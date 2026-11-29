#!/usr/bin/env python3
"""Incremental read-only storage attribution; never blocks urgent cleanup."""
import fcntl
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time


def roots(state):
    home=Path.home()
    return [state,home/".local/state/antonina",home,
            state.parent/"viche-seats",Path("/workspace"),Path("/tmp"),Path("/gnu/store")]


def scan(path):
    if not path.is_dir():
        return {"status":"absent"}
    try:
        result=subprocess.run(["nice","-n","10","du","-x","-k","-d1","-0","--",str(path)],
                              capture_output=True,timeout=150)
    except subprocess.TimeoutExpired:
        return {"status":"timeout"}
    if result.returncode:
        return {"status":"incomplete","returncode":result.returncode}
    rows=[]
    for item in result.stdout.split(b"\0"):
        if not item:continue
        try:
            count,name=item.split(b"\t",1)
            rows.append((int(count)*1024,os.fsdecode(name)))
        except ValueError:
            return {"status":"unreadable"}
    sizes=[n for n,p in rows if p==str(path)]
    if len(sizes)!=1:return {"status":"unreadable"}
    return {"status":"complete","allocated_bytes":sizes[0],
            "largest":[{"path":p,"allocated_bytes":n} for n,p in sorted(rows,reverse=True) if p!=str(path)][:12]}


def atomic(path,data):
    fd,tmp=tempfile.mkstemp(prefix=".space-map-",dir=path.parent)
    try:
        with os.fdopen(fd,"w") as f:
            json.dump(data,f,sort_keys=True);f.write("\n");f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)


def observe(state,now=None):
    now=int(time.time()) if now is None else now
    out=state/"janitor";out.mkdir(parents=True,exist_ok=True)
    target=out/"space-map.json"
    try:
        with (out/"space-map.lock").open("a") as fd:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            try:report=json.loads(target.read_text())
            except (OSError,ValueError):report={}
            if 0<=now-report.get("last_attempt",0)<180:
                return {"status":"not-due"}
            paths=roots(state)
            records=report.get("roots",{})
            start=int(report.get("cursor",0))%len(paths)
            # Scan one root per pass; even a timeout cannot starve other roots.
            v=os.statvfs(state);free=v.f_bavail*v.f_frsize
            for i in range(len(paths)):
                index=(start+i)%len(paths);path=paths[index];key=str(path)
                record=records.get(key,{})
                interval=21600 if key=="/gnu/store" else (1800 if free<40*1024**3 else 7200)
                if 0<=now-record.get("attempted_at",0)<interval:continue
                # Publish a truthful in-progress marker before the slow scan.
                record={**record,"attempted_at":now,"status":"scanning"}
                records[key]=record
                report={"last_attempt":now,"cursor":(index+1)%len(paths),
                        "roots":records,"note":"Root measurements overlap; do not sum. Unmeasured shared-device allocation is not necessarily outside the container."}
                atomic(target,report)
                measured=scan(path)
                record.update(status=measured["status"],finished_at=int(time.time()))
                if measured["status"]=="complete":
                    previous=record.get("last_complete",{})
                    record["last_complete"]={**measured,"at":now}
                    if "allocated_bytes" in previous:
                        record["delta_bytes"]=measured["allocated_bytes"]-previous["allocated_bytes"]
                        record["delta_seconds"]=now-previous["at"]
                atomic(target,report)
                return {"path":key,**record}
            return {"status":"not-due"}
    except BlockingIOError:
        return {"status":"busy"}


if __name__=="__main__":
    state=Path(os.environ.get("VICHE_STATE_ROOT","/var/lib/lubko/wd/viche-state"))
    print(json.dumps(observe(state),sort_keys=True))
