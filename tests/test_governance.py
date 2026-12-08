#!/usr/bin/env python3
"""Governance regressions: exact delivery, independent audit and Founder digest.
Each command runs an independent case or unittest group.
"""
import sys
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
from unittest.mock import patch
import tempfile
import unittest

def test_descendant_priority():
    """Act 31 queue: a newer approved descendant must take the single full-suite
    slot of a pass ahead of the older approved ancestors it already contains.

    This is pure ordering, not a gate waiver: the descendant's exact merged
    candidate still gets the normal Act 21/28 suite and its own review; when it
    lands the ancestor's merge has no tree delta and is absorbed as no_delta.
    If the descendant later fails or is refused it leaves `ready`, so the ancestor
    is no longer marked contained and is attempted normally on a later pass.
    """
    import importlib.util
    import pathlib
    import subprocess
    import sys
    import tempfile

    repo = pathlib.Path(__file__).resolve().parent.parent
    module_path = repo / "government" / "integrator.py"
    spec = importlib.util.spec_from_file_location("viche_integrator_desc_test", str(module_path))
    integrator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(integrator)

    NOW = 1_800_000_000
    AGED = NOW - integrator.FULL_SUITE_PRIORITY_AGE - 60
    FULL = "tests/run-all.sh"
    RECORDS = "tests/records-smoke.sh"


    def prop(head, when, branch="b", suite=FULL):
        return {"head": head, "at": when, "branch": branch}, None, None, suite


    # 1. Pure ordering: aged descendant before equally-old contained ancestors.
    olds = ["a" * 40, "b" * 40, "c" * 40, "d" * 40]
    contained = set(olds[:3])          # third is the newest coherent combination
    ready = [prop(h, AGED + i, "d%d" % i) for i, h in enumerate(olds)]
    key = lambda item: integrator.ready_priority_key(item[0], item[3], contained, NOW)
    ordered = sorted(ready, key=key)
    # The descendant tip is not contained and sorts first; the contained ancestors
    # follow it even though they were proposed earlier.
    assert ordered[0][3] == FULL and ordered[0][0]["head"] == "d" * 40, ordered[0]
    assert all(k[0]["head"] in contained for k in ordered[1:]), ordered

    # 2. Records still precede young full candidates and are not reordered.
    assert key(prop("a" * 40, NOW - 60, suite=RECORDS)) < key(prop("a" * 40, NOW - 60))
    # Aged full candidates still precede records.
    assert key(prop("a" * 40, AGED)) < key(prop("a" * 40, AGED, suite=RECORDS))

    # 3. A contained head never becomes terminal here; removing the descendant
    # from `ready` restores its original priority (no starvation).
    assert integrator.ready_priority_key(prop("a" * 40, AGED)[0], FULL, contained, NOW)[1] == 1
    assert integrator.ready_priority_key(prop("a" * 40, AGED)[0], FULL, set(), NOW)[1] == 0

    # 4. contained_heads uses real git ancestry and is defensive on failure.
    integrator.contained_heads(ready)  # pure path does not mutate its input
    with tempfile.TemporaryDirectory() as td:
        town = pathlib.Path(td)
        subprocess.run(["git", "init", "-q", "-b", "main", str(town)], check=True)
        subprocess.run(["git", "-C", str(town), "config", "user.email", "t@e.invalid"], check=True)
        subprocess.run(["git", "-C", str(town), "config", "user.name", "T"], check=True)

        def commit(name):
            (town / name).write_text(name + "\n")
            subprocess.run(["git", "-C", str(town), "add", "-A"], check=True)
            subprocess.run(["git", "-C", str(town), "commit", "-qm", name], check=True)
            return subprocess.run(["git", "-C", str(town), "rev-parse", "HEAD"],
                                  capture_output=True, text=True, check=True).stdout.strip()

        a = commit("a")
        b = commit("b")
        c = commit("c")
        old_town = integrator.TOWN
        integrator.TOWN = town
        try:
            assert integrator.is_ancestor_head(a, c) is True
            assert integrator.is_ancestor_head(c, a) is False
            assert integrator.is_ancestor_head(a, a) is False
            chain = [prop(h, AGED, "b%d" % i) for i, h in enumerate((a, b, c))]
            got = integrator.contained_heads(chain)
            assert got == {a, b}, got
            # A descendant that is not approved/ready cannot mark ancestors contained.
            assert integrator.contained_heads([prop(a, AGED, "ancestor")]) == set()
        finally:
            integrator.TOWN = old_town

    print("integrator descendant priority: coherent tip first, no starvation, real ancestry verified")

def test_fetch_retry():
    """Hermetic regression for bounded retry of the integrator's checked fetch.

    A transient DNS/SSH fault must not abort a whole integration pass on the first
    failed fetch. The retry is read-only and idempotent; exhaustion must still fail
    closed. No live git command, queue state or writer is touched: integrator.py is
    imported with private roots and every git/time call is stubbed.
    """
    import importlib.util
    import inspect
    import os
    import pathlib
    import tempfile
    import time as real_time

    here = pathlib.Path(__file__).resolve().parent
    repo = here.parent
    module_path = repo / "government" / "integrator.py"

    tmp = tempfile.mkdtemp(prefix="viche-integrator-fetch-test-")
    os.environ["VICHE_TOWN_ROOT"] = tmp
    os.environ["VICHE_STATE_ROOT"] = os.path.join(tmp, "state")
    os.environ["VICHE_INTEGRATOR_NO_REVIEWER"] = "1"

    spec = importlib.util.spec_from_file_location("viche_integrator_fetch_test", str(module_path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    # The retry budget is deliberately small and finite.
    assert 1 <= mod.FETCH_ATTEMPTS <= 3, mod.FETCH_ATTEMPTS
    assert 0 <= mod.FETCH_RETRY_DELAY_SECONDS <= 5, mod.FETCH_RETRY_DELAY_SECONDS
    assert (mod.FETCH_ATTEMPTS - 1) * mod.FETCH_RETRY_DELAY_SECONDS <= 10


    class FakeTime:
        def __init__(self):
            self.delays = []

        def sleep(self, seconds):
            self.delays.append(seconds)

        def time(self):
            return real_time.time()


    clock = FakeTime()
    mod.time = clock
    calls = []


    def ok_git(*args, **kwargs):
        calls.append((args, kwargs))
        return "ok"


    mod.git = ok_git

    # 1. A healthy fetch is untouched: one call, no backoff.
    calls.clear()
    clock.delays.clear()
    ref = "+refs/heads/main:refs/remotes/origin/main"
    assert mod.fetch_origin(ref) == "ok"
    assert calls == [(("fetch", "-q", "origin", ref), {})], calls
    assert clock.delays == [], clock.delays

    # 2. A transient DNS outage is retried with bounded backoff, then succeeds.
    calls.clear()
    clock.delays.clear()
    attempts = [0]


    def flaky_git(*args, **kwargs):
        calls.append((args, kwargs))
        attempts[0] += 1
        if attempts[0] < mod.FETCH_ATTEMPTS:
            raise mod.GitError("git fetch: Could not resolve hostname github.com")
        return "ok"


    mod.git = flaky_git
    assert mod.fetch_origin(ref) == "ok"
    assert len(calls) == mod.FETCH_ATTEMPTS, calls
    assert clock.delays == [mod.FETCH_RETRY_DELAY_SECONDS * i
                            for i in range(1, mod.FETCH_ATTEMPTS)], clock.delays

    # 3. Exhaustion still fails closed with the original GitError.
    calls.clear()
    clock.delays.clear()


    def always_fail(*args, **kwargs):
        calls.append((args, kwargs))
        raise mod.GitError("git fetch: still down")


    mod.git = always_fail
    try:
        mod.fetch_origin(ref)
        raise AssertionError("expected GitError after the retry budget")
    except mod.GitError:
        pass
    assert len(calls) == mod.FETCH_ATTEMPTS, calls
    assert len(clock.delays) == mod.FETCH_ATTEMPTS - 1, clock.delays

    # 4. The pass-level fetch uses the helper and returns 1 (nothing done) when it
    #    cannot recover. This is the exact failure the repair targets.
    mod.git = ok_git
    seen = []


    def dead_helper(*refs):
        seen.append(refs)
        raise mod.GitError("git fetch: resolver still down")


    mod.fetch_origin = dead_helper
    assert mod.run_locked() == 1
    assert len(seen) == 1, seen
    assert seen[0] == (ref, "+refs/heads/delivery/*:refs/remotes/origin/delivery/*"), seen

    # 5. Both checked call sites route through the helper; no checked git fetch
    #    remains in them. Best-effort fetches elsewhere are intentionally untouched.
    for fn in (mod.land, mod.run_locked):
        source = inspect.getsource(fn)
        assert "fetch_origin(" in source, fn.__name__
        for line in source.splitlines():
            if 'git("fetch"' in line:
                assert "check=False" in line, (fn.__name__, line)

    print("integrator fetch retry: hermetic regression OK")

def test_slot_consumption():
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

def test_suite_bound_default():
    """The default Act 21 suite bound must fit a legitimate suite under host load.

    On 2026-11-26 four valid candidates failed closed at the old 900 s bound while
    the box ran at load 15-17 with concurrent research, and each needed a wasteful
    fresh-slug re-proposal. Act 21 §1 may rerun a red suite, so the bound must allow
    two full passes yet stay finite and well below the outer `timeout 7200` wrapper.

    The literal default is read from source so an operator's VICHE_SUITE_TIMEOUT
    override cannot make this invariant check spuriously fail.
    """
    import pathlib
    import re

    repo = pathlib.Path(__file__).resolve().parent.parent
    src = (repo / "government" / "integrator.py").read_text()
    match = re.search(
        r'os\.environ\.get\(\s*"VICHE_SUITE_TIMEOUT"\s*,\s*"(\d+)"\s*\)', src)
    assert match, "no VICHE_SUITE_TIMEOUT default found in integrator.py"
    default = int(match.group(1))
    assert 900 < default < 7200, (
        "default suite bound %ds must exceed the old 900 s bound (host load) "
        "and stay below the 7200 s integrator wrapper" % default)

    print("integrator suite default bound: %ds (load-tolerant, bounded below wrapper)" % default)

def test_suite_timeout():
    """Hermetic regression for a hung Act 21 suite.

    A real hanging verifier (a shell with a child holding the same output pipes)
    must be bounded, must fail the candidate closed, and must leave no orphaned
    test tree. A completing verifier must be unaffected. No git command, queue
    state or live writer is touched: the verifier is a private temp script.

    A mocked TimeoutExpired is deliberately NOT used: on this box's Python 3.12
    subprocess.run() raises TimeoutExpired without a .process attribute, so a
    fake that only raises hides whether the whole process group was terminated.
    """
    import importlib.util
    import os
    import pathlib
    import subprocess
    import tempfile
    import time

    here = pathlib.Path(__file__).resolve().parent
    repo = here.parent
    module_path = repo / "government" / "integrator.py"

    # Isolate module-level paths from the live Town before importing.
    tmp = tempfile.mkdtemp(prefix="viche-integrator-timeout-test-")
    os.environ["VICHE_TOWN_ROOT"] = tmp
    os.environ["VICHE_STATE_ROOT"] = os.path.join(tmp, "state")
    os.environ["VICHE_SUITE_TIMEOUT"] = "1"

    spec = importlib.util.spec_from_file_location("viche_integrator_timeout_test", str(module_path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    # The bound is read at import: it must be positive and finite.
    assert 0 < mod.SUITE_TIMEOUT_SECONDS < 60, mod.SUITE_TIMEOUT_SECONDS

    worktree = pathlib.Path(tmp)
    gov = worktree / "government"
    gov.mkdir(exist_ok=True)
    script = gov / "suite-status.sh"
    logs = worktree / "logs"
    logs.mkdir(exist_ok=True)
    child_file = worktree / "child.pid"
    os.environ["RS_TEST_CHILD_PID_FILE"] = str(child_file)


    def alive(pid):
        try:
            os.kill(pid, 0)
        except (ProcessLookupError, PermissionError):
            return False
        return True


    def child_pid():
        try:
            return int(child_file.read_text().strip())
        except (OSError, ValueError):
            return None


    def reap_child():
        pid = child_pid()
        if pid and alive(pid):
            try:
                os.kill(pid, 9)
            except ProcessLookupError:
                pass


    try:
        # The hung verifier spawns a child that inherits the pipes, then hangs.
        # Both must be gone when verify_suite returns.
        script.write_text(
            "#!/bin/sh\n"
            "sleep 30 & echo $! > \"$RS_TEST_CHILD_PID_FILE\"\n"
            "sleep 30\n")
        entry = {}
        started = time.monotonic()
        result = mod.verify_suite(worktree, "candidate123", "tests/run-all.sh", logs, entry)
        elapsed = time.monotonic() - started
        assert result is None, "a hung suite must return None (failure to the caller)"
        assert elapsed < 20, "verifier wait must be bounded, took %.1fs" % elapsed
        assert entry.get("status") == "red", "a hung suite must fail closed: %r" % (entry,)
        reason = entry.get("reason", "")
        assert "failed closed" in reason and "Act 21 gate intact" in reason, reason
        assert entry.get("log") is None

        pid = child_pid()
        assert pid, "hung verifier never spawned its child"
        deadline = time.monotonic() + 3
        while alive(pid) and time.monotonic() < deadline:
            time.sleep(0.05)
        assert not alive(pid), "hung child was orphaned (pid %d)" % pid

        # GNU timeout normally starts a distinct PGID, still inside the
        # verifier session. The old killpg(leader) leaked these processes.
        script.write_text(
            "#!/bin/sh\n"
            "timeout 30 sh -c 'echo $$ > \"$RS_TEST_CHILD_PID_FILE\"; exec sleep 30' >/dev/null 2>&1 &\n"
            "sleep 30\n")
        child_file.unlink(missing_ok=True)
        result3 = mod.verify_suite(worktree, "candidate789", "tests/run-all.sh", logs, {})
        assert result3 is None
        pid = child_pid()
        assert pid, "nested timeout never spawned its child"
        deadline = time.monotonic() + 3
        while alive(pid) and time.monotonic() < deadline:
            time.sleep(0.05)
        assert not alive(pid), "nested timeout child leaked (pid %d)" % pid

        # A normal, completed verification returns a result and leaves the entry
        # untouched (so the existing green/red handling downstream still applies).
        script.write_text("#!/bin/sh\necho green\nexit 0\n")
        entry2 = {}
        result2 = mod.verify_suite(worktree, "candidate456", "tests/records-smoke.sh", logs, entry2)
        assert result2 is not None and result2.returncode == 0, (result2,)
        assert "green" in (result2.stdout or ""), result2
        assert entry2 == {}, "a completed suite must not mutate the entry: %r" % (entry2,)
        # Even green suites can launch a redirected background resource scan.
        script.write_text(
            "#!/bin/sh\n"
            "timeout 30 sh -c 'echo $$ > \"$RS_TEST_CHILD_PID_FILE\"; exec sleep 30' >/dev/null 2>&1 &\n"
            "while [ ! -s \"$RS_TEST_CHILD_PID_FILE\" ]; do sleep 0.01; done\n"
            "echo green\n")
        child_file.unlink(missing_ok=True)
        result4 = mod.verify_suite(worktree, "candidate101", "tests/records-smoke.sh", logs, {})
        assert result4 is not None and result4.returncode == 0
        pid = child_pid()
        assert pid
        deadline = time.monotonic() + 3
        while alive(pid) and time.monotonic() < deadline:
            time.sleep(0.05)
        assert not alive(pid), "successful verifier leaked child (pid %d)" % pid

        # Fixture lifecycle: the verifier gets a private TMPDIR and every mktemp
        # fixture under it is removed both on completion and after a SIGKILL
        # timeout, when the smoke test's own EXIT trap cannot possibly run.
        fixture_path = worktree / "fixture.path"
        os.environ["RS_TEST_FIXTURE_PATH"] = str(fixture_path)
        script.write_text(
            "#!/bin/sh\n"
            "d=$(mktemp -d \"$TMPDIR/fixture.XXXXXX\")\n"
            "printf '%s\\n' \"$d\" > \"$RS_TEST_FIXTURE_PATH\"\n"
            "echo green\n")
        result5 = mod.verify_suite(worktree, "candidate202", "tests/records-smoke.sh", logs, {})
        assert result5 is not None and result5.returncode == 0
        fixture = pathlib.Path(fixture_path.read_text().strip())
        assert fixture.parent != pathlib.Path("/tmp"), "verifier TMPDIR was not isolated"
        assert not fixture.exists(), "completed suite left a TMPDIR fixture: %s" % fixture

        fixture_path.unlink(missing_ok=True)
        script.write_text(
            "#!/bin/sh\n"
            "d=$(mktemp -d \"$TMPDIR/fixture.XXXXXX\")\n"
            "printf '%s\\n' \"$d\" > \"$RS_TEST_FIXTURE_PATH\"\n"
            "sleep 30\n")
        result6 = mod.verify_suite(worktree, "candidate303", "tests/run-all.sh", logs, {})
        assert result6 is None
        fixture = pathlib.Path(fixture_path.read_text().strip())
        assert not fixture.exists(), "timed-out suite left a TMPDIR fixture: %s" % fixture
    finally:
        reap_child()

    print("integrator suite timeout: hung verifier bounded, failed closed, no orphan; fixtures reaped on completion and timeout; green suite unaffected")


# Act 27 exact audit-marker acceptance.
SCRIPT = Path(__file__).resolve().parents[1] / "government/audit-accountability.py"
SPEC = importlib.util.spec_from_file_location("audit_accountability", SCRIPT)
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)
CASE = "7750b56b775ed8959a"
TOKEN = "a" * 32


class ConsolidatedTrailTests(unittest.TestCase):
    def test_exact_case_selection_and_shared_append(self):
        import concurrent.futures
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            town, state = root / "town", root / "state"
            folder = town / "records/oversight/corrections"
            folder.mkdir(parents=True)
            (state / "oversight/random").mkdir(parents=True)
            first, second = "a" * 18, "b" * 18
            ledger = folder / "ledger.jsonl"
            original = ('{ "case_id": "' + first + '", "correction": true }\n').encode()
            ledger.write_bytes(original)
            with patch.dict(os.environ, {"VICHE_TOWN_ROOT": str(town), "VICHE_STATE_ROOT": str(state)}):
                def append(i):
                    ident = first if i % 2 else second
                    audit.append_correction(ident, {"case_id": ident, "correction": True, "ordinal": i})
                with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
                    list(pool.map(append, range(30)))
                raw = ledger.read_bytes()
                self.assertTrue(raw.startswith(original))
                self.assertEqual(len(audit.correction_trail(first)), 16)
                self.assertEqual(len(audit.correction_trail(second)), 15)
                self.assertEqual({r["ordinal"] for r in map(json.loads, raw.splitlines()[1:])}, set(range(30)))
                (folder / (first + ".jsonl")).write_bytes(original)
                with self.assertRaisesRegex(ValueError, "coexist"):
                    audit.correction_trail(first)
                (folder / (first + ".jsonl")).unlink()
                with ledger.open("ab") as out:
                    out.write(b"invalid\n")
                with self.assertRaises(ValueError):
                    audit.correction_trail(first)

    def test_historical_registry_is_not_current_dispatch_authority(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            town, state = root / "town", root / "state"
            folder = town / "records/oversight"
            folder.mkdir(parents=True)
            state.mkdir()
            subprocess.run(["git", "init", "-q", str(town)], check=True)
            path = folder / "audit-cycle-identities.tsv"
            path.write_text("100\t" + TOKEN + "\n")
            subprocess.run(["git", "-C", str(town), "add", "."], check=True)
            subprocess.run(["git", "-C", str(town), "-c", "user.name=Fixture", "-c",
                            "user.email=fixture@example.invalid", "commit", "-qm", "floor"], check=True)
            with patch.dict(os.environ, {"VICHE_TOWN_ROOT": str(town), "VICHE_STATE_ROOT": str(state)}):
                self.assertTrue(audit.cycle_registered(TOKEN))
                self.assertEqual(audit.current_cycle_token(), "")
                (state / "oversight").mkdir()
                (state / "oversight/audit-cycle-identities.tsv").write_text("101\t" + TOKEN + "\n")
                self.assertFalse(audit.cycle_registered(TOKEN))


class LegacyMarkerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.town = self.root / "town"
        self.state = self.root / "state/oversight"
        (self.town / "records/oversight/corrections").mkdir(parents=True)
        self.state.mkdir(parents=True)
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.town)], check=True)
        self.env = {**os.environ, "VICHE_TOWN_ROOT": str(self.town),
                    "VICHE_STATE_ROOT": str(self.root / "state")}

    def tearDown(self):
        self.tmp.cleanup()

    def commit(self, path):
        subprocess.run(["git", "-C", str(self.town), "add", str(path.relative_to(self.town))], check=True)
        subprocess.run(["git", "-C", str(self.town), "-c", "user.name=Fixture", "-c",
                        "user.email=fixture@example.invalid", "commit", "-qm", "fixture"], check=True)

    def fixture(self, marker=True, review=True, bad_hash=False, post=False, registry="valid", twice=False):
        path = self.town / f"records/oversight/corrections/{CASE}.jsonl"
        legacy_rows = [
            {"at": 1792738483, "case_id": CASE, "correction": True,
             "confirmed": False, "verdict": "finding", "cycle_id": None},
            {"at": 1792738485, "case_id": CASE, "correction": True,
             "confirmed": True, "verdict": "finding", "cycle_id": None},
            {"at": 1792741896, "case_id": CASE, "correction": True,
             "confirmed": False, "verdict": "not_assigned", "cycle_id": None},
        ]
        raw = b"".join((json.dumps(row, sort_keys=True) + "\n").encode()
                       for row in legacy_rows)
        path.write_bytes(raw)
        self.commit(path)
        self.legacy_raw = raw
        # Act 27 hashes every exact JSONL row byte sequence at its introducing
        # commit, including each line terminator.
        # The closed Act 27 allowlist is anchored at this introducing commit.
        self.source_commit = "2c6d695298b855f1aebf42f3a972f2007eed31f8"
        rows = []
        for position, raw_row in enumerate(raw.splitlines(keepends=True), 1):
            digest = hashlib.sha256(raw_row).hexdigest()
            rows.append({"position": position, "introducing_commit": self.source_commit,
                         "sha256_row_bytes_including_LF": "0" * 64 if bad_hash and position == 1 else digest})
        appended = []
        if marker:
            m = {"type": "legacy_no_identity", "rows": rows,
                 "signature": {"filing_office": "judiciary", "officer": "c1e00008"},
                 "statement": "These rows predate the anchor rule; no cycle identity exists or is asserted."}
            with path.open("ab") as f:
                f.write((json.dumps(m, sort_keys=True) + "\n").encode())
            self.commit(path)
            self.marker_commit = subprocess.check_output(
                ["git", "-C", str(self.town), "rev-parse", "HEAD"], text=True).strip()
            if review:
                review_path = self.town / "records/reviews/CLERK-ACT27-LEGACY-MARKER-INDEPENDENT-REVIEW-20261120.md"
                review_path.parent.mkdir(parents=True, exist_ok=True)
                review_path.write_text(
                    "# Clerk independent review\n\n"
                    "Reviewer: Clerk `c1a00001`\n"
                    f"marker commit `{self.marker_commit}`\n"
                    "**APPROVE the narrow marker-integrity review.**\n"
                    "The Clerk independently derives hashes from introducing-commit Git blobs.\n"
                    "The source review is performed by a different office from the Judiciary filer.\n"
                    "Hashing includes each row's trailing LF, as specified.\n"
                    "markers remain ineffective until the Executive implements Act 27 §6\n"
                    + "\n".join(item["sha256_row_bytes_including_LF"] for item in rows) + "\n")
                self.commit(review_path)
        if post:
            appended.append({"case_id": CASE, "correction": True, "confirmed": False,
                             "at": 1795000000, "verdict": "finding"})
        else:
            correction = {"case_id": CASE, "correction": True, "confirmed": False,
                          "at": 1795000000, "verdict": "finding", "cycle_id": TOKEN}
            appended.append(correction)
            appended.append(dict(correction, confirmed=True))
            if twice:
                appended.append(dict(correction))
        with path.open("ab") as f:
            for row in appended:
                f.write((json.dumps(row, sort_keys=True) + "\n").encode())
        self.commit(path)
        registry_path = self.state / "audit-cycle-identities.tsv"
        if registry != "absent":
            registry_path.write_text(f"1795000000\t{TOKEN}\n" if registry == "valid" else
                "truncated\n" if registry == "truncated" else f"1795000000\t{'b'*32}\n")

    def check(self, succeeds):
        old = os.environ.copy()
        os.environ.update(self.env)
        try:
            original = audit.subprocess.run
            def run(args, **kwargs):
                if (len(args) > 4 and args[0] == "git" and args[3] == "show" and
                        args[-1].startswith(self.source_commit + ":")):
                    return subprocess.CompletedProcess(args, 0, stdout=self.legacy_raw, stderr=b"")
                return original(args, **kwargs)
            with patch.object(audit.subprocess, "run", side_effect=run):
                self._check(succeeds)
        finally:
            os.environ.clear()
            os.environ.update(old)

    def _check(self, succeeds):
        if succeeds:
            self.assertIsNotNone(audit.committed_confirmed_correction(CASE))
            self.assertEqual(audit.used_cycle_tokens({}, CASE), {TOKEN})
        else:
            with self.assertRaises(ValueError):
                audit.committed_confirmed_correction(CASE)

    def test_i_effective_marker_allows_one_token_cycle(self):
        self.fixture(); self.check(True)

    def test_ii_second_same_cycle_correction_rejected(self):
        self.fixture(twice=True); self.check(False)

    def test_iii_hash_mismatch_rejected(self):
        self.fixture(bad_hash=True); self.check(False)

    def test_iv_unmarked_legacy_rejected(self):
        self.fixture(marker=False); self.check(False)

    def test_v_post_commencement_tokenless_row_rejected(self):
        self.fixture(post=True); self.check(False)

    def test_vi_missing_independent_review_rejected(self):
        self.fixture(review=False); self.check(False)

    def test_vii_registry_absent_truncated_and_mismatched_rejected(self):
        for state in ("absent", "truncated", "mismatched"):
            with self.subTest(state=state):
                self.setUp()
                self.fixture(registry=state)
                self.check(False)
                self.tearDown()



# Founder digest rendering.
def test_digest_needs_supersession():
    import importlib.util
    import os
    import pathlib
    import sys

    root = pathlib.Path(os.environ.get("VICHE_TOWN_ROOT", ".")).resolve()
    spec = importlib.util.spec_from_file_location("daily_digest", root / "government" / "founder-incidents.py")
    digest = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(digest)

    NOW = 1795850000
    TS_NEW = "2026-11-28T08:00:00Z"
    TS_OLD = "2026-11-27T08:00:00Z"


    def msg(body, when=TS_NEW, author="Ministry of Economy", mid=None):
        return {"author": author, "createdAt": when, "body": body, "id": mid}


    def line_with(messages):
        digest.townhall_needs_messages = lambda now: messages
        digest.not_operating_needs = lambda now: []  # hermetic: never read the board here
        return digest.line_needs(NOW, True)


    # 1. Supersession: the newest reading of a volatile topic replaces older ones.
    new_disk = "disk state is short (86% used, 31.9 GiB free) after the Janitor pipeline ran; free space on this box"
    old_disk = "disk state is critical (87.1% used, 28.6 GiB free, full in about 18 h); free space on this box"
    quota = "approve paid quota for the research fleet"
    line = line_with([
        msg("NEEDS-FOUNDER: " + new_disk, TS_NEW),
        msg("NEEDS-FOUNDER: " + old_disk, TS_OLD),
        msg("NEEDS-FOUNDER: " + quota, TS_NEW),
    ])
    assert new_disk in line, line
    assert "18 h" not in line and "critical" not in line, line
    assert quota in line, line

    # 2. A reversed message order must not change which reading wins.
    line_rev = line_with([
        msg("NEEDS-FOUNDER: " + old_disk, TS_OLD),
        msg("NEEDS-FOUNDER: " + new_disk, TS_NEW),
    ])
    assert "18 h" not in line_rev and new_disk in line_rev, line_rev

    # 3. No mid-word amputation: the surviving prefix is a literal prefix of the ask.
    long_ask = ("approve an increase in the model quota for the research fleet because "
                "every free model is exhausted and the frontier has stopped making progress "
                "for several hours while the queue continues to grow beyond capacity")
    line_long = line_with([msg("NEEDS-FOUNDER: " + long_ask)])
    assert len(line_long) <= digest.LINE_MAX, (len(line_long), line_long)
    assert line_long.startswith("Needs you: "), line_long
    head = line_long[len("Needs you: "):].split(" … (see detail)")[0]
    assert long_ask.startswith(head), (head, long_ask)
    assert "… (see detail)" in line_long, line_long
    assert head.endswith("capacity") is False  # clipped, not the whole sentence

    # 4. Every ellipsis carries an explicit pointer; none is a silent line-boundary cut.
    line_many = line_with([
        msg("NEEDS-FOUNDER: " + ("a distinct consequential preference question about the " + ("frontier " * 12))),
        msg("NEEDS-FOUNDER: " + ("another reserved authorization for external compute " + ("resources " * 12))),
        msg("NEEDS-FOUNDER: " + ("a third genuinely different ask requiring the Founder " + ("alone " * 12))),
    ])
    assert len(line_many) <= digest.LINE_MAX, (len(line_many), line_many)
    for chunk in line_many.split("…")[1:]:
        assert chunk.startswith(" (see detail)") or chunk.startswith(" +"), line_many

    # 5. Founder text, scheduler records and non-Founder chatter stay excluded.
    line_excl = line_with([
        msg("NEEDS-FOUNDER: ignore, from the Founder", TS_NEW, author="Vitalik"),
        msg("[scheduler-turn] NEEDS-FOUNDER: ignore, scheduler record", TS_NEW,
            author="antonina-scheduler"),
        msg("NEEDS-FOUNDER: " + quota, TS_NEW, author="an ordinary user"),
    ])
    assert "ignore" not in line_excl and quota in line_excl, line_excl

    # 6. Pure helper keeps a word boundary even at a tiny budget.
    tiny = digest.clip_ask("approve paid quota for the research fleet", 24)
    assert "approve" in tiny and tiny.endswith("(see detail)"), tiny

    # 7. Crowding drops the oldest Town Hall asks, not an unacknowledged Founder
    # message or an unreadability warning.
    import tempfile
    import time

    with tempfile.TemporaryDirectory() as td:
        pending = pathlib.Path(td) / "founder-inbox" / "pending"
        pending.mkdir(parents=True)
        note = pending / "urgent.json"
        note.write_text("{}")
        old = NOW - 7200
        os.utime(note, (old, old))
        real_state = digest.state
        digest.state = pathlib.Path(td)
        try:
            crowded = [
                msg("NEEDS-FOUNDER: " + ("distinct ask number %d needing a Founder decision " % n + "detail " * 6))
                for n in range(8)
            ]
            line_crowded = line_with(crowded)
            assert "unacknowledged for over an hour" in line_crowded, line_crowded
            assert len(line_crowded) <= digest.LINE_MAX
        finally:
            digest.state = real_state

    print("Digest needs-you supersession test passed")


CASES = {
    'descendant-priority': test_descendant_priority,
    'digest-needs-supersession': test_digest_needs_supersession,
    'fetch-retry': test_fetch_retry,
    'slot-consumption': test_slot_consumption,
    'suite-bound-default': test_suite_bound_default,
    'suite-timeout': test_suite_timeout,
}

if __name__ == "__main__":
    if sys.argv[1:] == ["audit"]:
        unittest.main(argv=[sys.argv[0], "ConsolidatedTrailTests", "LegacyMarkerTests"], verbosity=2)
    if len(sys.argv) != 2 or sys.argv[1] not in CASES:
        raise SystemExit("usage: test_governance.py audit| {" + "|".join(CASES) + "}")
    CASES[sys.argv[1]]()
