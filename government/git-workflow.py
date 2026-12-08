#!/usr/bin/env python3
"""Git workflow: signed commits and a non-mutating delivery inventory.

One invocation-safe tool: Git author, committer and signer are always Otto Jung,
supplied through GIT_AUTHOR_*/GIT_COMMITTER_* and `git -c` rather than a shared
repository config (linked worktrees share that config and racing writers corrupt
each other).  Each commit is made with `git commit -S`, and its identity,
signature and final Co-authored-by trailers are verified before the tool exits.

Co-authors are accepted only as explicit, validated `--contributor 'Name <email>'`
values from the caller.  No identity is inferred from Git config, board labels,
agent prompts or file content.  With no declaration the actual producer is the
deterministic workflow itself, recorded as WORKFLOW.  Existing trailers can be
supplied with `--existing FILE` so squash/merge/correction style flows preserve
them.  Synthetic fixture repositories may set VICHE_COMMIT_FIXTURE=1; that is a
test-only escape hatch and never applies to a real delivery commit.
"""
import argparse
import concurrent.futures
import json
from pathlib import Path
from datetime import datetime, timezone
import os
import re
import subprocess
import sys
import tempfile

AUTHOR_NAME = "Otto Jung"
AUTHOR_EMAIL = "otto.jung@vauplace.com"
SIGNING_KEY = "08AF2726387BD4A4C87DF1821BEDDF96D7B1BA2B!"
WORKFLOW = "Viche Commit Workflow <commits@viche.local>"
GOOD_SIGNATURES = {"G", "U"}

_IDENT_RE = re.compile(
    r"^([^<>\r\n\t]{1,80}) <([A-Za-z0-9][A-Za-z0-9._%+-]*@"
    r"[A-Za-z0-9][A-Za-z0-9.-]*\.[A-Za-z]{2,})>$")
_TRAILER_RE = re.compile(r"^Co-authored-by:\s*(.+)$", re.IGNORECASE)


class AttributionError(ValueError):
    pass


def validate(value):
    if not isinstance(value, str) or len(value) > 200:
        raise AttributionError("contributor identity is not a bounded string")
    match = _IDENT_RE.fullmatch(value.strip())
    if not match:
        raise AttributionError("contributor must be 'Name <email>': %r" % value[:120])
    name, email = match.group(1).strip(), match.group(2)
    if not name or email.lower() == AUTHOR_EMAIL.lower() or \
            name.lower() == AUTHOR_NAME.lower():
        raise AttributionError("the shared signing identity is not a co-author")
    return name + " <" + email + ">"


def validated(values=(), existing=()):
    out, seen = [], set()
    for value in list(existing) + list(values or ()):
        ident = validate(value)
        email = ident.rsplit("<", 1)[1].rstrip(">").lower()
        if email not in seen:
            seen.add(email)
            out.append(ident)
    if len(out) > 8:
        raise AttributionError("too many co-authors")
    return out


def expected(values=(), existing=()):
    return validated(values, existing) or [validate(WORKFLOW)]


def parse(message):
    found = []
    for line in (message or "").splitlines():
        match = _TRAILER_RE.match(line.strip())
        if match:
            found.append(validate(match.group(1)))
    return validated(found)


def build(subject, values=(), existing_message=None):
    if not isinstance(subject, str) or not subject.strip() or \
            "\n" in subject.strip() or "\r" in subject:
        raise AttributionError("commit subject must be a single clean line")
    prior = parse(existing_message) if existing_message else ()
    lines = [subject.strip()] + [""] + [
        "Co-authored-by: " + ident for ident in expected(values, prior)]
    return "\n".join(lines) + "\n"


def git(repo, args, env=None, check=True):
    p = subprocess.run(["git", "-C", repo] + list(args), env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       text=True, timeout=120)
    if check and p.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (args[0], p.stderr.strip()[:600]))
    return p


def verify(repo, sha, idents):
    fmt = git(repo, ["log", "-1", "--format=" +
                     "%G?%n%GF%n%an%n%ae%n%cn%n%ce", sha]).stdout.splitlines()
    if len(fmt) != 6 or fmt[0] not in GOOD_SIGNATURES:
        raise RuntimeError("commit is not good-signed: %r" % fmt[:2])
    if fmt[1].upper() != SIGNING_KEY.rstrip("!").upper():
        raise RuntimeError("wrong signing subkey: " + fmt[1])
    if fmt[2:4] != [AUTHOR_NAME, AUTHOR_EMAIL]:
        raise RuntimeError("wrong author: %r" % fmt[2:4])
    if fmt[4:6] != [AUTHOR_NAME, AUTHOR_EMAIL]:
        raise RuntimeError("wrong committer: %r" % fmt[4:6])
    body = git(repo, ["log", "-1", "--format=%B", sha]).stdout
    if parse(body) != list(idents):
        raise RuntimeError("commit co-author trailers were not preserved")
    if git(repo, ["verify-commit", sha], check=False).returncode != 0:
        raise RuntimeError("git verify-commit failed")


DENIED_EXTRA = {"-m", "--message", "-c", "--no-verify", "--no-gpg-sign",
                "--gpg-sign", "-S", "--signoff"}


def commit(repo, subject, contributors, extra, fixture=False, no_verify=False,
           existing_message=None):
    extra = list(extra or [])
    # Never let caller-supplied extras replace the pinned identity/signing
    # settings or discard trailers from an amended commit.
    for token in extra:
        if token in DENIED_EXTRA or token.startswith("-c") or \
                token.startswith("--gpg-sign"):
            raise AttributionError("unsafe commit extra: %s" % token)
    if "--amend" in extra:
        if existing_message is None:
            existing_message = git(repo, ["log", "-1", "--format=%B"],
                                 check=False).stdout
    idents = expected(contributors, parse(existing_message) if existing_message else ())
    message = build(subject, contributors, existing_message)
    env = dict(os.environ,
               GIT_AUTHOR_NAME=AUTHOR_NAME, GIT_AUTHOR_EMAIL=AUTHOR_EMAIL,
               GIT_COMMITTER_NAME=AUTHOR_NAME, GIT_COMMITTER_EMAIL=AUTHOR_EMAIL)
    if fixture:
        args = ["-c", "commit.gpgsign=false"]
        commit_args = ["commit", "--no-gpg-sign"]
        print("commit-identity: fixture mode, signing disabled and unverified",
              file=sys.stderr)
    else:
        args = ["-c", "user.signingkey=" + SIGNING_KEY,
                "-c", "commit.gpgsign=true"]
        commit_args = ["commit", "-S"]
    if no_verify:
        commit_args.append("--no-verify")
    fd, path = tempfile.mkstemp(prefix="viche-commit-message-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(message)
        git(repo, args + commit_args + ["-F", path] + extra, env=env)
    finally:
        os.unlink(path)
    sha = git(repo, ["rev-parse", "HEAD"]).stdout.strip()
    if not fixture:
        verify(repo, sha, idents)
    print(sha)
    return sha


def identity_main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("commit", "message", "verify"):
        p = sub.add_parser(name)
        if name in ("commit", "message"):
            p.add_argument("--subject", required=True)
            p.add_argument("--contributor", action="append", default=[])
        else:
            p.add_argument("--contributor", action="append", default=[])
        if name in ("commit", "verify"):
            p.add_argument("--repo", required=True)
        if name == "message":
            p.add_argument("--existing")
        if name == "verify":
            p.add_argument("--commit", dest="sha", required=True)
        if name == "commit":
            p.add_argument("--no-verify", action="store_true")
            p.add_argument("extra", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    try:
        if args.cmd == "message":
            existing = None
            if args.existing:
                with open(args.existing, encoding="utf-8") as f:
                    existing = f.read()
            sys.stdout.write(build(args.subject, args.contributor, existing))
        elif args.cmd == "commit":
            extra = list(args.extra)
            if extra and extra[0] == "--":
                extra = extra[1:]
            fixture = os.environ.get("VICHE_COMMIT_FIXTURE") == "1"
            commit(args.repo, args.subject, args.contributor, extra, fixture,
                   no_verify=args.no_verify)
        else:
            verify(args.repo, args.sha, expected(args.contributor))
    except (AttributionError, RuntimeError, OSError) as exc:
        print("commit-identity: " + str(exc), file=sys.stderr)
        return 1
    return 0



def _int_env(name, default, low, high):
    """Read a bounded integer knob; bad values fall back to the safe default."""
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return default
    return max(low, min(value, high))


# The Executive cycle wrapper allows 300s for all read-only scans. Bound the
# worker pool so backend load and memory stay predictable as worktrees grow.
WORKERS = _int_env("VICHE_DELIVERY_WORKERS", 8, 1, 16)


def inventory_git(path, *args, required=True):
    proc = subprocess.run(
        ["git", "-C", str(path), *args],
        text=True, capture_output=True, check=False,
    )
    if proc.returncode and required:
        raise RuntimeError(f"git {' '.join(args)} in {path}: {proc.stderr.strip()}")
    return proc.stdout.strip() if proc.returncode == 0 else None


def classify(paths):
    files = [p for p in paths if p != "AGENTS.md"]
    if not files:
        return "policy-only"
    if any(p == "government/LAWS.md" or p.startswith("records/ballots/")
           or p.startswith("records/bills/") for p in files):
        return "legislative-review"
    if any(p.startswith(("government/", "tests/", "constitution/", "deploy/", ".github/"))
           for p in files):
        return "code-review"
    if all(p.startswith("records/") for p in files):
        return "records-review"
    return "mixed-review"


def _inspect(path):
    """Inspect one worktree; return an entry or None. Pure and order-independent."""
    branch = inventory_git(path, "symbolic-ref", "-q", "--short", "HEAD", required=False)
    if branch is None:
        return None
    counts = inventory_git(path, "rev-list", "--left-right", "--count",
                 "refs/remotes/origin/main...HEAD")
    behind, ahead = [int(v) for v in counts.split()]
    if ahead == 0:
        return None
    files = inventory_git(path, "diff", "--name-only", "refs/remotes/origin/main...HEAD").splitlines()
    if not files:
        return None
    category = classify(files)
    if category == "policy-only":
        return None
    dirty = inventory_git(path, "status", "--porcelain", "--untracked-files=normal").splitlines()
    remote = f"refs/remotes/origin/{branch}"
    published_sha = inventory_git(path, "rev-parse", "--verify", remote, required=False)
    unpublished = int(inventory_git(path, "rev-list", "--count", f"{remote}..HEAD")) if published_sha else ahead
    return {
        "branch": branch,
        "worktree": str(path),
        "head": inventory_git(path, "rev-parse", "HEAD"),
        "ahead_main": ahead,
        "behind_main": behind,
        "files": files,
        "category": category,
        "dirty": dirty,
        "unpublished_commits": unpublished,
        "needs": (
            "parliamentary authority and ballot audit before enactment"
            if category == "legislative-review" else
            "independent review and exact-commit full suite"
            if category in ("code-review", "mixed-review") else
            "independent records review and exact-commit records smoke"
        ),
    }


def collect(repo, seats):
    repo = Path(repo).resolve()
    seats = Path(seats).resolve()
    head = inventory_git(repo, "rev-parse", "refs/remotes/origin/main")
    paths = []
    for item in inventory_git(repo, "worktree", "list", "--porcelain").splitlines():
        if not item.startswith("worktree "):
            continue
        path = Path(item[len("worktree "):]).resolve()
        if path == seats or seats not in path.parents:
            continue
        paths.append(path)

    entries = []
    if paths:
        workers = min(WORKERS, len(paths))
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            futures = [pool.submit(_inspect, path) for path in paths]
            # Iterate in submission order so output and first-failure semantics
            # stay deterministic regardless of thread completion order.
            for future in futures:
                entry = future.result()
                if entry is not None:
                    entries.append(entry)

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "canonical": head,
        "candidate_count": len(entries),
        "candidates": sorted(entries, key=lambda x: (bool(x["dirty"]), x["category"], -x["ahead_main"], x["branch"])),
        "caveat": "Inventory is not proof of deliverability or legislative authority; no automatic merge permission.",
    }


def inventory_main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=os.environ.get("VICHE_TOWN_ROOT", "/var/lib/lubko/wd/viche"))
    parser.add_argument("--seats", default=os.environ.get("VICHE_SEATS_ROOT", "/var/lib/lubko/wd/viche-seats"))
    parser.add_argument("--brief", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = collect(args.repo, args.seats)
    except (OSError, RuntimeError, ValueError) as e:
        print(f"delivery-inventory: {e}", file=sys.stderr)
        return 1
    if not args.brief:
        print(json.dumps(result, indent=2))
    else:
        for item in result["candidates"]:
            status = ("dirty" if item["dirty"] else "clean")
            if item["unpublished_commits"]:
                status += f", unpublished={item['unpublished_commits']}"
            print(f"{item['category']} | {status} | ahead={item['ahead_main']} | {item['branch']}")
        print("Review, exact-commit verification and legal authority remain prerequisites.")
    return 0



if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "inventory":
        sys.exit(inventory_main(sys.argv[2:]))
    sys.exit(identity_main(sys.argv[1:]))
