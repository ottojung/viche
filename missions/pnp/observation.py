"""First-sighting evidence from complete, timely public frontier observations."""
from datetime import datetime
import fcntl
import json
import os
import time

from . import config, ledger, state

MAX_GAP = 120


def record(snapshot, now=None):
    now = time.time() if now is None else now
    try:
        at = float(snapshot["observed"])
        gaps = snapshot["gaps"]
        if not snapshot.get("complete") or not isinstance(gaps, dict) or not 0 <= now - at <= 45:
            return
        root = os.path.join(config.STATE_ROOT, "lbcert")
        os.makedirs(root, exist_ok=True)
        path = os.path.join(root, "seen-observation.json")
        with open(path + ".lock", "a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            try:
                with open(path) as f:
                    previous = json.load(f)
                old = set(previous["ids"])
                last = float(previous["at"])
            except (OSError, ValueError, KeyError, TypeError):
                old, last = set(), 0
                # Carry historical first sightings across migration, but never
                # consider the first new observation itself a fresh release.
                try:
                    with open(os.path.join(root, "seen.json")) as f:
                        old = set(json.load(f))
                except (OSError, ValueError, TypeError):
                    pass
            if at <= last:
                return
            new = set(gaps) - old
            # A bootstrap or observation outage is not evidence of a fresh release.
            state.atomic_write(path, json.dumps({"ids": sorted(old | set(gaps)), "at": at}) + "\n")
            if last and at - last <= MAX_GAP:
                for gid in sorted(new):
                    ledger.mark("seen", gid)
    except (OSError, ValueError, KeyError, TypeError):
        # Observation must never block allocation/publication on local disk failure.
        return

def timestamp(value):
    """Accept only explicit timezone-bearing source timestamps."""
    try:
        d=datetime.fromisoformat(value.replace("Z","+00:00"))
        return d.timestamp() if d.tzinfo else None
    except (AttributeError,ValueError,TypeError,OverflowError):
        return None


def _concrete_release(row):
    if row.get("kind") == "value":
        if row.get("held_now") is not False:
            return False
        from . import value
        try:
            value.packet(row)
        except (ValueError, TypeError):
            return False
        return True
    statement = row.get("statement")
    return isinstance(statement, str) and bool(statement.strip()) and "@@VALUE@@" not in statement


def posted_arrivals(doc, now):
    """Positive concrete releases only; a partial catalogue is not absence.

    The catalogue's explicit posted_at is an independent release clock.
    An HTTP cache refresh alone must never turn old inventory into a burst.
    """
    if not isinstance(doc,dict) or not isinstance(doc.get("gaps"),list):
        return []
    updated=timestamp(doc.get("updated_at"))
    if updated is None or not 0<=now-updated<=300:
        return []
    out=[]
    counts={}
    for r in doc["gaps"]:
        if not isinstance(r,dict):continue
        gid=r.get("id")
        if not isinstance(gid,str) or not config.GAP_ID_RE.fullmatch(gid):continue
        counts[gid]=counts.get(gid,0)+1
        at=timestamp(r.get("posted_at"))
        if (at is not None and 0<=now-at<=300 and at<=updated
                and r.get("offerable_now") is True
                and type(r.get("pr_open")) is int and r["pr_open"]==0
                and _concrete_release(r)):
            out.append((gid,at))
    return [(gid,at) for gid,at in out if counts[gid]==1]


def record_posted(doc, now=None):
    """Use the same deduplication journal as complete status observation."""
    now=time.time() if now is None else now
    arrivals=posted_arrivals(doc,now)
    if not arrivals:return
    root=os.path.join(config.STATE_ROOT,"lbcert")
    path=os.path.join(root,"seen-observation.json")
    try:
        os.makedirs(root,exist_ok=True)
        with open(path+".lock","a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            try:
                with open(path) as f:previous=json.load(f)
                old=set(previous["ids"])
                last=float(previous["at"])
            except FileNotFoundError:
                old=set();last=0
                try:
                    with open(os.path.join(root,"seen.json")) as f:
                        old=set(json.load(f))
                except (OSError,ValueError,TypeError):pass
            # Corrupt history is unknown, not permission to replay arrivals.
            new=[(gid,at) for gid,at in arrivals if gid not in old]
            if not new:return
            old.update(gid for gid,at in new)
            state.atomic_write(path,json.dumps({"ids":sorted(old),"at":last})+"\n")
            for gid,at in new:
                ledger.mark("seen",gid,source="catalog-posted-at",posted_at=at)
    except (OSError,ValueError,KeyError,TypeError):
        return
