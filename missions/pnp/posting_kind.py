"""Advisory ordinary-lease selection from fresh local catalog evidence.

A matcher hit is not a proof. Use the actual desk offer kind, not the
statement's syntactic negation. Bias three requests in four when one kind
has a materially greater matched fraction; retain unfiltered exploration.
The bias is symmetric so new refutation engines can change the preference.
No network, lease acquisition, or proof-of authorization in this module.
"""
import json
import time
from pathlib import Path

from . import config, state

TTL = 120


def path():
    return Path(config.STATE_ROOT) / "cache" / "posting-kind.json"


def load(now):
    try:
        row = json.loads(path().read_text())
        if row.get("schema") == 2 and 0 <= now - row["at"] <= TTL:
            return row
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return {}


def summarize(snapshot, rows, matches):
    counts = {"prove": 0, "refute": 0,
              "prove_match": 0, "refute_match": 0}
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or row.get("offerable_now") is not True or row.get("pr_open"):
            continue
        gid = row.get("id")
        if not isinstance(gid, str) or gid in seen:
            continue
        seen.add(gid)
        offer = snapshot.get("gaps", {}).get(gid, {})
        if offer.get("level") != "solid":
            continue
        bucket = offer.get("kind")
        if bucket not in ("prove", "refute"):
            continue
        statement = row.get("statement")
        if not isinstance(statement, str) or not statement.strip():
            continue
        counts[bucket] += 1
        if matches(statement):
            counts[bucket + "_match"] += 1
    return counts


def observe(snapshot, now=None):
    now = time.time() if now is None else now
    prior = load(now)
    if prior and now - prior["at"] < 60:
        return prior
    if snapshot.get("complete") is not True or not 0 <= now - snapshot.get("observed", 0) <= 60:
        return {}
    try:
        cache = Path(config.STATE_ROOT) / "lbcert" / "gaps-cache.json"
        meta = cache.with_suffix(".json.meta")
        before = json.loads(meta.read_text())
        at = before["at"]
        if not 0 <= now - at <= 90 or abs(snapshot["observed"] - at) > 90:
            return {}
        if cache.stat().st_size > 16 * 1024 * 1024 or cache.stat().st_mtime > at + 1:
            return {}
        rows = json.loads(cache.read_text())["gaps"]
        if json.loads(meta.read_text()) != before or not isinstance(rows, list):
            return {}
        from .lbcert import plugins
        found = plugins.discover()
        counts = summarize(snapshot, rows, lambda s: next(plugins.families_of(s, found), None) is not None)
        row = {"schema": 2, "at": now, **counts}
        path().parent.mkdir(parents=True, exist_ok=True)
        state.atomic_write(path(), json.dumps(row) + "\n")
        return row
    except (OSError, ValueError, TypeError, KeyError):
        return {}


def choose(mem, snapshot, now):
    if snapshot.get("complete") is not True or not 0 <= now - snapshot.get("observed", 0) <= 60:
        return None
    r = load(now)
    p, n = r.get("prove", 0), r.get("refute", 0)
    pm, nm = r.get("prove_match", 0), r.get("refute_match", 0)
    if not all(type(x) is int and x >= 0 for x in (p,n,pm,nm)):
        return None
    if p < 40 or n < 40 or pm > p or nm > n:
        return None
    # A 15%-matched lane versus a 0%-matched lane is useful evidence even
    # though neither reaches the old absolute 20% threshold. Require both
    # a meaningful sample and an eight-point, twofold coverage advantage.
    if pm >= 20 and pm / p - nm / n >= .08 and pm / p >= 2 * nm / n:
        preferred = "prove"
    elif nm >= 20 and nm / n - pm / p >= .08 and nm / n >= 2 * pm / p:
        preferred = "refute"
    else:
        return None
    # Exploration costs a lease on the unmatched lane. When that lane has no
    # matches at all in a real sample and the preferred lane is mostly
    # matched, explore one request in 16 instead of one in four.
    loser_match, loser_n = (nm, n) if preferred == "prove" else (pm, p)
    win_match, win_n = (pm, p) if preferred == "prove" else (nm, n)
    period = 16 if loser_match == 0 and win_match * 2 >= win_n else 4
    counter = mem.get("posting_kind_counter", 0)
    if type(counter) is not int or not 0 <= counter < period:
        counter = 0
    mem["posting_kind_counter"] = (counter + 1) % period
    return preferred if counter < period - 1 else None
