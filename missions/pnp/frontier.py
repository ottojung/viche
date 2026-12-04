"""Cheap desk observations and cooperative work checkpoints.

A failed or incomplete observation is unknown, never a stop instruction.
Only a recorded terminal state or a superseded lease tells a worker to stop.
No agent commands or desk mutations are performed here.
"""
import json
import fcntl
import os
from pathlib import Path
import subprocess
import time
from urllib.parse import urlencode

from . import config, state, build_control

MAX_AGE = 300
ACTIVE = ("LEASED", "RESEARCHING", "CANDIDATE_READY", "LOCAL_CHECKED")
STOPPED = ("STALE", "RELEASED", "ACCEPTED", "PR_OPEN")


def cache_path():
    return os.path.join(config.STATE_ROOT, "frontier.json")


def count(x):
    return x if type(x) is int and x >= 0 else None


def normalize(raw, now):
    if not isinstance(raw, dict) or not isinstance(raw.get("gaps"), list):
        raise ValueError("unreadable frontier")
    rows = {}
    for item in raw["gaps"]:
        if not isinstance(item, dict):
            raise ValueError("unreadable gap")
        gid = item.get("id")
        if not isinstance(gid, str) or not config.GAP_ID_RE.fullmatch(gid):
            raise ValueError("invalid gap id")
        if gid in rows:
            raise ValueError("duplicate gap")
        rows[gid] = {"held": count(item.get("held")),
                     "parallel": count(item.get("parallel")),
                     "points": count(item.get("points")),
                     "level": item.get("level") if item.get("level") in ("warmup","solid","hard","open") else None,
                     "kind": item.get("kind") if item.get("kind") in ("prove","refute","search","cut","value") else None,
                     "title": item.get("title", "")[:300] if isinstance(item.get("title"), str) else ""}
    total = count(raw.get("open_gaps"))
    return {"observed": now, "source_updated_at": raw.get("updated_at"), "complete": total == len(rows),
            "issuing": raw.get("issuing") if isinstance(raw.get("issuing"),str) else None,
            "open_gaps": total, "offerable": count(raw.get("offerable_now")),
            "ordinary": count(raw.get("offerable_now_ordinary")),
            "nonvalue": count(raw.get("offerable_now_without_value")),
            "held": count(raw.get("held_now")), "gaps": rows}


def issuing_paused(snapshot, now):
    """Explicit fresh desk pause, independent of completeness or latent counts."""
    at=snapshot.get("observed")
    return (snapshot.get("issuing")=="paused" and type(at) in (int,float)
            and 0<=now-at<=60)


def ordinary_count(snapshot, now):
    at=snapshot.get("observed")
    value=count(snapshot.get("ordinary"))
    if (snapshot.get("complete") is True and type(at) in (int,float)
            and 0<=now-at<=60):
        return value
    return None


def quiet(snapshot, now):
    return ordinary_count(snapshot,now)==0


def offer_levels(snapshot, rows):
    """Cross-check actual catalog offerability against the status total.

    A status row with held < parallel is not necessarily offerable: cuts,
    twins, cooldowns, reservations and shard limits also matter. Conversely,
    a sharded unit can be offered despite an apparently full row.
    """
    if snapshot.get("complete") is not True or type(snapshot.get("offerable")) is not int:
        return None
    levels={}
    seen=set()
    for row in rows:
        if not isinstance(row,dict) or row.get("offerable_now") is not True:
            continue
        gid=row.get("id")
        if not isinstance(gid,str) or gid in seen:return None
        level=snapshot.get("gaps",{}).get(gid,{}).get("level")
        if level not in ("warmup","solid","hard","open"):return None
        seen.add(gid);levels[level]=levels.get(level,0)+1
    return levels if len(seen)==snapshot["offerable"] else None


def value_offers(snapshot, rows):
    """Count only observed hard value units without an open PR."""
    if not isinstance(rows,list):
        return None
    found=set()
    for row in rows:
        if not isinstance(row,dict):
            return None
        gid=row.get("id")
        if (row.get("kind")=="value" and row.get("offerable_now") is True
                and type(row.get("pr_open")) is int and row["pr_open"]==0
                and snapshot.get("gaps",{}).get(gid,{}).get("kind")=="value"
                and snapshot["gaps"][gid].get("level")=="hard"):
            found.add(gid)
    # An incomplete status listing can corroborate a positive observation,
    # but cannot establish that all value offers are absent.
    return len(found) if found or snapshot.get("complete") is True else None


def positive_value_count(snapshot, now):
    """Positive evidence for one bounded kind=value request, not a gap claim.

    The desk also reports offerable_now and offerable_now_without_value
    from the same status response. Their positive difference is useful even
    when the per-gap listing is partial and cannot corroborate catalog rows.
    Do not turn missing, inconsistent or zero aggregates into an offer.
    """
    at=snapshot.get("observed")
    if type(at) not in (int,float) or not 0<=now-at<=60:
        return None
    n=count(snapshot.get("hard_value_offers"))
    total,other=count(snapshot.get("offerable")),count(snapshot.get("nonvalue"))
    aggregate=total-other if total is not None and other is not None and other<=total else 0
    return max(n or 0,aggregate) or None


def cached_value_offers(snapshot, now):
    try:
        p=Path(config.STATE_ROOT)/"lbcert"/"gaps-cache.json"
        meta=p.with_suffix(".json.meta")
        before=json.loads(meta.read_text())
        at=before["at"]
        if not 0<=now-at<=90 or abs(snapshot["observed"]-at)>90:
            return None
        if p.stat().st_size>16*1024*1024 or p.stat().st_mtime>at+1:
            return None
        rows=json.loads(p.read_text())["gaps"]
        if json.loads(meta.read_text())!=before:
            return None
        return value_offers(snapshot,rows)
    except (OSError,ValueError,TypeError,KeyError):
        return None


def cached_offer_levels(snapshot, now):
    """Only a recent matching public cache can narrow the quiet probe."""
    try:
        p=Path(config.STATE_ROOT)/"lbcert"/"gaps-cache.json"
        meta=p.with_suffix(".json.meta")
        before=json.loads(meta.read_text())
        at=before["at"]
        if not 0<=now-at<=90 or abs(snapshot["observed"]-at)>90:return None
        if p.stat().st_size>16*1024*1024 or p.stat().st_mtime>at+1:return None
        rows=json.loads(p.read_text())["gaps"]
        if json.loads(meta.read_text())!=before or not isinstance(rows,list):return None
        return offer_levels(snapshot,rows)
    except (OSError,ValueError,TypeError,KeyError):
        return None


def refresh():
    # A second uncoordinated curl defeats shared pacing on contention/429.
    # Retain the existing snapshot on failure, with its original timestamp.
    from .lbcert import live
    doc, observed = live.status_doc(max_age=15, timeout=20, with_time=True)
    snapshot = normalize(doc, observed)
    levels=cached_offer_levels(snapshot,time.time())
    if levels is not None:snapshot["offerable_levels"]=levels
    values=cached_value_offers(snapshot,time.time())
    if values is not None:snapshot["hard_value_offers"]=values
    path=cache_path()
    os.makedirs(os.path.dirname(path),exist_ok=True)
    with open(path+".lock","a") as lk:
        fcntl.flock(lk,fcntl.LOCK_EX)
        existing=load()
        if existing and existing.get("observed",0)>observed:
            return existing
        state.atomic_write(path,json.dumps(snapshot)+"\n")
    from . import observation
    observation.record(snapshot)
    return snapshot


def load(now=None):
    now = time.time() if now is None else now
    try:
        with open(cache_path(), encoding="utf-8") as f:
            data = json.load(f)
        age = now - data["observed"]
        if 0 <= age <= MAX_AGE and isinstance(data["gaps"], dict):
            return data
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return {}


def missing(snapshot, gap):
    return (snapshot.get("complete") is True and
            isinstance(snapshot.get("gaps"), dict) and gap not in snapshot["gaps"])


def checkpoint(gap, lease=None, now=None):
    """Read-only, constant-time decision. No network, no agent termination."""
    now = time.time() if now is None else now
    try:
        rec = state.load(gap)
    except (OSError, ValueError, TypeError):
        rec = None
    if not isinstance(rec, dict):
        return {"decision": "wait", "reason": "assignment unavailable"}
    status = rec.get("state")
    if lease and not rec.get("lease"):
        return {"decision": "wait", "reason": "assignment identity unavailable"}
    if lease and rec.get("lease") != lease:
        return {"decision": "stop", "reason": "assignment superseded"}
    if status == "PR_OPEN" and rec.get("local_check_status") == "failed" and rec.get("external_verdict") != "ACCEPTED":
        return {"decision": "continue", "reason": "correct existing PR after local compile failure"}
    if status in STOPPED:
        return {"decision": "stop", "reason": status}
    if status == "REJECTED" and rec.get("pr_number"):
        return {"decision": "continue", "reason": "correct existing PR"}
    if status not in ACTIVE:
        return {"decision": "wait", "reason": status or "unknown"}
    expiry = rec.get("lease_expires_at")
    if type(expiry) not in (float, int) or expiry <= now:
        return {"decision": "wait", "reason": "lease needs confirmation"}
    if status in ("CANDIDATE_READY", "LOCAL_CHECKED") and rec.get("queued_lease"):
        return {"decision": "wait", "reason": (
            "publisher needs more memory; preserve or simplify proof"
            if not build_control.resource_ready(rec) else "publisher owns candidate")}
    return {"decision": "continue", "reason": "live local assignment",
            "publisher_build_busy": build_control.busy()}


if __name__ == "__main__":
    try:
        refresh()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print("frontier temporarily unavailable:", exc)
