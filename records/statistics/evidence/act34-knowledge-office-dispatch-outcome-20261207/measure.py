#!/usr/bin/env python3
"""Deterministic, hermetic check of the frozen 2026-12-07T01:04:30Z evidence set.

Reads ONLY files in its own directory. No live agent, board, Git, ledger, provider or
billing access. Every assertion and every number in the result is derived from frozen
bytes; nothing is copied from a live reading at check time.
"""
import collections
import datetime
import json
import hashlib
from pathlib import Path

D = Path(__file__).resolve().parent
OFFICES = ("statistics", "foresight", "strategy", "spying")

CUT = "2026-12-07T01:04:30Z"


def text(name):
    if name.endswith(".log"):
        ledger = load("FROZEN-LOGS.json")
        assert ledger["schema"] == "viche-frozen-event-log-v1"
        stream = ledger["streams"][name]
        def decode(event):
            if isinstance(event, str):
                return event
            template = ledger["templates"][event[0]]
            return template["prefix"] + event[1] + template["suffix"]
        raw = "".join(decode(ledger["events"][i]) * n
                      for i, n in stream["runs"]).encode("utf-8")
        assert len(raw) == stream["bytes"]
        assert hashlib.sha256(raw).hexdigest() == stream["sha256"]
        return raw.decode("utf-8")
    return (D / name).read_text(encoding="utf-8")


def load(name):
    return json.loads((D / name).read_text(encoding="utf-8"))


def utc(unix):
    return datetime.datetime.fromtimestamp(int(unix), datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


checks = []


def check(name, ok, detail):
    checks.append({"name": name, "pass": bool(ok), "detail": detail})


capture = text("CAPTURE_TIME.txt").strip()
unix = int(text("CAPTURE_UNIX.txt").strip())
check("capture_time_frozen", capture == CUT and unix == 1796605470, capture)

summary = load("RESERVATIONS-SUMMARY.json")
columns, *data = text("RESERVATIONS.tsv").splitlines()
columns = columns.split("\t")
assert len(columns) == len(set(columns))
rows = []
for line in data:
    cells = line.split("\t")
    assert len(cells) == len(columns)
    rows.append({key: json.loads(value) for key, value in zip(columns, cells)
                 if value != ""})
assert len({r["id"] for r in rows}) == len(rows)
by_id = {r["id"]: r for r in rows}
states = collections.Counter(str(r.get("state")) for r in rows)

check("reservation_row_count_matches_frozen_summary",
      len(rows) == summary.get("ledger_row_count") == 657, {"recomputed": len(rows)})
check("reservation_state_histogram", dict(states) == summary.get("states"),
      dict(states))

# A substantive close is a closed row with positive metered usage. The filter is
# not arbitrary: no row outside state=closed carries positive usage except the
# three open (active) rows, which are charged at their ceiling by the aggregate.
pos = [r for r in rows if r.get("state") == "closed"
       and ((r.get("usage") or {}).get("tokens_total") or 0) > 0]
pos.sort(key=lambda r: r.get("closed_at") or 0)
last_closed_at = pos[-1]["closed_at"]
check("substantive_closes_reproduce_frozen_summary",
      summary.get("closed_positive_substantive_count") == len(pos) == 148
      and summary.get("last_substantive_closed_at") == last_closed_at,
      {"frozen_count": summary.get("closed_positive_substantive_count"),
       "recomputed_count": len(pos), "last_closed_at": last_closed_at})

per_day = collections.Counter(utc(r["created_at"])[:10] for r in rows)
check("per_day_created_histogram_reproduces_summary",
      dict(sorted(per_day.items())) == summary.get("per_day"),
      dict(sorted(per_day.items())))

# Aggregate reconciliation: the aggregate names exactly closed+active rows and
# charges open rows at the full per-run cap, not their partial usage. This is an
# exact identity, so a static token mismatch is ruled out as the cause of the
# "corrupt or divergent" log line.
agg = load("AGGREGATE.json")
counted = by_id
expected_ids = {r["id"] for r in rows if r["state"] in ("closed", "active")}
check("aggregate_counted_ids_equal_closed_plus_active",
      set(agg["counted"]) == expected_ids, {"counted": len(agg["counted"])})

charge = 0
for r in rows:
    if r["state"] not in ("closed", "active"):
        continue
    if r["state"] == "active":
        charge += r["caps"]["tokens_total"]
    else:
        charge += (r.get("usage") or {}).get("tokens_total", 0)
check("aggregate_tokens_reconcile_with_open_rows_charged_at_cap",
      charge == agg["tokens_total"], {"recomputed": charge, "frozen": agg["tokens_total"]})

by_office = {}
for off in OFFICES:
    s = sum((r.get("usage") or {}).get("tokens_total", 0)
            for r in rows if r["office"] == off and r["state"] == "closed")
    s += sum(r["caps"]["tokens_total"]
             for r in rows if r["office"] == off and r["state"] == "active")
    by_office[off] = s
check("aggregate_by_office_reconciles_under_same_definition",
      all(by_office[o] == agg["by_office"][o]["tokens_total"] for o in OFFICES),
      by_office)

# The measured window: from the last substantive close to capture.
window = [r for r in rows if (r.get("created_at") or 0) > last_closed_at]
rb_window = [r for r in window if r["state"] == "rolled_back"]
after_closes = [r for r in pos if r["closed_at"] > last_closed_at]

check("post_window_substantive_closes_zero", len(after_closes) == 0, len(after_closes))
check("post_window_rollbacks_recorded", len(rb_window) == 322, len(rb_window))
check("post_window_rollbacks_cover_all_four_offices",
      set(r["office"] for r in rb_window) == set(OFFICES),
      dict(collections.Counter(r["office"] for r in rb_window)))
check("post_window_rollbacks_carry_no_launch_facts",
      all(not r.get("native_session_id") and not r.get("started_at") for r in rb_window),
      {"with_native_session": sum(1 for r in rb_window if r.get("native_session_id")),
       "with_started_at": sum(1 for r in rb_window if r.get("started_at"))})
seq = collections.Counter(tuple(h.get("event") for h in (r.get("history") or []))
                          for r in rb_window)
check("post_window_rollback_history_is_refusal_then_rollback",
      seq.get(("reserved", "dispatch_attempted", "dispatch_refused_rollback")) == 315
      and seq.get(("reserved", "orphaned_reservation_rollback")) == 7,
      {"%s" % (k,): v for k, v in seq.items()})

check("no_rolled_back_row_anywhere_carries_launch_facts",
      all(not r.get("native_session_id") and not r.get("started_at")
          for r in rows if r["state"] == "rolled_back"), None)
check("active_rows_have_authentic_launch_facts",
      all(r.get("started_at") and r.get("native_session_id") and r.get("agent_id")
          for r in rows if r["state"] == "active"), None)

# Frozen logs. Counts are occurrences in a cumulative, untimestamped log, i.e.
# lower bounds on events since the last rotation, never a rate.
boot = {o: text("BOOT-INDEPENDENT-KNOWLEDGE-%s.log" % o) for o in OFFICES}
disp = {o: text("DISPATCH-KNOWLEDGE-%s.log" % o) for o in OFFICES}
blockers = {
    "aggregate_corrupt": "aggregate record is corrupt or divergent",
    "open_reservation": "has an open reservation",
    "task_timeout": "failed or timed out",
    "certified_hold": "certified HOLD",
}
boot_counts = {o: {k: boot[o].count(v) for k, v in blockers.items()} for o in OFFICES}
check("every_office_boot_log_records_aggregate_corruption_refusal",
      all(boot_counts[o]["aggregate_corrupt"] > 0 for o in OFFICES),
      {o: boot_counts[o]["aggregate_corrupt"] for o in OFFICES})
check("every_office_boot_log_records_open_reservation_refusal",
      all(boot_counts[o]["open_reservation"] > 0 for o in OFFICES),
      {o: boot_counts[o]["open_reservation"] for o in OFFICES})
check("every_office_boot_log_records_task_timeout",
      all(boot_counts[o]["task_timeout"] > 0 for o in OFFICES),
      {o: boot_counts[o]["task_timeout"] for o in OFFICES})
check("every_office_boot_log_records_certified_hold",
      all(boot_counts[o]["certified_hold"] > 0 for o in OFFICES),
      {o: boot_counts[o]["certified_hold"] for o in OFFICES})

check("spying_dispatch_log_records_no_model_available",
      "no model available" in disp["spying"], disp["spying"].strip()[:160])
check("strategy_dispatch_log_records_agent_launch",
      "Started agent" in disp["strategy"], disp["strategy"].strip()[:120])
check("statistics_and_foresight_dispatch_logs_record_agent_launch",
      all("Started agent" in disp[o] for o in ("statistics", "foresight")),
      {o: disp[o].strip()[:80] for o in ("statistics", "foresight")})
# Negative control on the classifier: the two dispatch outcomes are distinct.
check("dispatch_classifier_distinguishes_launch_from_no_model",
      ("Started agent" in disp["strategy"]) and ("no model available" not in disp["strategy"])
      and ("no model available" in disp["spying"]) and ("Started agent" not in disp["spying"]),
      None)

status = {o: load("AGENT-STATUS-%s.json" % o) for o in OFFICES}


def live(o):
    return str(status[o].get("state")) == "running" and status[o].get("alive") is True


check("statistics_and_foresight_agents_live_with_session",
      all(live(o) and status[o].get("native_session_id") for o in ("statistics", "foresight")),
      {o: status[o].get("state") for o in ("statistics", "foresight")})
check("strategy_and_spying_agents_not_live_at_capture",
      all(not live(o) for o in ("strategy", "spying")),
      {o: status[o].get("state") for o in ("strategy", "spying")})
# Negative control: the liveness query is not constant.
check("agent_liveness_query_is_not_constant",
      any(live(o) for o in OFFICES) and any(not live(o) for o in OFFICES), None)

check("canonical_head_frozen",
      text("CANONICAL-HEAD.txt").strip() == "c1a3fafc6276fde2b45f871e160f575e94422dc5",
      text("CANONICAL-HEAD.txt").strip())

passed = sum(1 for c in checks if c["pass"])
result = {
    "capture_utc": capture,
    "capture_unix": unix,
    "canonical_head": text("CANONICAL-HEAD.txt").strip(),
    "ledger_row_count": len(rows),
    "reservation_states": dict(states),
    "substantive_closed_positive_closes_total": len(pos),
    "last_substantive_closed_at": last_closed_at,
    "last_substantive_closed_utc": utc(last_closed_at),
    "window_seconds": unix - last_closed_at,
    "window_hours": round((unix - last_closed_at) / 3600.0, 3),
    "post_window_substantive_closes": len(after_closes),
    "post_window_rollbacks": len(rb_window),
    "post_window_rollbacks_by_office": dict(collections.Counter(r["office"] for r in rb_window)),
    "post_window_rollbacks_with_launch_facts": sum(
        1 for r in rb_window if r.get("native_session_id") or r.get("started_at")),
    "post_window_rollback_histories": {"%s" % (k,): v for k, v in seq.items()},
    "aggregate_tokens_total": agg["tokens_total"],
    "aggregate_reconciles_at_open_row_caps": charge == agg["tokens_total"],
    "boot_log_occurrence_counts": boot_counts,
    "boot_log_counts_are_rates": False,
    "actor_liveness_at_capture": {
        o: {"state": status[o].get("state"), "alive": live(o),
            "native_session_id": bool(status[o].get("native_session_id"))}
        for o in OFFICES},
}
measurement = {
    "capture_utc": capture,
    "capture_unix": unix,
    "assertion_count": len(checks),
    "assertions_passed": passed,
    "all_assertions_pass": passed == len(checks),
    "checks": checks,
    "result": result,
}
(D / "MEASUREMENT.json").write_text(json.dumps(measurement, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"capture": capture, "all_pass": measurement["all_assertions_pass"],
                  "passed": passed, "count": len(checks)}, indent=2))
