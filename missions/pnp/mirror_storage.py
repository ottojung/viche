"""Safe reclamation of abandoned Git fetch scratch and duplicated packed objects."""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import socket
import stat
import subprocess
import time
from . import config, gitctl, mirror, state

KEEP = re.compile(r"fetch-pack ([1-9][0-9]*) on ([^\n]+)\n?")
PACK = re.compile(r"pack-[0-9a-f]{40}\.keep")
TEMP = re.compile(r"tmp_pack_[a-zA-Z0-9]+")
AGE = 600
# Consolidation is driven by measured accumulation, never by every fetch.
# A single consolidated pack stays far below both thresholds, so a completed
# consolidation cannot immediately re-trigger itself.
PACK_THRESHOLD = 32
BYTE_THRESHOLD = 4 * mirror.GIB
# Loose objects live outside every pack, so pack-count and pack-byte triggers
# alone leave them to accumulate indefinitely. A repack -a -d -k folds them
# into the consolidated pack and then runs prune-packed, which removes only
# loose copies that are already stored in a pack. No object is deleted: -k
# keeps unreachable objects in the new pack instead of dropping them.
LOOSE_OBJECT_THRESHOLD = 1000
LOOSE_BYTE_THRESHOLD = mirror.GIB // 2
# -a rewrites all referenced objects into one pack, -d drops the now-redundant
# packs, -k keeps unreachable objects in the new pack instead of discarding
# them. No --prune, no expiry, no -A (which would loosen unreachables).
REPACK_COMMAND = ("repack", "-a", "-d", "-k", "--threads=2",
                  "--window=0", "--no-write-bitmap-index")
# A full repack can exceed its deadline on a large mirror. Falling back to an
# incremental loose-only repack still folds accumulated loose objects into a
# pack; prune-packed then removes only loose copies already stored in that
# pack. No -a, so existing packs are not rewritten, and -k keeps unreachable
# objects. A durable backoff prevents the same un-finishable full repack from
# holding the write lock again on every cycle.
LOOSE_REPACK_COMMAND = ("repack", "-d", "-k", "--threads=2",
                        "--window=0", "--no-write-bitmap-index")
LOOSE_REPACK_SECONDS = 300
FULL_REPACK_BACKOFF = 6 * 3600


def full_repack_retry_until():
    try:
        return float(Path(config.CACHE_DIR, "mirror-full-repack-retry").read_text())
    except (OSError, ValueError):
        return 0


def record_full_repack_failure(seconds=FULL_REPACK_BACKOFF):
    state.atomic_write(str(Path(config.CACHE_DIR, "mirror-full-repack-retry")),
                       str(time.time() + seconds) + "\n")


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


def needs_consolidation(stats):
    """True only when measured accumulation justifies a repack."""
    return (stats["packs"] >= PACK_THRESHOLD or
            stats["pack_bytes"] >= BYTE_THRESHOLD or
            stats.get("loose_objects", 0) >= LOOSE_OBJECT_THRESHOLD or
            stats.get("loose_bytes", 0) >= LOOSE_BYTE_THRESHOLD)


def _git_out(repo, *args, timeout=60):
    gd = ["git", "--git-dir=" + str(repo)]
    r = subprocess.run(gd + list(args), capture_output=True, text=True, timeout=timeout)
    if r.returncode:
        raise RuntimeError("git %s failed: %s" % (args[0], r.stderr[-300:]))
    return r.stdout


def loose(repo):
    """Loose-object accumulation, which pack-only statistics cannot see."""
    values = {}
    for line in _git_out(repo, "count-objects", "-v").splitlines():
        key, _, raw = line.partition(": ")
        try:
            values[key.replace("-", "_")] = int(raw)
        except ValueError:
            continue
    size_kib = values.get("size", 0)
    return {"loose_objects": values.get("count", 0),
            "loose_bytes": size_kib * 1024,
            "prune_packable": values.get("prune_packable", 0),
            "garbage": values.get("garbage", 0)}


def refs_snapshot(repo):
    """Every ref name and target, so ref loss is detectable after a repack."""
    return sorted(_git_out(repo, "for-each-ref", "--format=%(refname) %(objectname)").splitlines())


def worktrees_snapshot(repo):
    """Registered worktrees and their HEADs, unchanged by object repacking."""
    return _git_out(repo, "worktree", "list", "--porcelain")


def digest(value):
    raw = "\n".join(value) if isinstance(value, list) else value
    return hashlib.sha256(raw.encode()).hexdigest()


def log(row):
    p=Path(config.CACHE_DIR,"mirror-maintenance.jsonl")
    try:previous=p.read_text().splitlines()[-127:]
    except FileNotFoundError:previous=[]
    state.atomic_write(str(p),"\n".join([*previous,json.dumps({"at":time.time(),**row},sort_keys=True)])+"\n")


def loose_only_repack(repo, gd, refs_before, wt_before):
    """Bounded incremental fallback when a full repack cannot finish.

    Packs only loose objects (-d drops now-redundant packs, -k keeps
    unreachable objects) and then removes loose copies already stored in a
    pack. Existing packs are not rewritten, so this is much cheaper than -a.
    """
    root = repo / "objects/pack"
    before_ids, _ = packed(root)
    before = loose(repo)
    before_available = available(root)
    cpu_before = resource.getrusage(resource.RUSAGE_CHILDREN)
    started = time.monotonic()
    try:
        mirror.checked(["nice", "-n", "8", *gd, *LOOSE_REPACK_COMMAND],
                       LOOSE_REPACK_SECONDS, 8 * mirror.GIB)
        mirror.checked(gd + ["prune-packed"], 60, 8 * mirror.GIB)
    except (OSError, RuntimeError, TimeoutError, InterruptedError) as exc:
        return {"status": "loose-repack-failed", "reason": str(exc)[-500:],
                "before": before,
                "duration_seconds": round(time.monotonic() - started, 3)}
    duration = round(time.monotonic() - started, 3)
    cpu_after = resource.getrusage(resource.RUSAGE_CHILDREN)
    after_ids, after = packed(root)
    after.update(loose(repo))
    missing = before_ids - after_ids
    preserved = True
    if missing:
        q = subprocess.run(gd + ["cat-file", "--batch-check"],
                           input="".join(x.hex() + "\n" for x in missing),
                           text=True, capture_output=True, timeout=60)
        preserved = not (q.returncode or len(q.stdout.splitlines()) != len(missing)
                         or any(line.endswith(" missing") for line in q.stdout.splitlines()))
    refs_ok = refs_snapshot(repo) == refs_before
    wt_ok = worktrees_snapshot(repo) == wt_before
    return {"status": "loose-repacked" if (preserved and refs_ok and wt_ok)
                      else "loose-repack-verification-failed",
            "before": before, "after": after,
            "before_available": before_available, "after_available": available(root),
            "duration_seconds": duration,
            "cpu_seconds": round((cpu_after.ru_utime - cpu_before.ru_utime)
                                 + (cpu_after.ru_stime - cpu_before.ru_stime), 3),
            "refs_preserved": refs_ok, "worktrees_preserved": wt_ok,
            "objects_preserved": preserved}


def mirror_up_to_date(repo):
    """True when the mirror already sits at the last reported upstream revision.

    Recency alone is not the question for automatic repacking: a report older
    than mirror.FRESH still proves no fetch is *needed* while the mirror is at
    that exact revision. Requiring recency made automatic maintenance defer
    forever, since cycle.sh starts it before the refresh and the 120s window
    almost never covers that moment. A refresh in progress or a mirror behind
    the reported revision still yields to the fetch.
    """
    status = mirror.report()
    return status.get("status") == "ok" and status.get("revision") == mirror.current(repo)


def clean(repo, dry=False, force=False, automatic=False, locked=False):
    """Thresholded, non-pruning consolidation under the mirror write lock.

    `locked=True` means the caller already owns the single-flight mirror
    write lock (for example a refresh that just fetched). Reusing it keeps
    fetch and maintenance mutually exclusive without a second flock from the
    same process, which would deadlock.
    """
    repo=Path(repo).resolve();root=repo/"objects/pack"
    if repo!=Path(gitctl.MIRROR).resolve() or root.resolve()!=root or not root.is_dir():
        raise ValueError("unexpected mirror root")
    try:
        ctx=contextlib.nullcontext() if locked else mirror.lock()
        with ctx:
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
            stats.update(loose(repo))
            result={"status":"dry-run" if dry else "complete","scratch_files":len(removed),
                    "scratch_bytes":saved,"before":stats,"before_available":before,
                    "after_available":available(root)}
            if dry:return result
            if not force and not needs_consolidation(stats):
                log(result);return result
            # Automatic consolidation is optional. A stale mirror is a
            # direct competitiveness blocker, whereas repack can wait.
            # Scratch cleanup above remains available while stale. Never
            # hold the write lock for a long repack ahead of a needed fetch.
            if automatic and not force and not mirror_up_to_date(repo):
                result["status"]="repack-deferred-stale-mirror"
                log(result);return result
            # Recheck immediately before mutation: a legacy writer may have
            # appeared while scratch was inspected, and the disk reserve must
            # still hold for the temporary second pack.
            if active_writers(repo) or available(root)<12*mirror.GIB:
                result["status"]="repack-deferred"
                log(result);return result
            refs_before=refs_snapshot(repo)
            wt_before=worktrees_snapshot(repo)
            refs_digest_before=digest(refs_before)
            wt_digest_before=digest(wt_before)
            gd=["git","--git-dir="+str(repo)]
            retry_until=full_repack_retry_until()
            if automatic and not force and retry_until>time.time():
                # A full repack already failed to finish recently. Do not hold
                # the write lock for it again; still make bounded progress on
                # loose-object accumulation if that is what triggered us.
                measured=loose(repo)
                fallback=None
                if (measured["loose_objects"]>=LOOSE_OBJECT_THRESHOLD
                        or measured["loose_bytes"]>=LOOSE_BYTE_THRESHOLD):
                    fallback=loose_only_repack(repo,gd,refs_before,wt_before)
                result.update(status="repack-backoff",full_repack_retry_until=retry_until,
                              loose_repack=fallback)
                log(result);return result
            log({"status":"repack-plan",**stats,"before_available":available(root),
                 "pack_count_threshold":PACK_THRESHOLD,"pack_bytes_threshold":BYTE_THRESHOLD,
                 "refs_digest":refs_digest_before,"worktrees_digest":wt_digest_before,
                 "command":list(REPACK_COMMAND)})
            cpu_before=resource.getrusage(resource.RUSAGE_CHILDREN)
            started=time.monotonic()
            try:
                # Bounded by mirror.command's 900 s deadline and 8 GiB
                # emergency floor; interruptible via its process-group kill;
                # nice'd so it cannot starve the publisher. -k is the only
                # object-retention flag: no --prune, no expiry, no -A.
                mirror.checked(["nice","-n","8",*gd,*REPACK_COMMAND],900,8*mirror.GIB)
            except (OSError,RuntimeError,TimeoutError,InterruptedError) as exc:
                # Fail safe: a failed or interrupted repack must not crash the
                # maintenance entry point or alter a successful fetch report.
                failure={"status":"repack-failed","reason":str(exc)[-500:],
                         "refs_digest":refs_digest_before,"worktrees_digest":wt_digest_before,
                         "duration_seconds":round(time.monotonic()-started,3)}
                if isinstance(exc,TimeoutError):
                    record_full_repack_failure()
                    failure["full_repack_retry_until"]=full_repack_retry_until()
                    measured=loose(repo)
                    if (measured["loose_objects"]>=LOOSE_OBJECT_THRESHOLD
                            or measured["loose_bytes"]>=LOOSE_BYTE_THRESHOLD):
                        failure["loose_repack"]=loose_only_repack(repo,gd,refs_before,wt_before)
                # A 900s failed repack used to consume the whole 600s
                # start-based throttle, immediately starving the next
                # refresh. Record completion, not just attempt start.
                if automatic:
                    state.atomic_write(str(stamp),str(time.time())+"\n")
                log(failure);result.update(failure);return result
            if automatic:
                state.atomic_write(str(stamp),str(time.time())+"\n")
            duration=round(time.monotonic()-started,3)
            cpu_after=resource.getrusage(resource.RUSAGE_CHILDREN)
            after_ids,after_stats=packed(root)
            after_stats.update(loose(repo))
            missing=ids-after_ids
            preserved=True;verify_detail={}
            if missing:
                # A formerly packed object may have become loose; require
                # every such object to be readable before declaring success.
                q=subprocess.run(gd+["cat-file","--batch-check"],
                    input="".join(x.hex()+"\n" for x in missing),text=True,capture_output=True,timeout=60)
                if (q.returncode or len(q.stdout.splitlines())!=len(missing)
                        or any(line.endswith(" missing") for line in q.stdout.splitlines())):
                    preserved=False
                    verify_detail["formerly_packed_unreadable"]=len(missing)
            refs_after=refs_snapshot(repo)
            wt_after=worktrees_snapshot(repo)
            refs_ok=refs_before==refs_after
            wt_ok=wt_before==wt_after
            result.update(status="repacked",after=after_stats,after_available=available(root),
                          packed_objects_preserved=len(ids),formerly_packed_now_loose=len(missing),
                          refs_preserved=refs_ok,worktrees_preserved=wt_ok,objects_preserved=preserved,
                          refs_digest_before=refs_digest_before,refs_digest_after=digest(refs_after),
                          worktrees_digest_before=wt_digest_before,worktrees_digest_after=digest(wt_after),
                          duration_seconds=duration,
                          cpu_seconds=round((cpu_after.ru_utime-cpu_before.ru_utime)
                                            +(cpu_after.ru_stime-cpu_before.ru_stime),3),
                          command=" ".join(REPACK_COMMAND),**verify_detail)
            if not (refs_ok and wt_ok and preserved):
                result["status"]="repack-verification-failed"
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
