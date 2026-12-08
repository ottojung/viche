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


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
