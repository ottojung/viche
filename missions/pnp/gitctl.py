"""Fresh-checkout, signed-commit and restricted-push plumbing.

The publisher is the only caller.  Repository, remote, branch, author,
committer and signing key are fixed in config.py; no candidate or worker
prompt can supply them.
"""
import os
import shutil
import subprocess
import tempfile

from . import attribution, config, github, build_control, compile as compiler

MIRROR = os.path.join(config.CACHE_DIR, "fork.git")


class GitError(Exception):
    pass


GOOD_SIGNATURES = {"G", "U"}   # U = good signature, key not locally trusted


def check_commit_fields(fmt):
    """Verify %G?, %GF, author and committer.  Testable without a real key."""
    if len(fmt) != 6 or fmt[0] not in GOOD_SIGNATURES:
        raise GitError("commit is not good-signed: %r" % fmt[:2])
    if fmt[1].upper() != config.SIGNING_KEY.rstrip("!").upper():
        raise GitError("wrong signing subkey: " + fmt[1])
    if fmt[2:4] != [config.AUTHOR_NAME, config.AUTHOR_EMAIL]:
        raise GitError("wrong author: %r" % fmt[2:4])
    if fmt[4:6] != [config.AUTHOR_NAME, config.AUTHOR_EMAIL]:
        raise GitError("wrong committer: %r" % fmt[4:6])


# A publication checkout materialises the full pinned corpus into a fresh
# worktree. On a contended host that can exceed the ordinary 90 s git budget;
# a premature timeout leaves a half-built checkout that blocks every retry.
WORKTREE_CHECKOUT_SECONDS = 600


def run(argv, cwd=None, check=True, env=None, seconds=90):
    if cwd is None:
        # A publisher or reconciler may inherit the cwd of a worktree that was
        # removed after publication. Git resolves its repository from the
        # process cwd, so even remote-only commands such as `git ls-remote`
        # then fail with "Unable to read current working directory". Run every
        # git subprocess from a durable directory unless a caller pins one.
        cwd = config.CACHE_DIR
        os.makedirs(cwd, exist_ok=True)
    from . import mirror
    try:
        p = mirror.command(argv, seconds=seconds, cwd=cwd, env=env)
    except TimeoutError as exc:
        raise subprocess.TimeoutExpired(argv, seconds) from exc
    if check and p.returncode != 0:
        raise GitError("%s failed (%d): %s" %
                       (" ".join(argv[:4]), p.returncode,
                        p.stderr.strip()[:600]))
    return p


def upstream_url():
    return "https://github.com/" + github.repository_name(config.UPSTREAM_ID) + ".git"


def fork_url():
    return "git@github.com:" + github.repository_name(config.FORK_ID) + ".git"


def ensure_mirror(require_fresh=False):
    from . import mirror
    return mirror.ensure(MIRROR, require_fresh=require_fresh)


def remote_branch_sha(branch):
    p = run(["git", "ls-remote", "--heads", fork_url(),
             "refs/heads/" + branch], check=False)
    if p.returncode != 0:
        raise GitError("cannot check fork branch: " + p.stderr[:300])
    for line in p.stdout.splitlines():
        sha, ref = line.split("\t", 1)
        if ref == "refs/heads/" + branch:
            return sha
    return None


def fresh_worktree(gap_id, base_sha, branch):
    """Create an isolated checkout at the pinned SHA; never reuse untrusted
    candidate Git state, hooks or configs."""
    if not config.BRANCH_RE.match(branch):
        raise GitError("unsafe branch name")
    path = os.path.join(config.WORKTREES_DIR, gap_id)
    os.makedirs(config.WORKTREES_DIR, exist_ok=True)
    # A prior attempt may have left a locked worktree behind. Unlock it,
    # force-remove it (locked worktrees need two --force flags), then prune
    # stale administrative metadata. If it stays registered, the branch is
    # still "checked out elsewhere" and the decision below cannot reuse it.
    if os.path.exists(path):
        run(["git", "--git-dir=" + MIRROR, "worktree", "unlock", path],
            check=False, seconds=WORKTREE_CHECKOUT_SECONDS)
        run(["git", "--git-dir=" + MIRROR, "worktree", "remove",
             "--force", "--force", path], check=False,
            seconds=WORKTREE_CHECKOUT_SECONDS)
        shutil.rmtree(path, ignore_errors=True)
    run(["git", "--git-dir=" + MIRROR, "worktree", "prune"], check=False,
        seconds=WORKTREE_CHECKOUT_SECONDS)
    # `git branch --list` prefixes a branch checked out in another worktree
    # with '+ ', so an exact string comparison misreads it as absent and a
    # later `worktree add -b` fails with "a branch named ... already exists".
    # Query the ref directly instead of parsing human-oriented branch output.
    exists = run(["git", "--git-dir=" + MIRROR, "show-ref", "--verify",
                  "--quiet", "refs/heads/" + branch],
                 check=False).returncode == 0
    if exists:
        run(["git", "--git-dir=" + MIRROR, "worktree", "add", "--quiet",
             path, branch], seconds=WORKTREE_CHECKOUT_SECONDS)
    else:
        run(["git", "--git-dir=" + MIRROR, "worktree", "add", "--quiet",
             "-b", branch, path, base_sha],
            seconds=WORKTREE_CHECKOUT_SECONDS)
    run(["git", "-C", path, "config", "core.hooksPath", "/dev/null"])
    return path


def pin_candidate(worktree, path, candidate_bytes, correction=False):
    """Stage only the independently approved exact path as a new file."""
    target = os.path.join(worktree, path)
    if not target.startswith(os.path.join(worktree, "lean" + os.sep)):
        raise GitError("candidate path is outside lean/")
    if os.path.exists(target) and not correction:
        raise GitError("candidate path already exists at base")
    if correction and not os.path.isfile(target):
        raise GitError("correction requires the existing proof file")
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "wb") as f:              # candidate is data, not code
        f.write(candidate_bytes)
    run(["git", "-C", worktree, "add", "--", path])
    staged = run(["git", "-C", worktree, "diff", "--cached",
                  "--name-status"]).stdout.splitlines()
    expected_status = "M" if correction else "A"
    if staged != [expected_status + "\t" + path]:
        raise GitError("staged change is not exactly one proof file: %r" %
                       staged)
    other = run(["git", "-C", worktree, "status", "--porcelain"]).stdout
    other = [l for l in other.splitlines() if l[3:] != path]
    if other:
        raise GitError("unexpected additional worktree changes: %r" % other)


def prepare_build_cache(worktree):
    """Share pinned dependency packages, never another proof's mutable .lake."""
    seed = os.environ.get("PNP_SHARED_LAKE",
                          "/home/lubko/pequalnp-research-20261123/lean/.lake")
    lean = os.path.join(worktree, "lean")
    for name in ("lean-toolchain", "lake-manifest.json"):
        with open(os.path.join(lean, name), "rb") as a, \
             open(os.path.join(os.path.dirname(seed), name), "rb") as b:
            if a.read() != b.read():
                raise GitError("pinned dependency cache differs: " + name)
    local = os.path.join(lean, ".lake")
    if os.path.islink(local):
        raise GitError("publication checkout must not share mutable build state")
    os.makedirs(local, exist_ok=True)
    packages = os.path.join(seed, "packages")
    if not os.path.isdir(packages):
        raise GitError("pinned Mathlib package cache unavailable")
    dest = os.path.join(local, "packages")
    if not os.path.lexists(dest):
        os.symlink(packages, dest)
    elif not os.path.isdir(dest):
        raise GitError("invalid local package cache")


def build_diagnostic(output, failed):
    """Keep the first actionable Lean error, not a tail full of lint warnings."""
    output.seek(0, os.SEEK_END)
    end = output.tell()
    output.seek(max(0, end - 8000))
    tail = output.read().decode("utf-8", "replace")
    if not failed:
        return False, tail[-2000:]
    output.seek(0)
    errors = []
    current = None
    # Scan the existing spool with bounded memory. Retain at most three error
    # blocks, preserving their headers even when a diagnostic is very long.
    for raw in iter(lambda: output.readline(8192), b""):
        line = raw.decode("utf-8", "replace").rstrip()
        if line.startswith(("error: PEqualNP/", "error: ./PEqualNP/")):
            if len(errors) >= 3:
                break
            current = [line[:500]]
            errors.append(current)
        elif line.startswith(("warning:", "error:", "info:", "Some required targets")):
            current = None
        elif current is not None and sum(map(len, current)) < 500:
            current.append(line[:500])
    if errors:
        return True, "\n".join("\n".join(block)[:620] for block in errors)[:2000]
    return False, tail[-2000:]


def build(worktree, module, statement, runner=None):
    """One required local build; authoritative verdict comes from the PR.

    No local checker directory lock or second verifier build. The upstream
    checker independently judges the exact statement and allowed axioms.
    """
    if runner is not None:
        return runner(worktree, module, statement)
    if not isinstance(statement, str) or not statement.strip():
        return False, "missing authoritative gap statement"
    prepare_build_cache(worktree)
    lock_fd = os.environ.get("PNP_PUBLISH_LOCK_FD")
    inherited = (int(lock_fd),) if lock_fd else ()
    with tempfile.TemporaryFile() as output:
        code = compiler.run(["lake", "build", "+" + module],
                            cwd=os.path.join(worktree, "lean"),
                            heavy=True, publication=True,
                            output=output, inherited=inherited)
        proof_error, log = build_diagnostic(output, bool(code))
    if code and not proof_error:
        raise GitError("local build interrupted: " + log[-600:])
    return code == 0, log


def reusable_checked_tree(worktree, base_sha, path, data):
    """Reuse only the publisher's exact successful pinned build, never worker output."""
    if not worktree or not base_sha:
        return False
    try:
        if run(["git", "-C", worktree, "rev-parse", "HEAD"]).stdout.strip() != base_sha:
            return False
        if run(["git", "-C", worktree, "status", "--porcelain"]).stdout.splitlines() != ["A  " + path]:
            return False
        # Staged and working copies must both match the validated bytes.
        with open(os.path.join(worktree, path), "rb") as f:
            if f.read() != data:
                return False
        if run(["git", "-C", worktree, "diff", "--quiet"], check=False).returncode != 0:
            return False
        return True
    except (OSError, GitError, subprocess.SubprocessError):
        return False


def signed_commit(worktree, base_sha, message, signer=None, correction=False,
                  contributors=None, existing_message=None):
    """Create and verify exactly one signed, truthfully attributed commit.

    Identity is supplied per invocation (environment plus `git -c`): writing
    user.name/email with `git config` in a linked worktree mutates the shared
    repository config and races other offices.  Existing co-author trailers are
    preserved on corrections; new ones are accepted only from an explicit,
    validated declaration.  Hooks run unless the caller passes --no-verify.
    """
    if signer is not None:
        return signer(worktree, base_sha, message)
    prior = attribution.parse(existing_message) if existing_message else ()
    idents = attribution.expected(contributors, prior)
    final = attribution.build(message, contributors, existing_message)
    env = attribution.identity_env()
    run(["git", "-C", worktree] + attribution.signing_args() +
        ["commit", "-m", final], env=env)
    sha = run(["git", "-C", worktree, "rev-parse", "HEAD"]).stdout.strip()
    count = run(["git", "-C", worktree, "rev-list", "--count",
                 base_sha + "..HEAD"]).stdout.strip()
    if not correction and count != "1":
        raise GitError("expected exactly one new commit, got " + count)
    if correction and int(count) < 2:
        raise GitError("correction did not extend original commit history")
    fmt = run(["git", "-C", worktree, "log", "-1", "--format=" +
               "%G?%n%GF%n%an%n%ae%n%cn%n%ce"]).stdout.splitlines()
    check_commit_fields(fmt)
    body = run(["git", "-C", worktree, "log", "-1", "--format=%B"]).stdout
    attribution.verify(body, idents)
    v = run(["git", "-C", worktree, "verify-commit", sha], check=False)
    if v.returncode != 0:
        raise GitError("git verify-commit failed")
    return sha


def coauthors_of(sha, worktree=None):
    """Explicit trailers already in a commit, preserved on correction."""
    cmd = ["git"] + (["-C", worktree] if worktree else ["--git-dir=" + MIRROR])
    body = run(cmd + ["log", "-1", "--format=%B", sha]).stdout
    return attribution.parse(body)


def fast_signed_commit(base_sha, branch, path, candidate_bytes, message,
                       contributors=None, correction_from=None):
    """Build one signed proof commit in the bare mirror, without a checkout.

    New proofs extend the pinned upstream base. Corrections extend the exact
    existing PR head, replace its one proof blob, and preserve its co-author
    trailers. This is the same commit shape produced by the worktree path, but
    avoids materializing the large proof corpus under a short caller deadline.
    The publisher still verifies the remote head before any push.
    """
    import re
    if not config.BRANCH_RE.match(branch):
        raise GitError("unsafe branch name")
    if not re.fullmatch(r"[0-9a-f]{40}", base_sha or ""):
        raise GitError("base is not a full SHA")
    if correction_from is not None and not re.fullmatch(r"[0-9a-f]{40}", correction_from):
        raise GitError("correction head is not a full SHA")
    if not path.startswith("lean/") or ".." in path.split("/"):
        raise GitError("candidate path is outside lean/")
    gd = "--git-dir=" + MIRROR
    parent = correction_from or base_sha
    if correction_from:
        if run(["git", gd, "merge-base", "--is-ancestor", base_sha,
                correction_from], check=False).returncode != 0:
            raise GitError("correction head does not descend from pinned base")
    prior_body = None
    prior = ()
    if correction_from:
        fmt = run(["git", gd, "log", "-1", "--format=%G?%n%GF%n%an%n%ae%n%cn%n%ce",
                   correction_from]).stdout.splitlines()
        check_commit_fields(fmt)
        prior_body = run(["git", gd, "log", "-1", "--format=%B", correction_from]).stdout
        prior = attribution.parse(prior_body)
    exists = run(["git", gd, "cat-file", "-e", parent + ":" + path],
                 check=False).returncode == 0
    if correction_from and not exists:
        raise GitError("correction requires the existing proof file")
    if not correction_from and exists:
        raise GitError("candidate path already exists at base")
    if correction_from and run(["git", gd, "cat-file", "-t", parent + ":" + path],
                               check=False).stdout.strip() != "blob":
        raise GitError("correction target is not a proof blob")
    mode = "100644"
    if correction_from:
        entry = run(["git", gd, "ls-tree", parent, "--", path]).stdout.split()
        if len(entry) != 4 or entry[0] != "100644" or entry[1] != "blob" or entry[3] != path:
            raise GitError("correction target is not a regular proof file")
        mode = entry[0]
    final = attribution.build(message, contributors, prior_body)
    idents = attribution.expected(contributors, prior)
    p = subprocess.run(["git", gd, "hash-object", "-w", "--stdin"], input=candidate_bytes,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60, cwd=config.CACHE_DIR)
    if p.returncode != 0:
        raise GitError("hash-object failed: " + p.stderr.decode()[:300])
    blob = p.stdout.decode().strip()
    fd, index = tempfile.mkstemp(prefix="pnp-index-", dir=config.CACHE_DIR)
    os.close(fd)
    os.unlink(index)
    env = dict(attribution.identity_env(), GIT_INDEX_FILE=index)

    def g(*argv, **kw):
        q = subprocess.run(["git", gd] + list(argv), env=env, cwd=config.CACHE_DIR, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=90, **kw)
        if q.returncode != 0:
            raise GitError("git %s failed: %s" % (argv[0], q.stderr.strip()[:400]))
        return q.stdout.strip()
    try:
        g("read-tree", parent)
        g("update-index", "--add", "--cacheinfo", "%s,%s,%s" % (mode, blob, path))
        tree = g("write-tree")
        sha = g("-c", "user.signingkey=" + config.SIGNING_KEY, "commit-tree", tree, "-p", parent,
                "-S" + config.SIGNING_KEY, "-m", final)
    finally:
        try:
            os.unlink(index)
        except OSError:
            pass
    status = "M" if correction_from else "A"
    changed = run(["git", gd, "diff-tree", "--no-commit-id", "--name-status", "-r",
                   parent, sha]).stdout.splitlines()
    if changed != [status + "\t" + path]:
        raise GitError("commit is not exactly one %s proof file: %r" %
                       ("modified" if correction_from else "added", changed))
    fmt = run(["git", gd, "log", "-1", "--format=%G?%n%GF%n%an%n%ae%n%cn%n%ce", sha]).stdout.splitlines()
    check_commit_fields(fmt)
    body = run(["git", gd, "log", "-1", "--format=%B", sha]).stdout
    attribution.verify(body, idents)
    if run(["git", gd, "verify-commit", sha], check=False).returncode != 0:
        raise GitError("git verify-commit failed")
    if correction_from:
        run(["git", gd, "update-ref", "refs/heads/" + branch, sha, correction_from])
    else:
        run(["git", gd, "update-ref", "refs/heads/" + branch, sha])
    return sha


def sync_fork_base(latest=None, seconds=90):
    """Keep the fork's object store current with upstream main by advancing one fork branch
    (pnp/upstream-sync, never a PR head) to upstream main, off the critical path.  A proof
    branch can reuse objects already reachable in the fork rather than renegotiating
    and transferring the same upstream history on every proof publication."""
    latest = latest or run(["git", "--git-dir=" + MIRROR, "rev-parse", "refs/remotes/upstream/main"]).stdout.strip()
    p = run(["git", "--git-dir=" + MIRROR, "push", "--quiet", fork_url(),
             latest + ":refs/heads/" + SYNC_BRANCH], check=False, seconds=seconds)
    if p.returncode != 0:
        raise GitError("fork sync push failed: " + p.stderr.strip()[:300])
    return latest


SYNC_BRANCH = "pnp/upstream-sync"


def push_branch(branch, pusher=None):
    """Non-force push of one branch to the fork only."""
    if pusher is not None:
        return pusher(branch)
    if not config.BRANCH_RE.match(branch):
        raise GitError("unsafe branch name")
    p = run(["git", "--git-dir=" + MIRROR, "push", fork_url(),
             "refs/heads/" + branch + ":refs/heads/" + branch], check=False)
    if p.returncode != 0:
        raise GitError("push failed: " + p.stderr.strip()[:400])
    return remote_branch_sha(branch)


def new_commits(worktree, base_sha, head="HEAD"):
    """All commits above the pinned base, oldest first; mirror-safe if no worktree."""
    cmd = ["git"] + (["-C", worktree] if worktree else ["--git-dir=" + MIRROR])
    return list(reversed(run(cmd + ["rev-list", base_sha + ".." + head]).stdout.split()))


def all_new_commits_signed(worktree, base_sha, head="HEAD"):
    """For corrections: every PR commit beyond base must be signed/attributed."""
    shas = new_commits(worktree, base_sha, head=head)
    cmd = ["git"] + (["-C", worktree] if worktree else ["--git-dir=" + MIRROR])
    for sha in shas:
        fmt = run(cmd + ["log", "-1", "--format=" +
                         "%G?%n%GF%n%an%n%ae%n%cn%n%ce", sha]).stdout.splitlines()
        try:
            check_commit_fields(fmt)
        except GitError:
            return False
    return bool(shas)


def prepare_unpublished_ref(branch, previous):
    """Reconcile an unpublished correction ref after a pre-SIGNED crash.

    The remote PR head is authoritative. A local descendant may be left behind
    when the process died after commit/ref update but before durable SIGNED
    state. Rewind only that local ref, with compare-and-swap, after verifying
    both remote ground truth and ancestry; never rewrite the remote branch.
    """
    import re
    if not config.BRANCH_RE.match(branch) or not re.fullmatch(r"[0-9a-f]{40}", previous or ""):
        raise GitError("unsafe unpublished correction ref")
    if remote_branch_sha(branch) != previous:
        raise GitError("unexpected remote branch before correction commit")
    ref = "refs/heads/" + branch
    local = run(["git", "--git-dir=" + MIRROR, "rev-parse", "--verify", ref],
                check=False).stdout.strip()
    if not local or local == previous:
        return previous
    if run(["git", "--git-dir=" + MIRROR, "merge-base", "--is-ancestor",
            previous, local], check=False).returncode != 0:
        raise GitError("local correction ref is not an unpublished descendant")
    run(["git", "--git-dir=" + MIRROR, "update-ref", ref, previous, local])
    return previous


def prepare_unpublished(worktree, branch, base, previous=None):
    """Recover a crash before recording SIGNED, never rewrite a remote head."""
    remote = remote_branch_sha(branch)
    if remote != previous:
        raise GitError("unexpected remote branch before staging")
    target = previous or base
    run(["git", "-C", worktree, "reset", "--hard", target])
    run(["git", "-C", worktree, "clean", "-fd", "--", "lean"])


def is_upstream_ancestor(sha, latest):
    """Use a prior checked upstream base only if its ancestry is confirmed."""
    import re
    if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{40}", sha):
        return False
    return run(["git", "--git-dir=" + MIRROR, "merge-base", "--is-ancestor",
                sha, latest], check=False).returncode == 0
