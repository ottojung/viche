#!/usr/bin/env python3
"""Cheap, producer-specific disk measurements independent of full inventory."""
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import time

GIB=1024**3
MIB=1024**2
HISTORY=288


def atomic(path,data):
    fd,tmp=tempfile.mkstemp(prefix=".hotspots-",dir=path.parent)
    try:
        with os.fdopen(fd,"w") as f:
            json.dump(data,f,sort_keys=True)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)


def load(path,default):
    try:return json.loads(path.read_text())
    except (OSError,ValueError):return default


def pack_metrics(root):
    """Count only regular single-directory files, using allocated bytes."""
    rows={"pack_bytes":0,"pack_count":0,"temporary_bytes":0,
          "temporary_count":0,"fetch_keep_count":0,"other_bytes":0}
    if not root.is_dir():return None
    for p in root.iterdir():
        try:
            s=p.lstat()
            if not stat.S_ISREG(s.st_mode):continue
            n=s.st_blocks*512
            if re.fullmatch(r"pack-[0-9a-f]{40}\.pack",p.name):
                rows["pack_bytes"]+=n;rows["pack_count"]+=1
            elif p.name.startswith(("tmp_pack_",".tmp-","tmp_idx_")):
                rows["temporary_bytes"]+=n;rows["temporary_count"]+=1
            elif p.name.endswith(".keep"):
                if p.read_text().startswith("fetch-pack "):rows["fetch_keep_count"]+=1
            else:rows["other_bytes"]+=n
        except FileNotFoundError:pass
    return rows


def measure(state,now):
    root=state/"pnp/cache"
    v=os.statvfs(state)
    out={"at":now,"available_bytes":v.f_bavail*v.f_frsize,
         "mirror":pack_metrics(root/"fork.git/objects/pack"),"alerts":[]}
    refresh=load(root/"mirror-refresh.json",{})
    out["mirror_refresh"]={k:refresh[k] for k in ("status","started_at","finished_at","failures","next_retry_at","revision") if k in refresh}
    if out["mirror"]:
        m=out["mirror"]
        if m["fetch_keep_count"]>=8:
            out["alerts"].append("PnP Git: at least eight fetch keep markers; inspect abandoned fetches")
        if m["temporary_bytes"]>=512*MIB:
            out["alerts"].append("PnP Git: at least 512 MiB temporary pack allocation")
        if m["pack_count"]>=32:
            out["alerts"].append("PnP Git: pack count exceeds consolidation threshold")
        if refresh.get("status")=="refreshing" and now-refresh.get("started_at",now)>960:
            out["alerts"].append("PnP Git: refresh exceeds its expected bounded runtime")
        if refresh.get("failures",0)>=3:
            out["alerts"].append("PnP Git: repeated fetch failures; backoff active")
    return out


def delta_report(current,history):
    # A short comparison window captures new allocation before daily inventory.
    prior=[r for r in history if 60<=current["at"]-r["at"]<=1800]
    if not prior:return
    old=prior[0]
    seconds=current["at"]-old["at"]
    current["comparison_seconds"]=seconds
    current["available_delta_bytes"]=current["available_bytes"]-old["available_bytes"]
    a=current.get("mirror");b=old.get("mirror")
    if a and b:
        delta=sum(a[k]-b[k] for k in ("pack_bytes","temporary_bytes","other_bytes"))
        current["mirror_delta_bytes"]=delta
        if delta>=512*MIB:
            current["alerts"].append("PnP Git: rapid measured allocation growth")
    if current["available_delta_bytes"]<=-GIB:
        current["alerts"].append("Shared filesystem: at least 1 GiB net loss in comparison window")


def observe(state,now=None):
    now=int(time.time()) if now is None else now
    root=state/"janitor";root.mkdir(parents=True,exist_ok=True)
    try:
        with (root/"hotspots.lock").open("a") as fd:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            history=load(root/"hotspots-history.json",[])
            if history and now-history[-1]["at"]<60:
                return load(root/"hotspots.json",{})
            row=measure(state,now)
            delta_report(row,history)
            atomic(root/"hotspots.json",row)
            atomic(root/"hotspots-history.json",[*history[-(HISTORY-1):],row])
            return row
    except BlockingIOError:
        return {"status":"busy"}


if __name__=="__main__":
    state=Path(os.environ.get("VICHE_STATE_ROOT","/var/lib/lubko/wd/viche-state"))
    print(json.dumps(observe(state),sort_keys=True))
