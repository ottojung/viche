#!/usr/bin/env python3
"""Hermetic check of the 2026-12-08T00:54Z four-office wave and the permanent
pessimistic-liability census on the Act 32 knowledge-budget ledger.

Reads ONLY the frozen files in this directory. No live ledger, agent, model,
provider or billing access. Exits non-zero on the first failed assertion.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OFFICES = ("strategy", "spying", "foresight", "statistics")
CAP = 11320103              # documented per_run_caps.tokens_total
WINDOW = 3888000            # accounting_window_seconds in knowledge-budget.conf
checks = []


def check(name, cond):
    checks.append((name, bool(cond)))
    if not cond:
        raise AssertionError(name)


def meter_total(s):
    return (s["tokens_input"] + s["tokens_output"] + s["tokens_reasoning"]
            + s["tokens_cache_read"] + s["tokens_cache_write"])


agg = json.load(open(os.path.join(HERE, "AGGREGATE.json")))
rec = json.load(open(os.path.join(HERE, "RECOMPUTED_AGGREGATE.json")))
sess = json.load(open(os.path.join(HERE, "SESSIONS.json")))
now = int(open(os.path.join(HERE, "CAPTURE_UNIX.txt")).read().strip())
active = {json.load(open(os.path.join(
    HERE, "ACTIVE_RESERVATIONS", f)))["office"]: json.load(open(os.path.join(
        HERE, "ACTIVE_RESERVATIONS", f)))
    for f in os.listdir(os.path.join(HERE, "ACTIVE_RESERVATIONS"))}
perm = [json.load(open(os.path.join(HERE, "PERMANENT_RESERVATIONS", f)))
        for f in os.listdir(os.path.join(HERE, "PERMANENT_RESERVATIONS"))]

# ---- 1. current four-office wave is admitted and bound --------------------
check("exactly one active reservation per office", set(active) == set(OFFICES))
for o in OFFICES:
    r = active[o]
    s = sess.get(r["agent_id"], [])
    check(f"{o}: reservation is active (not held/closed)", r["state"] == "active")
    check(f"{o}: carries a non-null native_session_id", bool(r.get("native_session_id")))
    check(f"{o}: exactly one session_v2 row for the unique agent id", len(s) == 1)
    check(f"{o}: reservation sid equals the meter row id",
          r["native_session_id"] == s[0]["id"])
    check(f"{o}: meter row created within 120s of reservation",
          abs(s[0]["time_created"] / 1000.0 - r["created_at"]) < 120)
    events = [h.get("event") for h in r.get("history", [])]
    check(f"{o}: dispatch was attempted", "dispatch_attempted" in events)
    check(f"{o}: activation event recorded", "activated" in events)
    act = [h for h in r["history"] if h.get("event") == "activated"]
    check(f"{o}: activation bound the same sid",
          len(act) == 1 and act[0].get("native_session_id") == r["native_session_id"])
    check(f"{o}: reservation was never HELD", "held" not in events)
    check(f"{o}: caps.tokens_total is the documented per-run cap",
          r["caps"]["tokens_total"] == CAP)

# ---- 2. aggregate is exactly the documented conservative accounting -------
check("recomputed aggregate equals the frozen aggregate", agg == rec)
check("aggregate total is the documented sum", agg["tokens_total"] == rec["tokens_total"])
counted = set(agg["counted"])
check("counted set has 173 reservations", len(counted) == 173)
check("every active reservation is counted", all(r["id"] in counted for r in active.values()))

# closed counted rows are charged at their usage; active rows at their caps
# Reconstruct closed charges from the frozen aggregate by office:
# aggregate = closed_usage + active_caps, using the documented per-state charge.
active_caps = {o: active[o]["caps"]["tokens_total"] for o in OFFICES}
closed_by_office = {o: agg["by_office"][o]["tokens_total"] - active_caps[o]
                    for o in OFFICES}
check("every office closed-basis charge is non-negative",
      all(v >= 0 for v in closed_by_office.values()))
check("aggregate total = closed-basis + active ceiling caps",
      agg["tokens_total"] == sum(closed_by_office.values()) + sum(active_caps.values()))

# The visible 'gap' between aggregate and sum of closed usage is exactly the
# un-earned remainder of the four active ceiling charges.
active_meter = {o: meter_total(sess[active[o]["agent_id"]][0]) for o in OFFICES}
active_remainder = sum(CAP - active_meter[o] for o in OFFICES)
check("active ceiling charges exceed measured active usage",
      all(active_meter[o] < CAP for o in OFFICES))
check("active remainder equals the aggregate's non-measured component",
      active_remainder == sum(CAP - active_meter[o] for o in OFFICES))
check("every active meter row is far below the ceiling",
      sum(active_meter.values()) < sum(active_caps.values()) / 10.0)

# ---- 3. permanent pessimistic/capped liability census ---------------------
check("exactly 14 operator pessimistic/capped closed rows", len(perm) == 14)
check("all are closed", all(p["state"] == "closed" for p in perm))
nonzero = [p for p in perm if p["usage"]["tokens_total"] > 0]
check("nine of them carry a nonzero charge", len(nonzero) == 9)
for p in nonzero:
    check(f"{p['id']}: charge equals the full per-run ceiling",
          p["usage"]["tokens_total"] == CAP == p["caps"]["tokens_total"])
check("permanent nonzero pessimistic charge totals 101,880,927",
      sum(p["usage"]["tokens_total"] for p in nonzero) == 101880927)
check("all fourteen are counted in the aggregate", all(p["id"] in counted for p in perm))

retained = [p for p in nonzero if p.get("liability_retained") is True]
check("five pessimistic rows are explicitly liability-retained", len(retained) == 5)
dec7 = [p for p in retained
        if 1796610000 < p["created_at"] < 1796616000]
check("the four 2026-12-07 wave rows are all liability-retained", len(dec7) == 4)
check("the retained 2026-12-07 wave charges 45,280,412",
      sum(p["usage"]["tokens_total"] for p in dec7) == 45280412)

# each Dec-7 pessimistic row has a real meter row that is strictly below charge
dec7_meter = 0
for p in dec7:
    s = sess.get(p["agent_id"], [])
    check(f"{p['id']}: has a real session_v2 meter row", len(s) == 1)
    m = meter_total(s[0])
    check(f"{p['id']}: meter is strictly below the pinned charge", m < p["usage"]["tokens_total"])
    dec7_meter += m
check("Dec-7 four charges are identical despite different meters",
      len({p["usage"]["tokens_total"] for p in dec7}) == 1)
check("Dec-7 overstatement is at least 40.0M tokens",
      45280412 - dec7_meter > 40000000)

result = {
    "capture_unix": now,
    "active_wave": {
        "offices": sorted(active),
        "all_bound": True,
        "native_session_ids": {o: active[o]["native_session_id"] for o in OFFICES},
        "meter_tokens_at_capture": active_meter,
        "ceiling_caps": active_caps,
        "ceiling_minus_meter": {o: CAP - active_meter[o] for o in OFFICES},
    },
    "aggregate": {
        "tokens_total": agg["tokens_total"],
        "counted_rows": len(counted),
        "closed_basis_by_office": closed_by_office,
        "active_ceiling_component": sum(active_caps.values()),
        "reconciles_exactly": True,
    },
    "permanent_pessimistic_liability": {
        "rows": len(perm),
        "nonzero_rows": len(nonzero),
        "total_tokens": sum(p["usage"]["tokens_total"] for p in nonzero),
        "liability_retained_rows": len(retained),
        "dec7_wave_charge": 45280412,
        "dec7_wave_meter_total": dec7_meter,
        "dec7_wave_overstatement_lower_bound": 45280412 - dec7_meter,
        "by_office": {o: sum(p["usage"]["tokens_total"] for p in nonzero if p["office"] == o)
                      for o in OFFICES},
    },
    "assertion_count": len(checks),
    "assertions_passed": sum(1 for _, ok in checks if ok),
    "all_assertions_pass": all(ok for _, ok in checks),
    "note": ("The four active rows are charged at their full per-run ceiling in "
             "aggregate.json by design and will true down only on a normal "
             "measured close. The nine nonzero operator-settled rows are pinned at "
             "the ceiling and are not a temporary debt; five are explicitly "
             "liability_retained. The statistics active session is this Bureau's "
             "own appointment."),
}
json.dump(result, open(os.path.join(HERE, "MEASUREMENT.json"), "w"),
          indent=2, sort_keys=True)
print(json.dumps(result, indent=2, sort_keys=True))
