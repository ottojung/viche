"""Bounded, read-only outcome diagnostics: activity is not credited progress."""
from collections import Counter
from datetime import datetime
import json
import math
from pathlib import Path
import time

from . import leaderboard, ledger

MAX_BYTES = 2 * 1024 * 1024
WINDOW = 3600
FRESH = 900


def read_tail(path, limit=MAX_BYTES):
    """Avoid repeatedly replaying an unbounded production ledger."""
    try:
        with Path(path).open("rb") as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size-limit))
            raw = f.read(limit)
    except OSError:
        return []
    if size > limit:
        raw = raw.partition(b"\n")[2]
    result = []
    for line in raw.splitlines():
        try:
            row = json.loads(line)
            if isinstance(row, dict):
                result.append(row)
        except (ValueError, UnicodeError):
            continue
    return result


def epoch(s):
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return d.timestamp() if d.tzinfo else None
    except (AttributeError, ValueError, TypeError, OverflowError):
        return None


def assess(events, samples, current, now):
    rows = [e for e in events if type(e.get("t")) in (float, int)
            and math.isfinite(e["t"]) and e["t"] <= now]
    latest = max((e["t"] for e in rows), default=None)
    first = min((e["t"] for e in rows), default=None)
    last_pr = max((e["t"] for e in rows if e.get("stage") == "pr_opened"), default=None)
    recent = [e for e in rows if e["t"] >= now-WINDOW]
    postings = Counter(e["result"] if isinstance(e.get("result"),str) else "unknown"
                       for e in recent if e.get("stage") == "posting_generated")
    generated = postings["generated"]
    credits = {}
    for s in [*samples, current]:
        t = epoch(s.get("source_checked_at"))
        p = s.get("our_points")
        if (s.get("available") is True and s.get("score_metric") == "points"
                and t is not None and t <= now and type(p) is int):
            credits[t] = p
    ordered = sorted(credits.items())
    board_fresh = bool(ordered and now-ordered[-1][0] <= FRESH)
    anchor = [r for r in ordered if r[0] <= now-WINDOW]
    points_delta = ordered[-1][1]-anchor[-1][1] if board_fresh and anchor else None
    ledger_fresh = latest is not None and now-latest <= FRESH
    covered = first is not None and first <= now-WINDOW
    no_pr = covered and (last_pr is None or now-last_pr >= WINDOW)
    category = "unknown"
    if ledger_fresh and covered:
        if not no_pr:
            category = "credit_lag" if points_delta == 0 else "publication_active"
        elif generated:
            category = "generated_without_pr"
        elif sum(postings.values()):
            category = "generation_drought"
        else:
            category = "no_posting_activity"
    return {
        "category": category, "window_seconds": WINDOW,
        "ledger_fresh": ledger_fresh, "window_covered": covered,
        "leaderboard_fresh": board_fresh, "points_delta": points_delta,
        "last_pr_age_seconds": round(now-last_pr) if last_pr is not None else None,
        "no_pr_for_window": no_pr if ledger_fresh and covered else None,
        "posting_outcomes": dict(postings),
        "posting_acquisitions": sum(e.get("stage") == "leased" and e.get("lane") == "posting" for e in recent),
        "older_rival_observations": sum(e.get("stage") == "posting_rival_observed" for e in recent),
        "alert": category if category in ("generated_without_pr", "generation_drought", "no_posting_activity") else None,
        "caveat": "Counts are events, not distinct proofs. Categories describe observed outcomes, not established root causes."
    }


def snapshot(now=None):
    now = time.time() if now is None else now
    return assess(read_tail(ledger.path()),
                  read_tail(leaderboard.record_path()/"history.jsonl"),
                  leaderboard.load(), now)


if __name__ == "__main__":
    print(json.dumps(snapshot(), sort_keys=True))
