"""Target promising exact units via the desk's ordinary --unit selector.

Source stock is NOT checked proof stock. The broker never sends have=proof
for it. Positive public availability and a direct zero-rival observation
are required; the desk remains authoritative for granting the lease.
"""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import re
import time

from . import competition, config, desk, freshness, publication_history, state, value, validate
from .lbcert import cache_policy, ready, value_audit

# Scheduling history, not rival evidence. A 30-minute desk cooldown must
# not erase the rotation across a large backlog of old stock.
PROBE_HISTORY_SECONDS = 24 * 3600


def directory():
    return Path(config.STATE_ROOT)/"lbcert"/"value-targets"


def value_source(packet):
    """Exact current packet and source bytes, not a proof-of receipt."""
    try:
        p=value.packet(packet);gid=p["id"]
        root=directory();mark=root/(gid+".json");src=root/(gid+".lean")
        if mark.is_symlink() or src.is_symlink():return None
        info=json.loads(mark.read_text())
        with src.open("rb") as f:raw=f.read(config.MAX_FILE_BYTES+1)
        if info.get("digest")!=hashlib.sha256(raw).hexdigest():return None
        _,binding=value_audit.identity(p,raw)
        if info.get("binding")!=binding:return None
        return binding["value"],raw
    except (OSError,ValueError,TypeError,KeyError,AttributeError,validate.InvalidCandidate):
        return None


def stage(packet,raw,mirror,base,root=None):
    """Reproduce canonical source before staging; no compiler or desk calls."""
    if not isinstance(base,str) or not re.fullmatch(r"[0-9a-f]{40}",base):raise ValueError("invalid public pin")
    subprocess.run(["git","--git-dir="+str(mirror),"merge-base","--is-ancestor",
                    base,"refs/remotes/upstream/main"],check=True,timeout=10)
    meta,binding=value_audit.audit(packet,raw,mirror,base)
    gid=meta["id"];root=directory() if root is None else Path(root)
    root.mkdir(parents=True,exist_ok=True)
    if root.is_symlink():raise ValueError("symlink stock")
    info=dict(gap=gid,digest=hashlib.sha256(raw).hexdigest(),binding=binding,base=base)
    state.atomic_write(str(root/(gid+".lean")),raw.decode())
    state.atomic_write(str(root/(gid+".json")),json.dumps(info,sort_keys=True)+"\n")
    return info


def catalogue(now):
    path=Path(config.STATE_ROOT)/"lbcert"/"gaps-cache.json"
    try:
        before=json.loads(Path(str(path)+".meta").read_text())
        if not 0<=now-before["at"]<=120:return {}
        data=json.loads(path.read_text())
        at=datetime.fromisoformat(data["desk_read_at"].replace("Z","+00:00")).timestamp()
        if not 0<=now-at<=180:return {}
        rows=data["gaps"]
        if json.loads(Path(str(path)+".meta").read_text())!=before:return {}
        out={};duplicates=set()
        for q in rows:
            gid=q.get("id")
            if not isinstance(gid,str) or not config.GAP_ID_RE.fullmatch(gid):continue
            if gid in out:duplicates.add(gid)
            out[gid]=q
        for gid in duplicates:out.pop(gid,None)
        return out
    except (OSError,ValueError,TypeError,KeyError,AttributeError):return {}


def available(q,snapshot,now):
    at=snapshot.get("observed")
    if type(at) not in (int,float) or not 0<=now-at<=60:return False
    if (q.get("offerable_now") is not True or q.get("held_now") is not False
            or type(q.get("pr_open")) is not int or q["pr_open"]!=0):return False
    row=snapshot.get("gaps",{}).get(q["id"])
    if row is None:return snapshot.get("complete") is False
    return (type(row.get("held")) is int and type(row.get("parallel")) is int
            and row["held"]<row["parallel"])


def ordinary_source(q):
    gid=q["id"];root=ready.directory()
    try:
        marker=root/(gid+".status");source=root/(gid+".lean")
        if marker.is_symlink() or source.is_symlink():return False
        status=marker.read_text()
        if status.split()[:1] not in (["ok"],["generated"]):return False
        with source.open("rb") as f:raw=f.read(config.MAX_FILE_BYTES+1)
        if not cache_policy.eligible(gid,status,q.get("statement"),raw):return False
        validate.validate(q,raw)
        return True
    except (OSError,ValueError,IndexError,TypeError,KeyError,validate.InvalidCandidate):return False


def local_eligible(gid,now):
    r=state.load(gid)
    if r and (r.get("pr_number") or r.get("state") not in ("RELEASED","STALE")):return False
    return not publication_history.published(gid) and desk.retry_until(gid)<=now and not ready.verified(gid)


def identity(q):
    if q.get("kind")=="value":
        return value_audit.packet_digest(q)
    return hashlib.sha256(json.dumps([q.get(k) for k in ("id","statement","file","module","imports")],
                                     ensure_ascii=False,separators=(",",":")).encode()).hexdigest()


def pending(snapshot,mem,now,fresh_only=False):
    """Cheap optimistic rank; only candidates can enter a direct rival probe."""
    seen=freshness.recent(now)
    stock={p.stem for p in directory().glob("*.json")}
    ordinary={p.stem for p in ready.directory().glob("*.status")}
    if not (seen or stock or ordinary):return []
    cat=catalogue(now)
    out=[]
    probed=mem.setdefault("exact_unit_probed",{})
    probed={g:v for g,v in probed.items()
            if type(v) in (int,float) and 0<=now-v<PROBE_HISTORY_SECONDS}
    mem["exact_unit_probed"]=probed
    for gid in (seen.keys() if fresh_only else seen.keys()|stock|ordinary):
        q=cat.get(gid)
        if not q or not available(q,snapshot,now) or not local_eligible(gid,now):continue
        if now-probed.get(gid,0)<120:continue
        points=snapshot.get("gaps",{}).get(gid,{}).get("points")
        points=points if type(points) is int else 0
        # Optimistic stock rank. Invalid source can only make the rank worse.
        key=(gid not in seen,-seen.get(gid,0),False,probed.get(gid,0),-points,gid)
        out.append((key,q))
    return sorted(out,key=lambda x:x[0])


def materialize(key,q):
    """Never acquire merely because a catalogue row or stock marker exists."""
    from . import fastlane, value_fast
    gid=q["id"]
    try:
        isvalue=q.get("kind")=="value"
        stocked=(value_source(q) is not None if isvalue else ordinary_source(q))
        if not stocked:
            if key[0]:return None
            if isvalue:
                if not value_fast.supports(q):return None
            elif not fastlane.concrete(q):return None
        item=dict(gid=gid,value=isvalue,identity=identity(q))
    except (ValueError,TypeError,KeyError,validate.InvalidCandidate):return None
    return key[:2]+(not stocked,)+key[3:],item


def offers(snapshot,mem,now,fresh_only=False,limit=None):
    """Return the same validated priority order, optionally bounded."""
    if limit is not None and limit<=0:return []
    out=[]
    for key,q in pending(snapshot,mem,now,fresh_only):
        if limit is not None and len(out)>=limit and key>out[-1][0]:break
        item=materialize(key,q)
        if item is None:continue
        out.append(item)
        if limit is not None:
            out.sort(key=lambda x:x[0])
            del out[limit:]
    return [item for _,item in sorted(out,key=lambda x:x[0])]


def probe_hint(key,q):
    """Cheap exclusion of status-only refusals; never authorization to claim."""
    from . import fastlane, value_fast
    gid=q["id"]
    if q.get("kind")=="value":
        root=directory()
        paths=(root/(gid+".json"),root/(gid+".lean"))
        if all(p.is_file() and not p.is_symlink() for p in paths):return True
        return not key[0] and value_fast.supports(q)
    root=ready.directory()
    try:
        marker=root/(gid+".status")
        source=root/(gid+".lean")
        if (not marker.is_symlink() and not source.is_symlink() and source.is_file()
                and cache_policy.hint(marker.read_text())):return True
    except (OSError,ValueError,IndexError):pass
    return not key[0] and fastlane.concrete(q)


# Seconds between direct rival probes. One probe covers up to EXACT_BATCH units,
# so a faster cadence is the main lever for being first on a fresh wave.
PROBE_GAP=15


def choose(snapshot,mem,now,fresh_only=False):
    """Best single target (kept for callers that claim one unit per tick)."""
    found=choose_all(snapshot,mem,now,fresh_only)
    return found[0] if found else None


def choose_all(snapshot,mem,now,fresh_only=False):
    """Every viable, rival-free target from one probe, best first.

    The caller claims as many as it has free lease slots; a wave of fresh
    units is otherwise leased one per tick while rivals take the rest.
    """
    if now-mem.get("last_competition_probe",0)<PROBE_GAP:return []
    # Catalogue zeroes can be hours out of date. Do not parse and validate
    # large candidate files for already-contested units before checking PRs.
    # One bounded query widens coverage without adding a request to the desk.
    options=[]
    for key,q in pending(snapshot,mem,now,fresh_only):
        if probe_hint(key,q):options.append((key,q))
        if len(options)>=competition.EXACT_BATCH:break
    if not options:return []
    ids=[q["id"] for _,q in options]
    mem["last_competition_probe"]=now
    diagnostic={}
    started=time.monotonic()
    counts=competition.observe(ids,diagnostic=diagnostic)
    from . import ledger
    ledger.mark("exact_unit_observation","ordinary",
                targets=ids,counts=counts,reason=diagnostic.get("reason","unknown"),
                seconds=round(time.monotonic()-started,3),
                snapshot_age=round(time.time()-snapshot["observed"],3))
    probed=mem.setdefault("exact_unit_probed",{})
    for gid in ids:
        if type(counts.get(gid)) is not int or counts[gid]!=0:probed[gid]=now
    viable=[]
    for key,q in options:
        gid=q["id"]
        if type(counts.get(gid)) is not int or counts[gid]!=0:continue
        item=materialize(key,q)
        if item is None:
            # Do not let corrupt old stock monopolize every probe.
            probed[gid]=now
            continue
        viable.append(item)
    viable.sort(key=lambda x:x[0])
    return [dict(item,rival_observed=now) for _,item in viable]


def recheck(target,snapshot,now):
    gid=target["gid"];q=catalogue(now).get(gid)
    try:return bool(0<=now-target["rival_observed"]<=30 and q and available(q,snapshot,now) and local_eligible(gid,now)
                    and identity(q)==target["identity"])
    except (ValueError,TypeError,KeyError):return False


def stage_report(report, gid, mirror, root=None):
    """Import one existing research result, reproducing the exact source."""
    obj=json.loads(Path(report).read_text())
    rows=[q for q in obj["rows"] if q.get("gid")==gid and q.get("static") is True]
    if len(rows)!=1:raise ValueError("need one statically validated result")
    q=rows[0]
    p=dict(id=gid,kind="value",template=q["template"],value_holes=q["value_holes"],
           value_max=q["max"],file_form=q["file_form"],imports=q["imports"])
    _,_,_,emit=value_audit.engines()
    _,raw,digest=emit.build(mirror,obj["revision"],q)
    if digest!=q["sha256"]:raise ValueError("report digest mismatch")
    return stage(p,raw,mirror,obj["revision"],root)


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description="Stage existing static research; never acquire or publish")
    parser.add_argument("report")
    parser.add_argument("gid")
    parser.add_argument("--mirror",required=True)
    parser.add_argument("--root")
    args=parser.parse_args()
    print(json.dumps(stage_report(args.report,args.gid,args.mirror,args.root),sort_keys=True))
