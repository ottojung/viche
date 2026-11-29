#!/usr/bin/env python3
"""Bounded lossless compression of Viche's suite-compliance evidence.

The original JSON bytes are preserved; a historical .json reference remains
readable through the read command after adjacent .json.gz archival.
"""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tarfile
import tempfile
import time

NAME = re.compile(r"suite-compliance-\d+\.json")
QUARANTINE_NAME = re.compile(r"suite-compliance-archive-\d{8}T\d{4}Z")
MAX_FILE = 32 * 1024**2
AGE = 86400


def roots(state):
    branches = state / "branches"
    yield branches
    ledger = state / "janitor/quarantined.tsv"
    try:
        lines = ledger.read_text().splitlines()[1:]
    except FileNotFoundError:
        return
    for line in lines:
        fields = line.split("\t")
        if len(fields) != 5:
            continue
        dest = Path(fields[2])
        if (fields[1] == str(branches) and dest.parent == state/"quarantine"
                and QUARANTINE_NAME.fullmatch(dest.name)):
            yield dest


def free(path):
    s = os.statvfs(path)
    return s.f_bavail*s.f_frsize


def fsync_dir(path):
    fd = os.open(path, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def identity(st):
    return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns, st.st_nlink)


def valid(st, cutoff, dev):
    return (stat.S_ISREG(st.st_mode) and st.st_uid == os.getuid()
            and st.st_nlink == 1 and st.st_dev == dev
            and 0 < st.st_size <= MAX_FILE and st.st_mtime < cutoff)


def clear(root):
    target = str(root)
    def within(s):
        return s == target or s.startswith(target+"/")
    prefix = os.fsencode(target+"/")
    for p in Path("/proc").iterdir():
        if not p.name.isdigit() or int(p.name) == os.getpid():
            continue
        try:
            if p.stat().st_uid != os.getuid():
                continue
            fields = (p/"stat").read_text().rsplit(")",1)[1].split()
            if fields[0] in ("Z","X","x"):
                continue
            for link in [p/"cwd",p/"root",*(p/"fd").iterdir()]:
                try:
                    if within(os.readlink(link).removesuffix(" (deleted)")):
                        return False
                except FileNotFoundError:
                    pass
            for key in ("maps","cmdline"):
                try:
                    if prefix in (p/key).read_bytes():
                        return False
                except FileNotFoundError:
                    pass
        except FileNotFoundError:
            pass
        except (OSError,ValueError,IndexError):
            return False
    for line in Path("/proc/self/mountinfo").read_text().splitlines():
        fields = line.split()
        if len(fields)>4 and within(fields[4]):
            return False
    return True


def read_source(path, initial):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as f:
        if identity(os.fstat(f.fileno())) != identity(initial):
            raise ValueError("source changed")
        data = f.read(MAX_FILE+1)
        if len(data) != initial.st_size or identity(os.fstat(f.fileno())) != identity(initial):
            raise ValueError("source changed during read")
    return data


def pack(path, initial):
    raw = read_source(path, initial)
    packed = gzip.compress(raw, compresslevel=3, mtime=0)
    if len(packed) >= initial.st_size:
        return None
    out = path.with_name(path.name+".gz")
    if out.is_symlink():
        raise ValueError("archive is a symlink")
    if not out.exists():
        fd,name = tempfile.mkstemp(prefix=".suite-archive-",dir=path.parent)
        tmp=Path(name)
        try:
            with os.fdopen(fd,"wb") as f:
                f.write(packed)
                os.fchmod(f.fileno(), initial.st_mode & 0o777)
                os.utime(f.fileno(),ns=(initial.st_atime_ns,initial.st_mtime_ns))
                f.flush()
                os.fsync(f.fileno())
            if gzip.decompress(tmp.read_bytes()) != raw:
                raise ValueError("compression verification failed")
            try:
                os.link(tmp,out)
            except FileExistsError:
                pass
        finally:
            tmp.unlink(missing_ok=True)
    archived = out.lstat()
    if not stat.S_ISREG(archived.st_mode) or archived.st_uid != os.getuid() or archived.st_dev != initial.st_dev:
        raise ValueError("unexpected archive")
    if gzip.decompress(out.read_bytes()) != raw:
        raise ValueError("existing archive differs")
    fsync_dir(path.parent)
    return (path, initial, out, archived, hashlib.sha256(raw).hexdigest())


def emit(log, row):
    row = {"at":int(time.time()),**row}
    line=json.dumps(row,sort_keys=True)
    with log.open("a",encoding="utf-8") as f:
        f.write(line+"\n")
        f.flush()
        os.fsync(f.fileno())


def commit_batch(root,batch,log):
    if not batch or not clear(root):
        return 0,0
    plan=[{"name":p.name,"archive":o.name,"sha256":sha,"bytes":s.st_size,"mtime_ns":s.st_mtime_ns,"mode":s.st_mode & 0o777}
          for p,s,o,a,sha in batch]
    before=free(root)
    emit(log,{"event":"verified-plan","root":str(root),"files":plan,"available_before":before})
    removed=net=0
    for p,s,o,a,sha in batch:
        try:
            if identity(p.lstat())!=identity(s) or identity(o.lstat())!=identity(a):
                continue
            p.unlink()
            removed+=1
            net+=s.st_blocks*512-a.st_blocks*512
        except FileNotFoundError:
            continue
    fsync_dir(root)
    emit(log,{"event":"executed","root":str(root),"removed":removed,
              "net_allocated_bytes":net,"available_before":before,"available_after":free(root)})
    return removed,net


def archive(state,limit=256,seconds=25,dry=False):
    state=state.resolve()
    deadline=time.monotonic()+seconds
    log=state/"janitor/suite-archive.jsonl"
    cutoff=time.time()-AGE
    latest=None
    try:
        latest=json.loads((state/"branches/judiciary-measurements.json").read_text())["suite_compliance"].get("details_ref")
    except (OSError,ValueError,KeyError,TypeError):
        pass
    scanned=removed=net=0
    for root in roots(state):
        if not root.is_dir() or root.resolve()!=root or not clear(root):
            continue
        dev=root.stat().st_dev
        batch=[]
        for p in sorted(root.iterdir()):
            if scanned>=limit or time.monotonic()>=deadline:
                break
            if not NAME.fullmatch(p.name) or str(p)==latest:
                continue
            try:
                s=p.lstat()
                if not valid(s,cutoff,dev):
                    continue
                scanned+=1
                if dry:
                    net+=s.st_blocks*512
                    continue
                if free(root)<1024**3:
                    break
                item=pack(p,s)
                if item is not None:
                    batch.append(item)
                if len(batch)>=32:
                    count,saved=commit_batch(root,batch,log)
                    removed+=count;net+=saved
                    batch=[]
            except (OSError,ValueError,gzip.BadGzipFile,EOFError):
                continue
        if batch:
            count,saved=commit_batch(root,batch,log)
            removed+=count;net+=saved
        if scanned>=limit or time.monotonic()>=deadline:
            break
    return {"scanned":scanned,"removed":removed,
            "candidate_allocated_bytes" if dry else "net_allocated_bytes":net,
            "dry_run":dry}


def read_detail(state,reference,expected=None):
    """Resolve old raw paths, adjacent gzip, or an earlier quarantine archive."""
    p=Path(reference)
    if not p.is_absolute():
        p=state/"branches"/p
    if not NAME.fullmatch(p.name.removesuffix(".gz")):
        raise ValueError("not a suite evidence reference")
    if p.parent != state/"branches" and p.parent not in set(roots(state)):
        raise ValueError("reference outside suite evidence roots")
    candidates=[p]
    if not p.name.endswith(".gz"):
        candidates.append(p.with_name(p.name+".gz"))
        for root in roots(state):
            if root!=p.parent:
                candidates.extend([root/p.name,root/(p.name+".gz")])
    for q in candidates:
        if not q.is_file() or q.is_symlink():
            continue
        stored=q.read_bytes()
        raw=gzip.decompress(stored) if q.name.endswith(".gz") else stored
        checked=stored if p.name.endswith(".gz") else raw
        if expected and hashlib.sha256(checked).hexdigest()!=expected:
            continue
        return raw
    if not p.name.endswith(".gz"):
        for root in roots(state):
            if root==state/"branches" or not root.is_dir():
                continue
            for batch in sorted(root.glob("suite-compliance-batch-*.tar.gz")):
                with tarfile.open(batch,"r:gz") as tar:
                    try:
                        member=tar.getmember(p.name)
                    except KeyError:
                        continue
                    if not member.isfile() or member.size>MAX_FILE:
                        continue
                    with tar.extractfile(member) as f:
                        raw=f.read()
                    if not expected or hashlib.sha256(raw).hexdigest()==expected:
                        return raw
    raise FileNotFoundError("verified suite detail unavailable: "+str(p))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="command",required=True)
    a=sub.add_parser("archive")
    a.add_argument("--limit",type=int,default=256)
    a.add_argument("--seconds",type=int,default=25)
    a.add_argument("--dry-run",action="store_true")
    r=sub.add_parser("read")
    r.add_argument("reference");r.add_argument("--sha256")
    args=ap.parse_args()
    state=Path(os.environ.get("VICHE_STATE_ROOT","/var/lib/lubko/wd/viche-state")).resolve()
    if args.command=="read":
        sys.stdout.buffer.write(read_detail(state,args.reference,args.sha256))
    else:
        if not (1<=args.limit<=10000 and 1<=args.seconds<=120):
            ap.error("archive bounds exceeded")
        print(json.dumps(archive(state,args.limit,args.seconds,args.dry_run),sort_keys=True))


if __name__=="__main__":
    main()
