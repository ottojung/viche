#!/usr/bin/env python3
"""Act 31 slot accounting: a preflight-blocked candidate must not consume the
pass's single full-suite slot. Only a candidate that actually reaches the Act 21
suite may do so.

This is the regression for the 2026-11-29 queue starvation: integrator.py used
to set `full_attempted = True` before land(), so one candidate whose paths were
dirty in the canonical checkout re-consumed the single full-suite slot every
pass and starved every approved delivery behind it.

Hermetic: a throwaway git repo and monkeypatched verifier/preflight. No live
writer, no canonical file, no credential, no network.
"""
import importlib.util
import pathlib
import subprocess
import tempfile

repo = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location(
    "viche_integrator_slot_test", str(repo / "government" / "integrator.py"))
integrator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(integrator)


class ReachedSuite(Exception):
    """Raised by the stub verifier to record that a real suite was reached."""


def git(town, *args):
    return subprocess.run(["git", "-C", str(town)] + list(args),
                          capture_output=True, text=True, check=True).stdout.strip()


def make_repo(town):
    subprocess.run(["git", "init", "-q", "-b", "main", str(town)], check=True)
    git(town, "config", "user.email", "t@e.invalid")
    git(town, "config", "user.name", "T")
    (town / "government").mkdir()
    (town / "government" / "x.py").write_text("base\n")
    (town / "records").mkdir()
    git(town, "add", "-A")
    git(town, "commit", "-qm", "base")
    base = git(town, "rev-parse", "HEAD")
    git(town, "update-ref", "refs/remotes/origin/main", base)
    git(town, "checkout", "-qb", "delivery/test")
    (town / "government" / "x.py").write_text("changed\n")
    git(town, "add", "-A")
    git(town, "commit", "-qm", "change")
    return base, git(town, "rev-parse", "HEAD")


def call_land(town, root, base, head, blocked):
    """Run land() with a stubbed verifier; return (attempted, entry, reached)."""
    proposal = {"branch": "delivery/test", "head": head, "office": "test"}
    entry = {}
    attempted = []
    integrator.TOWN = town
    integrator.ROOT = root
    integrator.DELIVERY = root / "delivery"
    integrator.fetch_origin = lambda *a, **k: None
    integrator.canonical_preflight = (
        (lambda b, t: "edited canonical file would be overwritten: government/x.py")
        if blocked else (lambda b, t: None))
    integrator.verify_suite = lambda *a, **k: (_ for _ in ()).throw(ReachedSuite())
    reached = False
    try:
        integrator.land(proposal, entry, None, attempted)
    except ReachedSuite:
        reached = True
    return attempted, entry, reached


with tempfile.TemporaryDirectory() as td:
    root = pathlib.Path(td)
    town = root / "town"
    base, head = make_repo(town)

    # 1. Preflight block: land() stops before the suite and reports no attempt.
    attempted, entry, reached = call_land(town, root, base, head, blocked=True)
    assert not attempted, "a preflight-blocked candidate must not consume the slot: %r" % attempted
    assert not reached, "verifier must not run when preflight blocks"
    assert str(entry.get("reason") or "").startswith("waiting: "), entry

    # 2. Clean preflight: the candidate reaches the suite and reports exactly
    #    one attempt, so run_locked() consumes the slot.
    attempted, entry, reached = call_land(town, root, base, head, blocked=False)
    assert reached, "a clean full-suite candidate must reach the verifier"
    assert len(attempted) == 1 and attempted[0], "expected one real suite attempt: %r" % attempted

    # 3. A records-only change has its own lane and never consumes the full slot.
    git(town, "checkout", "-q", base)
    git(town, "branch", "-q", "-D", "delivery/test")
    git(town, "checkout", "-qb", "delivery/test")
    (town / "records" / "note.md").write_text("additive record\n")
    git(town, "add", "-A")
    git(town, "commit", "-qm", "record")
    rec_head = git(town, "rev-parse", "HEAD")
    attempted, entry, reached = call_land(town, root, base, rec_head, blocked=False)
    assert reached, "records-smoke still runs its own verifier"
    assert not attempted, "records-smoke must not consume the full-suite slot: %r" % attempted

print("integrator slot consumption: preflight block does not starve the queue")
