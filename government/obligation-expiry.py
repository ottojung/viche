#!/usr/bin/env python3
"""Obligation expiry (Founder directive 2026-11-16, "Act 30" in LAWS.md).

Every obligation that the town's scripts inject into an office's prompt now has
an owner who can close it alone and an expiry time. When the time passes and
nobody has renewed it with a reason, the obligation is ARCHIVED, never deleted:
the original evidence is kept, the state becomes ``expired`` and the injection
stops. An expired obligation is explicitly *unverified*; expiry is not proof
that the underlying problem is fixed (Constitution VI: no misrepresenting
progress), it only stops the obligation from taxing every future pass.

Kinds handled
  receipt  state/continuity/reconciliation-OFFICE.json  (state awaiting_reconciliation)
           owner: the office named in the receipt
  handoff  records/handoffs/queue.jsonl                  (status open)
           owner: the office that holds the handoff (see its ``assigned-by``)
  mailbox  state/oversight/judiciary-mailbox/inbox/*     (unreviewed reports)
           owner: the Judiciary

Commands
  sweep [--now EPOCH]                 expire everything past its time (default)
  report                              JSON summary of live and expired obligations
  renew receipt OFFICE --reason TEXT  restart the clock for one receipt
  renew handoff ID --reason TEXT      restart the clock for one handoff
  close receipt OFFICE --evidence TXT owner closes its own receipt, no verifier needed

Environment
  VICHE_OBLIGATION_TTL_HOURS   default 72 (0 disables expiry)
  VICHE_TOWN_ROOT / VICHE_STATE_ROOT
"""
import argparse
import csv
import datetime as dt
import hashlib
import contextlib
import fcntl
import secrets
from pathlib import Path
import datetime
import json
import os
import pathlib
import re
import shutil
import sys
import tempfile
import time

TOWN = pathlib.Path(os.environ.get("VICHE_TOWN_ROOT", "/var/lib/lubko/wd/viche"))
STATE = pathlib.Path(os.environ.get("VICHE_STATE_ROOT", "/var/lib/lubko/wd/viche-state"))
LEDGER_DIR = STATE / "obligations"
CONTINUITY = STATE / "continuity"
HANDOFFS = TOWN / "records" / "handoffs"
MAILBOX = STATE / "oversight" / "judiciary-mailbox"

def handoff_ledger():
    return (HANDOFFS / "queue.jsonl").is_file()


def ttl_seconds():
    raw = os.environ.get("VICHE_OBLIGATION_TTL_HOURS", "72")
    try:
        hours = float(raw)
    except ValueError:
        hours = 72.0
    return int(hours * 3600) if hours > 0 else 0


def iso_to_epoch(text):
    if not isinstance(text, str) or not text:
        return None
    value = text.strip()
    # Accept second-precision (canonical) and minute-precision timestamps;
    # the latter occur in durable records such as handoffs (e.g. "2026-...T16:02Z").
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%MZ"):
        try:
            return datetime.datetime.strptime(value, fmt).replace(
                tzinfo=datetime.timezone.utc).timestamp()
        except ValueError:
            continue
    return None


def epoch_to_iso(epoch):
    return datetime.datetime.fromtimestamp(int(epoch), datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def atomic_write(path, text, mode=None):
    path = pathlib.Path(path)
    fd, name = tempfile.mkstemp(prefix=".tmp.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w") as handle:
            handle.write(text)
        if mode is not None:
            os.chmod(name, mode)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def ledger(entry):
    LEDGER_DIR.mkdir(parents=True, exist_ok=True)
    with open(LEDGER_DIR / "ledger.jsonl", "a") as handle:
        handle.write(json.dumps(entry, sort_keys=True) + "\n")


# --- receipts ---------------------------------------------------------------

def receipt_clock(receipt):
    """Epoch from which the receipt's time-to-live is counted."""
    start = iso_to_epoch(receipt.get("at"))
    renewed = iso_to_epoch(receipt.get("renewed_at"))
    candidates = [value for value in (start, renewed) if value is not None]
    return max(candidates) if candidates else None


def receipts():
    for path in sorted(CONTINUITY.glob("reconciliation-*.json")):
        try:
            data = json.loads(path.read_text())
        except (OSError, ValueError):
            continue
        if isinstance(data, dict):
            yield path, data


def expire_receipts(now, ttl):
    expired = []
    for path, data in receipts():
        if data.get("state") != "awaiting_reconciliation":
            continue
        clock = receipt_clock(data)
        if clock is None or ttl <= 0 or now - clock < ttl:
            continue
        archive = CONTINUITY / "archive"
        archive.mkdir(parents=True, exist_ok=True)
        stamp = re.sub(r"[^0-9A-Za-z]", "", str(data.get("at", "unknown")))
        copy = archive / (path.stem + "-" + stamp + ".original.json")
        if not copy.exists():
            shutil.copy2(path, copy)
        updated = dict(data)
        updated.update({
            "state": "expired",
            "expired_at": epoch_to_iso(now),
            "expired_unverified": True,
            "expiry_reason": "ttl_elapsed_without_renewal",
            "expiry_ttl_hours": ttl / 3600,
            "original_preserved": str(copy.relative_to(STATE)),
        })
        atomic_write(path, json.dumps(updated, separators=(",", ":")) + "\n", 0o600)
        age = (now - clock) / 3600
        ledger({"at": epoch_to_iso(now), "kind": "receipt", "id": data.get("office", path.stem),
                "age_hours": round(age, 1), "action": "expired"})
        expired.append(data.get("office", path.stem))
    return expired


# --- handoffs ---------------------------------------------------------------

def handoff_fields(path):
    fields = {}
    try:
        for line in path.read_text().splitlines():
            match = re.match(r"^([a-z-]+):\s*(.*)$", line)
            if match:
                fields[match.group(1)] = match.group(2)
    except OSError:
        pass
    return fields


def expire_handoffs(now, ttl):
    store = handoff_ledger()
    if store:
        changes = queue_expire(TOWN, now, ttl)
        for ident, age in changes:
            ledger({"at": epoch_to_iso(now), "kind": "handoff", "id": ident,
                    "age_hours": age, "action": "expired"})
        return [ident for ident, _ in changes]
    expired = []
    if not HANDOFFS.is_dir():
        return expired
    for path in sorted(HANDOFFS.glob("H-*.txt")):
        fields = handoff_fields(path)
        if fields.get("status") != "open":
            continue
        created = iso_to_epoch(fields.get("created"))
        renewed = iso_to_epoch(fields.get("renewed"))
        clock = max([v for v in (created, renewed) if v is not None], default=None)
        if clock is None or ttl <= 0 or now - clock < ttl:
            continue
        text = path.read_text()
        text = re.sub(r"(?m)^status: open$", "status: expired", text, count=1)
        if not text.endswith("\n"):
            text += "\n"
        text += "closed: %s\nnote: expired unverified after %dh without renewal (Act 30); evidence preserved\n" % (
            epoch_to_iso(now), ttl // 3600)
        atomic_write(path, text)
        ledger({"at": epoch_to_iso(now), "kind": "handoff", "id": fields.get("id", path.stem),
                "age_hours": round((now - clock) / 3600, 1), "action": "expired"})
        expired.append(fields.get("id", path.stem))
    return expired


# --- Judiciary mailbox -------------------------------------------------------

def mailbox_item_epoch(path):
    match = re.match(r"^(\d{8})T(\d{4})(\d{2})?Z", path.name)
    if match:
        date, hhmm, ss = match.group(1), match.group(2), match.group(3) or "00"
        try:
            return datetime.datetime.strptime(date + hhmm + ss, "%Y%m%d%H%M%S").replace(
                tzinfo=datetime.timezone.utc).timestamp()
        except ValueError:
            pass
    try:
        return path.stat().st_mtime
    except OSError:
        return None


def expire_mailbox(now, ttl):
    expired = []
    inbox = MAILBOX / "inbox"
    if not inbox.is_dir() or ttl <= 0:
        return expired
    target = MAILBOX / "expired"
    for path in sorted(inbox.iterdir()):
        if not path.is_file() or path.name.startswith("."):
            continue
        stamp = mailbox_item_epoch(path)
        if stamp is None or now - stamp < ttl:
            continue
        target.mkdir(parents=True, exist_ok=True)
        destination = target / path.name
        if destination.exists():
            destination = target / (path.name + "." + str(int(now)))
        os.replace(path, destination)
        ledger({"at": epoch_to_iso(now), "kind": "mailbox", "id": path.name,
                "age_hours": round((now - stamp) / 3600, 1), "action": "expired"})
        expired.append(path.name)
    return expired


# --- commands ---------------------------------------------------------------

def sweep(now):
    ttl = ttl_seconds()
    result = {"at": epoch_to_iso(now), "ttl_hours": ttl / 3600,
              "receipts": expire_receipts(now, ttl),
              "handoffs": expire_handoffs(now, ttl),
              "mailbox": expire_mailbox(now, ttl)}
    LEDGER_DIR.mkdir(parents=True, exist_ok=True)
    atomic_write(LEDGER_DIR / "latest.json", json.dumps(result, sort_keys=True) + "\n")
    return result


def report(now):
    ttl = ttl_seconds()
    live = {"receipts": [], "handoffs": [], "mailbox": 0}
    for _, data in receipts():
        if data.get("state") == "awaiting_reconciliation":
            clock = receipt_clock(data)
            live["receipts"].append({
                "office": data.get("office"),
                "expires_at": epoch_to_iso(clock + ttl) if clock and ttl else None})
    store = handoff_ledger()
    if store:
        for row in queue_list_open(TOWN):
            due = queue_expires(row, ttl)
            live["handoffs"].append({"id": row["id"], "expires_at": epoch_to_iso(due) if due is not None else None})
    elif HANDOFFS.is_dir():
        for path in sorted(HANDOFFS.glob("H-*.txt")):
            fields = handoff_fields(path)
            if fields.get("status") == "open":
                created = iso_to_epoch(fields.get("created"))
                renewed = iso_to_epoch(fields.get("renewed"))
                clock = max([v for v in (created, renewed) if v is not None], default=None)
                live["handoffs"].append({
                    "id": fields.get("id"),
                    "expires_at": epoch_to_iso(clock + ttl) if clock and ttl else None})
    inbox = MAILBOX / "inbox"
    if inbox.is_dir():
        live["mailbox"] = sum(1 for p in inbox.iterdir() if p.is_file() and not p.name.startswith("."))
    totals = {"receipt": 0, "handoff": 0, "mailbox": 0}
    ledger_path = LEDGER_DIR / "ledger.jsonl"
    if ledger_path.is_file():
        for line in ledger_path.read_text().splitlines():
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if entry.get("action") == "expired" and entry.get("kind") in totals:
                totals[entry["kind"]] += 1
    return {"at": epoch_to_iso(now), "ttl_hours": ttl / 3600, "live": live, "expired_total": totals}


def renew(kind, ident, reason, now):
    if not reason or not reason.strip():
        raise SystemExit("renewal requires a reason")
    if kind == "receipt":
        path = CONTINUITY / ("reconciliation-" + ident + ".json")
        data = json.loads(path.read_text())
        if data.get("state") != "awaiting_reconciliation":
            raise SystemExit("receipt %s is %s, not awaiting_reconciliation" % (ident, data.get("state")))
        data["renewed_at"] = epoch_to_iso(now)
        data["renewals"] = int(data.get("renewals", 0)) + 1
        data["renewal_reason"] = reason.strip()
        atomic_write(path, json.dumps(data, separators=(",", ":")) + "\n", 0o600)
    elif kind == "handoff":
        store = handoff_ledger()
        if store:
            queue_renew(TOWN, ident, reason, now)
            ledger({"at": epoch_to_iso(now), "kind": kind, "id": ident, "action": "renewed", "reason": reason.strip()})
            return
        path = HANDOFFS / (ident + ".txt")
        fields = handoff_fields(path)
        if fields.get("status") != "open":
            raise SystemExit("handoff %s is %s, not open" % (ident, fields.get("status")))
        text = path.read_text()
        if not text.endswith("\n"):
            text += "\n"
        text += "renewed: %s\nrenewal-reason: %s\n" % (epoch_to_iso(now), " ".join(reason.split()))
        atomic_write(path, text)
    else:
        raise SystemExit("unknown kind " + kind)
    ledger({"at": epoch_to_iso(now), "kind": kind, "id": ident, "action": "renewed", "reason": reason.strip()})


def close_receipt(office, evidence, now):
    if not evidence or not evidence.strip():
        raise SystemExit("closing a receipt requires evidence text")
    path = CONTINUITY / ("reconciliation-" + office + ".json")
    data = json.loads(path.read_text())
    if data.get("state") != "awaiting_reconciliation":
        raise SystemExit("receipt %s is %s" % (office, data.get("state")))
    data.update({"state": "closed_by_owner", "closed_at": epoch_to_iso(now),
                 "closed_by": office, "closure_evidence": evidence.strip(),
                 "independently_verified": False})
    atomic_write(path, json.dumps(data, separators=(",", ":")) + "\n", 0o600)
    ledger({"at": epoch_to_iso(now), "kind": "receipt", "id": office, "action": "closed_by_owner",
            "evidence": evidence.strip()})


def close_handoff(ident, evidence, now):
    if not evidence or not evidence.strip():
        raise SystemExit("closing a handoff requires evidence text")
    store = handoff_ledger()
    if store:
        queue_close(TOWN, ident, evidence, now)
        ledger({"at": epoch_to_iso(now), "kind": "handoff", "id": ident, "action": "closed_by_owner",
                "evidence": evidence.strip()})
        return
    path = HANDOFFS / (ident + ".txt")
    if not path.is_file():
        raise SystemExit("no such handoff: %s" % ident)
    fields = handoff_fields(path)
    if fields.get("status") != "open":
        raise SystemExit("handoff %s is %s, not open" % (ident, fields.get("status")))
    text = path.read_text()
    if not text.endswith("\\n"):
        text += "\\n"
    text = re.sub(r"(?m)^status: open$", "status: closed_by_owner", text, count=1)
    text += "closed: %s\n" % epoch_to_iso(now)
    text += "closed-by: owner\n"
    text += "closure-evidence: %s\n" % " ".join(evidence.split())
    text += "independently-verified: false\n"
    atomic_write(path, text)
    ledger({"at": epoch_to_iso(now), "kind": "handoff", "id": ident, "action": "closed_by_owner",
            "evidence": evidence.strip()})


# --- Normalized handoff storage and command API -----------------------------
QUEUE_STATES = {"open", "done", "superseded", "expired", "closed_by_owner"}

def queue_validate(row):
    if not isinstance(row, dict) or not re.fullmatch(r"H-[A-Za-z0-9_-]+", row.get("id", "")):
        raise ValueError("invalid handoff identity")
    if row.get("status") not in QUEUE_STATES:
        raise ValueError("invalid handoff state")
    if not all(isinstance(row.get(k), str) and row[k] for k in ("created", "work", "assigned-by", "evidence")):
        raise ValueError("missing handoff evidence or intent")
    if iso_to_epoch(row["created"]) is None:
        raise ValueError("invalid handoff creation time")
    return row

def queue_load(path):
    rows = {}
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        row = queue_validate(json.loads(line))
        if row["id"] in rows:
            raise ValueError("duplicate handoff: " + row["id"])
        rows[row["id"]] = row
    # Detect older agents writing live work in the legacy format. Never silently
    # drop it or pretend it is already represented by the new ledger.
    for old in path.parent.glob("H-*.txt"):
        if any(m.group(1).strip() == "open" for m in re.finditer(r"(?m)^status:\s*([^\n]*)$", old.read_text())):
            raise ValueError("legacy open handoff requires reconciliation: " + old.name)
    return rows

def queue_save(path, rows):
    fd, tmp = tempfile.mkstemp(prefix=".handoffs-", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as handle:
            for row in sorted(rows.values(), key=lambda r: r["id"]):
                handle.write(json.dumps(queue_validate(row), ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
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
def queue_transaction(town, write=False):
    path = Path(town) / "records/handoffs/queue.jsonl"
    with (path.parent / ".queue.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX if write else fcntl.LOCK_SH)
        rows = queue_load(path)
        yield rows
        if write:
            queue_save(path, rows)

def queue_open_row(rows, ident):
    if ident not in rows:
        raise ValueError("no such handoff: " + ident)
    row = rows[ident]
    if row["status"] != "open":
        raise ValueError("handoff is not open: " + ident)
    return row

def queue_list_open(town):
    with queue_transaction(town) as rows:
        return sorted((r for r in rows.values() if r["status"] == "open"), key=lambda r:(r["created"],r["id"]))

def queue_expires(row, ttl):
    times = [iso_to_epoch(row.get(k)) for k in ("created", "renewed")]
    return max(t for t in times if t is not None) + ttl if ttl > 0 else None

def queue_expire(town, now, ttl):
    expired = []
    with queue_transaction(town, True) as rows:
        for row in rows.values():
            due = queue_expires(row, ttl)
            if row["status"] == "open" and due is not None and now >= due:
                row.update(status="expired", closed=epoch_to_iso(now), note="expired unverified after %dh without renewal (Act 30); evidence preserved" % (ttl // 3600))
                expired.append((row["id"], round((now-due+ttl)/3600, 1)))
    return expired

def queue_renew(town, ident, reason, now):
    with queue_transaction(town, True) as rows:
        row = queue_open_row(rows, ident)
        row.setdefault("renewals", []).append({"at":epoch_to_iso(now),"reason":reason.strip()})
        row.update(renewed=epoch_to_iso(now), **{"renewal-reason": " ".join(reason.split())})

def queue_close(town, ident, evidence, now):
    with queue_transaction(town, True) as rows:
        row = queue_open_row(rows, ident)
        row.update(status="closed_by_owner", closed=epoch_to_iso(now), **{"closed-by":"owner","closure-evidence":evidence.strip(),"independently-verified":False})

def queue_main(args):
    cmd, town, *rest = args
    now = int(time.time())
    if cmd == "list-open" and not rest:
        for row in queue_list_open(town):
            print(row["created"], row["id"], row["work"], sep="\t")
    elif cmd == "add" and len(rest) == 3:
        authority, evidence, work = rest
        if not all(x.strip() and "\n" not in x and "\t" not in x for x in rest):
            raise ValueError("authority, evidence and work must be nonempty single-line fields")
        with queue_transaction(town, True) as rows:
            ident = "H-%d-%s" % (now, secrets.token_hex(4))
            if ident in rows:
                raise ValueError("identity collision")
            rows[ident] = {"id":ident, "status":"open", "assigned-by":authority, "created":epoch_to_iso(now), "evidence":evidence, "work":work}
        print(ident)
    elif cmd == "mark" and len(rest) == 3 and rest[1] in {"done","superseded","expired"}:
        ident, status, note = rest
        with queue_transaction(town, True) as rows:
            queue_open_row(rows, ident).update(status=status,closed=epoch_to_iso(now),note=note)
    elif cmd == "show" and len(rest) == 1:
        with queue_transaction(town) as rows:
            print(json.dumps(rows[rest[0]],ensure_ascii=False,indent=2,sort_keys=True))
    else:
        raise ValueError("usage: obligation-expiry.py queue add|list-open|mark|show TOWN ...")



def legacy_queue(args):
    command, town, *rest = args
    directory = Path(town) / "records/handoffs"
    if command == "list-open" and not rest:
        rows = []
        for path in directory.glob("H-*.txt"):
            row = handoff_fields(path)
            if row.get("status") == "open":
                rows.append((row["created"], row["id"], row["work"]))
        for row in sorted(rows):
            print(*row, sep="\t")
        return
    if command == "add" and len(rest) == 3:
        if any(directory.glob("H-*.txt")):
            raise ValueError("legacy handoffs require explicit reconciliation before new writes")
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / "queue.jsonl"
        # Exclusive creation prevents one initializing writer truncating another.
        with (directory / ".queue.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if not path.exists():
                queue_save(path, {})
        queue_main(args)
        return
    if command == "mark" and len(rest) == 3 and rest[1] in {"done", "superseded", "expired"}:
        ident, status, note = rest
        if not re.fullmatch(r"H-[A-Za-z0-9_-]+", ident):
            raise ValueError("invalid legacy handoff identity")
        path = directory / (ident + ".txt")
        row = handoff_fields(path)
        if row.get("status") != "open":
            raise ValueError("legacy handoff not open: " + ident)
        text = re.sub(r"(?m)^status: open$", "status: " + status, path.read_text(), count=1)
        atomic_write(path, text.rstrip("\n") + "\nclosed: " + epoch_to_iso(time.time()) + "\nnote: " + note + "\n")
        return
    raise ValueError("invalid queue operation or absent ledger")


def queue_command(args):
    if len(args) < 2:
        raise ValueError("queue add|list-open|mark|show TOWN ...")
    path = Path(args[1]) / "records/handoffs/queue.jsonl"
    if path.is_file():
        return queue_main(args)
    return legacy_queue(args)


def main(argv):
    if argv and argv[0] == "queue":
        try:
            queue_command(argv[1:])
            return 0
        except (OSError, ValueError, KeyError) as error:
            print("handoff queue: " + str(error), file=sys.stderr)
            return 1
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--now", type=int, default=None)
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("sweep")
    sub.add_parser("report")
    renew_p = sub.add_parser("renew")
    renew_p.add_argument("kind", choices=["receipt", "handoff"])
    renew_p.add_argument("ident")
    renew_p.add_argument("--reason", required=True)
    close_p = sub.add_parser("close")
    close_p.add_argument("kind", choices=["receipt", "handoff"])
    close_p.add_argument("ident")
    close_p.add_argument("--evidence", required=True)
    args = parser.parse_args(argv)
    if args.command in ("renew", "close") and not re.fullmatch(r"[A-Za-z0-9_-]+", args.ident):
        parser.error("invalid obligation identity")
    now = args.now if args.now is not None else int(os.environ.get("VICHE_OBLIGATION_NOW", time.time()))
    command = args.command or "sweep"
    if command == "sweep":
        print(json.dumps(sweep(now), sort_keys=True))
    elif command == "report":
        print(json.dumps(report(now), sort_keys=True, indent=2))
    elif command == "renew":
        renew(args.kind, args.ident, args.reason, now)
    elif command == "close":
        if args.kind == "receipt":
            close_receipt(args.ident, args.evidence, now)
        elif args.kind == "handoff":
            close_handoff(args.ident, args.evidence, now)
    return 0


# Act 30 bounded requests and their terminal history.
HEADER = ("id", "status", "requester", "addressee", "class", "created",
          "deadline", "source_sha256", "public_action")
TERMINAL = {"approved", "declined", "audited-upheld", "audited-reversed",
            "audited-concern", "withdrawn"}
ACTIVE = {"pending", "due", "proceeded"}
ID = re.compile(r"P-[A-Za-z0-9_-]+")
OFFICE = re.compile(r"[A-Za-z0-9_-]+")


def parse(raw):
    data = {}
    for line in raw.decode("utf-8").splitlines():
        key, sep, value = line.partition(":")
        if sep:
            data.setdefault(key, value.strip())
    return data


def validate(row):
    if not ID.fullmatch(row.get("id", "")):
        raise ValueError("invalid request identity")
    if row.get("status") not in ACTIVE | TERMINAL:
        raise ValueError("invalid request status: " + row["id"])
    for k in ("requester", "addressee"):
        if not OFFICE.fullmatch(row.get(k, "")):
            raise ValueError("invalid office in " + row["id"])
    if row.get("class") not in ("reversible", "irreversible"):
        raise ValueError("invalid request class")
    for k in ("created", "deadline"):
        dt.datetime.strptime(row[k], "%Y-%m-%dT%H:%M:%SZ")
    if row["created"] > row["deadline"]:
        raise ValueError("inverted request deadline")
    return row


def archive(town):
    path = town / "records/proceed/terminal.tsv"
    if not path.exists():
        return {}
    if not path.is_file() or path.is_symlink():
        raise ValueError("invalid terminal ledger path")
    result = {}
    with path.open(newline="", encoding="utf8") as f:
        reader = csv.DictReader(f, delimiter="\t")
        if tuple(reader.fieldnames or ()) != HEADER:
            raise ValueError("invalid terminal ledger schema")
        for row in reader:
            if None in row or any(v is None for v in row.values()):
                raise ValueError("malformed terminal ledger row")
            validate(row)
            if (row["id"] in result or row["status"] not in TERMINAL or
                    not re.fullmatch(r"[0-9a-f]{64}", row["source_sha256"])):
                raise ValueError("invalid terminal disposition: " + row["id"])
            result[row["id"]] = row
    return result


def merged(town, state):
    terminal = archive(town)
    result = {k: dict(v, action=v["public_action"] or
                      "[terminal history; nonpublic action omitted]") for k, v in terminal.items()}
    for folder in (town / "records/proceed", state / "proceed"):
        for path in sorted(folder.glob("P-*.txt")):
            if path.is_symlink():
                raise ValueError("symlink request record")
            row = validate(parse(path.read_bytes()))
            if path.stem != row["id"]:
                raise ValueError("request path identity mismatch")
            old = terminal.get(row["id"])
            if old:
                if any(row[k] != old[k] for k in ("requester", "addressee",
                        "class", "created", "deadline")):
                    raise ValueError("request identity conflicts with terminal ledger")
                if row["status"] != old["status"]:
                    if folder == state / "proceed":
                        raise ValueError("local request conflicts with terminal disposition: " + row["id"])
                    continue
            previous = result.get(row["id"])
            if previous and any(previous[k] != row[k] for k in
                               ("requester", "addressee", "class", "created", "deadline")):
                raise ValueError("local request conflicts with prior identity: " + row["id"])
            result[row["id"]] = row
    return terminal, result


def iso(epoch):
    return dt.datetime.fromtimestamp(epoch, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def one_line(parts):
    return " ".join(" ".join(parts).replace("\t", " ").replace("\r", " ").splitlines())


def proceed_atomic_write(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".request-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
        fd = os.open(path.parent, os.O_DIRECTORY)
        try: os.fsync(fd)
        finally: os.close(fd)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)


def locate(town, state, ident):
    if not ID.fullmatch(ident):
        raise ValueError("invalid request identity")
    for directory in (state / "proceed", town / "records/proceed"):
        path = directory / (ident + ".txt")
        if path.is_symlink():
            raise ValueError("symlink request record")
        if path.is_file():
            return path
    raise ValueError("no such request: " + ident)


def change(town, state, row, status, key, note, now):
    ident = row["id"]
    source = locate(town, state, ident)
    raw = source.read_text(encoding="utf-8")
    if parse(raw.encode()) != row:
        raise ValueError("request changed during transaction")
    updated, count = re.subn(r"(?m)^status: .*$", "status: " + status, raw)
    if count != 1:
        raise ValueError("ambiguous request status")
    updated = updated.rstrip("\n") + "\n" + key + ": " + note + "\n" + key + "-at: " + iso(now) + "\n"
    proceed_atomic_write(state / "proceed" / (ident + ".txt"), updated.encode())


def brief(town, rows, office, now):
    if not OFFICE.fullmatch(office):
        raise ValueError("invalid office")
    may, waiting, audit = [], [], []
    for row in sorted(rows.values(), key=lambda r:r["id"]):
        line = f'{row["id"]} | {row["requester"]} -> {row["addressee"]} | deadline {row["deadline"]} | {row.get("action","")}'
        if row["status"] in {"pending", "due"}:
            if row["requester"] == office and row["class"] == "reversible" and row["deadline"] <= iso(now):
                may.append(line)
            elif row["addressee"] == office:
                waiting.append(line + " [class " + row["class"] + "]")
        elif row["status"] == "proceeded" and office in {row["addressee"], "judiciary"}:
            audit.append(line + " | proceeded: " + row.get("proceed-note",""))
    if not (may or waiting or audit):
        return
    print("=== PROCEED-BY-DEFAULT LEDGER (state/proceed/ with legacy records/proceed/ fallback; Act 30) ===")
    if may:
        print("DEADLINE PASSED, NO ANSWER: you may now proceed on these reversible requests. Do the work, then run")
        print(f"python3 government/obligation-expiry.py proceed proceed {town} ID NOTE   (do not wait any longer):")
        print(*may,sep="\n")
    if waiting:
        print("WAITING ON YOU: answer before the deadline, or the requester proceeds without you and you audit afterwards")
        print(f"(python3 government/obligation-expiry.py proceed answer {town} ID approved|declined NOTE):")
        print(*waiting,sep="\n")
    if audit:
        print("PROCEEDED BY DEFAULT, AWAITING YOUR AFTER-THE-FACT AUDIT")
        print(f"(python3 government/obligation-expiry.py proceed audit {town} ID upheld|reversed|concern NOTE):")
        print(*audit,sep="\n")
    print("=== END PROCEED-BY-DEFAULT LEDGER ===")


def checkpoint(town, state, terminal, rows):
    # Publish only the terminal identity, disposition and source hash.
    # New private notes and action text are never exported by this command.
    result = dict(terminal)
    for ident, row in rows.items():
        if ident in result or row["status"] not in TERMINAL:
            continue
        raw = locate(town,state,ident).read_bytes()
        if parse(raw) != row: raise ValueError("request changed during checkpoint")
        result[ident] = {**{k:row[k] for k in HEADER[:-2]},
                         "source_sha256":hashlib.sha256(raw).hexdigest(),
                         "public_action":"[terminal history; nonpublic action omitted]"}
    writer = csv.DictWriter(sys.stdout,fieldnames=HEADER,delimiter="\t",lineterminator="\n")
    writer.writeheader()
    for ident in sorted(result): writer.writerow(result[ident])
    print(f"checkpoint: {len(result)} terminal; {sum(r['status'] in ACTIVE for r in rows.values())} active NOT captured",file=sys.stderr)


def execute(cmd, town, state, args):
    now = int(time.time())
    terminal, rows = merged(town,state)
    if cmd == "verify":
        print(f"Act 30 terminal ledger: {len(terminal)} dispositions, {len(rows)} merged requests")
    elif cmd == "ids":
        print("\n".join(sorted(terminal)))
    elif cmd == "list":
        which = args[0] if args else "all"
        if len(args)>1 or which not in ACTIVE | TERMINAL | {"all"}: raise ValueError("invalid list filter")
        for row in sorted(rows.values(), key=lambda r: r["id"]):
            if which == "all" or row["status"] == which:
                fields = (row["id"], row["status"], row["requester"] + ">" + row["addressee"],
                          row["class"], row["deadline"], row.get("action", ""))
                print("\t".join(v.replace("\t", " ").replace("\n", " ") for v in fields))
    elif cmd == "brief" and len(args)==1:
        brief(town, rows, args[0], now)
    elif cmd == "checkpoint" and not args:
        checkpoint(town,state,terminal,rows)
    elif cmd == "request" and len(args)>=5:
        requester,addressee,hours,kind = args[:4]
        action = one_line(args[4:])
        if not hours.isascii() or not hours.isdigit() or not 1<=int(hours)<=72 or not action.strip():
            raise ValueError("request requires action and 1–72 hours")
        while True:
            ident = f"P-{now}-{secrets.token_hex(4)}"
            if ident not in rows: break
        row = validate(dict(id=ident,status="pending",requester=requester,addressee=addressee,
                            **{"class":kind},created=iso(now),deadline=iso(now+int(hours)*3600),action=action))
        proceed_atomic_write(state / "proceed" / (ident+".txt"), "".join(f"{k}: {v}\n" for k,v in row.items()).encode())
        print(ident)
    elif cmd == "sweep" and not args:
        for ident,row in rows.items():
            if ident not in terminal and row["status"]=="pending" and row["deadline"]<=iso(now):
                change(town,state,row,"due","due-note","deadline passed without an answer",now)
    elif cmd in {"answer","proceed","audit"} and len(args)>=2:
        ident = args[0]
        if not ID.fullmatch(ident) or ident not in rows:
            raise ValueError("invalid or unknown request")
        if ident in terminal: raise ValueError("canonical terminal disposition; refusing replay")
        row = rows[ident]
        status = row["status"]
        if cmd == "proceed":
            if row["class"]!="reversible":
                print("Irreversible requests never proceed by default",file=sys.stderr); return 3
            if status=="approved": return 0
            if status not in {"pending","due"} or row["deadline"]>iso(now):
                raise ValueError("request cannot proceed before deadline or after disposition")
            change(town,state,row,"proceeded","proceed-note",one_line(args[1:]),now)
        elif cmd == "answer" and len(args)>=3 and args[1] in {"approved","declined"} and status in {"pending","due"}:
            change(town,state,row,args[1],"answer",one_line(args[2:]),now)
        elif cmd == "audit" and len(args)>=3 and args[1] in {"upheld","reversed","concern"} and status=="proceeded":
            change(town,state,row,"audited-"+args[1],"audit-note",one_line(args[2:]),now)
        else: raise ValueError("invalid request transition")
    else:
        raise ValueError("invalid command or arguments")
    return 0


def proceed_main(argv):
    if len(argv)<2:
        raise ValueError("usage: obligation-expiry.py proceed COMMAND TOWN [ARGS]")
    cmd,town,*args=argv
    town=pathlib.Path(town)
    state=pathlib.Path(os.environ.get("VICHE_STATE_ROOT","/var/lib/lubko/wd/viche-state"))
    # Preserve explicit state argument for the historical reader API.
    if cmd in {"verify","ids"} and len(args)==1:
        state=pathlib.Path(args.pop(0))
    if cmd=="list" and args and args[0] not in ACTIVE | TERMINAL | {"all"}:
        state=pathlib.Path(args.pop(0))
    if cmd in {"list","brief","ids","verify","checkpoint"} and not (state/"proceed").exists():
        return execute(cmd,town,state,args)
    directory=state/"proceed"
    directory.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (directory/".lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        return execute(cmd,town,state,args)



if __name__ == "__main__":
    if sys.argv[1:2] == ["proceed"]:
        try:
            sys.exit(proceed_main(sys.argv[2:]))
        except (OSError, ValueError, KeyError) as exc:
            print("proceed ledger: " + str(exc), file=sys.stderr)
            sys.exit(1)
    sys.exit(main(sys.argv[1:]))
