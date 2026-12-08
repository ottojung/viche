#!/usr/bin/env python3
"""Act 35 §7(4): durable, source-linked ledger of Founder-found incidents.

When the Founder (or an operator acting for the Founder) reports a failure the
Town had not reported, the incident is counted once under its first durable
record and is not removed until an independent disposition is recorded. The
daily digest reports each open incident and the trend, not only a count.

This is observation and reporting only (Act 35 §8(2)): it is not a gate, it
assigns no blame, and it does not decide whether the report is true. The
Judiciary's §7(2) record is the independent substantiation; this ledger stores
its disposition by reference.

The ledger is append-only JSONL under the state directory, so the original
record is never rewritten and a later disposition is an added event.

Usage:
  founder-incidents.py record --id ID --source REF --summary TEXT
                              [--owner OFFICE] [--found-at ISO]
  founder-incidents.py dispose --id ID --disposition confirmed|not-substantiated|
                              superseded|withdrawn --evidence REF --by OFFICE
  founder-incidents.py report [--json] [--digest] [--now EPOCH]

`--json` prints the folded state; `--digest` prints one bounded digest clause.
Exit status is 0 when the ledger was read or written; unreadable ledger rows
are reported as errors, never silently dropped.
"""
import argparse
import datetime
import fcntl
import hashlib
import json
import os
import pathlib
import re
import tempfile
import sys
import subprocess
import time

STATE = pathlib.Path(os.environ.get("VICHE_STATE_ROOT", "/var/lib/lubko/wd/viche-state"))
LEDGER = STATE / "liveness/founder-found-incidents.jsonl"
DISPOSITIONS = ("confirmed", "not-substantiated", "superseded", "withdrawn")
TREND_DAYS = 30
DIGEST_MAX = 150


def now_epoch():
    return int(time.time())


def iso(epoch):
    return datetime.datetime.fromtimestamp(epoch, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(value):
    try:
        return int(datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
                   .replace(tzinfo=datetime.timezone.utc).timestamp())
    except (TypeError, ValueError):
        raise SystemExit("founder-incidents: --found-at must be YYYY-MM-DDTHH:MM:SSZ")


def read_events():
    """Return (events, errors). A missing ledger is an empty ledger, not an error."""
    events, errors = [], []
    try:
        text = LEDGER.read_text()
    except FileNotFoundError:
        return events, errors
    except OSError as exc:
        raise SystemExit("founder-incidents: ledger unreadable: %s" % (exc.strerror or exc))
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            errors.append("line %d is not JSON" % number)
            continue
        if not isinstance(row, dict) or row.get("event") not in ("open", "disposition"):
            errors.append("line %d has no valid event" % number)
            continue
        if not isinstance(row.get("id"), str) or not row["id"]:
            errors.append("line %d has no incident id" % number)
            continue
        events.append(row)
    return events, errors


def append(event):
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with open(LEDGER, "a", encoding="utf-8") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        handle.write(json.dumps(event, sort_keys=True) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def fold(events):
    """Incidents keyed by id; the first open record wins, dispositions add."""
    incidents = {}
    for row in events:
        if row["event"] == "open":
            incidents.setdefault(row["id"], {"id": row["id"], "source": row.get("source"),
                                             "summary": row.get("summary"),
                                             "owner": row.get("owner"),
                                             "found_at": row.get("at"),
                                             "dispositions": []})
        elif row["id"] in incidents:
            incidents[row["id"]]["dispositions"].append(
                {"disposition": row.get("disposition"), "evidence": row.get("evidence"),
                 "by": row.get("by"), "at": row.get("at")})
    for incident in incidents.values():
        incident["open"] = not incident["dispositions"]
    return incidents


def cmd_record(args):
    events, _ = read_events()
    if any(r["event"] == "open" and r["id"] == args.id for r in events):
        print("founder-incidents: %s already recorded; not duplicated" % args.id)
        return 0
    at = parse_iso(args.found_at) if args.found_at else now_epoch()
    append({"event": "open", "id": args.id, "source": args.source,
            "summary": args.summary, "owner": args.owner, "at": at,
            "recorded_at": now_epoch()})
    return 0


def cmd_dispose(args):
    events, _ = read_events()
    incident = fold(events).get(args.id)
    if incident is None:
        raise SystemExit("founder-incidents: unknown incident %s" % args.id)
    if not incident["open"]:
        raise SystemExit("founder-incidents: %s already has a disposition" % args.id)
    append({"event": "disposition", "id": args.id,
            "disposition": args.disposition, "evidence": args.evidence,
            "by": args.by, "at": now_epoch()})
    return 0


def cmd_report(args):
    events, errors = read_events()
    incidents = fold(events)
    now = args.now if args.now is not None else now_epoch()
    horizon = now - TREND_DAYS * 86400
    opened = [i for i in incidents.values() if (i.get("found_at") or 0) >= horizon]
    closed = [i for i in incidents.values()
              if i["dispositions"] and (i["dispositions"][-1].get("at") or 0) >= horizon]
    open_ids = sorted(i["id"] for i in incidents.values() if i["open"])
    if args.json:
        print(json.dumps({"at": iso(now), "open": open_ids,
                          "trend": {"days": TREND_DAYS, "opened": len(opened),
                                    "closed": len(closed)},
                          "errors": errors}, sort_keys=True))
    elif args.digest:
        trend = "%dd +%d/-%d" % (TREND_DAYS, len(opened), len(closed))
        if open_ids:
            text = "Founder-found: %d open [%s], %s" % (
                len(open_ids), ", ".join(open_ids), trend)
        else:
            text = "Founder-found: none open, %s" % trend
        if errors:
            text += ", ledger unreadable"
        print(text[:DIGEST_MAX])
    else:
        for incident in sorted(incidents.values(), key=lambda i: (not i["open"], i.get("found_at") or 0)):
            state = "OPEN"
            if incident["dispositions"]:
                last = incident["dispositions"][-1]
                state = "%s by %s (%s)" % (last.get("disposition"), last.get("by"), last.get("evidence"))
            print("%s\t%s\t%s\t%s\t%s" % (incident["id"], state, incident.get("owner") or "-",
                                         iso(incident.get("found_at") or 0),
                                         (incident.get("summary") or "")[:160]))
        for error in errors:
            print("ledger error: " + error, file=sys.stderr)
    return 0


# Founder intake checkpoints contain only settled receipt identities, never
# message bodies or credentials. A checkpoint is a lower bound on what the
# clerk processed; it cannot authorize replay of instructions after its cut.
CURSOR = re.compile(r"sha256:[A-Za-z0-9_-]{43}")
RECEIPT = re.compile(r"[0-9a-f]{64}")


def intake_snapshot(q, floor=False):
    cursors = {key: (q / key).read_text().strip()
               for key in ("town-cursor", "feed-cursor")}
    if not all(CURSOR.fullmatch(value) for value in cursors.values()):
        raise ValueError("intake checkpoint needs two exact opaque anchors")
    if any((q / "pending").iterdir()):
        raise ValueError("pending Founder events must be reconciled first")
    acknowledged = {p.name for p in (q / "ack").iterdir()
                    if p.is_file() and not p.is_symlink()}
    sent = {p.stem: p for p in (q / "sent").glob("*.json")}
    if set(sent) != acknowledged:
        raise ValueError("sent and acknowledged events differ")
    unverified = []
    for key, file in sent.items():
        if not RECEIPT.fullmatch(key) or file.is_symlink():
            raise ValueError("malformed receipt")
        event = json.loads(file.read_text())
        if (event.get("author") != "Vitalik" or
                not isinstance(event.get("id"), str) or
                hashlib.sha256(event["id"].encode()).hexdigest() != key):
            if not floor:
                raise ValueError("receipt does not match an exact Founder event")
            unverified.append(key)
    return {"schema": "viche-founder-intake-checkpoint-v1",
            **cursors, "acknowledged": sorted(acknowledged - set(unverified)),
            "unverified": sorted(unverified)}


def cmd_checkpoint(args):
    q = args.inbox
    snapshot = intake_snapshot(q, args.floor)
    if intake_snapshot(q, args.floor) != snapshot:
        raise ValueError("intake state changed during capture; retry")
    print(json.dumps(snapshot, indent=2, sort_keys=True))
    return 0


def cmd_restore(args):
    if args.checkpoint.name == "recovery.json":
        raw = subprocess.check_output([sys.executable, str(pathlib.Path(__file__).with_name("history.py")),
            "recovery", "intake", "--root", str(args.checkpoint.parent.parent)])
        data = json.loads(raw)
    else:
        data = json.loads(args.checkpoint.read_text())
    if (not isinstance(data, dict) or set(data) !=
            {"schema", "town-cursor", "feed-cursor", "acknowledged", "unverified"} or
            data["schema"] != "viche-founder-intake-checkpoint-v1" or
            not all(isinstance(data[k], str) and CURSOR.fullmatch(data[k])
                    for k in ("town-cursor", "feed-cursor")) or
            not all(isinstance(data[k], list) for k in ("acknowledged", "unverified")) or
            not all(isinstance(k, str) and RECEIPT.fullmatch(k)
                    for k in data["acknowledged"] + data["unverified"]) or
            len(set(data["acknowledged"] + data["unverified"])) !=
            len(data["acknowledged"] + data["unverified"])):
        raise ValueError("invalid Founder intake checkpoint")
    q = args.inbox
    if q.exists() or q.is_symlink():
        raise ValueError("restore refuses existing or partial local state")
    q.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".intake-restore-", dir=q.parent) as temp:
        staging = pathlib.Path(temp) / "inbox"
        staging.mkdir(mode=0o700)
        for sub in ("pending", "sent", "ack"):
            (staging / sub).mkdir()
        for key in ("town-cursor", "feed-cursor"):
            (staging / key).write_text(data[key] + "\n")
        for key in data["acknowledged"]:
            (staging / "ack" / key).touch()
        if data["unverified"]:
            (staging / "recovery-unverified.json").write_text(json.dumps(data["unverified"]) + "\n")
        (staging / "recovery-review-required").write_text(
            "Checkpoint restored. Reconcile newer Founder events against "
            "durable records before dispatch.\n")
        os.rename(staging, q)
    print("Founder intake checkpoint restored; newer events require reconciliation")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    record = sub.add_parser("record")
    record.add_argument("--id", required=True)
    record.add_argument("--source", required=True)
    record.add_argument("--summary", required=True)
    record.add_argument("--owner")
    record.add_argument("--found-at")
    record.set_defaults(func=cmd_record)
    dispose = sub.add_parser("dispose")
    dispose.add_argument("--id", required=True)
    dispose.add_argument("--disposition", required=True, choices=DISPOSITIONS)
    dispose.add_argument("--evidence", required=True)
    dispose.add_argument("--by", required=True)
    dispose.set_defaults(func=cmd_dispose)
    report = sub.add_parser("report")
    report.add_argument("--json", action="store_true")
    report.add_argument("--digest", action="store_true")
    report.add_argument("--now", type=int)
    report.set_defaults(func=cmd_report)
    checkpoint = sub.add_parser("checkpoint-intake")
    checkpoint.add_argument("--inbox", type=pathlib.Path, default=STATE / "founder-inbox")
    checkpoint.add_argument("--floor", action="store_true", help="record unmatched receipts as unresolved, never acknowledged")
    checkpoint.set_defaults(func=cmd_checkpoint)
    restore = sub.add_parser("restore-intake")
    restore.add_argument("checkpoint", type=pathlib.Path)
    restore.add_argument("--inbox", type=pathlib.Path, default=STATE / "founder-inbox")
    restore.set_defaults(func=cmd_restore)
    args = parser.parse_args()
    try:
        return args.func(args)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        print("founder records: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
