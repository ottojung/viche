"""Compact terminal research worktrees; preserve every non-reproducible file."""
import argparse
import collections
import contextlib
import fcntl
import hashlib
import json
import os
import shutil
import stat
import bisect
from pathlib import Path
import subprocess
import tarfile
import tempfile
import time

from . import assignment, build_control, config, staff, state
from .staffing import backend

OUT = "lean/PEqualNP/Outside"
TERMINAL = {"STALE", "RELEASED", "ACCEPTED"}


def git(path, *args):
    return subprocess.check_output(
        ["git", "--no-optional-locks", "-C", str(path), *args],
        stderr=subprocess.PIPE, timeout=60)


def names(raw):
    return [os.fsdecode(x) for x in raw.split(b"\0") if x]


def inside(value, path):
    return value == str(path) or value.startswith(str(path) + "/")


def exited_process(entry):
    """A zombie has exited and released cwd, root, maps and open files.

    Other inaccessible processes remain uncertain and block reclamation.
    A disappearing proc entry is also safe to ignore.
    """
    try:
        fields = (entry / "stat").read_text().rsplit(")", 1)[1].split()
        return bool(fields and fields[0] in ("Z", "X", "x"))
    except FileNotFoundError:
        return True
    except (OSError, ValueError, IndexError):
        return False


def idle(path, proc=Path("/proc")):
    for agent in backend.running():
        for key in ("cwd", "invocation_cwd"):
            if isinstance(agent.get(key), str) and inside(agent[key], path):
                return False
    for entry in proc.iterdir():
        if not entry.name.isdigit():
            continue
        try:
            if entry.stat().st_uid != os.getuid():
                continue
            for link in [entry / "cwd", entry / "root", *(entry / "fd").iterdir()]:
                try:
                    if inside(os.readlink(link).removesuffix(" (deleted)"), path):
                        return False
                except FileNotFoundError:
                    pass
        except FileNotFoundError:
            pass
        except PermissionError:
            if not exited_process(entry):
                return False
        except OSError:
            # The process vanished between iterdir() and stat(): it is gone, so
            # it cannot hold this path.  Ignore it rather than aborting.
            continue
    return True


def signature(path):
    status = git(path, "status", "--porcelain=v1", "-z", "--no-renames",
                 "--untracked-files=all")
    changed = set(names(git(path, "diff", "HEAD", "--name-only", "-z", "--", OUT)))
    for item in names(status):
        if item[:2] != "??" and item[3:].startswith(OUT + "/"):
            changed.add(item[3:])
    for flags in [("--others", "--exclude-standard"),
                  ("--others", "--ignored", "--exclude-standard")]:
        changed.update(names(git(path, "ls-files", "-z", *flags, "--", OUT)))
    files = {}
    for name in sorted(changed):
        q = path / name
        if q.is_symlink():
            files[name] = ["symlink", os.readlink(q)]
        elif q.is_file():
            with q.open("rb") as f:
                files[name] = ["file", hashlib.file_digest(f, "sha256").hexdigest(),
                               q.stat().st_mode & 0o777]
        elif not q.exists():
            files[name] = ["absent"]
        else:
            raise ValueError("unusual research file: " + name)
    return hashlib.sha256(status).hexdigest(), files


def backup(path, dest, files):
    """Verify compressed copies of unique excluded files before sparsifying."""
    if not files:
        return
    fd, tmp = tempfile.mkstemp(prefix=".retention-", suffix=".tgz", dir=dest.parent)
    os.close(fd)
    try:
        with tarfile.open(tmp, "w:gz", compresslevel=3, dereference=False) as out:
            for name, info in files.items():
                if info[0] != "absent":
                    out.add(path / name, arcname=name, recursive=False)
        with tarfile.open(tmp, "r:gz") as inp:
            for name, info in files.items():
                if info[0] == "absent":
                    continue
                member = inp.getmember(name)
                if info[0] == "symlink":
                    if not member.issym() or member.linkname != info[1]:
                        raise ValueError("backup link mismatch")
                elif not member.isfile():
                    raise ValueError("backup type mismatch")
                else:
                    with inp.extractfile(member) as f:
                        if hashlib.file_digest(f, "sha256").hexdigest() != info[1]:
                            raise ValueError("backup content mismatch")
        with open(tmp, "rb") as f:
            os.fsync(f.fileno())
        os.replace(tmp, dest)
        fd = os.open(dest.parent, os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


@contextlib.contextmanager
def gap_lock(gap):
    fd = os.open(Path(state.gap_dir(gap), ".lock"), os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def size_kib(path):
    return int(subprocess.check_output(["du", "-sk", str(path)], timeout=60).split()[0])


def orphaned(path):
    """A worktree whose linked gitdir no longer exists.

    Git refuses every command in such a checkout ("not a git repository"),
    yet the working files (and their disk use) remain. It cannot be safely
    compacted or have generated outputs verified, so callers skip it instead
    of raising and burning the bounded sweep on dead paths.
    """
    dotgit = Path(path) / ".git"
    if not dotgit.is_file():
        return False
    try:
        text = dotgit.read_text().strip()
    except OSError:
        return False
    if not text.startswith("gitdir:"):
        return False
    target = Path(text.split(":", 1)[1].strip())
    if not target.is_absolute():
        target = Path(path) / target
    return not target.exists()


def terminal(rec):
    return (isinstance(rec, dict) and rec.get("state") in TERMINAL
            and not rec.get("intent") and not rec.get("queued_lease"))


def compact(path, deadline=None):
    def in_budget():
        return deadline is None or time.monotonic() < deadline

    path = path.resolve()
    root = Path(config.GAPS_DIR).resolve()
    gap = path.relative_to(root).parts[0]
    marker = path.parent / "storage-compact.json"
    if marker.exists():
        return "already"
    if orphaned(path):
        return "orphaned"
    # Same lock order as the staffing controller; never compete with launch.
    with staff.staffing_lock(), gap_lock(gap):
        if marker.exists():
            return "already"
        if not in_budget():
            return "time_budget"
        if not terminal(state.load(gap)) or not assignment.binding(path):
            return "active_or_unbound"
        if not idle(path):
            return "in_use"
        if not (path / OUT).is_dir():
            return "already_sparse"
        if git(path, "ls-files", "-u"):
            return "unmerged"
        flags = git(path, "ls-files", "-v", "-z", "--", OUT)
        if any(x and x[:1] not in (b"H", b"S") for x in flags.split(b"\0")):
            return "unusual_index"
        base = git(path, "rev-parse", "HEAD").decode().strip()
        git(path, "cat-file", "-e", base + "^{commit}")
        if not in_budget():
            return "time_budget"
        before = size_kib(path)
        old = signature(path)
        removable = [name[2:] for name in names(flags)
                     if name.startswith("H ") and name[2:] not in old[1]
                     and (path / name[2:]).is_file()]
        ref = "refs/viche/storage-archive/" + hashlib.sha256(str(path).encode()).hexdigest()
        git(path, "update-ref", ref, base)
        if not removable:
            # New sparse workspaces normally need no duplicate delta archive.
            state.atomic_write(str(marker), json.dumps(
                {"base": base, "ref": ref, "status_sha256": old[0],
                 "unique_excluded_files": old[1], "before_kib": before, "after_kib": before,
                 "already_sparse": True, "at": time.time()}, sort_keys=True) + "\n")
            return "already_sparse"
        # Do not exhaust the filesystem by copying a large unique artifact.
        archive_limit = sum((path / n).stat().st_size for n, x in old[1].items()
                            if x[0] == "file")
        if archive_limit + 512 * 1024**2 > shutil.disk_usage(path).free:
            return "insufficient_archive_space"
        archive = path.parent / "storage-delta.tar.gz"
        if not in_budget():
            return "time_budget"
        backup(path, archive, old[1])
        if not idle(path):
            return "in_use"
        if not in_budget():
            return "time_budget"
        git(path, "sparse-checkout", "set", "--no-cone", "/*", "!/" + OUT + "/")
        if signature(path) != old:
            git(path, "sparse-checkout", "disable")
            raise ValueError("status/content changed; restored full materialization")
        after = size_kib(path)
        archive_kib = size_kib(archive) if archive.exists() else 0
        state.atomic_write(str(marker), json.dumps(
            {"base": base, "ref": ref, "status_sha256": old[0],
             "unique_excluded_files": old[1], "before_kib": before, "after_kib": after,
             "archive_kib": archive_kib, "restore": "git sparse-checkout disable", "at": time.time()},
            sort_keys=True, indent=2) + "\n")
        return before - after - archive_kib


def generated_build_file(path, base):
    name = path.name
    return (name.endswith((".olean", ".olean.private", ".olean.server",
                           ".ilean", ".trace", ".hash", ".o", ".a", ".so",
                           ".bc", ".ir", ".ir.sig", ".setup.json"))
            or (name.endswith(".c") and path.relative_to(base).parts[0] == "ir")
            or path.relative_to(base).parts == ("bin", "checklemma"))


def allocated_free(path):
    fs = os.statvfs(path)
    return fs.f_bavail * fs.f_frsize


def reclaim_compiled(path, max_files=1024, publisher=False):
    """Reclaim only old, ignored generated outputs of terminal exact bindings."""
    path = Path(path)
    root = Path(config.WORKTREES_DIR if publisher else config.GAPS_DIR).resolve()
    if path.resolve() != path:
        return 0
    gap = path.relative_to(root).parts[0]
    if not config.GAP_ID_RE.fullmatch(gap):
        return 0
    if publisher and path.parent != root:
        return 0
    if orphaned(path):
        return 0
    base = path / "lean/.lake/build"
    if not base.is_dir() or base.resolve() != base:
        return 0
    with staff.staffing_lock(), gap_lock(gap):
        rec = state.load(gap)
        if not terminal(rec):
            return 0
        if publisher:
            if rec.get("worktree") != str(path):
                return 0
            head = git(path, "rev-parse", "HEAD").decode().strip()
            if head not in (rec.get("commit_sha"), rec.get("base_sha")):
                return 0
            git(path, "cat-file", "-e", head + "^{commit}")
        elif not assignment.binding(path):
            return 0
        if not idle(path) or git(path, "ls-files", "--", "lean/.lake/build"):
            return 0
        ignored = subprocess.run(["git", "-C", str(path), "check-ignore", "-q",
                                  "--", "lean/.lake/build"], timeout=10)
        if ignored.returncode != 0:
            return 0
        dev = base.stat().st_dev
        cutoff = time.time() - 21600
        candidates = []
        for folder, dirs, files in os.walk(base, followlinks=False):
            dirs[:] = [d for d in dirs if not (Path(folder)/d).is_symlink()
                       and (Path(folder)/d).stat().st_dev == dev]
            for name in files:
                q = Path(folder) / name
                try:
                    st = q.lstat()
                    if (stat.S_ISREG(st.st_mode) and st.st_dev == dev
                            and st.st_uid == os.getuid() and st.st_nlink == 1
                            and st.st_mtime <= cutoff and generated_build_file(q, base)):
                        candidates.append((q, st))
                except FileNotFoundError:
                    continue
                if len(candidates) >= max_files:
                    break
            if len(candidates) >= max_files:
                break
        # The extensionless checker is regenerable only when its target is
        # declared in the pinned Lake manifest, not merely by its filename.
        if any(q.relative_to(base).parts == ("bin", "checklemma") for q, _ in candidates):
            import tomllib
            try:
                manifest = tomllib.loads(git(path, "show", "HEAD:lean/lakefile.toml").decode())
                checker_declared = any(t.get("name") == "checklemma" for t in manifest.get("lean_exe", []))
            except (OSError, ValueError, subprocess.SubprocessError):
                checker_declared = False
            if not checker_declared:
                candidates = [(q, st) for q, st in candidates
                              if q.relative_to(base).parts != ("bin", "checklemma")]
        if not candidates or not idle(path):
            return 0
        # Mount check and mapped-file/argv checks in addition to the running
        # roster, cwd and descriptors above. Refuse unknown live permissions.
        if not extra_clear(path):
            return 0
        before = allocated_free(base)
        state.event(gap, "compiled_reclaim_plan", {
            "path": str(base), "count": len(candidates),
            "recover": "lake build from pinned source", "before_available": before})
        removed = saved = 0
        for q, st in candidates:
            try:
                fresh = q.lstat()
                if (q.resolve() == q and fresh.st_nlink == 1
                        and (fresh.st_dev, fresh.st_ino, fresh.st_size, fresh.st_mtime_ns, fresh.st_ctime_ns)
                        == (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)):
                    q.unlink()
                    removed += 1
                    saved += st.st_blocks * 512
            except FileNotFoundError:
                continue
        state.event(gap, "compiled_reclaim", {
            "path": str(base), "count": removed, "allocated_bytes": saved,
            "before_available": before, "after_available": allocated_free(base)})
        return saved


def extra_clear(path):
    prefix = os.fsencode(str(path) + "/")
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            if entry.stat().st_uid != os.getuid() or exited_process(entry):
                continue
            for key in ("maps", "cmdline"):
                try:
                    if prefix in (entry / key).read_bytes():
                        return False
                except FileNotFoundError:
                    pass
        except FileNotFoundError:
            pass
        except PermissionError:
            if not exited_process(entry):
                return False
        except OSError:
            # The process vanished between iterdir() and stat(): it is gone, so
            # it cannot hold this path.  Ignore it rather than aborting.
            continue
    for line in Path("/proc/self/mountinfo").read_text().splitlines():
        fields = line.split()
        if len(fields) > 4 and inside(fields[4], path):
            return False
    return True


def pressure_turn(scan_limit=512, seconds=35):
    """Advance through individual worktrees, even inside a large gap."""
    free = build_control.disk_headroom()
    if free is None:
        return {"status": "unknown-pressure", "saved_bytes": 0}
    if free >= build_control.DISK_MAINTENANCE_TARGET:
        return {"status": "no-pressure", "saved_bytes": 0}
    root = Path(config.GAPS_DIR).resolve()
    if not root.is_dir():
        return {"status": "no-gaps", "saved_bytes": 0}
    cache = Path(config.CACHE_DIR)
    cache.mkdir(parents=True, exist_ok=True)
    cursor = cache / "retention-pressure.cursor"
    gaps = sorted(p.name for p in root.iterdir() if config.GAP_ID_RE.fullmatch(p.name))
    if not gaps:
        return {"status": "no-gaps", "saved_bytes": 0}
    raw = cursor.read_text().strip() if cursor.exists() else ""
    try:
        prev = json.loads(raw)
        gap_before, path_before = prev["gap"], prev["path"]
    except (ValueError, KeyError, TypeError):
        gap_before, path_before = raw, None
    index = bisect.bisect_left(gaps, gap_before) if path_before else bisect.bisect_right(gaps, gap_before)
    order = gaps[index:] + gaps[:index]
    end = time.monotonic() + seconds
    saved = checked = 0
    counts = collections.Counter()
    position = {"gap":gap_before,"path":path_before}
    # Orphaned terminal worktrees can never be compacted or verified, but their
    # content is preserved under refs before removal. Reclaim a few each turn;
    # the staffing controller offers this boundary with staff.lock free, so the
    # backlog shrinks without competing with launches.
    orphan = reclaim_orphans(dry_run=False, limit=6,
                             seconds=max(5, min(20, int(seconds) // 3)))
    saved += orphan.get("saved_kib", 0) * 1024
    for key, n in orphan.get("counts", {}).items():
        counts["orphan:" + key] += n

    def save_position(gap, path=None):
        position.update(gap=gap,path=path)
        state.atomic_write(str(cursor), json.dumps(position,sort_keys=True)+"\n")

    def finish(status):
        save_position(position["gap"],position["path"])
        return {"status":status,"checked":checked,"saved_bytes":saved,
                "counts":dict(counts),"cursor":dict(position)}

    # Terminal publication worktrees are a distinct ownership class. Keep
    # their Git/source and candidate intact, remove only known build outputs.
    pub = Path(config.WORKTREES_DIR).resolve()
    if pub.is_dir():
        for path in sorted(pub.iterdir()):
            if time.monotonic()>=end or saved >= 512*1024**2:
                break
            if not config.GAP_ID_RE.fullmatch(path.name) or not (path/"lean/.lake/build").is_dir():
                continue
            try:
                n = reclaim_compiled(path,publisher=True)
                saved += n
                if n:
                    counts["publisher_compiled"] += 1
            except BlockingIOError:
                counts["busy"] += 1
                continue
            except (OSError,ValueError,subprocess.SubprocessError,backend.Uncertain):
                counts["error"] += 1

    for gap in order[:scan_limit]:
        if time.monotonic() >= end:
            return finish("bounded")
        try:
            rec = state.load(gap)
            if terminal(rec):
                gd = root / gap
                paths = sorted(p for pat in ("attempts/*/workers/*/path", "attempts/*/path", "path")
                               for p in gd.glob(pat) if (p / ".git").is_file())
                for path in paths:
                    key = str(path.relative_to(gd))
                    if gap == gap_before and path_before and key <= path_before:
                        continue
                    if time.monotonic() >= end:
                        return finish("bounded")
                    try:
                        n = reclaim_compiled(path)
                    except BlockingIOError:
                        # A live worker holds this exact worktree lock. Skip it
                        # and keep scanning: aborting the whole turn would pin
                        # the cursor here and reclaim nothing turn after turn.
                        counts["busy"] += 1
                        position.update(gap=gap,path=key)
                        save_position(gap,key)
                        continue
                    saved += n
                    if n:
                        counts["compiled"] += 1
                    # Durable progress for a gap with multiple attempts.
                    position.update(gap=gap,path=key)
                    if n:
                        save_position(gap,key)
                counts["terminal"] += 1
            checked += 1
            position.update(gap=gap,path=None)
            if checked % 16 == 0:
                save_position(gap)
        except BlockingIOError:
            # Never pin the cursor on one busy gap: skip it and continue.
            counts["busy"] += 1
            position.update(gap=gap,path=None)
            save_position(gap,None)
            continue
        except (OSError, ValueError, subprocess.SubprocessError, backend.Uncertain) as exc:
            counts["error"] += 1
            counts["error:" + type(exc).__name__] += 1
            position.update(gap=gap,path=None)
    return finish("complete")


def record_pressure(result, before, after):
    path = Path(config.CACHE_DIR, "retention-pressure-history.jsonl")
    try:
        previous = path.read_text().splitlines()[-511:]
    except FileNotFoundError:
        previous = []
    row = {"at":time.time(),"before_available":before,"after_available":after,**result}
    state.atomic_write(str(path),"\n".join([*previous,json.dumps(row,sort_keys=True)])+"\n")


def sweep(limit=3, seconds=120):
    root = Path(config.GAPS_DIR).resolve()
    paths = sorted(p for pattern in ("*/attempts/*/workers/*/path", "*/attempts/*/path", "*/path")
                   for p in root.glob(pattern) if (p / ".git").is_file())
    counts = collections.Counter()
    saved = 0
    deadline = time.monotonic() + seconds
    for path in paths:
        if time.monotonic() >= deadline:
            counts["time_budget"] += 1
            break
        gap = path.relative_to(root).parts[0]
        if not terminal(state.load(gap)) or (path.parent / "storage-compact.json").exists():
            continue
        try:
            result = compact(path, deadline=deadline)
            if isinstance(result, int):
                counts["compacted"] += 1
                saved += result
                print("compacted", path.relative_to(root), "saved_kib", result, flush=True)
                if counts["compacted"] >= limit:
                    break
            else:
                counts[result] += 1
        except BlockingIOError:
            counts["busy"] += 1
            break
        except (OSError, ValueError, subprocess.SubprocessError, backend.Uncertain) as exc:
            counts["error"] += 1
            counts["error:" + type(exc).__name__] += 1
            print("deferred", path.relative_to(root), type(exc).__name__, flush=True)
    return {"counts": dict(counts), "saved_kib": saved}


def orphan_common(path):
    """Shared object store of an orphaned worktree, or None.

    An orphan is a worktree whose ``.git`` gitfile points at a per-worktree
    admin directory that no longer exists, while the shared object store
    survives.  Such a checkout can never be compacted by :func:`compact`
    because every ``git -C path`` command fails; its content is still mostly
    present in the object store, so exact-content reclamation is safe.
    """
    path = Path(path)
    try:
        text = (path / ".git").read_text().strip()
    except OSError:
        return None
    if not text.startswith("gitdir: "):
        return None
    admin = Path(text[len("gitdir: "):])
    if not admin.is_absolute():
        admin = path / admin
    admin = admin.resolve()
    if admin.exists() or admin.parent.name != "worktrees":
        return None
    common = admin.parent.parent
    if not (common / "objects").is_dir() or not (common / "HEAD").is_file():
        return None
    return common


def _orphan_files(path):
    """Regular files and all symlinks under path, or None for unusual content.

    Directory symlinks are recorded as entries (never descended into) so that
    removal cannot discard an unarchived link.  An unreadable directory raises
    instead of being silently skipped: the caller must fail closed rather than
    delete content it could not enumerate.
    """
    files = []
    for folder, dirs, names in os.walk(path, followlinks=False, onerror=_walk_error):
        kept = []
        for name in dirs:
            q = Path(folder) / name
            if q == path / ".git":
                continue
            try:
                st = q.lstat()
            except FileNotFoundError:
                continue
            if stat.S_ISLNK(st.st_mode):
                files.append((q, st, "symlink"))
            else:
                kept.append(name)
        dirs[:] = kept
        for name in names:
            q = Path(folder) / name
            if q == path / ".git":
                continue
            try:
                st = q.lstat()
            except FileNotFoundError:
                continue
            if stat.S_ISREG(st.st_mode):
                files.append((q, st, "file"))
            elif stat.S_ISLNK(st.st_mode):
                files.append((q, st, "symlink"))
            else:
                return None
    return files


def _walk_error(error):
    raise error


def _git_run(common, args, **kw):
    kw.setdefault("stdout", subprocess.PIPE)
    kw.setdefault("stderr", subprocess.PIPE)
    kw.setdefault("timeout", 600)
    return subprocess.run(["git", "--git-dir", str(common), *args], **kw)


def _orphan_entries(path, common, dry_run):
    """Hash every file, store unique blobs, and return index entries.

    Returns ``(entries, before_kib)`` or None when the content cannot be
    classified exactly.  Each entry is ``(mode, blob_hex, relpath)``.
    """
    files = _orphan_files(path)
    if files is None:
        return None
    rels = [str(q.relative_to(path)) for q, _, _ in files]
    if any("\n" in r or "\t" in r for r in rels):
        return None
    regular = [(q, st, r) for (q, st, kind), r in zip(files, rels) if kind == "file"]
    links = [(q, st, r) for (q, st, kind), r in zip(files, rels) if kind == "symlink"]
    hashes = []
    if regular:
        out = _git_run(common, ["hash-object", "--stdin-paths"],
                       input=("\n".join(r for _, _, r in regular) + "\n").encode(),
                       cwd=str(path), check=True)
        hashes = out.stdout.decode().split()
        if len(hashes) != len(regular):
            return None
    exist = set()
    if hashes:
        out = _git_run(common, ["cat-file", "--batch-check"],
                       input=("\n".join(hashes) + "\n").encode(), check=True)
        for line, h in zip(out.stdout.decode().splitlines(), hashes):
            if not line.endswith(" missing"):
                exist.add(h)
    missing = [h for h in hashes if h not in exist]
    if missing and not dry_run:
        _git_run(common, ["hash-object", "-w", "--stdin-paths"],
                 input=("\n".join(r for (_, _, r), h in zip(regular, hashes) if h not in exist) + "\n").encode(),
                 cwd=str(path), check=True)
    entries = []
    for (q, st, r), h in zip(regular, hashes):
        entries.append(("100755" if st.st_mode & 0o111 else "100644", h, r))
    for q, st, r in links:
        target = os.readlink(q)
        if dry_run:
            h = hashlib.sha1(b"blob %d\0" % len(target.encode()) + target.encode()).hexdigest()
        else:
            h = _git_run(common, ["hash-object", "-w", "--stdin"],
                         input=target.encode(), check=True).stdout.decode().strip()
        entries.append(("120000", h, r))
    return entries, size_kib(path)


def _pin_orphan(path, common, entries):
    """Record every entry under a durable ref so nothing is lost to gc."""
    fd, index = tempfile.mkstemp(prefix=".orphan-index-", dir=str(common))
    os.close(fd)
    env = dict(os.environ, GIT_INDEX_FILE=index)
    try:
        _git_run(common, ["read-tree", "--empty"], env=env, check=True)
        data = "".join(f"{mode} {blob}\t{rel}\n" for mode, blob, rel in entries).encode()
        _git_run(common, ["update-index", "--index-info"], input=data, env=env, check=True)
        tree = _git_run(common, ["write-tree"], env=env, check=True).stdout.decode().strip()
    finally:
        os.unlink(index)
    ident = dict(os.environ,
                 GIT_AUTHOR_NAME="Viche Retention", GIT_AUTHOR_EMAIL="retention@viche.invalid",
                 GIT_COMMITTER_NAME="Viche Retention", GIT_COMMITTER_EMAIL="retention@viche.invalid")
    commit = _git_run(common, ["commit-tree", tree, "-m",
                               "Orphan worktree archive: " + str(path)],
                      env=ident, check=True).stdout.decode().strip()
    ref = "refs/viche/orphan-archive/" + hashlib.sha256(str(path).encode()).hexdigest()
    _git_run(common, ["update-ref", ref, commit], check=True)
    listed = _git_run(common, ["ls-tree", "-r", tree], check=True).stdout.decode().splitlines()
    if len(listed) != len(entries):
        raise ValueError("orphan archive tree mismatch")
    stored = {line.split()[2] for line in listed if len(line.split()) >= 3}
    if stored != {blob for _, blob, _ in entries}:
        raise ValueError("orphan archive blob mismatch")
    return ref, commit


def _reclaim_orphan(path, common, dry_run):
    result = _orphan_entries(path, common, dry_run)
    if result is None:
        return None
    entries, before = result
    if dry_run:
        return before
    ref, commit = _pin_orphan(path, common, entries)
    if not idle(path) or not extra_clear(path):
        return None
    shutil.rmtree(path)
    state.atomic_write(str(path.parent / "storage-orphan.json"), json.dumps(
        {"ref": ref, "commit": commit, "files": len(entries), "before_kib": before,
         "restore": "git --git-dir=<common> worktree add", "at": time.time()},
        sort_keys=True, indent=2) + "\n")
    state.event(path.relative_to(config.GAPS_DIR).parts[0], "orphan_reclaim",
                {"path": str(path), "ref": ref, "files": len(entries), "before_kib": before})
    return before


def reclaim_orphans(dry_run=True, limit=50, seconds=120):
    """Reclaim orphaned terminal worktrees after preserving all content.

    Every file is pinned under a durable ref in the shared object store, so
    removal loses nothing; unique blobs are stored first.  Only terminal,
    idle worktrees are touched, under the same locks as launch.
    """
    root = Path(config.GAPS_DIR).resolve()
    if not root.is_dir():
        return {"status": "no-gaps", "counts": {}, "saved_kib": 0}
    deadline = time.monotonic() + seconds
    counts = collections.Counter()
    saved = done = 0
    paths = sorted(p for pattern in ("*/attempts/*/workers/*/path", "*/attempts/*/path", "*/path")
                   for p in root.glob(pattern) if (p / ".git").is_file())
    for path in paths:
        if done >= limit:
            break
        if time.monotonic() >= deadline:
            counts["time_budget"] += 1
            break
        common = orphan_common(path)
        if common is None:
            continue
        gap = path.relative_to(root).parts[0]
        if not config.GAP_ID_RE.fullmatch(gap):
            continue
        done += 1
        try:
            with staff.staffing_lock():
                # A busy *gap* only means that one gap is launching: skip it and
                # keep reclaiming other terminal gaps.  Only a busy global
                # staffing lock stops the sweep.  (Breaking on a gap lock let a
                # single active gap starve every later orphan of reclamation.)
                try:
                    with gap_lock(gap):
                        if not terminal(state.load(gap)):
                            counts["active"] += 1
                            continue
                        if not idle(path):
                            counts["in_use"] += 1
                            continue
                        if not extra_clear(path):
                            counts["uncertain"] += 1
                            continue
                        result = _reclaim_orphan(path, common, dry_run)
                        if result is None:
                            counts["uncertain"] += 1
                        else:
                            saved += result
                            counts["reclaimed"] += 1
                except BlockingIOError:
                    counts["busy_gap"] += 1
                    continue
        except BlockingIOError:
            counts["busy"] += 1
            break
        except (OSError, ValueError, subprocess.SubprocessError, backend.Uncertain) as exc:
            counts["error"] += 1
            counts["error:" + type(exc).__name__] += 1
    return {"status": "dry-run" if dry_run else "complete",
            "counts": dict(counts), "saved_kib": saved}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--pressure-turn", action="store_true")
    parser.add_argument("--reclaim-orphans", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--seconds", type=float, default=120)
    args = parser.parse_args()
    if not 1 <= args.limit <= 30:
        parser.error("limit must be 1..30")
    if args.reclaim_orphans:
        result = reclaim_orphans(dry_run=args.dry_run, limit=args.limit, seconds=args.seconds)
    elif args.pressure_turn:
        before = build_control.disk_headroom()
        result = pressure_turn()
        record_pressure(result,before,build_control.disk_headroom())
    else:
        result = sweep(args.limit)
    print(json.dumps(result,sort_keys=True))
