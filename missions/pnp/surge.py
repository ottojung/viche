"""Batch mode: observed frontier only; no lease or worker mutations here."""
import json
from pathlib import Path
import sys
import time

from . import config, freshness, ledger, state

QUIET_SECONDS = 1200
OBSERVATION_MAX_AGE = 60
RECOVERY_WINDOW = 900
RECOVERY_MIN_SPAN = 600
RECOVERY_MIN_GAPS = 40
PUBLICATION_GRACE = 120
# A handful of newly seen witness-hint gaps is ordinary frontier churn, not a
# posting burst. Without a real threshold, once surge is active the steady
# trickle of arrivals refreshes last_busy every cycle and surge never clears,
# permanently suppressing research staffing and obsolete-worker retirement.
BURST_MIN_GAPS = 25
LEDGER_TAIL_BYTES = 256 * 1024
WITNESS_HINTS = ("two-lit", "two lit", "one-a-side", "one a side",
                 "fan-in-two", "fan in two", "table a", "representation")


def path():
    return Path(config.STATE_ROOT)/"cache"/"surge.json"


def load():
    try:
        obj = json.loads(path().read_text())
        return obj if isinstance(obj, dict) else {}
    except (OSError, ValueError):
        return {}


def decide(previous, snapshot, seen, now):
    """Do not interpret missing or stale observations as a quiet frontier."""
    observed = snapshot.get("observed")
    if type(observed) not in (int, float) or not 0 <= now-observed <= OBSERVATION_MAX_AGE:
        return previous
    ordinary = snapshot.get("ordinary")
    rows = snapshot.get("gaps", {})
    arrivals = [t for gid,t in seen.items() if gid in rows
                and type(t) in (int,float) and 0 <= now-t <= 300
                and any(h in str(rows[gid].get("title", "")).lower()
                        for h in WITNESS_HINTS)]
    witnesses = len(arrivals)
    # A large claimable frontier alone is not a posting burst: surge must not
    # permanently suppress staffing whenever ordinary gaps are plentiful.
    # Only a genuine burst of new witness-hint arrivals throttles new starts.
    # A sporadic trickle must never refresh the quiet timer, otherwise a
    # single burst keeps surge active indefinitely and permanently disables
    # the controller's staffing and retirement of terminal assignments.
    busy = type(ordinary) is int and ordinary >= 100 and witnesses >= BURST_MIN_GAPS
    last_busy = previous.get("last_busy")
    if busy:
        last_busy = observed
    elif witnesses >= BURST_MIN_GAPS:
        # Keep the batch alive through a genuine burst, but never refresh its
        # timer merely because an old arrival remains in-window.
        last_busy = max(last_busy or 0, min(observed, max(arrivals)))
    active = bool(busy or (type(last_busy) in (int, float)
                            and 0 <= observed-last_busy < QUIET_SECONDS))
    # Stale input never extends a burst; a fresh positive observation does.
    return {"active": active, "last_busy": last_busy, "observed": observed,
            "ordinary": ordinary, "new_witnesses": witnesses}


def yield_evidence(events, now):
    """Separate raw supply from productive posting; no inference from missing data."""
    recent = [e for e in events if type(e.get("t")) in (int, float)
              and 0 <= now-e["t"] <= RECOVERY_WINDOW]
    # Generation is not publication. Older-rival vetoes and failed
    # outcomes must not keep the town in a fictitiously productive surge.
    successes = sum(e.get("stage") == "pr_opened" for e in recent)
    failure_results = {"unsupported", "unknown", "contested"}
    failures = [e for e in recent if isinstance(e.get("gid"), str) and (
        (e.get("stage") in ("posting_generated", "posting_outcome")
         and e.get("result") in failure_results)
        or (e.get("stage") == "posting_rival_observed"
            and type(e.get("open_prs")) is int and e["open_prs"] > 0))]
    terminal = {}
    for e in recent:
        if e.get("stage") == "posting_outcome" or e.get("stage") == "posting_rival_observed":
            if isinstance(e.get("gid"), str):
                terminal[e["gid"]] = max(terminal.get(e["gid"], 0), e["t"])
    # Give a fresh generated/submitted candidate a short opportunity to
    # publish, but no indefinite success credit. A later veto ends the grace.
    pending = sum(e.get("stage") in ("posting_generated", "posting_outcome")
                  and e.get("result") in ("generated", "submitted")
                  and now-e["t"] < PUBLICATION_GRACE
                  and (e.get("result") == "submitted"
                       or terminal.get(e.get("gid"), 0) < e["t"])
                  for e in recent)
    distinct = len({e["gid"] for e in failures})
    span = now-min((e["t"] for e in failures), default=now)
    return {"failed_gaps": distinct, "successes": successes,
            "pending": pending, "span": int(span),
            "stalled": distinct >= RECOVERY_MIN_GAPS
            and span >= RECOVERY_MIN_SPAN and successes == 0 and pending == 0}


def recent_yield(now):
    # The broker is latency-sensitive; read at most a bounded tail. A truncated
    # window is unknown, rather than evidence of zero successes.
    try:
        with open(ledger.path(), "rb") as f:
            f.seek(0, 2)
            start = max(0, f.tell()-LEDGER_TAIL_BYTES)
            f.seek(start)
            if start:
                f.readline()
            raw = f.read(LEDGER_TAIL_BYTES).splitlines()
        events = []
        for line in raw:
            try:
                e = json.loads(line)
                if isinstance(e, dict):events.append(e)
            except (ValueError, UnicodeError):
                return None
        if start and (not events or type(events[0].get("t")) not in (int, float)
                      or events[0]["t"] > now-RECOVERY_WINDOW):
            return None
        return yield_evidence(events, now)
    except OSError:
        return None


def recovery(now=None, record=None):
    now = time.time() if now is None else now
    record = load() if record is None else record
    return bool(active(now, record) and record.get("recovery") is True
                and type(record.get("observed")) in (int, float)
                and 0 <= now-record["observed"] <= OBSERVATION_MAX_AGE)


def update(snapshot, seen, now):
    old = load()
    new = decide(old, snapshot, seen, now)
    observed = snapshot.get("observed")
    if (type(observed) in (int,float) and 0 <= now-observed <= OBSERVATION_MAX_AGE
            and new.get("observed") == observed and active(now, new)):
        evidence = recent_yield(now)
        new = {**new, "yield": evidence,
               "recovery": bool(evidence and evidence["stalled"]
                                and new.get("new_witnesses", 0) < 50)}
    if new != old:
        path().parent.mkdir(parents=True, exist_ok=True)
        state.atomic_write(str(path()), json.dumps(new, sort_keys=True)+"\n")
        if bool(new.get("active")) != bool(old.get("active")):
            ledger.mark("surge_enter" if new.get("active") else "surge_exit",
                        "desk", ordinary=new.get("ordinary"),
                        new_witnesses=new.get("new_witnesses"))
        if bool(new.get("recovery")) != bool(old.get("recovery")):
            ledger.mark("surge_recovery_enter" if new.get("recovery") else "surge_recovery_exit",
                        "desk", evidence=new.get("yield"))
    return active(now, new)


def active(now=None, record=None):
    now = time.time() if now is None else now
    record = load() if record is None else record
    observed = record.get("observed")
    # Do not indefinitely suppress research when telemetry stops.
    return bool(record.get("active") and type(observed) in (int, float)
                and 0 <= now-observed <= QUIET_SECONDS)


if __name__ == "__main__":
    print("surge" if active() else "normal")
