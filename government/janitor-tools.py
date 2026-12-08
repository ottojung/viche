#!/usr/bin/env python3
"""Janitor observations, quarantine reconciliation, and suite evidence archival."""
from datetime import datetime, timezone
from pathlib import Path
import argparse
import fcntl
import gzip
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tarfile
import tempfile
import time


# Cheap, producer-specific disk measurements independent of full inventory.


GIB=1024**3


MIB=1024**2


HISTORY=288


def hotspot_atomic(path,data):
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


def hotspot_observe(state,now=None):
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
            hotspot_atomic(root/"hotspots.json",row)
            hotspot_atomic(root/"hotspots-history.json",[*history[-(HISTORY-1):],row])
            return row
    except BlockingIOError:
        return {"status":"busy"}


# Incremental read-only storage attribution; never blocks urgent cleanup.


def space_roots(state):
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


def space_atomic(path,data):
    fd,tmp=tempfile.mkstemp(prefix=".space-map-",dir=path.parent)
    try:
        with os.fdopen(fd,"w") as f:
            json.dump(data,f,sort_keys=True);f.write("\n");f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)


def space_observe(state,now=None):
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
            paths=space_roots(state)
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
                space_atomic(target,report)
                measured=scan(path)
                record.update(status=measured["status"],finished_at=int(time.time()))
                if measured["status"]=="complete":
                    previous=record.get("last_complete",{})
                    record["last_complete"]={**measured,"at":now}
                    if "allocated_bytes" in previous:
                        record["delta_bytes"]=measured["allocated_bytes"]-previous["allocated_bytes"]
                        record["delta_seconds"]=now-previous["at"]
                space_atomic(target,report)
                return {"path":key,**record}
            return {"status":"not-due"}
    except BlockingIOError:
        return {"status":"busy"}


# Adopt evidence-backed quarantine entries into the Janitor ledger.
#
# Material moved into ``VICHE_STATE_ROOT/quarantine`` outside the Janitor (observed
# 2026-12-04: three suite-compliance snapshot batches and one empty pnp directory)
# can carry Act 12.4 manifests yet have no row in
# ``VICHE_STATE_ROOT/janitor/quarantined.tsv``.  Both
# ``janitor.sh reclaim_quarantined()`` and ``janitor-suite-archive.py roots()``
# discover their work from that ledger, so unledgered material is invisible to
# reclaim and to the Janitor's audit trail.
#
# This tool scans direct children of the quarantine directory.  It adopts an entry
# only when all of the following hold:
#
# * the entry is a real directory or regular file, not a symlink, owned by the
#   current user, and a direct child of the quarantine root;
# * a manifest (MANIFEST.json, MANIFEST.txt or EVIDENCE.txt) declares a source
#   inside ``VICHE_STATE_ROOT/branches`` and an ISO-8601 quarantine timestamp that
#   is not in the future;
# * the destination is not already recorded in the ledger.
#
# For each adopted entry it appends an ordinary ledger row
# ``ts  src  dest  size_kb  quarantined_at``.  It never moves or deletes anything,
# and it never invents evidence: entries without a validated manifest are reported
# on stderr and left untouched.  The caller must hold the global Janitor lock; this
# tool performs no locking of its own.


HEADER = "ts\tsrc\tdest\tsize_kb\tquarantined_at\n"


def iso_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(value):
    """Parse an ISO-8601 UTC timestamp; return integer epoch seconds or None."""
    if not value:
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        stamp = datetime.fromisoformat(text)
    except ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return int(stamp.timestamp())


def key_values(path):
    """Yield (key, value) pairs from a key=value or key: value text file."""
    try:
        lines = path.read_text(errors="replace").splitlines()
    except OSError:
        return
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            key, _, value = line.partition("=")
        elif ":" in line:
            key, _, value = line.partition(":")
        else:
            continue
        yield key.strip().lower(), value.strip()


def manifest_evidence(entry):
    """Return (source, quarantined_at) from the entry's manifest, or raise ValueError."""
    source = None
    at = None
    manifest_json = entry / "MANIFEST.json"
    if manifest_json.is_file() and not manifest_json.is_symlink():
        try:
            data = json.loads(manifest_json.read_text())
        except (OSError, ValueError) as exc:
            raise ValueError("MANIFEST.json unreadable: %s" % exc)
        if isinstance(data, dict):
            source = data.get("source") or source
            at = data.get("at") or at
    for name in ("MANIFEST.txt", "EVIDENCE.txt"):
        path = entry / name
        if not path.is_file() or path.is_symlink():
            continue
        for key, value in key_values(path):
            if key == "source" and source is None:
                source = value
            elif key == "at" and at is None:
                at = value
    if not source:
        raise ValueError("manifest declares no source")
    if not at:
        raise ValueError("manifest declares no quarantine timestamp")
    epoch = parse_iso(at)
    if epoch is None:
        raise ValueError("unparseable quarantine timestamp: %r" % at)
    if epoch <= 0:
        raise ValueError("non-positive quarantine timestamp: %r" % at)
    if epoch > int(datetime.now(timezone.utc).timestamp()):
        raise ValueError("future quarantine timestamp: %r" % at)
    return source, epoch


def disk_kb(path):
    """Approximate ``du -sk`` for a directory tree or file, without following links."""
    total = 0
    if path.is_symlink():
        return 0
    try:
        info = path.lstat()
    except OSError:
        return 0
    total += info.st_blocks * 512
    if stat.S_ISDIR(info.st_mode):
        for base, dirs, files in os.walk(path, followlinks=False):
            for name in list(dirs):
                child = os.path.join(base, name)
                if os.path.islink(child):
                    dirs.remove(name)
                    try:
                        total += os.lstat(child).st_blocks * 512
                    except OSError:
                        pass
            for name in files:
                try:
                    total += os.lstat(os.path.join(base, name)).st_blocks * 512
                except OSError:
                    pass
    return (total + 1023) // 1024


def ledger_state(path):
    """Return the set of recorded destinations; validate a present header."""
    if not path.exists():
        return set()
    lines = path.read_text(errors="replace").splitlines(keepends=True)
    if not lines:
        return set()
    if lines[0] != HEADER:
        raise ValueError("unexpected quarantine ledger header in %s" % path)
    dests = set()
    for line in lines[1:]:
        fields = line.rstrip("\n").split("\t")
        if len(fields) == 5:
            dests.add(fields[2])
    return dests


def reconcile_main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--state", required=True, help="Viche state root")
    parser.add_argument("--quarantine-dir", help="default: STATE/quarantine")
    parser.add_argument("--dry-run", action="store_true", help="print rows, write nothing")
    args = parser.parse_args(argv)

    state = Path(args.state).resolve()
    quarantine = Path(args.quarantine_dir or state / "quarantine").resolve()
    ledger = state / "janitor" / "quarantined.tsv"
    branches = state / "branches"

    if not quarantine.is_dir():
        print("janitor: no quarantine directory at %s" % quarantine, file=sys.stderr)
        return 0
    try:
        known = ledger_state(ledger)
    except ValueError as exc:
        print("janitor: %s" % exc, file=sys.stderr)
        return 1
    except OSError as exc:
        print("janitor: cannot read %s: %s" % (ledger, exc), file=sys.stderr)
        return 1

    uid = os.getuid()
    rows = []
    skipped = []
    for entry in sorted(quarantine.iterdir(), key=lambda p: p.name):
        if entry.name in (".", ".."):
            continue
        try:
            info = entry.lstat()
        except OSError as exc:
            skipped.append((entry, "stat failed: %s" % exc))
            continue
        if stat.S_ISLNK(info.st_mode):
            skipped.append((entry, "symlink"))
            continue
        if not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)):
            skipped.append((entry, "not a directory or regular file"))
            continue
        if info.st_uid != uid:
            skipped.append((entry, "owner uid %s != %s" % (info.st_uid, uid)))
            continue
        if entry.resolve().parent != quarantine:
            skipped.append((entry, "not a direct child of the quarantine root"))
            continue
        dest = str(entry)
        if dest in known:
            continue
        try:
            source, epoch = manifest_evidence(entry)
        except ValueError as exc:
            skipped.append((entry, str(exc)))
            continue
        source_path = Path(source)
        if not source_path.is_absolute():
            skipped.append((entry, "manifest source is not absolute: %r" % source))
            continue
        if source_path != branches and branches not in source_path.parents:
            skipped.append((entry, "manifest source outside %s: %r" % (branches, source)))
            continue
        rows.append("\t".join((iso_now(), source, dest, str(disk_kb(entry)), str(epoch))))

    for row in rows:
        print(row)
    for entry, reason in skipped:
        print("janitor: not adopted %s: %s" % (entry.name, reason), file=sys.stderr)

    if args.dry_run or not rows:
        print("janitor: reconcile-quarantine %s%d entr%s"
              % ("dry-run " if args.dry_run else "", len(rows),
                 "y" if len(rows) == 1 else "ies"), file=sys.stderr)
        return 0

    try:
        ledger.parent.mkdir(parents=True, exist_ok=True)
        fresh = not ledger.exists()
        with ledger.open("a") as handle:
            if fresh:
                handle.write(HEADER)
            handle.write("\n".join(rows) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        dir_fd = os.open(ledger.parent, os.O_DIRECTORY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    except OSError as exc:
        print("janitor: cannot append to %s: %s" % (ledger, exc), file=sys.stderr)
        return 1
    print("janitor: reconcile-quarantine adopted %d entr%s"
          % (len(rows), "y" if len(rows) == 1 else "ies"), file=sys.stderr)
    return 0


# Bounded lossless compression of Viche's suite-compliance evidence.
#
# The original JSON bytes are preserved; a historical .json reference remains
# readable through the read command after adjacent .json.gz archival.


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


def archive_main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="command",required=True)
    a=sub.add_parser("archive")
    a.add_argument("--limit",type=int,default=256)
    a.add_argument("--seconds",type=int,default=25)
    a.add_argument("--dry-run",action="store_true")
    r=sub.add_parser("read")
    r.add_argument("reference");r.add_argument("--sha256")
    args=ap.parse_args(argv)
    state=Path(os.environ.get("VICHE_STATE_ROOT","/var/lib/lubko/wd/viche-state")).resolve()
    if args.command=="read":
        sys.stdout.buffer.write(read_detail(state,args.reference,args.sha256))
    else:
        if not (1<=args.limit<=10000 and 1<=args.seconds<=120):
            ap.error("archive bounds exceeded")
        print(json.dumps(archive(state,args.limit,args.seconds,args.dry_run),sort_keys=True))

def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        raise SystemExit("usage: janitor-tools.py {hotspots,space-map,reconcile-quarantine,archive,read}")
    command = argv[0]
    if command in ("archive", "read"):
        return archive_main(argv)
    if command == "reconcile-quarantine":
        return reconcile_main(argv[1:])
    if command not in ("hotspots", "space-map") or len(argv) != 1:
        raise SystemExit("invalid Janitor tool command")
    state = Path(os.environ.get("VICHE_STATE_ROOT", "/var/lib/lubko/wd/viche-state"))
    observer = hotspot_observe if command == "hotspots" else space_observe
    print(json.dumps(observer(state), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
