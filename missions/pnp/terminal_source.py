"""Lossless terminal source dematerialization. Uses exact Git blob comparison.

This is for old research attempts only. No clean/reset, no branch removal,
no deletion of untracked, ignored or modified files. Original commit stays
pinned and the original sparse selection is recorded for restoration.
"""
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import time

from missions.pnp import assignment, config, retention, staff, state

PREFIX="lean/PEqualNP/"
DROP=tuple(PREFIX+x for x in ("Library","MetaComplexity","Gct","ProofComplexity","Search","CircuitLowerBounds"))
OLD=("/*","!/lean/PEqualNP/Outside/")
SAFE=re.compile(r"[a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+)*")
MARKER="storage-source-compact.json"

def git(p,*args):
    return retention.git(p,*args)

def config_value(p,key):
    try:return git(p,"config","--get",key).decode().strip()
    except subprocess.CalledProcessError:return ""

def norm_roots(roots):
    return all(isinstance(x,str) and SAFE.fullmatch(x) and all(a not in (".","..") for a in x.split("/")) for x in roots)

def default_cones(p,base):
    parts=PREFIX.split("/")[:-1]+["Outside"]
    out=[]
    for i,part in enumerate(parts):
        prefix="/".join(parts[:i])
        ref=base+(":"+prefix if prefix else "")
        dirs=retention.names(git(p,"ls-tree","-d","--name-only","-z",ref))
        if part not in dirs or not norm_roots(dirs):return None
        sib=[d for d in dirs if d!=part]
        if i==len(parts)-1 and not sib:return None
        out.extend("/".join([*parts[:i],d]) for d in sib)
    return sorted(out)

def selection(p,base):
    if config_value(p,"core.sparseCheckout")!="true":return None
    cone=config_value(p,"core.sparseCheckoutCone")=="true"
    if cone:
        roots=git(p,"sparse-checkout","list").decode().splitlines()
        if not norm_roots(roots):return None
        return "cone",roots
    gd=Path(git(p,"rev-parse","--absolute-git-dir").decode().strip())
    lines=(gd/"info/sparse-checkout").read_text().splitlines()
    if tuple(lines)!=OLD:return None
    roots=default_cones(p,base)
    return ("default",roots) if roots is not None else None

def in_dir(name,root):
    return name==root or name.startswith(root+"/")

def unique_names(p):
    # --no-renames makes each porcelain record exactly one path.
    raw=git(p,"status","--porcelain=v1","-z","--no-renames",
            "--untracked-files=all")
    unique={item[3:] for item in retention.names(raw)}
    unique.update(retention.names(git(p,"ls-files","-z","--others","--ignored","--exclude-standard")))
    return raw,unique

def covered(name,roots):
    # Cone mode includes every file directly in ancestors of selected roots.
    parent=name.rpartition("/")[0]
    return not parent or any(in_dir(name,r) or r.startswith(parent+"/") for r in roots)

def index_for(p,root):
    rows=retention.names(git(p,"ls-files","--stage","-z","--",root))
    result={}
    for row in rows:
        meta,name=row.split("\t",1)
        mode,oid,stage=meta.split()
        if stage!="0" or mode not in ("100644","100755") or name in result:return None
        result[name]=(mode,oid)
    return result

def exact_clean(p,root,algo):
    """Every physical file in a removed cone is a clean regular Git blob."""
    base=p/root
    if not base.is_dir() or base.resolve()!=base:return None
    entries=index_for(p,root)
    if not entries:return None
    flags=retention.names(git(p,"ls-files","-v","-z","--",root))
    if any(not x.startswith("H ") for x in flags) or len(flags)!=len(entries):return None
    seen=set();allocated=0
    dev=base.stat().st_dev
    for folder,dirs,files in os.walk(base,followlinks=False):
        for d in dirs:
            q=Path(folder)/d;s=q.lstat()
            if not stat.S_ISDIR(s.st_mode) or s.st_dev!=dev:return None
        for f in files:
            q=Path(folder)/f;name=str(q.relative_to(p));s=q.lstat()
            if name not in entries or not stat.S_ISREG(s.st_mode) or s.st_dev!=dev or s.st_uid!=os.getuid():return None
            mode,oid=entries[name]
            if bool(s.st_mode&0o111)!=(mode=="100755"):return None
            h=hashlib.new(algo);h.update(("blob %d\0"%s.st_size).encode())
            with q.open("rb") as src:
                for b in iter(lambda:src.read(1024*1024),b""):h.update(b)
            t=q.lstat()
            if (t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns,t.st_ctime_ns)!=(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns) or h.hexdigest()!=oid:return None
            seen.add(name)
            if s.st_nlink==1:allocated+=s.st_blocks*512
    return allocated if seen==set(entries) else None

def plan(p):
    base=git(p,"rev-parse","HEAD").decode().strip()
    current=selection(p,base)
    if not current:return None
    kind,roots=current
    if PREFIX+"Defs" not in roots:return None
    # Avoid any hidden index modifications, merges or changed staged blob.
    if git(p,"ls-files","-u"):return None
    status,unique=unique_names(p)
    # For noncone conversion or cone reapply, explicitly preserve ignored
    # data at any excluded path. .lake itself is ignored and not tracked.
    # Refuse all other currently excluded unique paths rather than risk Git
    # removing ignored files while it prunes an excluded directory.
    retained=list(roots)
    if any(in_dir(x,"lean/.lake") for x in unique) and "lean/.lake" not in retained:
        if git(p,"ls-tree","--name-only",base,"lean/.lake"):return None
        retained.append("lean/.lake")
    if any(not covered(x,retained) for x in unique):return None
    algo=git(p,"rev-parse","--show-object-format").decode().strip()
    if algo not in ("sha1","sha256"):return None
    removable={}
    for root in DROP:
        if root not in roots or any(in_dir(x,root) for x in unique):continue
        if any(other!=root and in_dir(other,root) for other in roots):continue
        size=exact_clean(p,root,algo)
        if size:removable[root]=size
    if not removable:return None
    after=sorted(set(retained)-set(removable))
    if not after or any(not covered(x,after) for x in unique):return None
    return {"base":base,"original_kind":kind,"original_roots":roots,"retained_roots":after,
            "removed_roots":removable,"unique":sorted(unique),
            "status_sha256":hashlib.sha256(status).hexdigest(),
            "estimated_bytes":sum(removable.values())}

def compact(p,apply=False):
    p=Path(p)
    root=Path(config.GAPS_DIR).resolve()
    if p.resolve()!=p or not (p/".git").is_file():return {"status":"path"}
    gap=p.relative_to(root).parts[0]
    marker=p.parent/MARKER
    if marker.exists():return {"status":"already"}
    with staff.staffing_lock(),retention.gap_lock(gap):
        if marker.exists():return {"status":"already"}
        if not retention.terminal(state.load(gap)) or not assignment.binding(p):return {"status":"active_or_unbound"}
        if not retention.idle(p) or not retention.extra_clear(p):return {"status":"busy"}
        q=plan(p)
        if not q:return {"status":"no_safe_roots"}
        if not apply:return {"status":"eligible","path":str(p),**q}
        if not retention.terminal(state.load(gap)) or not retention.idle(p) or not retention.extra_clear(p):return {"status":"busy"}
        # Revalidate actual source bytes, Git state, selected roots and unique
        # paths immediately before executing the reversible Git operation.
        if plan(p)!=q:return {"status":"changed"}
        ref="refs/viche/storage-archive/"+hashlib.sha256(str(p).encode()).hexdigest()
        git(p,"update-ref",ref,q["base"])
        before=retention.allocated_free(p)
        info={"phase":"planned","path":str(p),"ref":ref,"at":time.time(),"before_available":before,**q}
        state.atomic_write(str(marker),json.dumps(info,sort_keys=True)+"\n")
        # No reset, no git clean, no force. Only already verified clean cones.
        git(p,"sparse-checkout","set","--cone","--sparse-index",*q["retained_roots"])
        raw,unique=unique_names(p)
        if (hashlib.sha256(raw).hexdigest()!=q["status_sha256"] or unique!=set(q["unique"])
                or git(p,"rev-parse","HEAD").decode().strip()!=q["base"]
                or any((p/r).exists() for r in q["removed_roots"])):
            raise RuntimeError("post-operation validation failed; pinned sources and plan retained")
        after=retention.allocated_free(p)
        info.update(phase="complete",after_available=after,observed_delta=after-before)
        state.atomic_write(str(marker),json.dumps(info,sort_keys=True)+"\n")
        return {"status":"compacted","path":str(p),"estimated_bytes":q["estimated_bytes"],"observed_delta":after-before}

def restore_for_assignment(p):
    """Called with the assignment preparation lock held, before worker launch.

    Only enlarge the sparse selection. A malformed/interrupted marker is a
    refusal, never authority to clean, reset or remove research files.
    """
    p=Path(p)
    marker=p.parent/MARKER
    if not marker.exists():return False
    from missions.pnp import build_control
    q=json.loads(marker.read_text())
    expected_ref="refs/viche/storage-archive/"+hashlib.sha256(str(p).encode()).hexdigest()
    if q.get("path")!=str(p) or q.get("ref")!=expected_ref or q.get("phase") not in ("planned","complete"):
        raise ValueError("invalid terminal source archive marker")
    base=git(p,"rev-parse","HEAD").decode().strip()
    if base!=q.get("base") or git(p,"rev-parse",expected_ref).decode().strip()!=base:
        raise ValueError("terminal source archive revision changed")
    original=q.get("original_roots")
    retained=q.get("retained_roots")
    if not isinstance(original,list) or not isinstance(retained,list) or not norm_roots(original+retained):
        raise ValueError("invalid terminal source archive selection")
    if q.get("original_kind") not in ("cone","default"):
        raise ValueError("unknown terminal source archive selection")
    current=selection(p,base)
    if not current or not set(current[1]).issubset(set(original)|set(retained)):
        raise ValueError("terminal source archive selection changed")
    # Union preserves ignored dependency links and every currently selected root.
    roots=sorted(set(original)|set(retained)|set(current[1]))
    before,unique=unique_names(p)
    if any(not covered(x,roots) for x in unique):
        raise ValueError("terminal source restoration would exclude unique files")
    est=q.get("estimated_bytes")
    if not isinstance(est,int) or est<0:
        raise ValueError("invalid terminal source archive size")
    if not set(original).issubset(current[1]):
        if retention.allocated_free(p)<build_control.DISK_CRITICAL_RESERVE+est:
            raise ValueError("terminal source restoration deferred: disk reserve")
        git(p,"sparse-checkout","set","--cone","--sparse-index",*roots)
    after,new_unique=unique_names(p)
    if before!=after or unique!=new_unique or git(p,"rev-parse","HEAD").decode().strip()!=base:
        raise RuntimeError("terminal source restoration validation failed")
    restored=selection(p,base)
    if not restored or not set(original).issubset(restored[1]):
        raise RuntimeError("terminal source restoration incomplete")
    marker.unlink()
    return True


def paths():
    root=Path(config.GAPS_DIR).resolve()
    for gd in sorted(root.iterdir()):
        if not config.GAP_ID_RE.fullmatch(gd.name) or not retention.terminal(state.load(gd.name)):continue
        for pat in ("attempts/*/workers/*/path","attempts/*/path","path"):
            for p in sorted(gd.glob(pat)):
                if (p/".git").is_file() and not (p.parent/MARKER).exists():
                    # Large roots only; sort by version and presence without expensive du.
                    if any((p/r).is_dir() for r in DROP):yield p

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply",action="store_true")
    ap.add_argument("--limit",type=int,default=10)
    ap.add_argument("--seconds",type=int,default=120)
    ap.add_argument("--path",type=Path)
    a=ap.parse_args()
    if not 1<=a.limit<=1000 or not 1<=a.seconds<=1200:ap.error("bounded limit/seconds")
    end=time.monotonic()+a.seconds;counts=collections.Counter();saved=0
    for p in ([a.path] if a.path else paths()):
        if time.monotonic()>=end or counts["eligible"]+counts["compacted"]>=a.limit:break
        try:
            r=compact(p,a.apply);counts[r["status"]]+=1
            if r["status"] in ("eligible","compacted"):
                saved+=r["estimated_bytes"];print(json.dumps({k:v for k,v in r.items() if k!="unique"},sort_keys=True),flush=True)
        except BlockingIOError:
            counts["lock_busy"]+=1;time.sleep(.3)
        except (OSError,ValueError,subprocess.SubprocessError,RuntimeError) as e:
            counts[type(e).__name__]+=1
            print("skip",str(p),type(e).__name__,str(e)[:200],flush=True)
            if isinstance(e,RuntimeError) and "post-operation" in str(e):raise
    print("FINAL",dict(counts),"estimated_bytes",saved,flush=True)
if __name__=="__main__":main()

