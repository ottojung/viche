"""Lossless, atomic migration of the regenerable checked-proof index."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
import subprocess
import tempfile
import time
from contextlib import closing

from . import corpus
from .. import config, gitctl, state

LEGACY_FILENAME = "proof-corpus.sqlite"
COLUMNS = "path,blob,statement,source,tactics,imports"
SCHEMA = """create table proof(path text primary key, blob text, statement text,
source blob, tactics text, imports text);
create table metadata(key text primary key, value text);"""


def file_identity(path):
    s = path.stat()
    return [s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns]


def rows(db):
    return db.execute("select " + COLUMNS + " from proof order by path")


def logical(row):
    return (*row[:3], corpus.decode_source(row[3]), *row[4:])


def digest_row(h, row):
    for v in logical(row):
        raw = v.encode("utf-8")
        h.update(len(raw).to_bytes(8, "big"))
        h.update(raw)


def checksum(db):
    h = hashlib.sha256()
    n = 0
    for row in rows(db):
        digest_row(h, row)
        n += 1
    return n, h.hexdigest()


def ro(path):
    return sqlite3.connect(path.resolve().as_uri()+"?mode=ro", uri=True, timeout=15)


def migrate(cache):
    """Preserve all logical fields. Publish the new index only after verification."""
    cache = Path(cache)
    old = cache / LEGACY_FILENAME
    new = cache / corpus.INDEX_FILENAME
    with (cache/"proof-corpus-migration.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if new.exists():
            raise FileExistsError(new)
        if old.is_symlink() or not old.is_file():
            raise ValueError("legacy index must be a regular file")
        fd, name = tempfile.mkstemp(prefix=".proof-corpus-migration-", dir=cache)
        os.close(fd)
        tmp = Path(name)
        started = time.monotonic()
        try:
            with closing(ro(old)) as src, closing(sqlite3.connect(tmp)) as dest:
                src.execute("begin")
                metadata = src.execute("select key,value from metadata order by key").fetchall()
                if dict(metadata).get("index_version") != "2":
                    raise ValueError("unexpected proof index version")
                before = file_identity(old)
                dest.executescript(SCHEMA)
                h = hashlib.sha256()
                n = 0
                with dest:
                    for row in rows(src):
                        clean = logical(row)
                        digest_row(h, clean)
                        dest.execute("insert into proof values(?,?,?,?,?,?)",
                                     (*clean[:3], corpus.encode_source(clean[3]), *clean[4:]))
                        n += 1
                        if n % 5000 == 0:
                            print("migrated", n, "rows", flush=True)
                    dest.executemany("insert into metadata values(?,?)", metadata)
                if checksum(dest) != (n, h.hexdigest()):
                    raise ValueError("logical corpus verification failed")
                if dest.execute("select key,value from metadata order by key").fetchall() != metadata:
                    raise ValueError("metadata verification failed")
                if dest.execute("pragma integrity_check").fetchone() != ("ok",):
                    raise ValueError("SQLite integrity check failed")
                if file_identity(old) != before:
                    raise ValueError("legacy index changed during migration")
            with tmp.open("rb") as f:
                os.fsync(f.fileno())
            if tmp.stat().st_size >= old.stat().st_size:
                raise ValueError("migration did not shrink index")
            os.link(tmp, new)
            tmp.unlink()
            dfd = os.open(cache, os.O_DIRECTORY)
            try:
                os.fsync(dfd)
            finally:
                os.close(dfd)
            receipt = {"old": str(old), "new": str(new), "old_identity": before,
                       "new_identity": file_identity(new), "rows": n,
                       "logical_sha256": h.hexdigest(), "metadata": dict(metadata),
                       "old_bytes": before[2], "new_bytes": new.stat().st_size,
                       "elapsed_s": round(time.monotonic()-started, 2)}
            state.atomic_write(str(cache/"proof-corpus-migration.json"),
                               json.dumps(receipt, sort_keys=True)+"\n")
            return receipt
        finally:
            tmp.unlink(missing_ok=True)


def process_clear(path):
    """Fail closed for an unreadable same-user live process or open old inode."""
    exact = str(path)
    for p in Path("/proc").iterdir():
        if not p.name.isdigit() or int(p.name)==os.getpid():
            continue
        try:
            if p.stat().st_uid!=os.getuid():
                continue
            fields=(p/"stat").read_text().rsplit(")",1)[1].split()
            if fields[0] in ("Z","X","x"):
                continue
            for fd in (p/"fd").iterdir():
                try:
                    if os.readlink(fd).removesuffix(" (deleted)")==exact:
                        return False
                except FileNotFoundError:
                    pass
            if os.fsencode(exact) in (p/"maps").read_bytes():
                return False
        except FileNotFoundError:
            pass
        except (OSError,ValueError,IndexError):
            return False
    return True


def reclaim_legacy(cache, mirror, dry=False):
    """Remove only the exact old database replaced by the verified migration."""
    cache=Path(cache).resolve()
    old=cache/LEGACY_FILENAME
    new=cache/corpus.INDEX_FILENAME
    receipt_path=cache/"proof-corpus-migration.json"
    with (cache/"proof-corpus-migration.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if not old.exists():
            return {"status":"already-reclaimed"}
        receipt=json.loads(receipt_path.read_text())
        if receipt["old"]!=str(old) or receipt["new"]!=str(new):
            raise ValueError("migration receipt path mismatch")
        s=old.lstat()
        if (not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid()
                or s.st_nlink!=1 or file_identity(old)!=receipt["old_identity"]):
            raise ValueError("legacy index changed since verification")
        if new.is_symlink() or not new.is_file():
            raise ValueError("replacement unavailable")
        # A later update of the replacement is valid. The old index was
        # verified byte-for-byte logically before cutover, and the exact old
        # upstream revision must remain pinned and recoverable in Git.
        revision=receipt["metadata"]["revision"]
        if not isinstance(revision,str) or len(revision)!=40 or any(c not in "0123456789abcdef" for c in revision):
            raise ValueError("invalid recovery revision")
        subprocess.run(["git","--git-dir="+mirror,"cat-file","-e",revision+"^{commit}"],check=True,timeout=30)
        with closing(ro(new)) as db:
            if db.execute("select value from metadata where key='index_version'").fetchone()!=("2",):
                raise ValueError("replacement index invalid")
            if not db.execute("select count(*) from proof").fetchone()[0]:
                raise ValueError("replacement empty")
        if any(Path(str(old)+suffix).exists() for suffix in ("-journal","-wal","-shm")) or not process_clear(old):
            return {"status":"deferred-live"}
        ref="refs/viche/storage-archive/proof-corpus-"+revision
        fs=os.statvfs(cache);before=fs.f_bavail*fs.f_frsize
        planned={"status":"verified-plan","legacy_allocated_bytes":s.st_blocks*512,
                 "revision":revision,"logical_sha256":receipt["logical_sha256"],
                 "available_before":before,"recover_ref":ref}
        if dry:
            return planned
        subprocess.run(["git","--git-dir="+mirror,"update-ref",ref,revision],check=True,timeout=30)
        state.atomic_write(str(cache/"proof-corpus-reclaim-plan.json"),
                           json.dumps(planned,sort_keys=True)+"\n")
        if file_identity(old)!=receipt["old_identity"] or not process_clear(old):
            return {"status":"deferred-changed-or-live"}
        if any(Path(str(old)+suffix).exists() for suffix in ("-journal","-wal","-shm")):
            return {"status":"deferred-journal"}
        old.unlink()
        dfd=os.open(cache,os.O_DIRECTORY)
        try:os.fsync(dfd)
        finally:os.close(dfd)
        fs=os.statvfs(cache)
        result={**planned,"status":"reclaimed","available_after":fs.f_bavail*fs.f_frsize}
        state.atomic_write(str(cache/"proof-corpus-reclaimed.json"),
                           json.dumps(result,sort_keys=True)+"\n")
        return result


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reclaim-legacy",action="store_true")
    parser.add_argument("--dry-run",action="store_true")
    args=parser.parse_args()
    if args.reclaim_legacy:
        result=reclaim_legacy(config.CACHE_DIR,gitctl.MIRROR,args.dry_run)
    else:
        if args.dry_run:parser.error("dry-run applies to reclaim only")
        result=migrate(config.CACHE_DIR)
    print(json.dumps(result,sort_keys=True),flush=True)
