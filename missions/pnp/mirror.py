"""Single-flight upstream mirror refresh, independent of caller time limits."""
import contextlib
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import re
import urllib.request
from . import config, state

FRESH = 120
RETRY = 90
REF = "refs/remotes/upstream/main"
GIB = 1024**3
# A full upstream fetch can exceed the default 900 s bound on a slow link.
# Keep the bound by default; an operator may raise it for one maintenance run.
FETCH_SECONDS = int(os.environ.get("PNP_MIRROR_FETCH_TIMEOUT", "900"))


def cache():
    p = Path(config.CACHE_DIR)
    p.mkdir(parents=True, exist_ok=True)
    return p


def report():
    try:
        return json.loads((cache()/"mirror-refresh.json").read_text())
    except (OSError, ValueError):
        return {}


def write_report(**data):
    state.atomic_write(str(cache()/"mirror-refresh.json"), json.dumps(data,sort_keys=True)+"\n")


@contextlib.contextmanager
def lock(name="mirror-write.lock"):
    with (cache()/name).open("a") as fd:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield


def command(args, seconds=30, floor=None, cwd=None, env=None):
    """Kill the complete Git subprocess group on timeout or emergency floor."""
    p = subprocess.Popen(args,cwd=cache() if cwd is None else cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                         text=True,start_new_session=True)
    end = time.monotonic()+seconds
    completed=False
    try:
        while True:
            try:
                out,err = p.communicate(timeout=min(5,max(.1,end-time.monotonic())))
                completed=True
                return subprocess.CompletedProcess(args,p.returncode,out,err)
            except subprocess.TimeoutExpired:
                if time.monotonic()>=end:
                    raise TimeoutError("mirror command exceeded deadline")
                if floor is not None:
                    fs=os.statvfs(cache())
                    if fs.f_bavail*fs.f_frsize<floor:
                        raise OSError("mirror emergency disk reserve threatened")
    finally:
        if not completed:
            try: os.killpg(p.pid,signal.SIGTERM)
            except ProcessLookupError: pass
            try: p.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                try: os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError: pass
                p.communicate()


def checked(args, seconds=30, floor=None):
    r=command(args,seconds,floor)
    if r.returncode:
        raise RuntimeError("Git mirror command failed: "+r.stderr[-500:])
    return r.stdout.strip()


def current(mirror):
    if not (Path(mirror)/"HEAD").exists():
        return None
    r=command(["git","--git-dir="+str(mirror),"rev-parse","--verify",REF+"^{commit}"],10)
    return r.stdout.strip() if r.returncode==0 else None


def fresh(mirror, status, now=None):
    now=time.time() if now is None else now
    return (status.get("status")=="ok" and 0<=now-status.get("finished_at",0)<FRESH
            and status.get("revision")==current(mirror))


def launch():
    # The worker owns the long-running lock. The short launch lock suppresses
    # storms of detached children before any worker has acquired it.
    if report().get("next_retry_at",0)>time.time():
        return
    try:
        with lock("mirror-launch.lock"):
            p=cache()/"mirror-launched"
            try:last=float(p.read_text())
            except (OSError,ValueError):last=0
            if 0<=time.time()-last<RETRY:
                return
            state.atomic_write(str(p),str(time.time())+"\n")
            subprocess.Popen([sys.executable,"-m","missions.pnp.mirror","refresh"],
                             cwd=Path(__file__).resolve().parents[2],
                             stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL,start_new_session=True)
    except BlockingIOError:
        pass


def ensure(mirror, require_fresh=False):
    from .gitctl import GitError
    revision=current(mirror)
    status=report()
    if revision and fresh(mirror,status):
        return revision
    launch()
    # Existing pinned base is a valid Git commit, not a claim of freshness.
    # A fresh scout must never withdraw evidence on the old snapshot.
    if revision and not require_fresh:
        return revision
    raise GitError("upstream mirror refresh pending; retry later")


def public_head(upstream):
    """Read the exact main ref of the already identity-pinned public upstream.

    No credential is sent. This is only a cheap reference probe; changed
    objects are always obtained via the existing locked Git fetch.
    Unknown URLs, redirects, API errors and malformed data fall back to Git.
    """
    m=re.fullmatch(r"https://github\.com/([A-Za-z0-9-]+/[A-Za-z0-9_.-]+)\.git", upstream)
    if not m:
        return None
    from . import github
    try:
        if m[1]!=github.repository_name(config.UPSTREAM_ID):
            return None
        url="https://api.github.com/repos/"+m[1]+"/git/ref/heads/main"
        req=urllib.request.Request(url,headers={"Accept":"application/vnd.github+json",
            "User-Agent":"Viche-PnP-mirror","Cache-Control":"no-cache"})
        with urllib.request.urlopen(req,timeout=8) as response:
            if response.geturl()!=url or response.status!=200:
                return None
            raw=response.read(16385)
        if len(raw)>16384:
            return None
        data=json.loads(raw)
        obj=data.get("object")
        if data.get("ref")!="refs/heads/main" or not isinstance(obj,dict) or obj.get("type")!="commit":
            return None
        sha=obj.get("sha")
        return sha if isinstance(sha,str) and re.fullmatch(r"[0-9a-f]{40}",sha) else None
    except (OSError,ValueError,AttributeError,TypeError,github.GitHubError,subprocess.SubprocessError):
        return None


def probe_head(upstream):
    sha=public_head(upstream)
    if sha is not None:
        return sha,"public-ref-api"
    remote=checked(["git","-c","protocol.version=2","ls-remote",upstream,"refs/heads/main"],30)
    lines=remote.splitlines()
    if len(lines)!=1 or len(lines[0].split())!=2:
        raise RuntimeError("upstream main reference unavailable")
    advertised,ref=lines[0].split()
    if ref!="refs/heads/main" or not re.fullmatch(r"[0-9a-f]{40}",advertised):
        raise RuntimeError("invalid upstream main reference")
    return advertised,"git-ls-remote"


def refresh(mirror, upstream, fork):
    try:
        with lock():
            previous=report()
            if fresh(mirror,previous):
                return previous
            start=time.time()
            if previous.get("next_retry_at",0)>start:
                return {"status":"backoff"}
            from . import mirror_storage
            if mirror_storage.active_writers(Path(mirror).resolve()):
                return {"status":"deferred-legacy-writer"}
            old=current(mirror)
            failures=int(previous.get("failures",0))
            write_report(status="refreshing",started_at=start,previous_revision=old,failures=failures)
            stage="reserve"
            try:
                fs=os.statvfs(cache())
                if fs.f_bavail*fs.f_frsize<12*GIB:
                    raise OSError("mirror refresh deferred below 12 GiB reserve")
                if not (Path(mirror)/"HEAD").exists():
                    stage="clone"
                    checked(["git","clone","--bare","--quiet",fork,str(mirror)],600,8*GIB)
                stage="setup"
                gd=["git","--git-dir="+str(mirror)]
                # Prevent caller-triggered automatic GC from competing with the
                # explicitly managed mirror maintenance operation.
                checked(gd+["config","gc.auto","0"])
                checked(gd+["config","maintenance.auto","false"])
                old=current(mirror)
                args=gd+["fetch","--quiet","--no-tags","--no-auto-maintenance"]
                if old: args+=["--negotiation-tip="+REF]
                args += [upstream,"+refs/heads/main:"+REF]
                # A remote HEAD probe is cheap. Do not fetch a corpus which
                # we already hold at the same verified reference.
                stage="probe"
                probe_started=time.monotonic()
                advertised,probe_method=probe_head(upstream)
                probe_seconds=round(time.monotonic()-probe_started,3)
                if advertised!=old:
                    stage="fetch"
                    checked(args, FETCH_SECONDS, 8*GIB)
                stage="verify"
                revision=current(mirror)
                if not revision:raise RuntimeError("missing fetched main")
                result={"status":"ok","revision":revision,"started_at":start,"finished_at":time.time(),"failures":0,
                        "probe_method":probe_method,"probe_seconds":probe_seconds}
            except (OSError,RuntimeError,TimeoutError) as exc:
                failures=min(failures+1,10)
                result={"status":"deferred","previous_revision":current(mirror),
                        "started_at":start,"finished_at":time.time(),"reason":str(exc)[-500:],"stage":stage,
                        "failures":failures,"next_retry_at":time.time()+min(1800,90*2**(failures-1))}
            write_report(**result)
            return result
    except BlockingIOError:
        return {"status":"busy"}


def sync_fork(now=None):
    """Best-effort, non-force sync of only the dedicated fork history ref.

    Separate from lease publication. Reuse the mirror lock and the existing
    fixed-repository helper; never change a proof head or upstream ref.
    """
    from . import gitctl, github
    now=time.time() if now is None else now
    path=cache()/"fork-sync.json"
    try:
        with lock():
            try:previous=json.loads(path.read_text())
            except (OSError,ValueError):previous={}
            if not isinstance(previous,dict):previous={}
            if now<previous.get("next_retry_at",0):
                return {"status":"backoff"}
            rev=current(gitctl.MIRROR)
            if not rev:return {"status":"no-mirror"}
            if previous.get("status")=="ok" and previous.get("revision")==rev:
                return {"status":"unchanged"}
            # Record attempt before network activity, so interrupted cycles
            # do not immediately start another large pack upload.
            start=time.time()
            state.atomic_write(str(path),json.dumps(dict(status="syncing",revision=rev,
                started_at=start,next_retry_at=start+600))+"\n")
            try:
                github.identity()
                remote=gitctl.remote_branch_sha(gitctl.SYNC_BRANCH)
                if remote!=rev:
                    gitctl.sync_fork_base(rev,seconds=300)
                    remote=gitctl.remote_branch_sha(gitctl.SYNC_BRANCH)
                if remote!=rev:raise RuntimeError("sync ref does not match pinned base")
                result=dict(status="ok",revision=rev,remote_revision=remote)
            except (OSError,RuntimeError,ValueError,subprocess.SubprocessError,gitctl.GitError,github.GitHubError) as exc:
                result=dict(status="deferred",revision=rev,reason=str(exc)[-350:],
                            next_retry_at=time.time()+600)
            result.update(started_at=start,finished_at=time.time())
            state.atomic_write(str(path),json.dumps(result,sort_keys=True)+"\n")
            return result
    except BlockingIOError:
        return {"status":"busy"}


def interrupt(signum, frame):
    raise InterruptedError("mirror worker interrupted")


if __name__=="__main__":
    from . import gitctl
    signal.signal(signal.SIGTERM,interrupt)
    signal.signal(signal.SIGINT,interrupt)
    if sys.argv[1:]==["sync-fork"]:
        result=sync_fork()
    else:
        result=refresh(gitctl.MIRROR,gitctl.upstream_url(),gitctl.fork_url())
        if result.get("status")=="ok":
            sync_fork()
    print(json.dumps(result,sort_keys=True))
