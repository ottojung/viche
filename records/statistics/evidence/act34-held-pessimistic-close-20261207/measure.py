#!/usr/bin/env python3
"""Hermetic check of the 2026-12-07 held-then-pessimistic-close episode.

Reads ONLY the frozen files in this directory. No live ledger, agent, model,
provider or billing access. Exits non-zero on the first failed assertion.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OFFICES = ("strategy", "spying", "foresight", "statistics")
checks = []


def check(name, cond):
    checks.append((name, bool(cond)))
    if not cond:
        raise AssertionError(name)


def total_tokens(s):
    # inclusive upper estimate: every counter field summed
    return (s["tokens_input"] + s["tokens_output"] + s["tokens_reasoning"]
            + s["tokens_cache_read"] + s["tokens_cache_write"])


def conservative_tokens(s):
    # cache_read may be a subset of input, so do not double count it
    return (max(s["tokens_input"], s["tokens_cache_read"])
            + s["tokens_output"] + s["tokens_reasoning"] + s["tokens_cache_write"])


agg = json.load(open(os.path.join(HERE, "AGGREGATE.json")))
sessions = json.load(open(os.path.join(HERE, "SESSIONS.json")))
res = {o: json.load(open(os.path.join(HERE, "RESERVATIONS", f + ".json")))
       for o, f in {
           "strategy": "r1796612051-75uWV5dT",
           "spying": "r1796612064-A0rw49mJ",
           "foresight": "r1796615737-bQAntbP4",
           "statistics": "r1796615742-9CPuY2Sa",
       }.items()}

check("aggregate has a counted list", isinstance(agg.get("counted"), list))
check("session file has one row per office", all(len(sessions[o]) == 1 for o in OFFICES))

charged = {}
actual = {}
conserv = {}
for o in OFFICES:
    r = res[o]
    s = sessions[o][0]
    check(f"{o}: reservation closed", r["state"] == "closed")
    check(f"{o}: held for the unbound reason",
          r.get("held_reason") == "meter_or_session_binding_unknown_after_launch")
    check(f"{o}: native session id is null in the reservation", r.get("native_session_id") is None)
    check(f"{o}: usage source is pessimistic, not measured",
          r["usage"].get("source") == "unmetered_pessimistic_charge")
    check(f"{o}: cost not reported", r["usage"].get("cost_reported") is False)
    check(f"{o}: reservation is in the aggregate counted set", r["id"] in agg["counted"])
    # binding control: the session was created within two minutes of the reservation
    check(f"{o}: session created within 120s of reservation",
          abs(s["time_created"] / 1000.0 - r["created_at"]) < 120)
    charged[o] = r["usage"]["tokens_total"]
    actual[o] = total_tokens(s)
    conserv[o] = conservative_tokens(s)
    check(f"{o}: actual meter (inclusive) is strictly below the charge", actual[o] < charged[o])
    check(f"{o}: actual meter (conservative) is strictly below the charge", conserv[o] < charged[o])

check("all four charges are identical despite different sessions",
      len(set(charged.values())) == 1)
check("the identical charge is the per-run ceiling 11320103",
      set(charged.values()) == {11320103})

charged_total = sum(charged.values())
actual_total = sum(actual.values())
conserv_total = sum(conserv.values())
result = {
    "offices": OFFICES,
    "charged_tokens_by_office": charged,
    "meter_tokens_inclusive_by_office": actual,
    "meter_tokens_conservative_by_office": conserv,
    "charged_total": charged_total,
    "meter_total_inclusive": actual_total,
    "meter_total_conservative": conserv_total,
    "overstatement_lower_bound_inclusive": charged_total - actual_total,
    "overstatement_upper_bound_conservative": charged_total - conserv_total,
    "charge_to_meter_ratio_inclusive": round(charged_total / actual_total, 3),
    "charge_to_meter_ratio_conservative": round(charged_total / conserv_total, 3),
    "assertion_count": len(checks),
    "assertions_passed": sum(1 for _, ok in checks if ok),
    "all_assertions_pass": all(ok for _, ok in checks),
    "caveat_statistics_session_still_running_at_capture": True,
    "note": ("The statistics session was still running at capture, so its meter "
             "counters can only have grown after the reservation closed; its "
             "actual-at-close is at most the captured value and its overstatement "
             "is at least the captured one. The other three sessions ended before "
             "the 04:43Z close."),
}
json.dump(result, open(os.path.join(HERE, "MEASUREMENT.json"), "w"), indent=2, sort_keys=True)
print(json.dumps(result, indent=2, sort_keys=True))
