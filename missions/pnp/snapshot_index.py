"""Compact old PnP OpenCode snapshot indexes via Git's native sparse format.

Only terminal exact assignments; never mutate agent worktrees or snapshot
objects. Build/verify the new index off-line, then use Git's index.lock
protocol, recheck raw bytes and ownership before atomic installation.
"""
import argparse, collections, configparser, contextlib, hashlib, json, os, re
import signal, stat, struct, subprocess, tempfile, time
from pathlib import Path
from missions.pnp import assignment, build_control, config, retention, staff, state
from missions.pnp.staffing import backend

ROOT=Path.home()/".local/state/antonina/opencode-service/data/opencode/snapshot"
HEX=re.compile(r"[0-9a-f]{40}")
MIN_AGE=900
MAX_SIZE=24*1024**2
MIN_SIZE=1024**2
ENV={k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
ENV.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL="/dev/null",GIT_OPTIONAL_LOCKS="0")

def git(*args, index=None, cwd=None, seconds=45):
    env=ENV.copy()
    if index is not None:env["GIT_INDEX_FILE"]=str(index)
    return subprocess.check_output(["git","--no-optional-locks","-c","advice.sparseIndexExpanded=false",*map(str,args)],
        env=env,cwd=cwd,stderr=subprocess.PIPE,timeout=seconds)

def stat_id(s):
    return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_mode,s.st_uid,s.st_nlink)

def header(raw):
    sig,v,n=struct.unpack(">4sII",raw[:12])
    if sig!=b"DIRC" or v not in (2,3,4) or n<1:raise ValueError("invalid Git index header")
    return v,n

def fingerprint(repo,index,work):
    opts=["--git-dir="+str(repo),"--work-tree="+str(work)]
    # --debug captures stat fields and flags, --stage includes all paths,
    # object IDs, modes and merge stages. Resolve-undo is a separate extension.
    h=hashlib.sha256()
    h.update(git(*opts,"ls-files","--stage","--debug","-z",index=index))
    h.update(b"\0resolve-undo\0")
    h.update(git(*opts,"ls-files","--resolve-undo","-z",index=index))
    return h.hexdigest()

def binding(p):
    root=ROOT.resolve()
    if p.resolve()!=p or p.parent.parent.parent!=root or p.name!="index":
        return None
    if not HEX.fullmatch(p.parent.name) or not HEX.fullmatch(p.parent.parent.name):return None
    st=p.lstat()
    if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_nlink!=1 or not MIN_SIZE<=st.st_size<=MAX_SIZE:
        return None
    if time.time()-st.st_mtime<MIN_AGE:return None
    # Parse only a local, literal worktree setting; no config interpolation.
    cp=configparser.ConfigParser(interpolation=None,strict=True)
    cp.read(p.parent/"config")
    w=Path(cp["core"]["worktree"])
    if not w.is_absolute() or w.resolve()!=w or not w.is_dir():return None
    b=assignment.binding(w)
    if not b or not retention.terminal(state.load(b[0])):return None
    if not (w/".git").is_file():return None
    return w,b,st

def proposed(p,raw,work,tmp):
    repo=p.parent
    g=tmp/"git"
    git("init","--bare","--template=",g)
    empty=tmp/"empty";empty.mkdir()
    (g/"info").mkdir(exist_ok=True)
    (g/"objects/info").mkdir(exist_ok=True)
    idx=g/"index";idx.write_bytes(raw)
    (g/"objects/info/alternates").write_text(str(repo/"objects")+"\n")
    # Use the exact real-worktree cone patterns, but only in our sandbox.
    # The snapshot's historical skip-worktree flags remain authoritative:
    # complete expanded-index equality must hold even if patterns changed.
    cone=False
    try:
        if git("-C",work,"config","--get","core.sparseCheckoutCone").strip()==b"true":
            gd=Path(git("-C",work,"rev-parse","--absolute-git-dir").decode().strip())
            pat=gd/"info/sparse-checkout"
            if pat.is_file() and pat.stat().st_size<=65536:
                (g/"info/sparse-checkout").write_bytes(pat.read_bytes())
                cone=True
    except subprocess.CalledProcessError:pass
    orig=fingerprint(repo,idx,empty)
    opts=["--git-dir="+str(g),"--work-tree="+str(empty),"-c","core.bare=false",
          "-c","core.splitIndex=false","-c","core.untrackedCache=false"]
    if cone:opts+=["-c","core.sparseCheckout=true","-c","core.sparseCheckoutCone=true","-c","index.sparse=true"]
    git(*opts,"update-index","--index-version","4","--force-write-index")
    compact=idx.read_bytes()
    if len(compact)>=len(raw)-65536:return None
    # Critical: verify in the ORIGINAL snapshot object database/config.
    # Any newly created tree present only in scratch makes this fail.
    after=fingerprint(repo,idx,empty)
    if orig!=after:raise ValueError("expanded-index semantics differ")
    entries=git(*opts,"ls-files","--sparse","--stage","-z",index=idx)
    sparse=[]
    for line in entries.split(b"\0"):
        if line.startswith(b"040000 "):
            oid=line.split(b" ",2)[1].decode("ascii")
            if not HEX.fullmatch(oid):raise ValueError("invalid sparse tree oid")
            git("--git-dir="+str(repo),"cat-file","-e",oid+"^{tree}")
            path=line.split(b"\t",1)[1].rstrip(b"/").decode("utf-8")
            # Newly introduced tree references must be reachable from the
            # assignment's pinned commit, not merely exist as loose objects.
            if git("-C",work,"rev-parse","HEAD:"+path).strip().decode()!=oid:
                raise ValueError("sparse tree not pinned by assignment HEAD")
            sparse.append(oid)
    return compact,{"before_entries":header(raw)[1],"after_entries":header(compact)[1],
                    "version":header(compact)[0],"sparse_trees":len(sparse),
                    "semantic_sha256":orig}

@contextlib.contextmanager
def installation_lock(gap,seconds=15):
    end=time.monotonic()+seconds
    while True:
        stack=contextlib.ExitStack()
        try:
            stack.enter_context(staff.staffing_lock())
            stack.enter_context(retention.gap_lock(gap))
        except BlockingIOError:
            stack.close()
            if time.monotonic()>=end:raise
            time.sleep(.2)
            continue
        with stack:yield
        return

def compact(p,apply=False):
    p=Path(p)
    b=binding(p)
    if not b:return {"status":"ineligible"}
    work,assign,old=b
    raw=p.read_bytes()
    if stat_id(old)!=stat_id(p.lstat()):return {"status":"changed"}
    v,_=header(raw)
    # Skip already compressed version-four snapshots below threshold;
    # v4 can still benefit from native sparse conversion.
    with tempfile.TemporaryDirectory(prefix="pnp-snapshot-index-") as td:
        q=proposed(p,raw,work,Path(td))
    if not q:return {"status":"no_gain"}
    data,meta=q
    record={"path":str(p),"worktree":str(work),"gap":assign[0],"lease":assign[1],
            "before":len(raw),"after":len(data),"saved_bytes":len(raw)-len(data),
            "raw_before_sha256":hashlib.sha256(raw).hexdigest(),
            "raw_after_sha256":hashlib.sha256(data).hexdigest(),**meta}
    if not apply:return {"status":"eligible",**record}
    # No long Git operation while holding the staffing lock. Only installation.
    lock=p.with_name("index.lock")
    with installation_lock(assign[0]):
        current=binding(p)
        if not current or current[1]!=assign or stat_id(current[2])!=stat_id(old):
            return {"status":"changed"}
        if not retention.idle(work):return {"status":"busy"}
        try:
            fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,stat.S_IMODE(old.st_mode))
        except FileExistsError:return {"status":"index_locked"}
        lockid=os.fstat(fd)
        try:
            if stat_id(p.lstat())!=stat_id(old) or p.read_bytes()!=raw:
                return {"status":"changed"}
            before=p.stat().st_blocks*512
            with os.fdopen(os.dup(fd),"wb") as f:
                f.write(data);f.flush();os.fsync(f.fileno())
            st=lock.lstat()
            if (st.st_dev,st.st_ino)!=(lockid.st_dev,lockid.st_ino):raise RuntimeError("lock replaced")
            # Git readers see either complete index; cooperating writers wait.
            os.replace(lock,p)
            after=p.stat().st_blocks*512
            dfd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY)
            try:os.fsync(dfd)
            finally:os.close(dfd)
            return {"status":"compacted","allocated_saved":before-after,**record}
        finally:
            os.close(fd)
            try:
                st=lock.lstat()
                if (st.st_dev,st.st_ino)==(lockid.st_dev,lockid.st_ino):lock.unlink()
            except FileNotFoundError:pass

def paths():
    rows=[]
    for p in ROOT.glob("*/*/index"):
        try:
            b=binding(p)
            if b:rows.append((b[2].st_size,p))
        except (OSError,ValueError,KeyError,configparser.Error):continue
    return [p for _,p in sorted(rows,key=lambda x:(-x[0],str(x[1])))]

def pressure():
    free=build_control.disk_headroom()
    return free is not None and free < build_control.DISK_LIGHT_RESERVE

def journal(q):
    path=Path(config.CACHE_DIR)/"snapshot-index-history.jsonl"
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("a",encoding="utf-8") as f:
        f.write(json.dumps({"at":time.time(),**q},sort_keys=True)+"\n")
        f.flush();os.fsync(f.fileno())

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply",action="store_true");ap.add_argument("--path",type=Path)
    ap.add_argument("--limit",type=int,default=5);ap.add_argument("--seconds",type=int,default=120)
    ap.add_argument("--pressure-turn",action="store_true")
    a=ap.parse_args()
    if a.pressure_turn and not pressure():
        print("FINAL pressure absent or unknown",flush=True);return
    if a.pressure_turn:a.apply=True
    def terminate(signum,frame):raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,terminate)
    if not 1<=a.limit<=1500 or not 1<=a.seconds<=1500:ap.error("bounded limit/seconds")
    end=time.monotonic()+a.seconds;c=collections.Counter();saved=0
    for p in [a.path] if a.path else paths():
        if time.monotonic()>=end or c["eligible"]+c["compacted"]>=a.limit:break
        if a.pressure_turn and not pressure():break
        try:
            q=compact(p,a.apply);c[q["status"]]+=1
            if q["status"] in ("eligible","compacted"):
                saved+=q.get("allocated_saved",q["saved_bytes"]);print(json.dumps(q,sort_keys=True),flush=True)
                if a.pressure_turn:journal(q)
        except (BlockingIOError,backend.Uncertain) as e:c["lock_busy"]+=1
        except (OSError,ValueError,KeyError,configparser.Error,subprocess.SubprocessError,struct.error) as e:
            c[type(e).__name__]+=1
            print("skip",str(p),type(e).__name__,str(e)[:300],flush=True)
    print("FINAL",dict(c),"saved_bytes",saved,flush=True)

if __name__=="__main__":main()
