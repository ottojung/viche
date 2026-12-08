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
import collections
import glob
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


# Founder-facing daily summary, independently scheduled.
WINDOW = 24 * 3600
LINE_MAX = 300
NEEDS_FOUNDER = re.compile(r"^\s*NEEDS-FOUNDER:\s*(.+)$", re.M)
# An external scheduler floods Town Hall with operational records that can quote
# the phrase "NEEDS-FOUNDER". They are not requests to the Founder and must not
# crowd the real, once-posted asks out of the bounded "Needs you" line.
SCHEDULER_TURN = re.compile(r"^\s*\[scheduler-turn\b", re.I)
# The "Needs you" line is a 300-char attention surface, not the durable record
# (Founder directive 2026-11-16 §4; Constitution VI). A volatile topic such as
# disk capacity can be posted several times a day with different forecasts;
# showing an older, more alarming reading beside a newer one presents as two
# current asks what is one superseded ask. Supersede only a small, explicit
# vocabulary of volatile topics; every other ask keeps the id-only behaviour.
NEEDS_TOPICS = (
    ("disk", re.compile(r"\b(?:disk|filesystem|free space|storage|quarantine)\b", re.I)),
    ("models", re.compile(r"\b(?:model|quota|rate[- ]limit)\b", re.I)),
)
NEEDS_ITEM_MAX = 110

town = pathlib.Path(os.environ.get("VICHE_TOWN_ROOT", "/var/lib/lubko/wd/viche"))
state = pathlib.Path(os.environ.get("VICHE_STATE_ROOT", "/var/lib/lubko/wd/viche-state"))
home = pathlib.Path(os.environ.get("HOME", "/home/lubko"))
ant_state = pathlib.Path(os.environ.get(
    "ANTONINA_HOST_XDG_STATE_HOME",
    os.environ.get("XDG_STATE_HOME", str(home / ".local/state")))) / "antonina"
ant_config = pathlib.Path(os.environ.get("XDG_CONFIG_HOME", str(home / ".config"))) / "antonina/config.json"
townhall = os.environ.get("VICHE_TOWNHALL_ID", "302")
other_repos = [p for p in os.environ.get("VICHE_DIGEST_REPOS", str(home / "soring301")).split(":") if p]


class Unavailable(Exception):
    pass


def run(args, timeout=60):
    try:
        done = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise Unavailable(str(error)[:80])
    if done.returncode != 0:
        raise Unavailable((done.stderr.strip() or "exit %d" % done.returncode)[-80:])
    return done.stdout


def antonina_json(*args):
    try:
        return json.loads(run(["antonina", *args, "--json"]))
    except ValueError:
        raise Unavailable("unparseable antonina output")


def age(seconds):
    if seconds < 3600:
        return "%dm" % (seconds // 60)
    if seconds < 2 * 86400:
        return "%dh" % (seconds // 3600)
    return "%dd" % (seconds // 86400)


def iso_epoch(value):
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return datetime.datetime.fromisoformat(str(value).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def guarded(fn, label):
    try:
        return fn()
    except Unavailable as error:
        return "%s unavailable (%s)" % (label, error)
    except Exception as error:  # a digest line must never take the others down
        return "%s unavailable (%s)" % (label, type(error).__name__)


def git_log(repo, since, ref):
    """Non-merge commits since `since`, each as {subject, files}."""
    out = run(["git", "-C", str(repo), "log", ref, "--no-merges", "--since=@%d" % since,
               "--format=%x00%s", "--name-only"])
    changes = []
    for chunk in out.split("\0")[1:]:
        lines = [line.strip() for line in chunk.split("\n")]
        changes.append({"subject": lines[0], "files": [line for line in lines[1:] if line]})
    return changes


def line_viche(now):
    try:
        run(["git", "-C", str(town), "fetch", "-q", "origin", "main"], timeout=40)
        ref = "FETCH_HEAD"
    except Unavailable:
        ref = "main"
    changes = git_log(town, now - WINDOW, ref)
    # Act 31 status carriers are bookkeeping for the landing before them, not work.
    changes = [c for c in changes if not c["subject"].startswith("Act 21 suite-status for ")]
    code = [c for c in changes if any(not f.startswith("records/") for f in c["files"])]
    records = sum(1 for c in changes if c["files"] and c not in code)  # empty commits count as neither
    head = "; ".join(c["subject"][:70] for c in code[:3])
    return "Shipped (Viche main): %d law/code change(s), %d records-only commit(s)%s%s" % (
        len(code), records, queue_summary(), (" — " + head) if head else "")


def queue_summary():
    """Act 31 integration queue: what is waiting, and what came back to its proposer."""
    root = pathlib.Path(os.environ.get("VICHE_STATE_ROOT", "/var/lib/lubko/wd/viche-state"))
    try:
        entries = json.loads((root / "delivery" / "queue.json").read_text()).get("entries", [])
    except (OSError, ValueError):
        return ""
    count = {}
    for e in entries:
        count[e.get("status")] = count.get(e.get("status"), 0) + 1
    parts = [("%d awaiting review" % (count.get("awaiting_review", 0) + count.get("reviewing", 0))),
             ("%d stalled review" % count.get("review_stalled", 0)),
             ("%d approved, not yet landed" % count.get("approved", 0))]
    parts = [p for p in parts if not p.startswith("0 ")]
    return "; queue: " + (", ".join(parts) if parts else "empty")


def line_elsewhere(now):
    parts = []
    for repo in other_repos:
        name = pathlib.Path(repo).name
        try:
            try:
                run(["git", "-C", repo, "fetch", "-q", "origin", "main"], timeout=40)
                ref = "FETCH_HEAD"
            except Unavailable:
                ref = "origin/main"
            changes = git_log(repo, now - WINDOW, ref)
            parts.append("%s main %d commit(s)" % (name, len(changes)))
        except Unavailable:
            parts.append("%s unavailable" % name)
    closed = []
    for page in range(1, 11):
        issues = antonina_json("board", "list", "--state", "closed", "--page", str(page))
        if not isinstance(issues, list):
            raise Unavailable("board list shape")
        for issue in issues:
            when = iso_epoch(issue.get("updatedAt") or issue.get("lastActivityAt"))
            if when is not None and when >= now - WINDOW:
                closed.append(issue.get("title", "")[:50])
        if len(issues) == 0:
            break
    detail = (" — " + "; ".join(closed[:3])) if closed else ""
    return "Shipped (elsewhere): %s; board issues closed (whole board): %d%s" % (", ".join(parts) or "none tracked", len(closed), detail)


def all_agents():
    agents = []
    for page in range(1, 100):
        data = antonina_json("agent", "list", "--page", str(page), "--limit", "100")
        if data.get("unreadable"):
            raise Unavailable("%d unreadable agent records" % len(data["unreadable"]))
        batch = data.get("agents") or []
        agents += batch
        if len(batch) < 100:
            return agents
    raise Unavailable("agent pagination incomplete")


def line_agents(now, agents):
    done = [a for a in agents if (a.get("finished_at") or 0) >= now - WINDOW]
    states = collections.Counter(a.get("state") for a in done)
    running = sum(1 for a in agents if a.get("state") == "running")
    return "Agent runs finished: %d (%d clean, %d failed, %d stopped/killed); %d running now" % (
        len(done), states.get("clearexit", 0), states.get("failed", 0),
        states.get("stopped", 0) + states.get("killed", 0), running)


def line_handoffs(now):
    out = run(["python3", str(town / "government/obligation-expiry.py"), "queue", "list-open", str(town)])
    rows = [r.split("\t") for r in out.split("\n") if r.strip()]
    if not rows:
        return "Blocked (handoffs): none open"
    oldest = rows[0]
    created = iso_epoch(oldest[0]) or now
    return "Blocked (handoffs): %d open, oldest %s — %s" % (len(rows), age(now - created), oldest[2][:120])


def founder_incident_clause():
    """Act 35 §7(4): open Founder-found incidents and their trend.

    The durable ledger is kept by government/founder-incidents.py; the digest
    only reports it. A missing tool in a minimal fixture is not an error, but an
    unreadable ledger is reported as unavailable, never as "none".
    """
    script = town / "government/founder-incidents.py"
    if not script.is_file():
        return ""
    try:
        proc = subprocess.run([sys.executable, str(script), "report", "--digest"],
                              capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return "Founder-found: unavailable"
    text = proc.stdout.strip()
    if proc.returncode != 0 or not text:
        return "Founder-found: unavailable"
    return text


def line_cases(now):
    index = json.loads((state / "institutional-cases/index.json").read_text())
    cases = []
    for path in sorted((state / "institutional-cases").glob("*.json")):
        if path.name.startswith("archive-") or path.name == "index.json":
            continue
        try:
            case = json.loads(path.read_text())
        except ValueError:
            continue
        if isinstance(case, dict) and case.get("state") == "open":
            cases.append(case)
    auto_today = sum(1 for c in index.get("auto_closed", []) if (c.get("closed_at") or 0) >= now - WINDOW)
    if not cases:
        base = "Blocked (cases): none open; auto-closed in window: %d" % auto_today
    else:
        oldest = min(cases, key=lambda c: c.get("first_seen", now))
        base = "Blocked (cases): %d open, oldest %s (%s, owner %s); auto-closed in window: %d" % (
            len(cases), age(now - oldest.get("first_seen", now)), oldest.get("signal"),
            oldest.get("owner"), auto_today)
    incident = founder_incident_clause()
    if not incident:
        return base
    room = LINE_MAX - len(incident) - 2
    if len(base) > room:
        base = base[:max(0, room - 1)].rstrip(" ;,") + "…"
    return base + "; " + incident


def scan_logs(now):
    """Model steps, context tokens and provider-limit errors per consumer in the window."""
    since_ms = (now - WINDOW) * 1000
    steps = collections.Counter()
    tokens = collections.Counter()
    limits = collections.Counter()
    for meta_path in glob.glob(str(ant_state / "agents/*/meta.json")):
        log = pathlib.Path(meta_path).with_name("output.log")
        try:
            if log.stat().st_mtime < now - WINDOW:
                continue
            meta = json.loads(pathlib.Path(meta_path).read_text())
        except (OSError, ValueError):
            continue
        title = (meta.get("title") or "") + " " + (meta.get("cwd") or "")
        # Group by task title prefix, not a list of named projects.
        head = title.split()[0].rstrip(":") if title.split() else ""
        who = "town" if head == "Viche" else (
            head if head.isidentifier() and len(head) <= 48 else "other")
        with open(log, errors="replace") as handle:
            for line in handle:
                if line.startswith('{"type":"step_finish"'):
                    try:
                        event = json.loads(line)
                    except ValueError:
                        continue
                    if event.get("timestamp", 0) < since_ms:
                        continue
                    t = event.get("part", {}).get("tokens") or {}
                    steps[who] += 1
                    tokens[who] += int(t.get("input", 0)) + int((t.get("cache") or {}).get("read", 0)) \
                        + int(t.get("output", 0)) + int(t.get("reasoning", 0))
                elif line.startswith('{"type":"error"'):
                    try:
                        event = json.loads(line)
                    except ValueError:
                        continue
                    if event.get("timestamp", 0) < since_ms:
                        continue
                    kind = (event.get("error") or {}).get("type") or ""
                    if kind in ("provider.quota", "provider.free-limit") or "usage limit" in str(event.get("error")):
                        limits["quota"] += 1
                    elif kind == "provider.rate-limit":
                        limits["rate"] += 1
    return steps, tokens, limits


def line_quota(scan):
    steps, tokens, _ = scan
    total = sum(tokens.values())
    if total == 0:
        return "Quota split: no model steps completed in the window"
    def pct(value):
        share = 100 * value / total
        return "<1%" if 0 < share < 0.5 else "%d%%" % round(share)
    labels = (["town"] if tokens.get("town") else []) + sorted(
        k for k in tokens if k not in ("town", "other"))
    if tokens.get("other"):
        labels.append("other")
    split = ", ".join("%s %s" % (k, pct(tokens[k])) for k in labels) or "none"
    return "Quota split (context+output tokens): %s — %.1fM tokens over %d steps" % (
        split, total / 1e6, sum(steps.values()))


def cooling_models(models, now):
    """Currently cooling cooldown entries for exactly these model IDs."""
    cooling = {}
    for path in glob.glob(str(ant_state / "model-cooldowns/*.json")):
        try:
            entry = json.loads(pathlib.Path(path).read_text())
        except (OSError, ValueError):
            continue
        if entry.get("model") in models and (entry.get("until") or 0) > now:
            cooling[entry["model"]] = entry
    return cooling


def knowledge_allowlist_models():
    """Model IDs the knowledge offices can actually launch, or None if absent.

    The offices dispatch through a dedicated free-only Antonina config
    (knowledge-free-dispatch.sh), not the global ladder. A quota outage that
    empties this list blocks all four offices while the global "Models:" line
    can still show usable paid or Go routes. Reading the real allowlist keeps a
    repeated refusal from staying invisible.
    """
    path = state / "knowledge/free-allowlist/antonina/config.json"
    if not path.is_file():
        return None
    data = json.loads(path.read_text())
    entries = data.get("models") if isinstance(data, dict) else None
    if not isinstance(entries, list):
        raise ValueError("knowledge allowlist malformed")
    return [e["model"] for e in entries
            if isinstance(e, dict) and isinstance(e.get("model"), str)]


def line_models(now, scan):
    models = [m["model"] for m in json.loads(ant_config.read_text())["models"]]
    cooling = cooling_models(models, now)
    _, _, limits = scan
    detail = "; ".join("%s %s for %s" % (m.split("/")[-1], e["reason"].replace("_", " "), age(e["until"] - now))
                       for m, e in sorted(cooling.items(), key=lambda kv: kv[1]["until"]))
    funding = ""
    try:
        risk = json.loads((state / "economy/report.json").read_text()).get("funding_risk")
        if risk:
            funding = "; free-model funding risk: %s" % risk
    except (OSError, ValueError):
        pass
    try:
        res = json.loads((state / "economy/resources.json").read_text())
        flagged = []
        for key, r in sorted(res.get("resources", {}).items()):
            if key == "model_funding" or r.get("status", "ok") == "ok":
                continue
            part = "%s %s" % (key.replace("disk:", "disk "), r["status"])
            if r.get("used_pct") is not None:
                part += " %.0f%%" % r["used_pct"]
            if r.get("hours_to_full") is not None:
                part += ", full in %s" % age(r["hours_to_full"] * 3600)
            flagged.append(part)
        funding += "; resources: " + ("; ".join(flagged) if flagged else "all ok")
        if res.get("needs_founder"):
            funding += " (NEEDS-FOUNDER)"
    except (OSError, ValueError, KeyError, TypeError):
        pass
    try:
        kb_models = knowledge_allowlist_models()
        if kb_models:
            kb_cooling = cooling_models(kb_models, now)
            funding += "; knowledge free-only %d/%d usable" % (
                len(kb_models) - len(kb_cooling), len(kb_models))
            if kb_cooling:
                earliest = min((e.get("until") or 0) for e in kb_cooling.values())
                if earliest > now:
                    funding += " (earliest returns in %s)" % age(earliest - now)
    except (OSError, ValueError, KeyError, TypeError):
        funding += "; knowledge free-only unavailable"
    return "Models: %d/%d usable now%s; provider limit errors in window: %d quota, %d rate%s" % (
        len(models) - len(cooling), len(models), (" — " + detail) if detail else "", limits["quota"], limits["rate"], funding)


def line_inaction(now):
    """Inaction as a cost: what was skipped, what expired, what was defaulted, who is quiet."""
    short = {"executive": "exec", "clerk": "clerk", "judiciary": "jud",
             "recovery-steward": "steward", "economy": "econ"}
    ran, skipped = collections.Counter(), collections.Counter()
    events = state / "dispatch-gate/events.tsv"
    if events.exists():
        for row in events.read_text().splitlines():
            cols = row.split("\t")
            if len(cols) >= 3 and cols[0].isdigit() and int(cols[0]) >= now - WINDOW:
                (ran if cols[2] == "dispatch" else skipped)[cols[1]] += 1
    gate = ", ".join("%s %d/%d" % (short.get(k, k), ran[k], skipped[k])
                     for k in sorted(set(ran) | set(skipped))) or "gate idle"
    expired = 0
    ledger = state / "obligations/ledger.jsonl"
    if ledger.exists():
        for row in ledger.read_text().splitlines():
            try:
                entry = json.loads(row)
            except ValueError:
                continue
            when = iso_epoch(entry.get("at"))
            if entry.get("action") == "expired" and when is not None and when >= now - WINDOW:
                expired += 1
    defaulted = audited = 0
    proceed_reader = town / "government/obligation-expiry.py"
    if proceed_reader.is_file():
        for row in run(["python3", str(proceed_reader), "proceed", "list", str(town), str(state), "all"]).splitlines():
            fields = row.split("\t")
            if len(fields) < 2:
                raise Unavailable("invalid proceed ledger row")
            if fields[1] == "proceeded":
                defaulted += 1
            elif fields[1].startswith("audited-"):
                defaulted += 1
                audited += 1
    else:
        # Compatibility with older detached test fixtures.
        proceed_dir = town / "records/proceed"
        for path in proceed_dir.glob("P-*.txt"):
            status = re.search(r"^status:\s*(\S+)", path.read_text(), re.M)
            if status and status.group(1) == "proceeded":
                defaulted += 1
            elif status and status.group(1).startswith("audited-"):
                defaulted += 1
                audited += 1
    quiet = []
    branches = pathlib.Path(os.environ.get("VICHE_SEATS_ROOT", "/var/lib/lubko/wd/viche-seats")) / "branches"
    for name, label in (("executive", "exec"), ("judiciary", "jud"), ("innovation-office", "innov"),
                        ("economy", "econ"), ("recovery-steward", "steward")):
        tree = branches / name
        if not (tree / ".git").exists():
            continue
        try:
            stamp = int(run(["git", "-C", str(tree), "log", "-1", "--format=%ct", "HEAD"]).strip())
            quiet.append("%s %s" % (label, age(now - stamp)))
        except (Unavailable, ValueError):
            quiet.append("%s ?" % label)
    return "Inaction: passes run/skipped %s; obligations expired %d; by default %d (%d audited); last commit %s" % (
        gate, expired, defaulted, audited, ", ".join(quiet) or "n/a")


def townhall_needs_messages(now):
    """Town Hall messages within WINDOW, newest first, deduplicated by id.

    The digest used to read only page 1. A high-rate external scheduler can push
    a substantive NEEDS-FOUNDER line onto a later page while it is still well
    inside WINDOW, hiding an open Founder decision from "Needs you". Scan every
    page that still holds in-window messages instead. Messages are returned
    newest first by `board show`, so stop at the last page (a short page) or as
    soon as a page is entirely older than the window. A failed page read is an
    Unavailable, never an empty result. Messages without an id (test doubles)
    are not deduplicated. A message with an unreadable createdAt timestamp is
    also Unavailable, never silently omitted from the scan.
    """
    messages = []
    seen = set()
    for page in range(1, 1000):
        show = antonina_json("board", "show", "--id", townhall, "--page", str(page))
        batch = show.get("messages")
        if not isinstance(batch, list):
            raise Unavailable("board show messages shape")
        in_window = 0
        for message in batch:
            when = iso_epoch(message.get("createdAt"))
            if when is None:
                raise Unavailable("board show message createdAt shape")
            if when < now - WINDOW:
                continue
            in_window += 1
            mid = message.get("id")
            if mid is not None:
                if mid in seen:
                    continue
                seen.add(mid)
            messages.append(message)
        if in_window == 0 or len(batch) < 50:
            break
    return messages


def needs_topic(text):
    """Volatile topic of an ask, or None for asks that must not be superseded."""
    for name, pattern in NEEDS_TOPICS:
        if pattern.search(text):
            return name
    return None


def clip_ask(text, limit=NEEDS_ITEM_MAX):
    """Fit one ask in `limit` chars without cutting a word or sentence short."""
    if len(text) <= limit:
        return text
    marker = " … (see detail)"
    budget = limit - len(marker)
    head = text[:budget].rsplit(" ", 1)[0].rstrip(" ,;:.")
    return (head or text[:budget].rstrip()) + marker


def fit_needs_line(items, limit=LINE_MAX):
    """Render the line whole; never amputate an ask at the line boundary."""
    prefix = "Needs you: "
    if not items:
        return prefix + "nothing"
    chosen = list(items)
    while True:
        hidden = len(items) - len(chosen)
        suffix = " … +%d more on Town Hall" % hidden if hidden else ""
        text = prefix + "; ".join(chosen) + suffix
        if len(text) <= limit:
            return text
        if len(chosen) <= 1:
            return prefix + clip_ask(items[0], limit - len(prefix) - len(suffix)) + suffix
        chosen.pop()


def registry_needs(now):
    """Act 35 §2(1): reconcile institution registries against activation records.

    The comparison and its dated durable artifact are produced by
    government/institutional-cases.py; the digest only reports the
    discrepancies. Absence of the program in a minimal fixture is not an error.
    """
    script = town / "government/institutional-cases.py"
    if not script.is_file():
        return []
    try:
        proc = subprocess.run(
            [sys.executable, str(script), "registry", "--now", str(int(now)), "--print"],
            capture_output=True, text=True, timeout=30)
        if proc.returncode != 0:
            return ["institution registry reconciliation failed"]
        data = json.loads(proc.stdout)
        return ["institution registry: " + item["detail"]
                for item in data.get("discrepancies", [])
                if isinstance(item, dict) and item.get("detail")]
    except (OSError, ValueError, subprocess.SubprocessError):
        return ["institution registry reconciliation unavailable"]


def not_operating_needs(now):
    """Founder self-repair directive (2026-12-03): an institution that has produced
    no output in its interval is reported as "Not operating: NAME" on the board.
    A Founder-facing attention line must show one that has stayed open for over a
    day, otherwise a persistent failure repeats identically and is never seen.
    The board is read here; an unreadable board is reported, never treated as zero.
    """
    found = []
    try:
        for page in range(1, 11):
            issues = antonina_json("board", "list", "--state", "open", "--page", str(page))
            if not isinstance(issues, list):
                raise Unavailable("board list shape")
            for issue in issues:
                title = issue.get("title") or ""
                if not title.lower().startswith("not operating:"):
                    continue
                when = iso_epoch(issue.get("createdAt") or issue.get("updatedAt")
                                 or issue.get("lastActivityAt"))
                if when is None:
                    continue
                if now - when >= 86400:
                    name = title.split(":", 1)[1].strip() or title
                    found.append("Not operating %s: %s (#%s)" % (
                        age(now - when), name[:60], issue.get("number", "?")))
            if len(issues) == 0:
                break
    except Unavailable:
        return ["board unreadable, so Not operating issues may be missing"]
    return found


def line_needs(now, scan_ok):
    needs = []
    try:
        models = [m["model"] for m in json.loads(ant_config.read_text())["models"]]
        cooling = cooling_models(models, now)
        if models and len(cooling) == len(models):
            needs.append("every configured model is rate-limited or out of quota (add quota or a model)")
    except (OSError, ValueError, KeyError):
        pass
    # The knowledge offices launch only from their own free-only allowlist. If
    # every entry there is cooling, all four offices are blocked even when the
    # global ladder still has usable Go or paid routes. Without this, a repeated
    # identical refusal never changes an input and stays silent for days.
    try:
        kb_models = knowledge_allowlist_models()
        kb_cooling = cooling_models(kb_models or [], now)
        if kb_models and len(kb_cooling) == len(kb_models):
            earliest = min((e.get("until") or 0) for e in kb_cooling.values())
            needs.append("knowledge offices blocked: all %d free-only models cooling (earliest returns in %s)"
                         % (len(kb_models), age(max(0, earliest - now))))
    except (OSError, ValueError, KeyError, TypeError):
        pass
    needs.extend(registry_needs(now))
    needs.extend(not_operating_needs(now))
    # Machine-derived needs go first: if the bounded line has to drop items,
    # it drops the oldest Town Hall asks, never an unacknowledged Founder
    # message or an unreadability warning.
    inbox = state / "founder-inbox"
    try:
        acked = {p.name for p in (inbox / "ack").iterdir()} if (inbox / "ack").exists() else set()
        pending = []
        for sub in ("pending", "sent"):
            if (inbox / sub).exists():
                pending += [p for p in (inbox / sub).iterdir()
                            if p.name.split(".")[0] not in acked and now - p.stat().st_mtime > 3600]
        if pending:
            needs.append("%d Founder message(s) unacknowledged for over an hour" % len(pending))
    except OSError:
        pass
    try:
        seen_topics = set()
        messages = sorted(townhall_needs_messages(now),
                          key=lambda m: iso_epoch(m.get("createdAt")) or 0,
                          reverse=True)
        for message in messages:
            body = message.get("body") or ""
            if message.get("author") == "Vitalik" or SCHEDULER_TURN.match(body):
                continue
            for match in NEEDS_FOUNDER.finditer(body):
                ask = match.group(1).strip()
                topic = needs_topic(ask)
                if topic is not None:
                    if topic in seen_topics:
                        continue  # a newer reading of this volatile topic already stands
                    seen_topics.add(topic)
                needs.append(clip_ask(ask))
    except Unavailable:
        needs.append("Town Hall unreadable, so requests may be missing")
    return fit_needs_line(needs)


def build(now):
    stamp = datetime.datetime.fromtimestamp(now, datetime.timezone.utc)
    try:
        agents = all_agents()
        agents_line = line_agents(now, agents)
    except Unavailable as error:
        agents_line = "Agent runs: unavailable (%s)" % error
    try:
        scan = scan_logs(now)
        scan_ok = True
    except OSError:
        scan, scan_ok = (collections.Counter(), collections.Counter(), collections.Counter()), False
    lines = [
        "Viche daily digest — %s (24h to %s); detail in %s/digest/, records/handoffs/, institutional-cases/index.json; no model call" % (
            stamp.strftime("%Y-%m-%d"), stamp.strftime("%H:%MZ"), state),
        guarded(lambda: line_viche(now), "Shipped (Viche main):"),
        guarded(lambda: line_elsewhere(now), "Shipped (elsewhere):"),
        agents_line,
        guarded(lambda: line_handoffs(now), "Blocked (handoffs):"),
        guarded(lambda: line_cases(now), "Blocked (cases):"),
        line_quota(scan) if scan_ok else "Quota split: agent logs unavailable",
        guarded(lambda: line_models(now, scan), "Models:"),
        line_needs(now, scan_ok),
        guarded(lambda: line_inaction(now), "Inaction:"),
    ]
    lines = [(l if len(l) <= LINE_MAX else l[:LINE_MAX - 1] + "…") for l in lines]
    assert len(lines) == 10
    return "\n".join(lines) + "\n"


def digest_main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--post", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--now", type=float)
    args = parser.parse_args(argv)
    now = args.now or time.time()
    day = datetime.datetime.fromtimestamp(now, datetime.timezone.utc)
    out_dir = state / "digest"
    marker = out_dir / "last-posted"
    if args.post and not args.force:
        if day.hour < int(os.environ.get("VICHE_DIGEST_HOUR", "15")):
            return 0
        if marker.exists() and marker.read_text().strip() == day.strftime("%Y-%m-%d"):
            return 0
    digest = build(now)
    if not args.post:
        sys.stdout.write(digest)
        return 0
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / (day.strftime("%Y-%m-%d") + ".md")).write_text(digest)
    run(["antonina", "board", "comment", "--id", townhall, "--author", "Viche daily digest",
         "--body", digest], timeout=60)
    marker.write_text(day.strftime("%Y-%m-%d") + "\n")
    sys.stdout.write(digest)
    return 0



if __name__ == "__main__":
    raise SystemExit(digest_main(sys.argv[2:]) if sys.argv[1:2] == ["digest"] else main())
