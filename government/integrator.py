#!/usr/bin/env python3
"""The integration queue: lands reviewed work on main (Act 31, Founder directive
2026-11-18). Deterministic; the only model call it makes is to commission an
independent reviewer.

Measured problem. Landing a change used to be a procedure performed by hand
across several offices: the Clerk ran the suite on the exact commit, another
office wrote and pinned a pre-landing record, the Clerk fast-forwarded main and
then committed a copy of the record. If main moved at any point the whole
verification was void (Act 28 §3.4). Commits reaching main fell from 380 in
the week of 2 November to 57 and then 2; more than forty delivery branches were
left unlanded, many of them the same change rebuilt as -r2, -r3, -refreshed.
Nobody owned the queue, and the Clerk's inputs did not include it.

What the integrator does, every boot cycle, under a lock:

  1. Reads proposals made with government/propose-delivery.sh --office.
  2. Decides whether each needs review. Additive records (only new files, or
     pure appends to existing files, all under records/) do not: they cannot
     destroy evidence. Everything else needs an approval from an office other
     than the proposer. When no review exists the integrator commissions a
     fresh, independent Antonina reviewer agent for that exact commit.
  3. Lands ready proposals one at a time, each built afresh on the current
     main: a single squashed candidate commit whose parent is main (Act 28
     §3.2), the applicable suite run on that exact commit and tree by
     government/suite-status.sh (Act 21 §§1-3, flaky-red rule included), a
     status carrier commit whose only path is records/suite-status.json
     (Act 28 §§1, 3.3), and one non-force push of the carrier (Act 28 §3.4).
     If main moved meanwhile, the push is refused and the next cycle rebuilds.
     Nothing has to be re-verified by hand.
  4. Writes what happened where the proposer will see it:
     state/delivery/office/OFFICE.json (an input of the office's dispatch gate,
     so the office wakes when its delivery lands, is rejected, goes red or
     conflicts), state/delivery/queue.json, and for every landing a pre-landing
     record state/delivery/integration-CANDIDATE.json with content assertions,
     plus state/delivery/landed.jsonl and trailers in the candidate commit.

Refused, never landed: constitution/ (Founder only); government/LAWS.md or
government/seats.tsv unless the delivery's commits carry "Enacts: BILL" and
government/tally.sh BILL passes on the exact candidate; deliveries marked
"Act25-Phase:" (Act 26 governs those; land them manually).

  integrator.py run             one pass (government/boot.sh)
  integrator.py status          the queue as JSON
  integrator.py office OFFICE   what an office needs to know about its deliveries

Environment: VICHE_TOWN_ROOT, VICHE_STATE_ROOT, VICHE_INTEGRATOR=off,
VICHE_INTEGRATOR_NOW (tests), VICHE_INTEGRATOR_NO_REVIEWER=1 (never commission),
VICHE_SUITE_TIMEOUT (seconds bounding suite-status.sh; default 1800).
"""
import datetime
import fcntl
import hashlib
import json
import os
import pathlib
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

TOWN = pathlib.Path(os.environ.get("VICHE_TOWN_ROOT", "/var/lib/lubko/wd/viche"))
STATE = pathlib.Path(os.environ.get("VICHE_STATE_ROOT", "/var/lib/lubko/wd/viche-state"))
DELIVERY = STATE / "delivery"
ROOT = DELIVERY / "integrator"
OFFICES = DELIVERY / "office"
EXPIRE_SECONDS = 14 * 86400
REVIEW_TIMEOUT = 24 * 3600
REVIEW_ATTEMPTS = 2
# Prefer ready short deliveries, but allow an old full-suite candidate first.
FULL_SUITE_PRIORITY_AGE = 3600
LANDED_VISIBLE = 3 * 86400
# A hung suite must not hold the queue's single internal.lock forever. Bound the
# verifier subprocess and fail the candidate closed on timeout; never waive Act 21.
# The bound must still fit a legitimate suite under host load: on 2026-11-26 four
# valid candidates failed closed at 900 s while the box ran at load 15-17 with
# concurrent PnP research, and each needed a wasteful fresh-slug re-proposal.
# Act 21 §1 may rerun a red suite, so allow two full passes. The outer
# `timeout 7200` integrator wrapper remains the real backstop; this stays finite
# and far below it, and VICHE_SUITE_TIMEOUT still overrides for operators/tests.
SUITE_TIMEOUT_SECONDS = int(os.environ.get("VICHE_SUITE_TIMEOUT", "1800"))
# A checked origin fetch is a single point of failure for the whole queue. A
# transient resolver fault made 82 passes log "fetch failed, nothing done"
# between 2026-11-23T17:44Z and 2026-11-28T03:20Z while the same host resolved
# github.com on the very next minute. Retry only this read-only fetch, with a
# bounded backoff; a still-failing fetch raises as before (fail closed, no push,
# no gate waiver). Best-effort (check=False) fetches are unchanged.
FETCH_ATTEMPTS = 3
FETCH_RETRY_DELAY_SECONDS = 2
# Final for this exact head: a new proposal (a new head) starts again.
TERMINAL = {"landed", "no_delta", "refused", "rejected", "superseded", "expired", "red", "conflict"}
OFFICE_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


# ---------------------------------------------------------------- utilities

def now():
    return int(os.environ.get("VICHE_INTEGRATOR_NOW", time.time()))


def iso(t):
    return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def atomic_write(path, text):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".tmp.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w") as handle:
            handle.write(text)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def load(path, default):
    try:
        return json.loads(pathlib.Path(path).read_text())
    except (OSError, ValueError):
        return default


def append(path, obj):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as handle:
        handle.write(json.dumps(obj, sort_keys=True) + "\n")


def git(*args, cwd=None, check=True, env=None):
    done = subprocess.run(["git", "-C", str(cwd or TOWN)] + list(args),
                          capture_output=True, text=True, env=env)
    if check and done.returncode != 0:
        raise GitError("git %s: %s" % (" ".join(args[:3]), done.stderr.strip()[-300:]))
    return done.stdout.strip() if check else done


class GitError(Exception):
    pass


def fetch_origin(*refs):
    """Read-only origin fetch with bounded retries for transient faults.

    DNS/SSH resolution on this box is occasionally unavailable for a few
    minutes. One failed fetch previously aborted an entire integration pass
    without reviewing or landing anything. Repeating the idempotent fetch a
    bounded number of times removes that single point of failure without
    changing the Act 21 gate: on exhaustion the original GitError propagates
    and the caller fails closed exactly as before.
    """
    args = ("fetch", "-q", "origin") + tuple(refs)
    for attempt in range(1, FETCH_ATTEMPTS + 1):
        try:
            return git(*args)
        except GitError:
            if attempt == FETCH_ATTEMPTS:
                raise
            time.sleep(FETCH_RETRY_DELAY_SECONDS * attempt)


# The shared signing identity is Otto Jung. Contributor credit is separate.
IDENT = dict(os.environ, GIT_AUTHOR_NAME="Otto Jung", GIT_AUTHOR_EMAIL="otto.jung@vauplace.com",
             GIT_COMMITTER_NAME="Otto Jung", GIT_COMMITTER_EMAIL="otto.jung@vauplace.com")

OFFICE_NAMES = {
    "economy": "Ministry of Economy", "statistics": "Statistics Bureau",
    "foresight": "Foresight Institute", "strategy": "Ministry of Strategic Development",
    "spying": "Ministry of Spying", "innovation-centre": "Legislative Innovation Centre",
    "innovation-office": "Executive Innovation Office",
}


def contributor_trailers(office, base, head):
    # Read explicit co-authors, never infer from legacy shared Git identities.
    # If absent, the recorded proposing office is the best durable attribution.
    messages = git("log", "--format=%B%x00", base + ".." + head)
    authors = {}
    for message in messages.split("\0"):
        for line in message.splitlines():
            match = re.fullmatch(r"Co-authored-by: ([^<>]+) <([^<>\s]+@[^<>\s]+)>",
                                 line, re.IGNORECASE)
            if match:
                name, email = match.groups()
                if email.lower() != IDENT["GIT_AUTHOR_EMAIL"].lower():
                    authors.setdefault(email.lower(), name.strip() + " <" + email + ">")
    if not authors:
        name = OFFICE_NAMES.get(office, office.replace("-", " ").title())
        authors[office + "@viche.local"] = "Viche " + name + " <" + office + "@viche.local>"
    return ["Co-authored-by: " + a for a in authors.values()]


def log(message):
    print("%s integrator: %s" % (iso(now()), message), file=sys.stderr)


# ---------------------------------------------------------------- inputs

def proposals():
    """Latest proposal per delivery branch, from propose-delivery.sh rows that
    name an office (column 7). Older rows without an office predate Act 31."""
    path = DELIVERY / "proposals.tsv"
    latest = {}
    try:
        lines = path.read_text().splitlines()
    except OSError:
        return []
    for line in lines:
        f = line.split("\t")
        if len(f) < 7 or not f[2].startswith("refs/heads/delivery/") or not OFFICE_RE.match(f[6]):
            continue
        if not re.fullmatch(r"[0-9a-f]{40}", f[3]):
            continue
        branch = f[2][len("refs/heads/"):]
        try:
            at = int(datetime.datetime.strptime(f[0], "%Y-%m-%dT%H:%M:%SZ")
                     .replace(tzinfo=datetime.timezone.utc).timestamp())
        except ValueError:
            continue
        latest[branch] = {"branch": branch, "head": f[3], "office": f[6], "at": at}
    return sorted(latest.values(), key=lambda p: p["at"])


def reviews():
    out = []
    try:
        for line in (DELIVERY / "reviews.jsonl").read_text().splitlines():
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    except OSError:
        pass
    return out


def verdict_for(p, all_reviews):
    """Latest verdict on this exact head by an office other than the proposer."""
    found = None
    for r in all_reviews:
        if (r.get("branch") == p["branch"] and r.get("head") == p["head"]
                and r.get("office") and r.get("office") != p["office"]
                and r.get("verdict") in ("approve", "reject")):
            found = r
    return found


# ---------------------------------------------------------------- classification

def changes(base, head):
    """[(status, path, old_blob, new_blob)] from the merge base to head."""
    mb = git("merge-base", base, head)
    out = git("diff", "--raw", "--no-renames", "--no-abbrev", mb, head)
    found = []
    for line in out.splitlines():
        meta, _, path = line.partition("\t")
        parts = meta.split()
        if len(parts) >= 5:
            found.append((parts[4], path, parts[2], parts[3]))
    return found


def is_append(old_blob, new_blob):
    old = subprocess.run(["git", "-C", str(TOWN), "cat-file", "blob", old_blob], capture_output=True).stdout
    new = subprocess.run(["git", "-C", str(TOWN), "cat-file", "blob", new_blob], capture_output=True).stdout
    return len(new) >= len(old) and new.startswith(old)


def classify(base, head):
    found = changes(base, head)
    paths = [c[1] for c in found]
    if not paths:
        return {"paths": [], "protected": None, "laws": False, "additive": False}
    protected = next((p for p in paths if p.startswith("constitution/")), None)
    laws = any(p in ("government/LAWS.md", "government/seats.tsv") for p in paths)
    additive = all(
        path.startswith("records/") and path != "records/suite-status.json" and
        (status == "A" or (status == "M" and is_append(old, new)))
        for status, path, old, new in found)
    return {"paths": paths, "protected": protected, "laws": laws, "additive": additive}


def messages(base, head):
    return git("log", "--format=%B", "%s..%s" % (git("merge-base", base, head), head))


# ---------------------------------------------------------------- reviewers

def commission_reviewer(p, base, entry):
    if os.environ.get("VICHE_INTEGRATOR_NO_REVIEWER") == "1":
        return
    attempt = int(entry.get("review_attempts", 0)) + 1
    wt = ROOT / "review" / p["head"][:12]
    if not wt.exists():
        git("worktree", "add", "--detach", str(wt), p["head"])
    title = "Viche reviewer: %s" % p["branch"]
    done = subprocess.run(["antonina", "agent", "new", "--title", title, "--cwd", str(wt)],
                          capture_output=True, text=True, timeout=120)
    agent = done.stdout.strip().split()[-1] if done.returncode == 0 and done.stdout.strip() else ""
    if not agent:
        entry["note"] = "could not create a reviewer agent: " + done.stderr.strip()[-160:]
        return
    office = "reviewer-" + re.sub(r"[^a-z0-9-]", "", agent.lower())[:50]
    prompt = REVIEW_PROMPT.format(branch=p["branch"], head=p["head"], proposer=p["office"],
                                  base=base, town=TOWN, office=office,
                                  charter=os.environ.get("VICHE_CONSTITUTION",
                                                         "/var/lib/lubko/from-host/viche-constitution/CONSTITUTION.md"))
    run = subprocess.run(["antonina", "agent", "run", "--id", agent, "--cwd", str(wt),
                          "--prompt", prompt, "--detach", "--wait-for-model"],
                         capture_output=True, text=True, timeout=120)
    if run.returncode != 0:
        entry["note"] = "reviewer run refused: " + run.stderr.strip()[-160:]
        return
    entry.update({"status": "reviewing", "reviewer_agent": agent, "reviewer_office": office,
                  "review_commissioned_at": now(), "review_attempts": attempt})
    log("commissioned reviewer %s for %s@%s" % (agent, p["branch"], p["head"][:12]))


def reviewer_finished(agent):
    try:
        done = subprocess.run(["antonina", "agent", "status", "--id", agent, "--json"],
                              capture_output=True, text=True, timeout=60)
        state = json.loads(done.stdout).get("state") if done.returncode == 0 else None
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return False
    return state in ("clearexit", "failed", "stopped", "killed")


REVIEW_PROMPT = """You are an independent reviewer for Viche (Act 31). You did not write this change and
you have no other duty in this session.

Change: {branch} at commit {head}, proposed by office {proposer}.
You are in a checkout of that commit. Main is at {base}.
  git diff {base}...{head}      the change
  git log {base}..{head}        its commit messages

Decide whether it should land on main:
- Does it do what its messages say, correctly, without collateral damage?
- Does it respect the Constitution ({charter}) and current law ({town}/government/LAWS.md)?
  A change to government/LAWS.md or government/seats.tsv must carry an "Enacts: BILL"
  trailer for a bill that government/tally.sh BILL passes.
- Does it delete or rewrite evidence under records/ without a stated reason?
The integrator runs the test suite on the exact merged commit; you need not run it.
Reject only for a concrete defect the proposer can fix, and say exactly what it is.

Record your verdict exactly once, then stop:
  /bin/sh {town}/government/propose-delivery.sh --review {branch} {head} approve --office {office} --reason "one or two sentences"
  /bin/sh {town}/government/propose-delivery.sh --review {branch} {head} reject --office {office} --reason "the defect"
Do not modify any branch, worktree or file.
"""


# ---------------------------------------------------------------- landing

def trailer(text, name):
    found = re.findall(r"^%s:\s*(\S+)\s*$" % re.escape(name), text, re.MULTILINE)
    return found[-1] if found else None


def suite_for(paths):
    return "tests/records-smoke.sh" if all(p.startswith("records/") or p == "AGENTS.md" for p in paths) \
        else "tests/run-all.sh"


def ballot_rows(blob, digest, seats):
    """Validate exact newline-terminated rows; never normalize or invent votes."""
    if blob and not blob.endswith(b"\n"):
        raise ValueError("incomplete ballot row")
    rows = {}
    for row in blob.splitlines(keepends=True):
        fields = row[:-1].split(b"\t")
        if (len(fields) != 3 or fields[0] not in seats
                or fields[1] not in (b"yes", b"no", b"abstain")
                or fields[2] != digest or fields[0] in rows):
            raise ValueError("invalid or conflicting ballot row")
        rows[fields[0]] = row
    return rows


def resolve_ballot_append(wt, path, proposer):
    """Merge only independent, exact-SHA append-only ballots.

    An incoming auto-resolution may add only the proposing seat's own row.
    All prior rows and current main rows stay byte-identical; a conflicting
    same-seat vote or amended bill is never guessed at. The actual merged
    candidate still runs the ordinary suite and any required tally.
    """
    match = re.fullmatch(r"records/ballots/([A-Za-z0-9_-]+)[.]tsv", path)
    if not match:
        return False
    bill = wt / "records" / "bills" / (match[1] + ".md")
    roster = wt / "government" / "seats.tsv"
    if any(x.is_symlink() or not x.is_file() for x in (bill, roster)):
        return False
    target = wt / path
    # Never interpret a symlink, gitlink, or non-regular conflict stage as
    # ballot data or write through it. The merge worktree is disposable.
    stages = git("ls-files", "-u", "--", path, cwd=wt).splitlines()
    if target.is_symlink() or any(line.split()[0] != "100644" for line in stages):
        return False
    def stage(n):
        result = subprocess.run(["git", "-C", str(wt), "show", ":%d:%s" % (n, path)],
                                capture_output=True)
        return result.stdout if result.returncode == 0 else None
    old, ours, theirs = stage(1), stage(2), stage(3)
    if ours is None or theirs is None:
        return False  # deletion, not a concurrent append
    old = old if old is not None else b""
    if not ours.startswith(old) or not theirs.startswith(old):
        return False
    try:
        digest = hashlib.sha256(bill.read_bytes()).hexdigest().encode("ascii")
        seats = {line.split(b"\t", 1)[0] for line in roster.read_bytes().splitlines()}
        before = ballot_rows(old, digest, seats)
        current = ballot_rows(ours, digest, seats)
        incoming = ballot_rows(theirs, digest, seats)
        additions = {seat: row for seat, row in incoming.items() if seat not in before}
        if set(additions) - {proposer.encode("ascii")}:
            return False
        for seat, row in additions.items():
            if seat in current and current[seat] != row:
                return False
        combined = ours + b"".join(row for seat, row in additions.items() if seat not in current)
        ballot_rows(combined, digest, seats)
        target.write_bytes(combined)
        git("add", "--", path, cwd=wt)
        return True
    except (OSError, ValueError, GitError):
        return False


def reconcile_canonical(base):
    """Propagate Founder work committed directly into the canonical checkout.

    The canonical checkout is boot-owned and must stay on main. A Founder
    operator can commit there between integration cycles; those commits then
    sit ahead of origin/main and canonical_preflight() blocks *every* delivery
    with "canonical checkout is at X, not main Y". Repeating a manual
    fast-forward per incident is a workaround, not a repair of the shared
    runtime, and the failure recurred twice on 2026-11-25.

    When canonical main is a *strict fast-forward* of origin/main, advance the
    origin ref with a non-force push and re-fetch so the queue flows again.
    Never force, never push from a foreign/detached branch, and never guess on
    divergence: any ambiguity is left to the existing preflight and an agent.
    Returns (effective_base, note) where note is None / "reconciled" /
    "diverged" / "push_failed".
    """
    try:
        branch = git("symbolic-ref", "--quiet", "--short", "HEAD", check=False)
        if branch.returncode != 0 or branch.stdout.strip() != "main":
            return base, None
        head = git("rev-parse", "HEAD", check=False)
        local_main = git("rev-parse", "refs/heads/main", check=False)
        if (head.returncode != 0 or local_main.returncode != 0 or
                head.stdout.strip() != local_main.stdout.strip()):
            return base, None
        canonical = head.stdout.strip()
        if canonical == base:
            return base, None
        # Only a strict descendant of base may be published. A true divergence
        # (origin has commits canonical lacks) is escalated, never force-pushed.
        if git("merge-base", "--is-ancestor", base, canonical, check=False).returncode != 0:
            return base, "diverged"
        # A local operator fast-forward is also a publication path.
        if repository_limit_preflight(base, canonical):
            return base, "repository_limits"
        if git("push", "-q", "origin", "refs/heads/main:refs/heads/main", check=False).returncode != 0:
            return base, "push_failed"
        git("fetch", "-q", "origin", "+refs/heads/main:refs/remotes/origin/main", check=False)
        updated = git("rev-parse", "refs/remotes/origin/main", check=False)
        if updated.returncode == 0 and updated.stdout.strip() != base:
            return updated.stdout.strip(), "reconciled"
        return base, "push_failed"
    except GitError:
        return base, None


def repository_limit_preflight(base, candidate):
    """Check canonical publication limits using the previously landed checker."""
    limits = TOWN / "government" / "repository-limits.py"
    if not limits.is_file():
        # Older hermetic fixtures and pre-migration revisions have no checker.
        return None
    check_limits = subprocess.run(
        [sys.executable, str(limits), "--revision", candidate,
         "--transition-base", base], cwd=str(TOWN), capture_output=True, text=True)
    if check_limits.returncode:
        return "repository limits: " + (check_limits.stderr + check_limits.stdout).strip()[-1500:]
    return None


def canonical_preflight(base, candidate):
    """The canonical checkout must be at base and hold no untracked or edited
    file the landing would overwrite (same rule as propose-delivery.sh --merge)."""
    head = git("rev-parse", "HEAD")
    if head != base:
        # The boot supervisor normally fast-forwards first; do it here too.
        git("merge", "--ff-only", base, check=False)
        if git("rev-parse", "HEAD") != base:
            return "canonical checkout is at %s, not main %s" % (head[:12], base[:12])
    blocked = repository_limit_preflight(base, candidate)
    if blocked:
        return blocked
    for path in git("diff", "--name-only", base, candidate).splitlines():
        if not path:
            continue
        if path == "records/suite-status.json":
            # A generated record (Act 21 §3). The old manual route copied
            # receipts into the canonical tree; the carrier now supersedes it.
            # Keep the local copy in state, then let the landing replace it.
            local = TOWN / path
            if local.is_file() and (git("diff", "--quiet", "HEAD", "--", path, check=False).returncode != 0):
                shutil.copyfile(str(local), str(DELIVERY / ("suite-canonical-%d.json" % now())))
                git("restore", "--staged", "--worktree", "--source=HEAD", "--", path, check=False)
            continue
        full = TOWN / path
        tracked = git("ls-files", "--error-unmatch", "--", path, check=False).returncode == 0
        if (full.exists() or full.is_symlink()) and not tracked:
            return "untracked canonical file would be overwritten: " + path
        if tracked and (git("diff", "--quiet", "--", path, check=False).returncode != 0 or
                        git("diff", "--cached", "--quiet", "--", path, check=False).returncode != 0):
            return "edited canonical file would be overwritten: " + path
    return None


def _kill_verifier_group(proc):
    """Kill the verifier's private session, including nested timeout groups.

    GNU timeout creates another process group in the same session. Killing
    only the original PGID leaves resource scans alive after gate timeouts.
    Session IDs remain allocated while members exist; do not touch our own.
    """
    sid = proc.pid
    if sid == os.getsid(0):
        return
    try:
        if os.getsid(proc.pid) != sid:
            proc.kill()
            return
    except ProcessLookupError:
        pass  # the leader may have exited while session members remain
    except OSError:
        return
    try:
        os.killpg(sid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OSError):
        pass
    # The leader is stopped first; nested groups cannot keep a test subtree
    # alive. Re-scan in case a surviving child forked during the first pass.
    for _ in range(3):
        found = False
        try:
            entries = os.listdir("/proc")
        except OSError:
            return
        for name in entries:
            if not name.isdigit():
                continue
            pid = int(name)
            try:
                if os.getsid(pid) == sid:
                    os.kill(pid, signal.SIGKILL)
                    found = True
            except (ProcessLookupError, PermissionError, OSError):
                pass
        if not found:
            break


def verify_suite(wt, candidate, suite, logs, entry):
    """Run the Act 21 suite on the exact candidate under a bounded wait.

    The integrator holds the single internal.lock for the whole pass, so an
    unbounded verifier hang serialises every delivery. The wait is bounded and
    the verifier runs in its own session. On timeout the candidate FAILS CLOSED:
    the entry is marked red, no push or gate waiver occurs, and the caller
    returns False.

    Popen is used deliberately instead of subprocess.run: Python 3.12's
    TimeoutExpired carries no ``.process``, and run() only kills the top-level
    shell. Without the retained child and an explicit process-group kill the
    hung test tree would be orphaned while the queue moved on.

    Returns the CompletedProcess on completion, or None after recording a
    timeout failure in ``entry``.
    """
    # An Act 21 timeout group-kill uses SIGKILL, so a smoke test's EXIT trap
    # cannot remove its own mktemp fixture. Give the whole verifier tree a
    # private TMPDIR (suite-status.sh and the smoke tests all use mktemp, which
    # honours it) and delete that single root on every exit path. This stops
    # the orphaned /tmp/tmp.* fixtures without changing the fail-closed gate.
    fixture_root = pathlib.Path(tempfile.mkdtemp(prefix="viche-suite-fixtures-"))
    cmd = ["/bin/sh", str(wt / "government" / "suite-status.sh"),
           "--commit", candidate, "--suite", suite]
    proc = subprocess.Popen(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        cwd=str(wt),
        env=dict(os.environ, VICHE_TOWN_ROOT=str(wt),
                 SUITE_STATUS_VERIFIER="integrator",
                 SUITE_STATUS_LOG_DIR=str(logs),
                 TMPDIR=str(fixture_root)),
        start_new_session=True)
    timed_out = False
    try:
        stdout, stderr = proc.communicate(timeout=SUITE_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        # Kill the whole session first so the bounded drains below return
        # promptly; deferring this until finally would double the wait bound.
        _kill_verifier_group(proc)
        timed_out = True
        try:
            proc.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            try:
                proc.kill()
            except (ProcessLookupError, OSError):
                pass
            try:
                proc.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                pass
    finally:
        # Every fixture the verifier created must go even when SIGKILL
        # defeated the smoke test's own EXIT trap.
        shutil.rmtree(str(fixture_root), ignore_errors=True)
    if timed_out:
        entry.update({"status": "red",
                      "reason": "%s exceeded the %ss verification bound; failed closed (no push, Act 21 gate intact)" % (
                          suite, SUITE_TIMEOUT_SECONDS),
                      "log": None})
        log("%s timed out after %ss; candidate %s failed closed" % (
            suite, SUITE_TIMEOUT_SECONDS, candidate[:12]))
        return None
    # A successful verifier must not leak a redirected background refresh.
    _kill_verifier_group(proc)
    return subprocess.CompletedProcess(cmd, proc.returncode, stdout=stdout, stderr=stderr)


def land(p, entry, review, attempted=None):
    fetch_origin("+refs/heads/main:refs/remotes/origin/main")
    base = git("rev-parse", "refs/remotes/origin/main")
    info = classify(base, p["head"])
    wt = ROOT / "work"
    if wt.exists():
        git("worktree", "remove", "--force", str(wt), check=False)
        shutil.rmtree(str(wt), ignore_errors=True)
    git("worktree", "prune", check=False)
    git("worktree", "add", "--detach", str(wt), base)
    try:
        merged = git("merge", "--no-commit", "--no-ff", p["head"], cwd=wt, check=False,
                     env=dict(os.environ, GIT_MERGE_AUTOEDIT="no"))
        if merged.returncode != 0:
            conflicted = [f for f in git("diff", "--name-only", "--diff-filter=U", cwd=wt).splitlines() if f]
            if not conflicted:
                raise GitError("merge failed without conflicts: " + merged.stderr.strip()[-200:])
            unresolved = [path for path in conflicted if path != "AGENTS.md"
                          and not resolve_ballot_append(wt, path, p["office"])]
            if unresolved:
                entry.update({"status": "conflict", "reason": "conflicts with main in " + ", ".join(unresolved[:8])})
                return False
        # The canonical Founder policy always wins over a branch's old copy.
        git("checkout", base, "--", "AGENTS.md", cwd=wt, check=False)
        git("add", "-A", cwd=wt)
        tree = git("write-tree", cwd=wt)
        if tree == git("rev-parse", base + "^{tree}"):
            entry.update({"status": "no_delta", "reason": "main already contains this change"})
            return False
        blocked = canonical_preflight(base, tree)
        if blocked:
            entry.update({"status": "approved", "reason": "waiting: " + blocked})
            return False
        text = messages(base, p["head"])
        if "Act25-Phase:" in text:
            entry.update({"status": "refused", "reason": "an Act 25 phase lands under Act 26, by hand"})
            return False
        bill = None
        if info["laws"]:
            bill = trailer(text, "Enacts")
            if not bill or not re.fullmatch(r"[a-zA-Z0-9_-]+", bill):
                entry.update({"status": "refused", "reason": "changes law or seats without an 'Enacts: BILL' trailer"})
                return False
        git("merge", "--quit", cwd=wt, check=False)
        subject = git("log", "-1", "--format=%s", p["head"])
        body = ["Integrate %s (%s): %s" % (p["branch"], p["office"], subject[:120]), "",
                "Landed by the integration queue (Act 31) as one candidate on main %s." % base[:12], "",
                "Delivery-Branch: " + p["branch"],
                "Delivery-Head: " + p["head"],
                "Proposed-By: " + p["office"],
                "Reviewed-By: " + (review["office"] if review else "none (additive records, Act 31 §3)"),
                "Integrated-By: government/integrator.py (Act 31)"]
        if review:
            body.insert(-1, "Review-Reason: " + " ".join(str(review.get("reason", "")).split())[:300])
        if bill:
            body.insert(-1, "Enacts: " + bill)
        body += [""] + contributor_trailers(p["office"], base, p["head"])
        msgfile = ROOT / "message.txt"
        atomic_write(msgfile, "\n".join(body) + "\n")
        git("commit", "-q", "--no-verify", "-F", str(msgfile), cwd=wt, env=IDENT)
        candidate = git("rev-parse", "HEAD", cwd=wt)
        if git("rev-parse", candidate + "^") != base or git("rev-parse", candidate + "^{tree}") != tree:
            entry.update({"status": "refused", "reason": "candidate is not a single commit on main"})
            return False
        if bill:
            tally = subprocess.run(["/bin/sh", str(wt / "government" / "tally.sh"), bill],
                                   capture_output=True, text=True, cwd=str(wt),
                                   env=dict(os.environ, VICHE_TOWN_ROOT=str(wt)))
            if tally.returncode != 0:
                entry.update({"status": "refused", "reason": "tally.sh %s does not pass: %s" % (bill, tally.stdout.strip()[-200:])})
                return False
        suite = suite_for(info["paths"])
        logs = DELIVERY / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        # Report a real suite attempt to the caller. A candidate stopped by
        # canonical_preflight above returns before this point, so it cannot
        # consume the pass's single full-suite slot and starve the approved
        # entries behind it. Records-smoke has its own lane and is not counted.
        if attempted is not None and suite != "tests/records-smoke.sh":
            attempted.append(candidate)
        check = verify_suite(wt, candidate, suite, logs, entry)
        if check is None:
            return False
        status_file = wt / "records" / "suite-status.json"
        record = load(status_file, {})
        if check.returncode != 0 or record.get("result") != "green":
            runs = record.get("runs") or []
            last = runs[-1].get("output_sha256") if runs else None
            entry.update({"status": "red", "reason": "%s failed twice on the merged candidate" % suite,
                          "log": str(logs / ("suite-%s.log" % last)) if last else None})
            return False
        if record.get("commit") != candidate or record.get("tree") != tree:
            entry.update({"status": "refused", "reason": "suite record does not name the exact candidate"})
            return False
        receipt = DELIVERY / ("verified-%s.json" % candidate)
        shutil.copyfile(str(status_file), str(receipt))
        git("add", "records/suite-status.json", cwd=wt)
        git("commit", "-q", "--no-verify", "-m", "Act 21 suite-status for %s (%s green)" % (candidate[:12], suite),
            "-m", "Co-authored-by: Viche Integrator <integrator@viche.local>", cwd=wt, env=IDENT)
        carrier = git("rev-parse", "HEAD", cwd=wt)
        carrier_paths = git("diff", "--name-only", candidate, carrier).splitlines()
        assertions = [
            {"name": "candidate parent is main", "expected": base, "actual": git("rev-parse", candidate + "^")},
            {"name": "candidate tree is the merge of main and the delivery head", "expected": tree,
             "actual": git("rev-parse", candidate + "^{tree}")},
            {"name": "suite result on the exact candidate", "expected": "green", "actual": record.get("result")},
            {"name": "carrier changes only records/suite-status.json",
             "expected": ["records/suite-status.json"], "actual": carrier_paths},
            {"name": "carrier parent is the candidate", "expected": candidate, "actual": git("rev-parse", carrier + "^")},
        ]
        if any(a["expected"] != a["actual"] for a in assertions):
            # No push occurred. A concurrent process may have replaced the
            # temporary working HEAD during verification. Preserve the failed
            # assertion and retry under the internal lock, never waive the gate.
            entry.update({"status": "approved",
                          "reason": "pre-landing assertion failed; no push; retry",
                          "assertions": assertions})
            return False
        blocked = canonical_preflight(base, carrier)
        if blocked:
            entry.update({"status": "approved", "reason": "waiting: " + blocked})
            return False
        prelanding = {"generated_by": "government/integrator.py", "act": 31, "at": iso(now()),
                      "branch": p["branch"], "head": p["head"], "office": p["office"],
                      "reviewed_by": review["office"] if review else None,
                      "review_reason": review.get("reason") if review else None,
                      "base": base, "candidate": candidate, "tree": tree, "carrier": carrier,
                      "suite": suite, "suite_record_sha256": hashlib.sha256(receipt.read_bytes()).hexdigest(),
                      "enacts": bill, "paths": info["paths"], "assertions": assertions}
        atomic_write(DELIVERY / ("integration-%s.json" % candidate), json.dumps(prelanding, sort_keys=True, indent=1) + "\n")
        pushed = git("push", "-q", "origin", carrier + ":refs/heads/main", cwd=wt, check=False)
        if pushed.returncode != 0:
            entry.update({"status": "approved", "reason": "main moved during landing; rebuilt next cycle"})
            return False
        atomic_write(DELIVERY / ("published-%s.json" % candidate), json.dumps(
            {"generated_by": "government/integrator.py", "commit": candidate,
             "published_at_ns": time.time_ns(),
             "receipt_sha256": hashlib.sha256(receipt.read_bytes()).hexdigest()}, sort_keys=True) + "\n")
        git("fetch", "-q", "origin", "+refs/heads/main:refs/remotes/origin/main", check=False)
        git("merge", "--ff-only", carrier, check=False)
        append(DELIVERY / "landed.jsonl", {k: prelanding[k] for k in
               ("at", "branch", "head", "office", "reviewed_by", "candidate", "carrier", "suite", "enacts")})
        entry.update({"status": "landed", "reason": None, "candidate": candidate, "carrier": carrier,
                      "landed_at": now(), "log": None})
        log("landed %s (%s) as %s" % (p["branch"], p["office"], candidate[:12]))
        return True
    finally:
        git("worktree", "remove", "--force", str(wt), check=False)
        shutil.rmtree(str(wt), ignore_errors=True)


# ---------------------------------------------------------------- the pass

def run():
    if os.environ.get("VICHE_INTEGRATOR", "on") == "off":
        return 0
    ROOT.mkdir(parents=True, exist_ok=True)
    # Supervisor locking is not enough: agents may invoke integrator.py
    # directly. Shared ROOT/work must never have two concurrent writers.
    # A DIFFERENT file from the outer S6 run.lock avoids self-deadlock.
    with (ROOT / "internal.lock").open("a+") as lock:
        try:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            log("internal lock busy; another integration run owns worktree")
            return 0
        return run_locked()


def is_ancestor_head(head, other):
    """True iff head is a strict git ancestor of other. Defensive on failure."""
    if head == other:
        return False
    try:
        return git("merge-base", "--is-ancestor", head, other, check=False).returncode == 0
    except (GitError, OSError, subprocess.SubprocessError):
        return False


def contained_heads(ready):
    """Approved heads whose exact change is already contained in another
    approved, still-ready head. Landing the descendant first lets the single
    full-suite gate cover the whole chain; the ancestor then classifies as
    no_delta on a later pass and consumes no second suite.

    This is pure prioritization: it never marks a proposal terminal, never
    skips review or a suite, and only reorders attempts inside one pass. The
    descendant must itself be approved and ready; its own exact candidate is
    still built and verified by the normal Act 21/28 gate.
    """
    heads = list({p["head"] for p, _, _, _ in ready})
    return {h for h in heads if any(is_ancestor_head(h, o) for o in heads)}


def ready_priority_key(p, suite, contained, at):
    """Act 31 attempt order: aged full candidates, then records, then young
    full candidates (unchanged). Within a full-suite tier, a head already
    contained in an approved descendant is attempted *after* that descendant.

    This is a tiebreaker, not a new terminal state: if the descendant later
    fails or is refused it leaves `ready`, the ancestor is no longer marked
    contained, and it is attempted normally on the next pass. When the
    descendant lands, the ancestor's merge yields no tree delta and the
    existing no_delta check absorbs it -- so one full suite covers the chain.
    No review, suite or gate is waived; only ordering inside a pass changes.
    """
    subsumed = 1 if (suite != "tests/records-smoke.sh" and p["head"] in contained) else 0
    if suite != "tests/records-smoke.sh" and at - p["at"] >= FULL_SUITE_PRIORITY_AGE:
        return (0, subsumed, p["at"], p["branch"])
    if suite == "tests/records-smoke.sh":
        return (1, 0, p["at"], p["branch"])
    return (2, subsumed, p["at"], p["branch"])


def run_locked():
    try:
        fetch_origin("+refs/heads/main:refs/remotes/origin/main",
                     "+refs/heads/delivery/*:refs/remotes/origin/delivery/*")
    except GitError as error:
        log("fetch failed, nothing done: %s" % error)
        return 1
    base = git("rev-parse", "refs/remotes/origin/main")
    base, reconcile_note = reconcile_canonical(base)
    if reconcile_note == "reconciled":
        log("canonical main fast-forwarded origin/main to %s" % base[:12])
    elif reconcile_note:
        log("canonical reconciliation %s; preflight may still block this cycle" % reconcile_note)
    state = load(ROOT / "state.json", {})
    all_reviews = reviews()
    ready = []
    for p in proposals():
        key = "%s@%s" % (p["branch"], p["head"])
        entry = state.setdefault(key, {"status": "queued", "branch": p["branch"], "head": p["head"],
                                       "office": p["office"], "proposed_at": p["at"]})
        if entry["status"] in TERMINAL:
            continue
        current = git("rev-parse", "refs/remotes/origin/" + p["branch"], check=False)
        if current.returncode != 0 or current.stdout.strip() != p["head"]:
            entry.update({"status": "superseded", "reason": "the branch no longer points at this commit; propose again"})
            continue
        if now() - p["at"] > EXPIRE_SECONDS and entry["status"] != "approved":
            entry.update({"status": "expired", "reason": "not landed within 14 days; propose again if still wanted"})
            continue
        try:
            info = classify(base, p["head"])
        except GitError as error:
            entry.update({"status": "refused", "reason": "unreadable history: %s" % error})
            continue
        if not info["paths"]:
            entry.update({"status": "no_delta", "reason": "nothing to land"})
            continue
        if info["protected"]:
            entry.update({"status": "refused", "reason": "the Constitution is the Founder's: " + info["protected"]})
            continue
        review = None
        if not info["additive"] or info["laws"]:
            review = verdict_for(p, all_reviews)
            if review and review["verdict"] == "reject":
                entry.update({"status": "rejected", "reason": "%s: %s" % (review["office"], review.get("reason", ""))})
                continue
            if not review:
                commissioned = int(entry.get("review_commissioned_at", 0))
                agent = entry.get("reviewer_agent")
                due = (not agent or now() - commissioned > REVIEW_TIMEOUT or reviewer_finished(agent))
                if due and int(entry.get("review_attempts", 0)) >= REVIEW_ATTEMPTS:
                    entry.update({"status": "review_stalled",
                                  "reason": "no verdict after %d reviewer attempts" % REVIEW_ATTEMPTS})
                elif due:
                    entry["status"] = "awaiting_review"
                    commission_reviewer(p, base, entry)
                continue
        entry.update({"status": "approved", "reason": None,
                      "reviewed_by": review["office"] if review else None})
        ready.append((p, entry, review, suite_for(info["paths"])))
    # A newer proposal on the same branch replaces every older unfinished one.
    latest = {p["branch"]: p["head"] for p in proposals()}
    for entry in state.values():
        if (entry.get("status") not in TERMINAL and entry.get("branch") in latest
                and entry.get("head") != latest[entry["branch"]]):
            entry.update({"status": "superseded", "reason": "a newer commit was proposed on this branch"})
    # Short ready records should not wait behind several full-suite candidates.
    # A code proposal aged >= 1h gets first priority (oldest first); at most
    # one full candidate is attempted per pass, so the next pass can discover
    # newly arrived records rather than monopolizing the queue.
    # A newer approved delivery may already contain an older one's exact
    # change (a rebased/squashed descendant). Let the descendant take the
    # single full-suite slot of this pass; the ancestor is absorbed as no_delta
    # afterwards. This only reorders attempts and never skips review or a suite.
    contained = contained_heads(ready)

    def priority(item):
        p, _, _, suite = item
        return ready_priority_key(p, suite, contained, now())

    def persist():
        publish(state)
        atomic_write(ROOT / "state.json", json.dumps(state, sort_keys=True, indent=1) + "\n")

    persist()
    full_attempted = False
    for p, entry, review, suite in sorted(ready, key=priority):
        if entry.get("status") in TERMINAL:
            continue
        if suite != "tests/records-smoke.sh" and full_attempted:
            continue
        attempted = []
        try:
            land(p, entry, review, attempted)
        except (GitError, OSError, subprocess.SubprocessError) as error:
            entry.update({"status": "approved", "reason": "landing error, retried next cycle: %s" % error})
            log("landing %s failed: %s" % (p["branch"], error))
        # Only a candidate that actually reached the suite consumes the slot.
        # A preflight-blocked candidate leaves `attempted` empty, so the next
        # approved full-suite candidate is attempted in this same pass instead
        # of being starved for as long as the blocker remains.
        if attempted:
            full_attempted = True
        entry["updated_at"] = now()
        persist()  # wake an office as soon as its record lands, before a full suite
    for key, entry in state.items():
        if entry.get("status") in TERMINAL and entry.get("head"):
            review_wt = ROOT / "review" / entry["head"][:12]
            if review_wt.exists():
                git("worktree", "remove", "--force", str(review_wt), check=False)
    publish(state)
    atomic_write(ROOT / "state.json", json.dumps(state, sort_keys=True, indent=1) + "\n")
    return 0


def publish(state):
    queue = sorted(state.values(), key=lambda e: e.get("proposed_at", 0))
    atomic_write(DELIVERY / "queue.json", json.dumps(
        {"at": iso(now()), "entries": queue}, sort_keys=True, indent=1) + "\n")
    by_office = {}
    for e in queue:
        if e.get("_seen_status") != e["status"]:
            e["_seen_status"], e["status_since"] = e["status"], now()
        if e["status"] in TERMINAL and now() - int(e.get("status_since", 0)) > LANDED_VISIBLE:
            continue
        if e["status"] in ("superseded", "no_delta"):
            continue
        # Only state that should wake the office; no timestamps that change by themselves.
        by_office.setdefault(e["office"], []).append(
            {k: e.get(k) for k in ("branch", "head", "status", "reason", "candidate", "log", "reviewer_agent")})
    OFFICES.mkdir(parents=True, exist_ok=True)
    for path in OFFICES.glob("*.json"):
        if path.stem not in by_office:
            path.unlink()
    for office, entries in by_office.items():
        atomic_write(OFFICES / (office + ".json"), json.dumps(entries, sort_keys=True, indent=1) + "\n")


ADVICE = {
    "landed": "landed on main as {candidate}",
    "approved": "approved; landing ({reason})",
    "queued": "queued",
    "awaiting_review": "waiting for an independent reviewer",
    "reviewing": "under independent review by agent {reviewer_agent}",
    "review_stalled": "no reviewer verdict ({reason}); ask any other office to review it with government/propose-delivery.sh --review",
    "rejected": "REJECTED by {reason}. Fix it on your branch and propose again",
    "red": "RED: {reason}; log {log}. Fix it on your branch and propose again",
    "conflict": "CONFLICT: {reason}. Merge main into your branch and propose again",
    "refused": "REFUSED: {reason}",
    "expired": "expired: {reason}",
}


def office_brief(office):
    entries = load(OFFICES / (office + ".json"), [])
    if not entries:
        return ""
    lines = ["=== YOUR DELIVERIES (integration queue, Act 31) ==="]
    for e in entries:
        text = ADVICE.get(e.get("status"), e.get("status") or "?").format(
            **{k: (e.get(k) or "")[:300] if isinstance(e.get(k), str) else (e.get(k) or "") for k in
               ("candidate", "reason", "log", "reviewer_agent")})
        lines.append("- %s (%s): %s" % (e["branch"], (e.get("head") or "")[:12], text))
    lines.append("=== END YOUR DELIVERIES ===")
    return "\n".join(lines)


def main(argv):
    command = argv[0] if argv else "run"
    if command == "run":
        return run()
    if command == "status":
        print(json.dumps(load(DELIVERY / "queue.json", {}), sort_keys=True, indent=1))
        return 0
    if command == "office" and len(argv) == 2:
        brief = office_brief(argv[1])
        if brief:
            print(brief)
        return 0
    print("usage: integrator.py run | status | office OFFICE", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
