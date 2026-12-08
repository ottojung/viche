#!/usr/bin/env python3
"""Durable Act 19 queue. One JSON row per handoff, atomic serialized updates."""
import contextlib
import datetime
import fcntl
import json
import os
from pathlib import Path
import re
import secrets
import sys
import tempfile
import time

STATES = {"open", "done", "superseded", "expired", "closed_by_owner"}

def stamp(now):
    return datetime.datetime.fromtimestamp(now, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def clock(value):
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%MZ"):
        try:
            return datetime.datetime.strptime(value, fmt).replace(tzinfo=datetime.timezone.utc).timestamp()
        except (TypeError, ValueError):
            pass
    return None

def fields(text):
    result = {}
    for line in text.splitlines():
        m = re.fullmatch(r"([a-z-]+):\s*(.*)", line)
        if m:
            result[m[1]] = m[2]
    return result

def validate(row):
    if not isinstance(row, dict) or not re.fullmatch(r"H-[A-Za-z0-9_-]+", row.get("id", "")):
        raise ValueError("invalid handoff identity")
    if row.get("status") not in STATES:
        raise ValueError("invalid handoff state")
    if not all(isinstance(row.get(k), str) and row[k] for k in ("created", "work", "assigned-by", "evidence")):
        raise ValueError("missing handoff evidence or intent")
    if clock(row["created"]) is None:
        raise ValueError("invalid handoff creation time")
    return row

def load(path):
    rows = {}
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        row = validate(json.loads(line))
        if row["id"] in rows:
            raise ValueError("duplicate handoff: " + row["id"])
        rows[row["id"]] = row
    # Detect older agents writing live work in the legacy format. Never silently
    # drop it or pretend it is already represented by the new ledger.
    for old in path.parent.glob("H-*.txt"):
        if any(m.group(1).strip() == "open" for m in re.finditer(r"(?m)^status:\s*([^\n]*)$", old.read_text())):
            raise ValueError("legacy open handoff requires reconciliation: " + old.name)
    return rows

def save(path, rows):
    fd, tmp = tempfile.mkstemp(prefix=".handoffs-", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as handle:
            for row in sorted(rows.values(), key=lambda r: r["id"]):
                handle.write(json.dumps(validate(row), ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
        fd = os.open(path.parent, os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

@contextlib.contextmanager
def transaction(town, write=False):
    path = Path(town) / "records/handoffs/queue.jsonl"
    with (path.parent / ".queue.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX if write else fcntl.LOCK_SH)
        rows = load(path)
        yield rows
        if write:
            save(path, rows)

def open_row(rows, ident):
    if ident not in rows:
        raise ValueError("no such handoff: " + ident)
    row = rows[ident]
    if row["status"] != "open":
        raise ValueError("handoff is not open: " + ident)
    return row

def list_open(town):
    with transaction(town) as rows:
        return sorted((r for r in rows.values() if r["status"] == "open"), key=lambda r:(r["created"],r["id"]))

def expires(row, ttl):
    times = [clock(row.get(k)) for k in ("created", "renewed")]
    return max(t for t in times if t is not None) + ttl if ttl > 0 else None

def expire(town, now, ttl):
    expired = []
    with transaction(town, True) as rows:
        for row in rows.values():
            due = expires(row, ttl)
            if row["status"] == "open" and due is not None and now >= due:
                row.update(status="expired", closed=stamp(now), note="expired unverified after %dh without renewal (Act 30); evidence preserved" % (ttl // 3600))
                expired.append((row["id"], round((now-due+ttl)/3600, 1)))
    return expired

def renew(town, ident, reason, now):
    with transaction(town, True) as rows:
        row = open_row(rows, ident)
        row.setdefault("renewals", []).append({"at":stamp(now),"reason":reason.strip()})
        row.update(renewed=stamp(now), **{"renewal-reason": " ".join(reason.split())})

def close(town, ident, evidence, now):
    with transaction(town, True) as rows:
        row = open_row(rows, ident)
        row.update(status="closed_by_owner", closed=stamp(now), **{"closed-by":"owner","closure-evidence":evidence.strip(),"independently-verified":False})

def main(args):
    cmd, town, *rest = args
    now = int(time.time())
    if cmd == "list-open" and not rest:
        for row in list_open(town):
            print(row["created"], row["id"], row["work"], sep="\t")
    elif cmd == "add" and len(rest) == 3:
        authority, evidence, work = rest
        if not all(x.strip() and "\n" not in x and "\t" not in x for x in rest):
            raise ValueError("authority, evidence and work must be nonempty single-line fields")
        with transaction(town, True) as rows:
            ident = "H-%d-%s" % (now, secrets.token_hex(4))
            if ident in rows:
                raise ValueError("identity collision")
            rows[ident] = {"id":ident, "status":"open", "assigned-by":authority, "created":stamp(now), "evidence":evidence, "work":work}
        print(ident)
    elif cmd == "mark" and len(rest) == 3 and rest[1] in {"done","superseded","expired"}:
        ident, status, note = rest
        with transaction(town, True) as rows:
            open_row(rows, ident).update(status=status,closed=stamp(now),note=note)
    elif cmd == "show" and len(rest) == 1:
        with transaction(town) as rows:
            print(json.dumps(rows[rest[0]],ensure_ascii=False,indent=2,sort_keys=True))
    else:
        raise ValueError("usage: handoff-queue.sh add|list-open|mark|show TOWN ...")

if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (OSError, ValueError, KeyError) as error:
        print("handoff-ledger: " + str(error), file=sys.stderr)
        sys.exit(1)
