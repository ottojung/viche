#!/usr/bin/env python3
"""Adopt evidence-backed quarantine entries into the Janitor ledger.

Material moved into ``VICHE_STATE_ROOT/quarantine`` outside the Janitor (observed
2026-12-04: three suite-compliance snapshot batches and one empty pnp directory)
can carry Act 12.4 manifests yet have no row in
``VICHE_STATE_ROOT/janitor/quarantined.tsv``.  Both
``janitor.sh reclaim_quarantined()`` and ``janitor-suite-archive.py roots()``
discover their work from that ledger, so unledgered material is invisible to
reclaim and to the Janitor's audit trail.

This tool scans direct children of the quarantine directory.  It adopts an entry
only when all of the following hold:

* the entry is a real directory or regular file, not a symlink, owned by the
  current user, and a direct child of the quarantine root;
* a manifest (MANIFEST.json, MANIFEST.txt or EVIDENCE.txt) declares a source
  inside ``VICHE_STATE_ROOT/branches`` and an ISO-8601 quarantine timestamp that
  is not in the future;
* the destination is not already recorded in the ledger.

For each adopted entry it appends an ordinary ledger row
``ts  src  dest  size_kb  quarantined_at``.  It never moves or deletes anything,
and it never invents evidence: entries without a validated manifest are reported
on stderr and left untouched.  The caller must hold the global Janitor lock; this
tool performs no locking of its own.
"""
import argparse
import json
import os
from pathlib import Path
import stat
import sys
from datetime import datetime, timezone

HEADER = "ts\tsrc\tdest\tsize_kb\tquarantined_at\n"


def iso_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(value):
    """Parse an ISO-8601 UTC timestamp; return integer epoch seconds or None."""
    if not value:
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        stamp = datetime.fromisoformat(text)
    except ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return int(stamp.timestamp())


def key_values(path):
    """Yield (key, value) pairs from a key=value or key: value text file."""
    try:
        lines = path.read_text(errors="replace").splitlines()
    except OSError:
        return
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            key, _, value = line.partition("=")
        elif ":" in line:
            key, _, value = line.partition(":")
        else:
            continue
        yield key.strip().lower(), value.strip()


def manifest_evidence(entry):
    """Return (source, quarantined_at) from the entry's manifest, or raise ValueError."""
    source = None
    at = None
    manifest_json = entry / "MANIFEST.json"
    if manifest_json.is_file() and not manifest_json.is_symlink():
        try:
            data = json.loads(manifest_json.read_text())
        except (OSError, ValueError) as exc:
            raise ValueError("MANIFEST.json unreadable: %s" % exc)
        if isinstance(data, dict):
            source = data.get("source") or source
            at = data.get("at") or at
    for name in ("MANIFEST.txt", "EVIDENCE.txt"):
        path = entry / name
        if not path.is_file() or path.is_symlink():
            continue
        for key, value in key_values(path):
            if key == "source" and source is None:
                source = value
            elif key == "at" and at is None:
                at = value
    if not source:
        raise ValueError("manifest declares no source")
    if not at:
        raise ValueError("manifest declares no quarantine timestamp")
    epoch = parse_iso(at)
    if epoch is None:
        raise ValueError("unparseable quarantine timestamp: %r" % at)
    if epoch <= 0:
        raise ValueError("non-positive quarantine timestamp: %r" % at)
    if epoch > int(datetime.now(timezone.utc).timestamp()):
        raise ValueError("future quarantine timestamp: %r" % at)
    return source, epoch


def disk_kb(path):
    """Approximate ``du -sk`` for a directory tree or file, without following links."""
    total = 0
    if path.is_symlink():
        return 0
    try:
        info = path.lstat()
    except OSError:
        return 0
    total += info.st_blocks * 512
    if stat.S_ISDIR(info.st_mode):
        for base, dirs, files in os.walk(path, followlinks=False):
            for name in list(dirs):
                child = os.path.join(base, name)
                if os.path.islink(child):
                    dirs.remove(name)
                    try:
                        total += os.lstat(child).st_blocks * 512
                    except OSError:
                        pass
            for name in files:
                try:
                    total += os.lstat(os.path.join(base, name)).st_blocks * 512
                except OSError:
                    pass
    return (total + 1023) // 1024


def ledger_state(path):
    """Return the set of recorded destinations; validate a present header."""
    if not path.exists():
        return set()
    lines = path.read_text(errors="replace").splitlines(keepends=True)
    if not lines:
        return set()
    if lines[0] != HEADER:
        raise ValueError("unexpected quarantine ledger header in %s" % path)
    dests = set()
    for line in lines[1:]:
        fields = line.rstrip("\n").split("\t")
        if len(fields) == 5:
            dests.add(fields[2])
    return dests


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--state", required=True, help="Viche state root")
    parser.add_argument("--quarantine-dir", help="default: STATE/quarantine")
    parser.add_argument("--dry-run", action="store_true", help="print rows, write nothing")
    args = parser.parse_args(argv)

    state = Path(args.state).resolve()
    quarantine = Path(args.quarantine_dir or state / "quarantine").resolve()
    ledger = state / "janitor" / "quarantined.tsv"
    branches = state / "branches"

    if not quarantine.is_dir():
        print("janitor: no quarantine directory at %s" % quarantine, file=sys.stderr)
        return 0
    try:
        known = ledger_state(ledger)
    except ValueError as exc:
        print("janitor: %s" % exc, file=sys.stderr)
        return 1
    except OSError as exc:
        print("janitor: cannot read %s: %s" % (ledger, exc), file=sys.stderr)
        return 1

    uid = os.getuid()
    rows = []
    skipped = []
    for entry in sorted(quarantine.iterdir(), key=lambda p: p.name):
        if entry.name in (".", ".."):
            continue
        try:
            info = entry.lstat()
        except OSError as exc:
            skipped.append((entry, "stat failed: %s" % exc))
            continue
        if stat.S_ISLNK(info.st_mode):
            skipped.append((entry, "symlink"))
            continue
        if not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)):
            skipped.append((entry, "not a directory or regular file"))
            continue
        if info.st_uid != uid:
            skipped.append((entry, "owner uid %s != %s" % (info.st_uid, uid)))
            continue
        if entry.resolve().parent != quarantine:
            skipped.append((entry, "not a direct child of the quarantine root"))
            continue
        dest = str(entry)
        if dest in known:
            continue
        try:
            source, epoch = manifest_evidence(entry)
        except ValueError as exc:
            skipped.append((entry, str(exc)))
            continue
        source_path = Path(source)
        if not source_path.is_absolute():
            skipped.append((entry, "manifest source is not absolute: %r" % source))
            continue
        if source_path != branches and branches not in source_path.parents:
            skipped.append((entry, "manifest source outside %s: %r" % (branches, source)))
            continue
        rows.append("\t".join((iso_now(), source, dest, str(disk_kb(entry)), str(epoch))))

    for row in rows:
        print(row)
    for entry, reason in skipped:
        print("janitor: not adopted %s: %s" % (entry.name, reason), file=sys.stderr)

    if args.dry_run or not rows:
        print("janitor: reconcile-quarantine %s%d entr%s"
              % ("dry-run " if args.dry_run else "", len(rows),
                 "y" if len(rows) == 1 else "ies"), file=sys.stderr)
        return 0

    try:
        ledger.parent.mkdir(parents=True, exist_ok=True)
        fresh = not ledger.exists()
        with ledger.open("a") as handle:
            if fresh:
                handle.write(HEADER)
            handle.write("\n".join(rows) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        dir_fd = os.open(ledger.parent, os.O_DIRECTORY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    except OSError as exc:
        print("janitor: cannot append to %s: %s" % (ledger, exc), file=sys.stderr)
        return 1
    print("janitor: reconcile-quarantine adopted %d entr%s"
          % (len(rows), "y" if len(rows) == 1 else "ies"), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
