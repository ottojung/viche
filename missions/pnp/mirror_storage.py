"""Safe reclamation of abandoned Git fetch scratch and duplicated packed objects."""
import argparse
import json
import os
from pathlib import Path
import re
import socket
import stat
import subprocess
import time
from . import config, gitctl, mirror, state

KEEP = re.compile(r"fetch-pack ([1-9][0-9]*) on ([^\n]+)\n?")
PACK = re.compile(r"pack-[0-9a-f]{40}\.keep")
TEMP = re.compile(r"tmp_pack_[a-zA-Z0-9]+")
AGE = 600


def identity(s):
    return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink)


def available(path):
    s=os.statvfs(path)
    return s.f_bavail*s.f_frsize


def proc_alive(pid):
    try:
        text=Path("/proc",str(pid),"stat").read_text()
        return text.rsplit(")",1)[1].split()[0] not in ("Z","X")
    except FileNotFoundError:
        return False
    except (OSError,IndexError):
        return True


def owner_gone(pid, marker_mtime):
    if not proc_alive(pid):
        return True
    try:
        fields=Path("/proc",str(pid),"stat").read_text().rsplit(")",1)[1].split()
        ticks=int(fields[19])
        boot=int(next(line.split()[1] for line in Path("/proc/stat").read_text().splitlines() if line.startswith("btime ")))
        started=boot+ticks/os.sysconf("SC_CLK_TCK")
        return started>marker_mtime+2
    except (OSError,ValueError,IndexError,StopIteration):
        return False


def active_writers(repo):
    """Legacy uncoordinated fetches must drain before maintenance."""
    root=os.fsencode(str(repo))
    for p in Path("/proc").iterdir():
        if not p.name.isdigit() or not proc_alive(p.name):
            continue
        try:
            if p.stat().st_uid!=os.getuid():continue
            args=(p/"cmdline").read_bytes().split(b"\0")
            if not args or os.path.basename(args[0]) not in (b"git",b"git-remote-http",b"git-remote-https"):
                continue
            if not any(a in (b"fetch",b"index-pack",b"pack-objects",b"repack",b"gc",b"maintenance") for a in args):
                continue
            cwd=os.fsencode(os.readlink(p/"cwd"))
            env=(p/"environ").read_bytes().split(b"\0")
            if (any(root in a for a in args) or cwd==root or cwd.startswith(root+b"/")
                    or any(e.startswith(b"GIT_DIR=") and root in e for e in env)
                    or (cwd==os.fsencode(str(repo.parent)) and b"index-pack" in args)):
                return True
        except FileNotFoundError:
            pass
        except OSError:
            if proc_alive(p.name):return True
    return False


def referenced(path):
    exact=str(path)
    for p in Path("/proc").iterdir():
        if not p.name.isdigit() or not proc_alive(p.name):continue
        try:
            if p.stat().st_uid!=os.getuid():continue
            for f in (p/"fd").iterdir():
                try:
                    if os.readlink(f).removesuffix(" (deleted)")==exact:return True
                except FileNotFoundError:pass
            if os.fsencode(exact) in (p/"maps").read_bytes():return True
        except FileNotFoundError:pass
        except OSError:
            if proc_alive(p.name):return True
    return False


def eligible(path, root, now):
    try:
        s=path.lstat()
        if (path.resolve()!=path or not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid()
                or s.st_nlink!=1 or s.st_dev!=root.stat().st_dev or now-s.st_mtime<AGE):
            return None
        if TEMP.fullmatch(path.name):
            return s
        if not PACK.fullmatch(path.name):return None
        m=KEEP.fullmatch(path.read_text())
        if not m or m[2]!=socket.gethostname() or not owner_gone(int(m[1]),s.st_mtime):
            return None
        if not path.with_suffix(".pack").is_file() or not path.with_suffix(".idx").is_file():
            return None
        return s
    except (OSError,ValueError,UnicodeError):
        return None


def packed(root):
    ids=set(); total=0; size=0; packs=0
    for p in sorted(root.glob("pack-*.idx")):
        raw=p.read_bytes()
        if raw[:4]!=b"\xfftOc" or raw[4:8]!=b"\0\0\0\2":
            raise ValueError("unsupported pack index")
        n=int.from_bytes(raw[1028:1032],"big")
        if len(raw)<1032+20*n+40:raise ValueError("truncated pack index")
        ids.update(raw[i:i+20] for i in range(1032,1032+20*n,20))
        total+=n;packs+=1;size+=p.with_suffix(".pack").stat().st_size
    return ids,{"packed_entries":total,"unique_objects":len(ids),"packs":packs,"pack_bytes":size}


def log(row):
    p=Path(config.CACHE_DIR,"mirror-maintenance.jsonl")
    try:previous=p.read_text().splitlines()[-127:]
    except FileNotFoundError:previous=[]
    state.atomic_write(str(p),"\n".join([*previous,json.dumps({"at":time.time(),**row},sort_keys=True)])+"\n")


def clean(repo, dry=False, force=False, automatic=False):
    repo=Path(repo).resolve();root=repo/"objects/pack"
    if repo!=Path(gitctl.MIRROR).resolve() or root.resolve()!=root or not root.is_dir():
        raise ValueError("unexpected mirror root")
    try:
        with mirror.lock():
            if automatic:
                stamp=Path(config.CACHE_DIR,"mirror-maintenance.last")
                try:last=float(stamp.read_text())
                except (OSError,ValueError):last=0
                if 0<=time.time()-last<600:
                    return {"status":"not-due"}
            if active_writers(repo):
                return {"status":"deferred-legacy-writer"}
            if automatic:
                state.atomic_write(str(stamp),str(time.time())+"\n")
            before=available(root)
            candidates=[]
            for p in sorted(root.iterdir()):
                s=eligible(p,root,time.time())
                if s is None:continue
                if TEMP.fullmatch(p.name) and referenced(p):continue
                candidates.append((p,s))
            if candidates:
                log({"status":"scratch-plan","files":[p.name for p,_ in candidates],
                     "allocated_bytes":sum(s.st_blocks*512 for _,s in candidates),
                     "before_available":before,"dry_run":dry})
            removed=[];saved=0
            for p,s in candidates:
                if not dry:
                    try:
                        if identity(p.lstat())!=identity(s):continue
                        if TEMP.fullmatch(p.name) and referenced(p):continue
                        p.unlink()
                    except FileNotFoundError:continue
                removed.append(p.name);saved+=s.st_blocks*512
            if removed and not dry:
                log({"status":"scratch-reclaimed","files":removed,
                     "allocated_bytes":saved,"before_available":before,"after_available":available(root)})
            ids,stats=packed(root)
            result={"status":"dry-run" if dry else "complete","scratch_files":len(removed),
                    "scratch_bytes":saved,"before":stats,"before_available":before,
                    "after_available":available(root)}
            if dry:return result
            if not force and (stats["packs"]<4 or stats["pack_bytes"]<mirror.GIB or
                              stats["packed_entries"]<1.5*max(1,len(ids))):
                log(result);return result
            if active_writers(repo) or available(root)<12*mirror.GIB:
                result["status"]="repack-deferred"
                log(result);return result
            # Git's -k explicitly preserves every unreachable object. Never
            # expire or prune history, and retain intentional .keep markers.
            log({"status":"repack-plan",**stats,"before_available":available(root)})
            gd=["git","--git-dir="+str(repo)]
            mirror.checked(["nice","-n","8",*gd,"repack","-a","-d","-k",
                            "--threads=2","--window=0","--no-write-bitmap-index"],900,8*mirror.GIB)
            after_ids,after_stats=packed(root)
            missing=ids-after_ids
            if missing:
                # A formerly packed object may have become loose; require
                # every such object to be readable before declaring success.
                q=subprocess.run(gd+["cat-file","--batch-check"],
                    input="".join(x.hex()+"\n" for x in missing),text=True,capture_output=True,timeout=60)
                if q.returncode or len(q.stdout.splitlines())!=len(missing) or any(line.endswith(" missing") for line in q.stdout.splitlines()):
                    raise RuntimeError("formerly packed object unavailable after repack")
            result.update(status="repacked",after=after_stats,after_available=available(root),
                          packed_objects_preserved=len(ids),formerly_packed_now_loose=len(missing))
            log(result);return result
    except BlockingIOError:
        return {"status":"busy"}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run",action="store_true")
    parser.add_argument("--force-repack",action="store_true")
    parser.add_argument("--automatic",action="store_true")
    args=parser.parse_args()
    import signal
    signal.signal(signal.SIGTERM,mirror.interrupt)
    signal.signal(signal.SIGINT,mirror.interrupt)
    print(json.dumps(clean(gitctl.MIRROR,args.dry_run,args.force_repack,args.automatic),sort_keys=True))
