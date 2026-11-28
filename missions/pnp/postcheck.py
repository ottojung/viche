"""Independent local verification of a published, immutable candidate revision."""
import hashlib
import os
from pathlib import Path
import time
import json
import tempfile
import subprocess
import re

from . import build_control, config, earlycheck, gitctl, research_workspace, retention, state


def pending(rec):
    return bool(rec and rec.get("state") == "PR_OPEN" and
                rec.get("local_check_status") == "pending" and
                rec.get("commit_sha") and
                (rec.get("worktree") or (rec.get("base_sha") and rec.get("candidate_digest"))))


def owners():
    return Path(config.CACHE_DIR, "postcheck-owners")


def identity(pid):
    """PID reuse cannot make an old initialization look like a live owner."""
    try:
        fields = Path("/proc", str(pid), "stat").read_text().rsplit(")", 1)[1].split()
        if fields[0] in ("Z", "X", "x"):
            return None
        return (Path("/proc/sys/kernel/random/boot_id").read_text().strip(), fields[19])
    except FileNotFoundError:
        return None


def owner_dead(row):
    try:
        old = row["identity"]
        if not isinstance(old, list) or len(old) != 2 or not all(isinstance(v, str) for v in old):
            return False
        return identity(int(row["pid"])) != tuple(old)
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        return False


def private_path(path):
    return (path.parent == Path(config.WORKTREES_DIR).resolve()
            and re.fullmatch(r"pnp-postcheck-[a-z0-9_]+", path.name)
            and path.resolve() == path)


def process_clear(path):
    """No live process may reference a private disposable checkout."""
    prefix = os.fsencode(str(path) + "/")
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            if entry.stat().st_uid != os.getuid() or retention.exited_process(entry):
                continue
            for link in [entry / "cwd", entry / "root", *(entry / "fd").iterdir()]:
                try:
                    value = os.readlink(link).removesuffix(" (deleted)")
                    if retention.inside(value, path):
                        return False
                except FileNotFoundError:
                    pass
            for name in ("cmdline", "maps"):
                try:
                    data = (entry / name).read_bytes()
                    if prefix in data or os.fsencode(str(path)) + b"\0" in data:
                        return False
                except FileNotFoundError:
                    pass
        except FileNotFoundError:
            pass
        except PermissionError:
            if not retention.exited_process(entry):
                return False
    for line in Path("/proc/self/mountinfo").read_text().splitlines():
        fields = line.split()
        if len(fields) > 4 and retention.inside(fields[4], path):
            return False
    return True


def drop(path, marker, stale=False):
    """Only a marked private checkout. Never force-delete arbitrary leftovers."""
    path = Path(path)
    if not private_path(path) or not marker.is_file():
        return False
    row = json.loads(marker.read_text())
    if row.get("path") != str(path) or not re.fullmatch(r"[0-9a-f]{40}", row.get("sha", "")):
        return False
    if stale:
        if not owner_dead(row) or not retention.idle(path):
            return False
    elif row.get("pid") != os.getpid() or tuple(row.get("identity", ())) != identity(os.getpid()):
        return False
    if not process_clear(path):
        return False
    gd = ["git", "--git-dir=" + gitctl.MIRROR, "worktree"]
    # A marked, dead initializing owner may leave a lock. Never touch an
    # unmarked initialization or a live Git child.
    if not path.exists():
        gitctl.run(gd + ["prune"], check=False)
        marker.unlink(missing_ok=True)
        return True
    if not (path / ".git").is_file():
        # Lost registration: exact-content orphan reclamation is Janitor's job.
        return False
    head = gitctl.run(["git", "-C", str(path), "rev-parse", "HEAD"], check=False)
    changes = gitctl.run(["git", "-C", str(path), "status", "--porcelain",
                          "--untracked-files=all"], check=False)
    if head.returncode or head.stdout.strip() != row["sha"] or changes.returncode or changes.stdout.strip():
        return False
    if stale:
        gitctl.run(gd + ["unlock", str(path)], check=False)
    result = gitctl.run(gd + ["remove", "--force", str(path)], check=False)
    if result.returncode == 0 and not path.exists():
        marker.unlink(missing_ok=True)
        return True
    return False


def sweep_stale(limit=4):
    """Called only while jobs.run_postcheck owns the preallocation lock."""
    count = 0
    for marker in sorted(owners().glob("pnp-postcheck-*.json"))[:limit]:
        try:
            row = json.loads(marker.read_text())
            if not owner_dead(row):
                continue
            path = Path(row["path"])
            if drop(path, marker, stale=True):
                count += 1
        except (OSError, ValueError, RuntimeError, KeyError, subprocess.SubprocessError, retention.backend.Uncertain, gitctl.GitError):
            continue
    return count


def fast_worktree(rec):
    """Sparse exact commit; materialize the candidate and its import closure."""
    sha = rec["commit_sha"]
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise gitctl.GitError("invalid signed revision")
    root = Path(config.WORKTREES_DIR).resolve()
    root.mkdir(parents=True, exist_ok=True)
    owners().mkdir(parents=True, exist_ok=True, mode=0o700)
    path = Path(tempfile.mkdtemp(prefix="pnp-postcheck-", dir=root))
    marker = owners() / (path.name + ".json")
    owner = identity(os.getpid())
    if not owner:
        raise gitctl.GitError("cannot identify postcheck owner")
    state.atomic_write(str(marker), json.dumps({"path": str(path), "sha": sha,
                       "pid": os.getpid(), "identity": owner}) + "\n")
    try:
        # The marker exists before Git can create any large files. No full
        # corpus materialization, even transiently.
        research_workspace.create(gitctl.MIRROR, path, sha,
                                  [rec["module"], *rec.get("imports", [])])
        gitctl.run(["git", "-C", str(path), "config", "core.hooksPath", "/dev/null"])
        return str(path), marker
    except BaseException:
        # Leave evidence on any uncertain/incomplete removal.
        try:
            drop(path, marker)
        except Exception:
            pass
        raise

def run(gap, git=gitctl):
    rec = state.load(gap)
    if not pending(rec) or earlycheck.inflight(rec):
        return
    sha = rec["commit_sha"]
    if not build_control.resource_ready(rec):
        return
    def update(**fields):
        with state.lock(gap):
            current = state.load(gap)
            if pending(current) and current["commit_sha"] == sha:
                current.update(fields)
                state.save(current)
                state.event(gap, "postcheck", {"sha": sha, **fields})
    os.environ.update(PNP_PUBLISH_GAP=gap, PNP_PUBLISH_LEASE=rec["lease"],
                      PNP_POSTCHECK_SHA=sha)
    marker = None
    wt = rec.get("worktree")
    try:
        if wt is None:
            sweep_stale()
            wt, marker = fast_worktree(rec)
        def exact():
            return (git.run(["git", "-C", wt, "rev-parse", "HEAD"]).stdout.strip() == sha
                    and not git.run(["git", "-C", wt, "status", "--porcelain",
                                     "--untracked-files=all", "--", "lean"]).stdout.strip()
                    and hashlib.sha256(Path(wt, rec["path"]).read_bytes()).hexdigest()
                    == rec["candidate_digest"])
        if not exact():
            raise gitctl.GitError("published checkout differs from exact proof")
        ok, log = git.build(wt, rec["module"], rec["statement"])
        if not exact():
            raise gitctl.GitError("published checkout changed during check")
        update(local_check_status="passed" if ok else "failed",
               local_check_log=log[-2000:], local_check_retry_at=None,
               publisher_memory_required=None)
    except Exception as exc:
        fields = {"local_check_retry_at": time.time() + 60,
                  "local_check_log": str(exc)[-2000:]}
        if isinstance(exc, build_control.MemoryDeferred):
            fields["publisher_memory_required"] = exc.required
        update(**fields)
    finally:
        if marker is not None:
            try:
                drop(Path(wt), marker)
            except Exception:
                pass
        os.environ.pop("PNP_POSTCHECK_SHA", None)


def resume(gap, rec):
    from . import jobs
    if (not pending(rec) or earlycheck.inflight(rec) or (rec.get("local_check_retry_at") or 0) > time.time()
            or not build_control.resource_ready(rec)):
        return
    fd = jobs.claim(gap)
    if fd is not None:
        try:
            jobs.launch(gap, fd)
        finally:
            os.close(fd)
