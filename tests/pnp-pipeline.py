#!/usr/bin/env python3
"""Offline, mocked acceptance tests for the PnP subsystem.

No real desk claim, Git push or upstream PR is made here; real external
effects are exercised only after these tests are green.
"""
import hashlib
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
TMP_DIR = tempfile.TemporaryDirectory(prefix="pnp-tests-")
TMP = TMP_DIR.name
TEST_ROOT = os.path.join(TMP, "state")

from missions.pnp import config, desk, gitctl, github, publish, reconcile, state, validate  # noqa: E402

def setUpModule():
    # Called after all modules were imported, before this module's tests.
    sys.path.insert(0, os.path.dirname(__file__))
    import pnp_test_scope
    scope = pnp_test_scope.enter(TEST_ROOT)
    unittest.addModuleCleanup(scope.close)


GAP = "L-meta-582"
PATH = "lean/PEqualNP/Outside/L_meta_582.lean"
MODULE = "PEqualNP.Outside.L_meta_582"
STATEMENT = "1 + 1 = 2"
SHA = "a" * 40
GOOD = """import Mathlib

namespace PEqualNP.Outside.L_meta_582
lemma helper : 1 = 1 := rfl
end PEqualNP.Outside.L_meta_582

theorem PEqualNP.Outside.L_meta_582 : 1 + 1 = 2 := by
  norm_num
"""


def gap_meta():
    return {"id": GAP, "file": PATH, "module": MODULE,
            "statement": STATEMENT, "imports": []}


def new_state(status="CANDIDATE_READY", **extra):
    fields = dict(state="CANDIDATE_READY", statement=STATEMENT,
                  module=MODULE, path=PATH, imports=[],
                  lease="lease-1", lease_expires_at=time.time() + 1200,
                  lease_beat_at=time.time(),
                  candidate_digest=hashlib.sha256(GOOD.encode()).hexdigest())
    fields.update(extra)
    fields["state"] = status
    return state.create(GAP, **fields)


def candidate_file(content=GOOD):
    p = os.path.join(TMP, "candidate.lean")
    with open(p, "w", encoding="utf-8") as f:
        f.write(content)
    return p


class TestLiteralMatrixWitness(unittest.TestCase):
    def check(self, bound=1, rows="0x1, 0x0", codes="(false,0,2)", out=4):
        statement = ("∃ C : PEqualNP.CircuitLowerBounds.Circuit, "
            "PEqualNP.MetaComplexity.FanInTwo C ∧ C.size ≤ " + str(bound) +
            " ∧ PEqualNP.Represents.Represents (fun u v : Fin 2 => "
            "(([" + rows + "] : List ℕ).getD u.val 0).testBit v.val) C")
        aux = MODULE + "_aux"
        source = f"""import Mathlib
import PEqualNP.Defs
namespace {aux}
open PEqualNP.CircuitLowerBounds PEqualNP.MetaComplexity
def asGate (t : Bool × Nat × Nat) : Gate :=
  ⟨if t.1 then .or else .and, [t.2.1,t.2.2]⟩
def codes : List (Bool × Nat × Nat) := [{codes}]
def circuit : Circuit := ⟨codes.map asGate, {out}⟩
lemma fan : FanInTwo circuit := by
  intro g hg
  obtain ⟨⟨b,i,j⟩, _, rfl⟩ := List.mem_map.mp (show g ∈ codes.map asGate from hg)
  cases b <;> simp [asGate]
end {aux}
theorem {MODULE} : {statement} := by
  refine ⟨{aux}.circuit, {aux}.fan, by decide +kernel, by decide +kernel⟩
"""
        meta = dict(gap_meta(), statement=statement, imports=["PEqualNP.Defs"])
        return validate.validate(meta,source.encode())

    def test_correct_literal_passes(self):
        self.assertEqual(len(self.check()),64)

    def test_overbound_fails_before_publication(self):
        with self.assertRaisesRegex(validate.InvalidCandidate,"1 gates, bound 0"):
            self.check(bound=0)

    def test_incorrect_truth_table_fails(self):
        with self.assertRaisesRegex(validate.InvalidCandidate,"one-hot truth table"):
            self.check(rows="0x0, 0x1")
        with self.assertRaisesRegex(validate.InvalidCandidate,"one-hot truth table"):
            self.check(codes="(true,0,2)")

    def test_unknown_expression_remains_ordinary_validation(self):
        self.assertEqual(len(self.check(codes="(false,0,2), (true,4,4)",out=5,bound=2)),64)
        self.assertEqual(len(self.check(codes="(false,0,2 + 0)")),64)


class TestGitRunCwd(unittest.TestCase):
    def test_remote_only_git_uses_durable_cwd_when_unspecified(self):
        # A deleted launcher worktree must not break `git ls-remote`, which
        # resolves its repository from the process cwd even for a remote URL.
        captured = {}

        class FakeResult:
            returncode = 0
            stdout = ""
            stderr = ""

        def fake_run(argv, cwd=None, **kw):
            captured["cwd"] = cwd
            return FakeResult()

        from missions.pnp import mirror
        with mock.patch.object(mirror, "command", fake_run):
            gitctl.run(["git", "ls-remote", "--heads", "url", "refs/heads/x"])
        self.assertEqual(captured["cwd"], config.CACHE_DIR)
        self.assertTrue(os.path.isdir(config.CACHE_DIR))

    def test_explicit_cwd_is_respected(self):
        captured = {}

        class FakeResult:
            returncode = 0
            stdout = ""
            stderr = ""

        def fake_run(argv, cwd=None, **kw):
            captured["cwd"] = cwd
            return FakeResult()

        from missions.pnp import mirror
        with mock.patch.object(mirror, "command", fake_run):
            gitctl.run(["git", "rev-parse", "HEAD"], cwd="/example/worktree")
        self.assertEqual(captured["cwd"], "/example/worktree")


class FakeDesk:
    def __init__(self, beat=200):
        self.beat_status = beat
        self.beats = []
        self.releases = []

    def docs(self, refresh=False):
        return "join.txt"

    def status(self):
        return {"open_gaps": 1, "gaps": [{"id": GAP}]}

    def beat(self, lease):
        self.beats.append(lease)
        return self.beat_status

    def release(self, lease, reason, program=None):
        self.releases.append((lease, reason))
        return {}


class FakeGit:
    def __init__(self, remote=None, build_ok=True):
        self.remote = remote
        self.build_ok = build_ok
        self.calls = []

    def ensure_mirror(self):
        return "base1"

    def fresh_worktree(self, gid, base, branch):
        self.calls.append(("worktree", gid, branch))
        return os.path.join(TMP, "wt")

    def pin_candidate(self, wt, path, data):
        self.calls.append(("pin", path))

    def build(self, wt, module, statement, runner=None):
        return self.build_ok, "ok" if self.build_ok else "boom"

    def signed_commit(self, wt, base, message, signer=None, correction=False,
                      contributors=None, existing_message=None):
        self.calls.append(("commit", message, contributors))
        return SHA

    def coauthors_of(self, sha, worktree=None):
        return []

    def remote_branch_sha(self, branch):
        return self.remote

    def push_branch(self, branch, pusher=None):
        self.calls.append(("push", branch))
        return SHA

    def all_new_commits_signed(self, wt, base):
        return True

    def new_commits(self, wt, base):
        return [SHA]


class FakeGH:
    def __init__(self, verified=True, existing=None):
        self.verified = verified
        self.existing = existing
        self.created = 0

    def identity(self):
        return "renamed-contributor"

    def repository_id(self, name):
        return config.UPSTREAM_ID if name in ("old-owner/proofs", "new-owner/proofs") else 999

    def commit_verification(self, sha):
        return {"sha": sha, "verified": self.verified,
                "name": config.AUTHOR_NAME, "email": config.AUTHOR_EMAIL}

    def pr_exists_for(self, branch, gap, api=None):
        return self.existing

    def create_pr(self, branch, gap, lease=None):
        self.created += 1
        return "123"

    def validate_created(self, number, sha, path, expected_commits=None):
        return {"url": "https://example.test/pr/123"}, []


def fresh(gap=GAP):
    """Isolate each test's state directory."""
    assert config.STATE_ROOT == TEST_ROOT, "PnP fixture escaped test scope"
    state_path = state.state_path(gap)
    if os.path.exists(state_path):
        os.unlink(state_path)
    d = state.gap_dir(gap)
    events = state.events_path(gap)
    if os.path.exists(events):
        os.unlink(events)


class TestBuildDiagnostic(unittest.TestCase):
    def test_early_error_survives_many_trailing_warnings(self):
        import io
        data=(b"warning: before\nerror: PEqualNP/Outside/V_meta_42.lean:17:3: unknown identifier\n  badName\n"
              + b"warning: ignored linter diagnostic\n"*1000 + b"error: build failed\n")
        proof_error,log=gitctl.build_diagnostic(io.BytesIO(data),True)
        self.assertTrue(proof_error)
        self.assertIn("unknown identifier",log)
        self.assertIn("badName",log)
        self.assertNotIn("ignored linter",log)
        self.assertLessEqual(len(log),2000)
    def test_interruption_not_proof_error(self):
        import io
        proof_error,log=gitctl.build_diagnostic(io.BytesIO(b"error: process killed\n"),True)
        self.assertFalse(proof_error);self.assertIn("killed",log)
    def test_success_keeps_tail(self):
        import io
        proof_error,log=gitctl.build_diagnostic(io.BytesIO(b"x"*20000+b"Build completed successfully"),False)
        self.assertFalse(proof_error);self.assertTrue(log.endswith("Build completed successfully"))
        self.assertLessEqual(len(log),2000)


class TestValidate(unittest.TestCase):
    def test_comment_scan_matches_legacy(self):
        import random
        def old(text):
            out=[];i=0;block=False
            while i<len(text):
                if block:
                    if text.startswith("-}",i):
                        block=False;i+=2;continue
                    out.append("\n" if text[i]=="\n" else " ");i+=1;continue
                if text.startswith("{-",i):
                    block=True;i+=2;continue
                if text.startswith("--",i):
                    while i<len(text) and text[i]!="\n":i+=1
                    continue
                out.append(text[i]);i+=1
            if block:raise validate.InvalidCandidate("unterminated block comment")
            return "".join(out)
        rng=random.Random(113)
        words=["a","{-","-}","--","\n","\r","λ"," ","/-","-/","-", "sorry"]
        for _ in range(10000):
            text="".join(rng.choice(words) for _ in range(rng.randrange(40)))
            try:
                expected=old(text)
            except validate.InvalidCandidate:
                with self.assertRaisesRegex(validate.InvalidCandidate,"unterminated"):
                    validate.strip_comments(text)
            else:
                self.assertEqual(validate.strip_comments(text),expected)

    def test_combined_banned_scan_preserves_first_rejection(self):
        for bad,why in [
            (GOOD+"\n-- sorry macro\n","banned word macro in comment"),
            (GOOD.replace("norm_num","by run_tac macro"),"forbidden declaration: macro"),
            (GOOD+"\n-- native_decide initialize\n","banned word initialize in comment"),
        ]:
            with self.assertRaisesRegex(validate.InvalidCandidate,why):
                validate.validate(gap_meta(),bad.encode())

    def test_good_candidate(self):
        self.assertEqual(len(validate.validate(gap_meta(), GOOD.encode())), 64)

    def test_rejections(self):
        bad = {
            "sorry": GOOD.replace("norm_num", "sorry"),
            "axiom": "axiom foo : 1 = 2\n" + GOOD,
            "native_decide": GOOD.replace("norm_num", "native_decide"),
            "hash": GOOD + "\n#eval 1\n",
            "quotes": GOOD.replace("1 = 1 := rfl", '1 = 1 := by exact "x"'),
            "wrong statement": GOOD.replace("1 + 1 = 2", "1 + 1 = 3"),
            "extra theorem": GOOD + "\ntheorem other : True := by trivial\n",
            "bad import": GOOD.replace("import Mathlib", "import Mathlib\nimport Evil"),
            "bad option": GOOD.replace("theorem", "set_option pp.all true in\ntheorem"),
            "bad namespace": GOOD.replace("namespace PEqualNP.Outside.L_meta_582",
                                           "namespace Other"),
        }
        for name, content in bad.items():
            with self.subTest(name=name):
                with self.assertRaises(validate.InvalidCandidate):
                    validate.validate(gap_meta(), content.encode())

    def test_narrow_imports_and_nested_namespace(self):
        src = GOOD.replace("import Mathlib", "import Mathlib.Tactic.NormNum")
        src = src.replace("lemma helper", "namespace Inner\nlemma helper").replace(
            "end "+MODULE, "end Inner\nend "+MODULE)
        self.assertEqual(len(validate.validate(gap_meta(),src.encode())),64)
        for bad in (
            src.replace("namespace Inner","namespace _root_.Other"),
            src.replace("end Inner","end Wrong"),
            src.replace("namespace Inner\n",""),
            src.replace("import Mathlib.Tactic.NormNum","import Evil"),
            src.replace("namespace "+MODULE,"namespace Other"),
        ):
            with self.assertRaises(validate.InvalidCandidate):
                validate.validate(gap_meta(),bad.encode())

    def test_noncomputable_section_scope(self):
        for section,end in (("noncomputable section","end"),
                            ("noncomputable section core","end core")):
            src=GOOD.replace("lemma helper",section+"\nlemma helper").replace(
                "end "+MODULE,end+"\nend "+MODULE)
            self.assertEqual(len(validate.validate(gap_meta(),src.encode())),64)
            for bad in (
                src.replace(end+"\nend "+MODULE,"end Wrong\nend "+MODULE),
                src.replace(section+"\n",""),
                src.replace(end+"\nend "+MODULE,"end "+MODULE),
                src.replace("lemma helper","axiom evil : False\nlemma helper"),
                src+"\nnoncomputable section\n",
                "import Mathlib\n"+section+"\n"+src.split("\n",1)[1],
            ):
                with self.assertRaises(validate.InvalidCandidate):
                    validate.validate(gap_meta(),bad.encode())

    def test_size_and_encoding(self):
        with self.assertRaises(validate.InvalidCandidate):
            validate.validate(gap_meta(), GOOD.encode() + b"x" * (513 * 1024))
        with self.assertRaises(validate.InvalidCandidate):
            validate.validate(gap_meta(), b"import Mathlib\n\xff")

    def test_bad_gap_id(self):
        m = gap_meta()
        m["id"] = "not a gap; rm -rf /"
        with self.assertRaises(validate.InvalidCandidate):
            validate.validate(m, GOOD.encode())


class TestState(unittest.TestCase):
    def setUp(self):
        fresh()

    def test_transitions_events_and_intent(self):
        new_state()
        self.assertEqual(state.load(GAP)["state"], "CANDIDATE_READY")
        state.intent(GAP, "push", {"sha": SHA})
        self.assertEqual(state.load(GAP)["intent"]["what"], "push")
        state.clear_intent(GAP)
        self.assertIsNone(state.load(GAP)["intent"])
        state.transition(GAP, "LOCAL_CHECKED")
        state.transition(GAP, "SIGNED", commit_sha=SHA)
        with self.assertRaises(ValueError):
            state.transition(GAP, "RESEARCHING")
        with open(state.events_path(GAP), encoding="utf-8") as f:
            kinds = [__import__("json").loads(l)["kind"] for l in f]
        self.assertIn("state", kinds)
        self.assertIn("update", kinds)

    def test_reacquire_rejects_active_states(self):
        new_state("LEASED")
        with self.assertRaises(ValueError):
            state.reacquire(GAP, lease="fresh")


class TestPublish(unittest.TestCase):
    def setUp(self):
        fresh()
        self.file = candidate_file()

    def test_success(self):
        new_state()
        d, g, h = FakeDesk(), FakeGit(), FakeGH()
        r = publish.publish(GAP, self.file, desk=d, git=g, gh=h)
        self.assertEqual(r["pr"], 123)
        self.assertEqual(state.load(GAP)["state"], "PR_OPEN")
        self.assertEqual(h.created, 1)
        self.assertEqual(d.releases, [("lease-1", "submitted")])
        self.assertIn(("push", config.branch_for(GAP)), g.calls)

    def test_restart_after_push_does_not_duplicate(self):
        new_state("PUSHED", commit_sha=SHA, base_sha="base1",
                  branch=config.branch_for(GAP))
        d, g, h = FakeDesk(), FakeGit(remote=SHA), FakeGH(existing="123")
        r = publish.publish(GAP, self.file, desk=d, git=g, gh=h)
        self.assertEqual(r["pr"], 123)
        self.assertEqual(h.created, 0)
        self.assertNotIn(("push", config.branch_for(GAP)), g.calls)

    def test_push_timeout_recovers_same_signed_candidate(self):
        import subprocess
        for landed in (False, True):
            with self.subTest(landed=landed):
                fresh()
                new_state()
                g, h, d = FakeGit(), FakeGH(), FakeDesk()
                def interrupted(branch, pusher=None):
                    g.calls.append(("push", branch))
                    if landed:
                        g.remote = SHA
                    raise subprocess.TimeoutExpired(["git", "push"], 90)
                with mock.patch.object(g, "push_branch", side_effect=interrupted):
                    with self.assertRaises(publish.StopPublish):
                        publish.publish(GAP, self.file, desk=d, git=g, gh=h)
                r = state.load(GAP)
                self.assertEqual(r["state"], "SIGNED")
                self.assertEqual(r["commit_sha"], SHA)
                self.assertEqual(r["intent"]["what"], "push")
                self.assertEqual(h.created, 0)
                publish.publish(GAP, self.file, desk=d, git=g, gh=h)
                self.assertEqual(state.load(GAP)["state"], "PR_OPEN")
                self.assertEqual(h.created, 1)
                self.assertEqual(sum(c[0] == "commit" for c in g.calls), 1)
                self.assertEqual(sum(c[0] == "push" for c in g.calls), 1 if landed else 2)

    def test_retry_push_checks_lease_and_remote_identity(self):
        for remote, beat in ((None, 410), ("b"*40, 200)):
            with self.subTest(remote=remote):
                fresh()
                new_state("SIGNED", commit_sha=SHA, base_sha="base1",
                          branch=config.branch_for(GAP))
                d, g, h = FakeDesk(beat=beat), FakeGit(remote=remote), FakeGH()
                with self.assertRaises(publish.StopPublish):
                    publish.publish(GAP, self.file, desk=d, git=g, gh=h)
                self.assertEqual(state.load(GAP)["state"], "FAULT")
                self.assertFalse(any(c[0] == "push" for c in g.calls))
                self.assertEqual(h.created, 0)

    def test_pr_creation_network_error_keeps_recoverable_push(self):
        class Outage(FakeGH):
            def create_pr(self, branch, gap, lease=None):
                raise RuntimeError("temporary GitHub outage")
        new_state()
        g = FakeGit()
        gh = Outage()
        with self.assertRaises(publish.StopPublish):
            publish.publish(GAP, candidate_file(), desk=FakeDesk(),
                            git=g, gh=gh)
        rec = state.load(GAP)
        self.assertEqual(rec["state"], "PUSHED")
        self.assertIsNone(rec["pr_number"])
        self.assertEqual(rec["commit_sha"], SHA)

    def test_existing_pr_is_reused(self):
        new_state("LOCAL_CHECKED")
        g, h = FakeGit(remote=SHA), FakeGH(existing="77")
        r = publish.publish(GAP, self.file, desk=FakeDesk(), git=g, gh=h)
        self.assertEqual(r["pr"], 77)
        self.assertEqual(h.created, 0)

    def test_compilation_not_a_publication_gate(self):
        new_state()
        g, h = FakeGit(build_ok=False), FakeGH()
        with mock.patch.object(g, "build", side_effect=AssertionError("pre-PR build")):
            r = publish.publish(GAP, self.file, desk=FakeDesk(), git=g, gh=h)
        self.assertEqual(r["pr"], 123)
        self.assertEqual(state.load(GAP)["local_check_status"], "pending")
        self.assertEqual(state.load(GAP)["state"], "PR_OPEN")

    def test_exact_evidence_skips_postcheck(self):
        from missions.pnp import evidence
        rec = new_state()
        state.update(GAP, build_evidence={
            "lease": rec["lease"], "base": "base1", "digest": rec["candidate_digest"],
            "module": MODULE, "path": PATH, "statement": STATEMENT, "imports": []})
        self.assertTrue(evidence.matching(state.load(GAP), rec["candidate_digest"], "base1"))
        self.assertFalse(evidence.matching(state.load(GAP), "changed", "base1"))
        self.assertFalse(evidence.matching(state.load(GAP), rec["candidate_digest"], "base2"))
        publish.publish(GAP, self.file, desk=FakeDesk(), git=FakeGit(), gh=FakeGH())
        self.assertEqual(state.load(GAP)["local_check_status"], "passed")

    def test_bad_candidate_stops_before_git(self):
        new_state()
        g = FakeGit()
        with self.assertRaises(publish.StopPublish):
            publish.publish(GAP, candidate_file(GOOD.replace("norm_num", "sorry")),
                            desk=FakeDesk(), git=g, gh=FakeGH())
        self.assertNotIn(("push", config.branch_for(GAP)), g.calls)
        self.assertEqual(state.load(GAP)["state"], "RESEARCHING")

    def test_lease_410_stops(self):
        new_state()
        with self.assertRaises(publish.StopPublish):
            publish.publish(GAP, self.file, desk=FakeDesk(beat=410),
                            git=FakeGit(), gh=FakeGH())
        self.assertEqual(state.load(GAP)["state"], "STALE")

    def test_failed_local_check_can_queue_same_pr_correction(self):
        from missions.pnp import jobs
        new_state("PR_OPEN", local_check_status="failed", pr_number=123,
                  pr_url="u", commit_sha=SHA)
        corrected = candidate_file(GOOD.replace("norm_num", "decide"))
        with mock.patch.object(jobs, "launch") as launch:
            jobs.submit(GAP, corrected)
            launch.assert_called_once()
        rec = state.load(GAP)
        self.assertEqual(rec["state"], "REJECTED")
        self.assertEqual(rec["pr_number"], 123)
        self.assertEqual(rec["queued_lease"], "lease-1")

    def test_correction_uses_same_pr_and_can_resume(self):
        new_state("REJECTED", pr_number=123, pr_url="u", commit_sha=SHA,
                  base_sha="base1", branch=config.branch_for(GAP))
        new_sha = "b" * 40
        class CorrectionGit(FakeGit):
            def pin_candidate(self, wt, path, data, correction=False):
                self.calls.append(("pin", correction))
            def signed_commit(self, wt, base, message, signer=None, correction=False,
                              contributors=None, existing_message=None):
                self.calls.append(("commit", correction))
                return new_sha
            def new_commits(self, wt, base):
                return [SHA, new_sha]
            def push_branch(self, branch, pusher=None):
                self.remote = new_sha
                return new_sha
        g = CorrectionGit(remote=SHA)
        h = FakeGH()
        h.get_pr = lambda n: {"state": "open", "head_sha": g.remote}
        h.commit_verification = lambda sha: {"sha": sha, "verified": True,
            "name": config.AUTHOR_NAME, "email": config.AUTHOR_EMAIL}
        h.validate_created = lambda n, sha, path, expected_commits=None: (
            {"url": "u"}, [] if expected_commits == [SHA, new_sha] else ["wrong range"])
        d = FakeDesk()
        r = publish.publish(GAP, candidate_file(GOOD.replace("norm_num", "decide")),
                            desk=d, git=g, gh=h)
        self.assertEqual(r["pr"], 123)
        self.assertEqual(h.created, 0)
        self.assertEqual(d.releases, [])
        self.assertEqual(state.load(GAP)["commit_sha"], new_sha)
        self.assertEqual(state.load(GAP)["local_check_status"], "pending")

    def test_fast_correction_uses_no_checkout_and_same_pr(self):
        new_state("REJECTED", pr_number=123, pr_url="u", commit_sha=SHA,
                  base_sha="base1", branch=config.branch_for(GAP))
        new_sha = "c" * 40
        class FastCorrectionGit(FakeGit):
            def fresh_worktree(self, *args):
                raise AssertionError("correction must not materialize a worktree")
            def prepare_unpublished_ref(self, branch, previous):
                self.calls.append(("recover-unpublished", branch, previous))
                return previous
            def fast_signed_commit(self, base, branch, path, data, message,
                                   contributors=None, correction_from=None):
                self.calls.append(("fast", correction_from, contributors))
                return new_sha
            def all_new_commits_signed(self, wt, base, head="HEAD"):
                self.calls.append(("signed-range", wt, head))
                return True
            def new_commits(self, wt, base, head="HEAD"):
                self.calls.append(("range", wt, head))
                return [SHA, new_sha]
            def push_branch(self, branch, pusher=None):
                self.remote = new_sha
                return new_sha
        g = FastCorrectionGit(remote=SHA)
        h = FakeGH()
        h.get_pr = lambda n: {"state": "open", "head_sha": g.remote}
        h.commit_verification = lambda sha: {"sha": sha, "verified": True,
            "name": config.AUTHOR_NAME, "email": config.AUTHOR_EMAIL}
        h.validate_created = lambda n, sha, path, expected_commits=None: (
            {"url": "u"}, [] if expected_commits == [SHA, new_sha] else ["wrong range"])
        r = publish.publish(GAP, candidate_file(GOOD.replace("norm_num", "decide")),
                            desk=FakeDesk(), git=g, gh=h)
        self.assertEqual(r["pr"], 123)
        self.assertIn(("recover-unpublished", config.branch_for(GAP), SHA), g.calls)
        self.assertLess(g.calls.index(("recover-unpublished", config.branch_for(GAP), SHA)),
                        g.calls.index(("fast", SHA, [])))
        self.assertIn(("fast", SHA, []), g.calls)
        self.assertIn(("range", None, new_sha), g.calls)
        self.assertIsNone(state.load(GAP)["worktree"])
        self.assertEqual(h.created, 0)

    def test_gap_settled_during_build_never_pushes(self):
        new_state()
        d, g, h = FakeDesk(), FakeGit(), FakeGH()
        def beat(lease):
            d.beats.append(lease)
            return 200 if len(d.beats) == 1 else 410
        d.beat = beat
        with self.assertRaises(publish.StopPublish):
            publish.publish(GAP, self.file, desk=d, git=g, gh=h)
        self.assertEqual(state.load(GAP)["state"], "STALE")
        self.assertEqual(h.created, 0)
        self.assertFalse(any(c[0] == "push" for c in g.calls))

    def test_confirmed_stale_reply_does_not_touch_new_lease(self):
        new_state("LEASED")
        self.assertFalse(state.stale_lease(GAP, "old-lease", "old reply"))
        self.assertEqual(state.load(GAP)["state"], "LEASED")

    def test_partial_frontier_does_not_invalidate_live_assignment(self):
        new_state("LEASED")
        d = FakeDesk(beat=410)
        reconcile.reconcile_gap(GAP, desk=d, git=FakeGit(), gh=FakeGH(),
                                observed={"complete": False, "gaps": {}})
        self.assertEqual(state.load(GAP)["state"], "LEASED")
        self.assertEqual(d.beats, [])
        reconcile.reconcile_gap(GAP, desk=d, git=FakeGit(), gh=FakeGH(),
                                observed={"complete": True, "gaps": {}})
        self.assertEqual(state.load(GAP)["state"], "STALE")

    def test_github_verification_false_means_no_pr(self):
        new_state()
        h = FakeGH(verified=False)
        with self.assertRaises(publish.StopPublish):
            publish.publish(GAP, self.file, desk=FakeDesk(),
                            git=FakeGit(), gh=h)
        self.assertEqual(h.created, 0)
        self.assertEqual(state.load(GAP)["state"], "PUSHED")


class TestSignatureFields(unittest.TestCase):
    def good(self, sig="U"):
        return [sig, config.SIGNING_KEY.rstrip("!"), config.AUTHOR_NAME,
                config.AUTHOR_EMAIL, config.AUTHOR_NAME, config.AUTHOR_EMAIL]

    def test_accepts_good_and_locally_untrusted(self):
        gitctl.check_commit_fields(self.good("G"))
        gitctl.check_commit_fields(self.good("U"))

    def test_rejects_wrong_key_author_committer_and_bad_signature(self):
        for fmt in ([self.good()[0], "AAAAAAAA", *self.good()[2:]],
                    [self.good()[0], self.good()[1], "Someone",
                     config.AUTHOR_EMAIL, *self.good()[4:]],
                    [self.good()[0], self.good()[1], *self.good()[2:4],
                     "Someone", config.AUTHOR_EMAIL],
                    self.good("N")):
            with self.subTest(fmt=fmt):
                with self.assertRaises(gitctl.GitError):
                    gitctl.check_commit_fields(fmt)


class TestGitHubValidation(unittest.TestCase):
    def test_renamed_account_and_impostor(self):
        import json
        with mock.patch.object(github, "gh", return_value=json.dumps({
            "id": config.CONTRIBUTOR_ID, "login": "new-login"})):
            self.assertEqual(github.identity(), "new-login")
        with mock.patch.object(github, "gh", return_value=json.dumps({
            "id": 999, "login": config.DESK_HANDLE})):
            with self.assertRaises(github.GitHubError):
                github.identity()

    def test_discover_repository_by_id_not_name(self):
        import json
        with mock.patch.object(github, "gh", return_value=json.dumps({
            "id": config.UPSTREAM_ID, "full_name": "future-owner/future-name"})) as call:
            self.assertEqual(github.repository_name(config.UPSTREAM_ID), "future-owner/future-name")
            self.assertEqual(call.call_args.args[1], "repositories/" + str(config.UPSTREAM_ID))
        with mock.patch.object(github, "gh", return_value=json.dumps({
            "id": config.FORK_ID, "full_name": "other/proofs", "owner_id": 999})):
            with self.assertRaises(github.GitHubError):
                github.repository_name(config.FORK_ID)


    def test_repository_rename_and_identity(self):
        pr = {"author": "renamed-contributor", "author_id": config.CONTRIBUTOR_ID, "head_repo": "renamed-contributor/proofs",
              "head_repo_id": config.FORK_ID, "base_repo": "renamed/project",
              "base_repo_id": config.UPSTREAM_ID, "head_sha": SHA, "base_ref": "main"}
        with mock.patch.object(github, "get_pr", return_value=pr), \
             mock.patch.object(github, "pr_files", return_value=[PATH]), \
             mock.patch.object(github, "pr_commits", return_value=[SHA]), \
             mock.patch.object(github, "commit_verification", return_value={
                 "verified": True, "name": config.AUTHOR_NAME, "email": config.AUTHOR_EMAIL}):
            self.assertEqual(github.validate_created(1, SHA, PATH)[1], [])
            pr.update(base_repo="new-owner/proofs", base_repo_id=999)
            self.assertIn("base repo is not upstream", github.validate_created(1, SHA, PATH)[1])

    def test_post_create_checks(self):
        pr = {"number": 1, "author": "renamed-contributor", "author_id": config.CONTRIBUTOR_ID,
              "head_repo": "renamed-contributor/proofs", "base_repo": "new-owner/proofs",
              "head_repo_id": config.FORK_ID, "base_repo_id": config.UPSTREAM_ID,
              "head_sha": SHA,
              "base_ref": "main", "url": "u"}
        with mock.patch.object(github, "get_pr", return_value=pr), \
             mock.patch.object(github, "pr_files", return_value=[PATH]), \
             mock.patch.object(github, "pr_commits", return_value=[SHA]), \
             mock.patch.object(github, "commit_verification",
                               return_value={"verified": True,
                                             "name": config.AUTHOR_NAME,
                                             "email": config.AUTHOR_EMAIL}):
            got, problems = github.validate_created(1, SHA, PATH)
            self.assertEqual(problems, [])
        with mock.patch.object(github, "get_pr", return_value=pr), \
             mock.patch.object(github, "pr_files", return_value=[PATH, "x"]), \
             mock.patch.object(github, "pr_commits", return_value=[SHA]), \
             mock.patch.object(github, "commit_verification",
                               return_value={"verified": False,
                                             "name": config.AUTHOR_NAME,
                                             "email": config.AUTHOR_EMAIL}):
            _, problems = github.validate_created(1, SHA, PATH)
            self.assertEqual(len(problems), 2)


class TestCli(unittest.TestCase):
    def setUp(self):
        fresh()

    def test_submit_snapshots_and_launches_without_agent_git(self):
        from missions.pnp import cli, jobs
        new_state("LEASED")
        seen = []
        def launch(gap_id, fd):
            seen.append((gap_id, state.load(gap_id)["state"]))
        with mock.patch.object(jobs, "launch", side_effect=launch):
            self.assertEqual(cli.cmd_submit(
                type("Args", (), {"gap": GAP, "candidate": candidate_file()})()), 0)
            self.assertEqual(seen, [(GAP, "CANDIDATE_READY")])
            self.assertTrue(jobs.resume(GAP))
        with open(jobs.candidate_path(GAP)) as f:
            self.assertEqual(f.read(), GOOD)
        self.assertEqual(state.load(GAP)["queued_lease"], "lease-1")

    def test_superseded_workspace_cannot_queue_candidate(self):
        from missions.pnp import jobs, publish
        new_state("LEASED")
        with mock.patch.object(jobs, "launch") as launch:
            with self.assertRaises(publish.StopPublish):
                jobs.submit(GAP, candidate_file(), expected_lease="old-lease")
            launch.assert_not_called()
        self.assertEqual(state.load(GAP)["state"], "LEASED")
        self.assertIsNone(state.load(GAP).get("queued_lease"))

    def test_publication_retry_backoff_preserves_candidate(self):
        from missions.pnp import jobs
        new_state("LEASED")
        with mock.patch.object(jobs, "launch"):
            jobs.submit(GAP, candidate_file())
        jobs.defer(GAP, "old-lease")
        self.assertIsNone(state.load(GAP).get("publisher_retry_at"))
        jobs.defer(GAP, "lease-1")
        rec = state.load(GAP)
        self.assertEqual(rec["publisher_failures"], 1)
        self.assertGreater(rec["publisher_retry_at"], time.time())
        with mock.patch.object(jobs, "launch") as launch:
            self.assertTrue(jobs.resume(GAP))
            launch.assert_not_called()
        self.assertTrue(os.path.isfile(jobs.candidate_path(GAP)))
        self.assertEqual(rec["state"], "CANDIDATE_READY")

    def test_concurrent_publisher_lock_prevents_duplicate_launch(self):
        from missions.pnp import jobs
        new_state("LEASED")
        fd = jobs.claim(GAP)
        try:
            with mock.patch.object(jobs, "launch") as launch:
                self.assertEqual(jobs.submit(GAP, candidate_file())["status"],
                                 "publishing")
                launch.assert_not_called()
        finally:
            os.close(fd)

    def test_reacquire_adopts_fresh_lease_without_releasing(self):
        """A re-offered released/stale gap must be re-leased, not handed back.

        Releasing with 'other' re-arms the desk's one-hour cooldown and the
        ten-minute step rate limit; churning workers used to lock the handle
        out of the desk entirely.
        """
        from missions.pnp import cli
        args = type("Args", (), {"hard": False, "another": False})()
        answer = {"gap": gap_meta(), "lease": "fresh-lease"}
        for previous in ("RELEASED", "STALE"):
            with self.subTest(previous=previous):
                fresh()
                new_state(previous, lease="old-lease",
                          failure_reason="out_of_time",
                          base_sha="old-base", branch="pnp/old",
                          worktree="/tmp/old-wt", commit_sha="old-sha",
                          pr_number=7, pr_url="https://old/pr/7",
                          external_verdict="REJECTED")
                fake = FakeDesk()
                fake._next_gap = lambda **kw: answer
                with mock.patch.object(cli.desk_mod, "Desk",
                                       return_value=fake):
                    self.assertEqual(cli.cmd_acquire(args), 0)
                # Crucially, no 'other'/'out_of_time' release -> no cooldown.
                self.assertEqual(fake.releases, [])
                rec = state.load(GAP)
                self.assertEqual(rec["state"], "LEASED")
                self.assertEqual(rec["lease"], "fresh-lease")
                self.assertIsNone(rec["failure_reason"])
                # Reviewer finding: stale publish artifacts must be cleared so
                # a fresh candidate can be checked and submitted without a
                # false "candidate digest changed since local check" FAULT.
                for stale in ("candidate_digest", "base_sha", "branch",
                              "worktree", "commit_sha", "pr_number",
                              "pr_url", "external_verdict"):
                    self.assertIsNone(rec[stale], stale)

    def test_active_lease_duplicate_is_not_released_into_cooldown(self):
        from missions.pnp import cli
        fresh()
        new_state("RESEARCHING", lease="active-lease")
        fake = FakeDesk()
        fake._next_gap = lambda **kw: {"gap": gap_meta(),
                                      "lease": "spare-lease"}
        args = type("Args", (), {"hard": False, "another": False})()
        with mock.patch.object(cli.desk_mod, "Desk", return_value=fake):
            self.assertEqual(cli.cmd_acquire(args), 1)
        self.assertEqual(fake.releases, [])
        self.assertEqual(state.load(GAP)["state"], "RESEARCHING")
        self.assertEqual(state.load(GAP)["lease"], "active-lease")


def verdict_comment(sha, verdict, author="renamed-checker", date="2026"):
    return {"author": author, "author_id": config.CHECKER_ID if author != "other" else 999, "created_at": date,
            "body": "Checked on the base repository at commit `%s`.\n\n**%s (checker exit 0)**\n\nRun: https://github.com/old-owner/proofs/actions/runs/123" % (sha[:10], verdict)}


def owned_pr_identity():
    return {"author_id": config.CONTRIBUTOR_ID, "head_repo_id": config.FORK_ID,
            "base_repo_id": config.UPSTREAM_ID, "base_ref": config.BASE_REF,
            "head_ref": config.branch_for(GAP), "title": GAP}


class TestReconcile(unittest.TestCase):
    def setUp(self):
        fresh()

    def test_pushed_to_accepted(self):
        new_state("PUSHED", commit_sha=SHA, base_sha="base1",
                  branch=config.branch_for(GAP))
        gh = FakeGH(existing="123")
        gh.get_pr = lambda n: {**owned_pr_identity(), "url": "u", "number": n, "head_sha": SHA, "merged": True}
        gh.pr_comments = lambda n: [verdict_comment(SHA, "ACCEPTED")]
        g = FakeGit(remote=SHA)
        r = reconcile.reconcile_gap(GAP, desk=FakeDesk(), gh=gh, git=g)
        self.assertEqual(state.load(GAP)["state"], "ACCEPTED")
        self.assertEqual(r["state"], "ACCEPTED")

    def test_merged_without_checker_comment_becomes_accepted(self):
        # The intake bot can merge a validated proof without posting a
        # parseable ACCEPTED comment. The merge itself is definitive credit;
        # do not strand the gap in PR_OPEN with verdict "pending" forever.
        new_state("PR_OPEN", commit_sha=SHA, pr_number=123)
        gh = FakeGH()
        gh.get_pr = lambda n: {**owned_pr_identity(), "url": "u", "number": n,
                               "head_sha": SHA, "merged": True}
        gh.pr_comments = lambda n: []
        r = reconcile.reconcile_gap(GAP, desk=FakeDesk(), gh=gh, git=FakeGit(remote=SHA))
        self.assertEqual(state.load(GAP)["state"], "ACCEPTED")
        self.assertEqual(state.load(GAP)["external_verdict"], "ACCEPTED")
        self.assertEqual(r["state"], "ACCEPTED")

    def test_fault_adopts_existing_validated_pr_without_duplicate(self):
        new_state("FAULT", commit_sha=SHA, branch=config.branch_for(GAP),
                  queued_lease="lease-1", expected_commits=[SHA])
        gh = FakeGH(existing=8143)
        gh.get_pr = lambda n: {**owned_pr_identity(), "url": "u", "head_sha": SHA, "state": "open"}
        gh.pr_comments = lambda n: []
        d = FakeDesk()
        reconcile.reconcile_gap(GAP, desk=d, gh=gh, git=FakeGit(remote=SHA))
        self.assertEqual(state.load(GAP)["state"], "PR_OPEN")
        self.assertEqual(state.load(GAP)["pr_number"], 8143)
        self.assertIsNone(state.load(GAP)["queued_lease"])
        self.assertEqual(gh.created, 0)
        self.assertEqual(d.releases, [("lease-1", "submitted")])

    def test_release_retry_does_not_lose_pr(self):
        new_state("FAULT", commit_sha=SHA, pending_pr_number=8143)
        gh = FakeGH()
        gh.get_pr = lambda n: {**owned_pr_identity(), "url": "u", "head_sha": SHA, "state": "open"}
        gh.pr_comments = lambda n: []
        d = FakeDesk()
        with mock.patch.object(d, "release", side_effect=OSError("offline")):
            reconcile.reconcile_gap(GAP, desk=d, gh=gh, git=FakeGit(remote=SHA))
        self.assertEqual(state.load(GAP)["state"], "PR_OPEN")
        self.assertTrue(state.load(GAP)["release_pending"])
        reconcile.reconcile_gap(GAP, desk=d, gh=gh, git=FakeGit(remote=SHA))
        self.assertFalse(state.load(GAP)["release_pending"])
        self.assertEqual(d.releases, [("lease-1", "submitted")])

    def test_fault_does_not_adopt_wrong_pr(self):
        new_state("FAULT", commit_sha=SHA, pending_pr_number=8143)
        gh = FakeGH()
        gh.validate_created = lambda *a, **k: ({}, ["head mismatch"])
        d = FakeDesk()
        reconcile.reconcile_gap(GAP, desk=d, gh=gh, git=FakeGit(remote=SHA))
        self.assertEqual(state.load(GAP)["state"], "FAULT")
        self.assertIsNone(state.load(GAP)["pr_number"])
        self.assertEqual(d.releases, [])

    def _set_candidate(self, present=True):
        from missions.pnp import jobs
        path = jobs.candidate_path(GAP)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if os.path.exists(path):
            os.unlink(path)
        if present:
            with open(path, "w", encoding="utf-8") as f:
                f.write(GOOD)
        return path

    def _open_pr_gh(self):
        gh = FakeGH()
        gh.get_pr = lambda number: {**owned_pr_identity(),
                                    "url": "https://example.test/pr/123",
                                    "number": number, "head_sha": SHA,
                                    "state": "open"}
        gh.pr_comments = lambda number: []
        return gh

    def test_pushed_fault_resumes_to_single_pr(self):
        # A fork push timed out after the signed commit landed.  No PR exists
        # yet, so recover_fault cannot help; reconciliation must return the
        # record to the publisher and finish at exactly one PR, never strand
        # the proof in FAULT.
        self._set_candidate()
        new_state("FAULT", commit_sha=SHA, base_sha="base1",
                  branch=config.branch_for(GAP))
        gh = self._open_pr_gh()
        r = reconcile.reconcile_gap(GAP, desk=FakeDesk(), gh=gh, git=FakeGit(remote=SHA))
        self.assertEqual(r["state"], "PR_OPEN")
        self.assertEqual(state.load(GAP)["state"], "PR_OPEN")
        self.assertEqual(gh.created, 1)
        # Idempotent: a repeated pass must not open a duplicate PR.
        reconcile.reconcile_gap(GAP, desk=FakeDesk(), gh=gh, git=FakeGit(remote=SHA))
        self.assertEqual(gh.created, 1)

    def test_fault_without_landed_commit_is_not_resumed(self):
        # The fork does not carry the signed commit: the push truly failed, so
        # there is nothing to resume and the publisher must not re-push here.
        self._set_candidate()
        new_state("FAULT", commit_sha=SHA, base_sha="base1",
                  branch=config.branch_for(GAP))
        gh = self._open_pr_gh()
        r = reconcile.reconcile_gap(GAP, desk=FakeDesk(), gh=gh,
                                    git=FakeGit(remote=None))
        self.assertEqual(r["result"], "unresolved-fault")
        self.assertEqual(state.load(GAP)["state"], "FAULT")
        self.assertEqual(gh.created, 0)

    def test_fault_without_candidate_bytes_is_not_resumed(self):
        # No preserved candidate means the publisher cannot finish; do not
        # manufacture a transition or a PR from an absent proof.
        self._set_candidate(present=False)
        new_state("FAULT", commit_sha=SHA, base_sha="base1",
                  branch=config.branch_for(GAP))
        gh = self._open_pr_gh()
        r = reconcile.reconcile_gap(GAP, desk=FakeDesk(), gh=gh,
                                    git=FakeGit(remote=SHA))
        self.assertEqual(r["result"], "unresolved-fault")
        self.assertEqual(state.load(GAP)["state"], "FAULT")
        self.assertEqual(gh.created, 0)

    def test_fault_with_expired_lease_is_not_resumed(self):
        # Opening a PR needs a live desk beat. Do not bounce an ended lease
        # back to the publisher on every reconciliation cycle.
        self._set_candidate()
        new_state("FAULT", commit_sha=SHA, base_sha="base1",
                  branch=config.branch_for(GAP),
                  lease_expires_at=time.time() - 1)
        gh = self._open_pr_gh()
        r = reconcile.reconcile_gap(GAP, desk=FakeDesk(), gh=gh,
                                    git=FakeGit(remote=SHA))
        self.assertEqual(r["result"], "unresolved-fault")
        self.assertEqual(state.load(GAP)["state"], "FAULT")
        self.assertEqual(gh.created, 0)

    def test_renamed_checker_link(self):
        c = verdict_comment(SHA, "ACCEPTED")
        resolve = FakeGH().repository_id
        self.assertEqual(reconcile.current_verdict([c], SHA, resolve), "ACCEPTED")
        c["body"] = c["body"].replace("old-owner/proofs", "new-owner/proofs")
        self.assertEqual(reconcile.current_verdict([c], SHA, resolve), "ACCEPTED")
        c["body"] = c["body"].replace("new-owner/proofs", "unrelated/proofs")
        self.assertIsNone(reconcile.current_verdict([c], SHA, resolve))
        c["body"] = c["body"].replace("unrelated/proofs", "new-owner/proofs")
        c["author_id"] = 999
        self.assertIsNone(reconcile.current_verdict([c], SHA, resolve))

    def test_intake_app_requires_both_numeric_ids(self):
        c = verdict_comment(SHA, "ACCEPTED", author="pequalnp-intake[bot]")
        c["author_id"] = config.CHECKER_INTAKE_BOT_ID
        resolve = FakeGH().repository_id
        self.assertIsNone(reconcile.current_verdict([c], SHA, resolve))
        c["app_id"] = config.CHECKER_INTAKE_APP_ID
        self.assertEqual(reconcile.current_verdict([c], SHA, resolve), "ACCEPTED")
        c["app_id"] = 999
        self.assertIsNone(reconcile.current_verdict([c], SHA, resolve))
        c["app_id"] = config.CHECKER_INTAKE_APP_ID
        c["author_id"] = 999
        self.assertIsNone(reconcile.current_verdict([c], SHA, resolve))

    def test_competitor_pr_cannot_credit_our_gap(self):
        new_state("PR_OPEN", commit_sha=SHA, pr_number=123)
        gh = FakeGH()
        gh.get_pr = lambda n: {**owned_pr_identity(), "author_id": 999,
                               "head_sha": SHA, "merged": True}
        gh.pr_comments = mock.Mock(return_value=[verdict_comment(SHA, "ACCEPTED")])
        r = reconcile.reconcile_gap(GAP, desk=FakeDesk(), gh=gh, git=FakeGit(remote=SHA))
        self.assertEqual(r["result"], "invalid-pr")
        self.assertEqual(state.load(GAP)["state"], "PR_OPEN")
        gh.pr_comments.assert_not_called()

    def test_old_or_untrusted_verdict_ignored(self):
        new_state("PR_OPEN", commit_sha=SHA, pr_number=123)
        gh = FakeGH()
        gh.get_pr = lambda n: {**owned_pr_identity(), "url": "u", "head_sha": SHA, "state": "open"}
        gh.pr_comments = lambda n: [verdict_comment("b"*40, "REJECTED", date="2027"),
                                    verdict_comment(SHA, "ACCEPTED", author="other")]
        reconcile.reconcile_gap(GAP, desk=FakeDesk(), gh=gh, git=FakeGit(remote=SHA))
        self.assertEqual(state.load(GAP)["state"], "PR_OPEN")
        gh.pr_comments = lambda n: [verdict_comment(SHA, "REJECTED")]
        reconcile.reconcile_gap(GAP, desk=FakeDesk(), gh=gh, git=FakeGit(remote=SHA))
        self.assertEqual(state.load(GAP)["state"], "REJECTED")

    def test_repeat_rejection_is_not_a_new_verdict_event(self):
        from missions.pnp import ledger
        new_state("PR_OPEN", commit_sha=SHA, pr_number=123)
        gh = FakeGH()
        gh.get_pr = lambda n: {**owned_pr_identity(), "url": "u", "head_sha": SHA, "state": "open"}
        gh.pr_comments = lambda n: [verdict_comment(SHA, "REJECTED")]
        with mock.patch.object(ledger, "mark") as mark:
            for _ in range(3):
                reconcile.reconcile_gap(GAP, desk=FakeDesk(), gh=gh, git=FakeGit(remote=SHA))
            events = [c for c in mark.call_args_list if c.args and c.args[0] == "verdict"]
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0].kwargs["sha"], SHA)
            self.assertEqual(events[0].kwargs["pr"], 123)
            new_sha = "b"*40
            state.update(GAP, state="PR_OPEN", commit_sha=new_sha, external_verdict="pending")
            gh.get_pr = lambda n: {**owned_pr_identity(), "url": "u", "head_sha": new_sha, "state": "open"}
            gh.pr_comments = lambda n: [verdict_comment(new_sha, "REJECTED")]
            reconcile.reconcile_gap(GAP, desk=FakeDesk(), gh=gh, git=FakeGit(remote=new_sha))
            events = [c for c in mark.call_args_list if c.args and c.args[0] == "verdict"]
            self.assertEqual(len(events), 2)
            self.assertEqual(events[-1].kwargs["sha"], new_sha)

    def test_checker_acceptance_without_merge_is_not_terminal(self):
        new_state("PR_OPEN", commit_sha=SHA, pr_number=123)
        gh = FakeGH()
        gh.get_pr = lambda n: {**owned_pr_identity(), "url": "u", "head_sha": SHA, "state": "open", "merged": False}
        gh.pr_comments = lambda n: [verdict_comment(SHA, "ACCEPTED")]
        reconcile.reconcile_gap(GAP, desk=FakeDesk(), gh=gh, git=FakeGit(remote=SHA))
        self.assertEqual(state.load(GAP)["state"], "PR_OPEN")
        self.assertEqual(state.load(GAP)["external_verdict"], "ACCEPTED")

    def test_signed_push_without_pr_is_recovered_to_one_pr(self):
        from pathlib import Path
        candidate = candidate_file()
        new_state("PUSHED", commit_sha=SHA, base_sha="base1",
                  worktree=str(Path(candidate).parent), path=Path(candidate).name,
                  branch=config.branch_for(GAP))
        gh = FakeGH()
        gh.get_pr = lambda number: {**owned_pr_identity(), "url": "https://example.test/pr/123",
                                    "number": number}
        gh.pr_comments = lambda number: []
        g = FakeGit(remote=SHA)
        # The retained candidate path in a real worktree is a Lean path;
        # keep the test fixture identical to the expected module path.
        Path(candidate).parent.joinpath(PATH).parent.mkdir(
            parents=True, exist_ok=True)
        Path(candidate).parent.joinpath(PATH).write_text(GOOD)
        state.update(GAP, worktree=str(Path(candidate).parent), path=PATH)
        r = reconcile.reconcile_gap(GAP, desk=FakeDesk(), gh=gh, git=g)
        self.assertEqual(r["state"], "PR_OPEN")
        self.assertEqual(gh.created, 1)
        r = reconcile.reconcile_gap(GAP, desk=FakeDesk(), gh=gh, git=g)
        self.assertEqual(gh.created, 1)

    def test_lease_410_becomes_stale(self):
        new_state("LEASED", lease_expires_at=time.time() - 1)
        r = reconcile.reconcile_gap(GAP, desk=FakeDesk(beat=410),
                                    gh=FakeGH(), git=FakeGit())
        self.assertEqual(state.load(GAP)["state"], "STALE")


class TestPostcheck(unittest.TestCase):
    def setUp(self):
        fresh()

    def test_exact_published_revision_checked_and_failure_recorded(self):
        from missions.pnp import postcheck, build_control
        from pathlib import Path as P
        with tempfile.TemporaryDirectory() as wt:
            proof = P(wt, PATH)
            proof.parent.mkdir(parents=True)
            proof.write_text(GOOD)
            new_state("PR_OPEN", commit_sha=SHA, pr_number=123, worktree=wt,
                      local_check_status="pending")
            g = FakeGit(build_ok=False)
            g.run = lambda args: type("Result", (), {"stdout": SHA if "rev-parse" in args else ""})()
            with mock.patch.dict(os.environ, {}, clear=False):
                with mock.patch.object(g, "build", wraps=g.build) as build:
                    postcheck.run(GAP, git=g)
                    build.assert_called_once()
            rec = state.load(GAP)
            self.assertEqual(rec["state"], "PR_OPEN")
            self.assertEqual(rec["local_check_status"], "failed")
            self.assertIsNone(rec["external_verdict"])
            with mock.patch.dict(os.environ, {"PNP_POSTCHECK_SHA": SHA}):
                self.assertTrue(build_control.obsolete(GAP, "lease-1"))

    def test_parallel_check_does_not_need_an_open_pr(self):
        from missions.pnp import earlycheck, support
        from missions.pnp.remote import protocol
        rec = new_state("SIGNED", base_sha=SHA, commit_sha="b"*40,
                        local_check_status="pending")
        job = protocol.make(gap_meta(), GOOD.encode(), SHA, config.LEAN_TOOLCHAIN,
                            support.attempt(rec))
        result = protocol.make_result(job, "elaborated", 100, 1024, "", 0)
        self.assertTrue(earlycheck.apply(GAP, earlycheck.key(rec), job, result))
        self.assertEqual(state.load(GAP)["local_check_status"], "passed")
        self.assertEqual(state.load(GAP)["state"], "SIGNED")

    def test_parallel_check_cannot_overwrite_newer_candidate(self):
        from missions.pnp import earlycheck, support
        from missions.pnp.remote import protocol
        rec = new_state("PUSHED", base_sha=SHA, commit_sha="b"*40,
                        local_check_status="pending")
        job = protocol.make(gap_meta(), GOOD.encode(), SHA, config.LEAN_TOOLCHAIN,
                            support.attempt(rec))
        result = protocol.make_result(job, "rejected", 100, None, "bad proof", 1)
        state.update(GAP, commit_sha="c"*40)
        self.assertFalse(earlycheck.apply(GAP, earlycheck.key(rec), job, result))
        self.assertEqual(state.load(GAP)["local_check_status"], "pending")

    def test_parallel_check_resource_failure_does_not_mark_proof_bad(self):
        from missions.pnp import earlycheck, support
        from missions.pnp.remote import protocol
        rec = new_state("PR_OPEN", base_sha=SHA, commit_sha="b"*40,
                        local_check_status="pending")
        job = protocol.make(gap_meta(), GOOD.encode(), SHA, config.LEAN_TOOLCHAIN,
                            support.attempt(rec))
        result = protocol.make_result(job, "resource", 0, None, "busy")
        self.assertFalse(earlycheck.apply(GAP, earlycheck.key(rec), job, result))
        self.assertEqual(state.load(GAP)["local_check_status"], "pending")

    def test_pending_postcheck_admitted_only_for_matching_revision(self):
        from missions.pnp import build_control
        new_state("PR_OPEN", commit_sha=SHA, local_check_status="pending")
        with mock.patch.dict(os.environ, {"PNP_POSTCHECK_SHA": SHA}):
            self.assertFalse(build_control.obsolete(GAP, "lease-1"))
            self.assertTrue(build_control.obsolete(GAP, "wrong-lease"))
            state.update(GAP, commit_sha="b"*40)
            self.assertTrue(build_control.obsolete(GAP, "lease-1"))

class TestDeskNextGap(unittest.TestCase):
    """join.txt documents an explicit null gap as 'no gaps right now'."""

    def setUp(self):
        self.d = desk.Desk(min_interval=0, sleep=lambda _: None)
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        scoped=mock.patch.object(desk,"retry_path",return_value=os.path.join(tmp.name,"retry.json"))
        scoped.start()
        self.addCleanup(scoped.stop)

    def call(self, data):
        with mock.patch.object(self.d, "_call", return_value=(200, data)):
            return self.d._next_gap()

    def test_documented_empty_frontier_without_lease_key_is_no_gap(self):
        self.assertIsNone(self.call({
            "gap": None,
            "note": "every open gap is held right now; ask again in a few minutes",
            "retry_after_s": 300,
        }))

    def test_documented_cooldown_blocks_wire_requests(self):
        self.assertIsNone(self.call({"gap":None,"retry_after_s":60}))
        with mock.patch.object(self.d,"_call") as call:
            self.assertIsNone(self.d._next_gap())
            call.assert_not_called()

    def test_both_null_keys_is_no_gap(self):
        self.assertIsNone(self.call({"gap": None, "lease": None}))

    def test_hard_and_another_flags_still_use_next(self):
        for flags in ({"hard": True}, {"another": True}):
            with self.subTest(flags=flags):
                with mock.patch.object(self.d, "_call", return_value=(200, {"gap": None})) as call:
                    self.assertIsNone(self.d._next_gap(**flags))
                self.assertEqual(call.call_args[0][1], "/next")
                expected = {"handle": config.DESK_HANDLE,"model":"unknown"}
                expected.update({k: "1" for k in flags})
                self.assertEqual(call.call_args[0][2], expected)

    def test_offered_gap_requires_lease(self):
        gap = {"id": "L-meta-1", "file": PATH, "module": MODULE}
        self.assertEqual(self.call({"gap": gap, "lease": "L1"}),
                         {"gap": gap, "lease": "L1"})
        with self.assertRaises(desk.DeskError):
            self.call({"gap": gap})

    def test_malformed_answers_are_errors_not_empty_frontier(self):
        for bad in ({}, {"lease": "L1"}, {"gap": "not-an-object", "lease": "L1"},
                    "not-a-json-object"):
            with self.subTest(bad=bad):
                with self.assertRaises(desk.DeskError):
                    self.call(bad)


if __name__ == "__main__":
    unittest.main(verbosity=2)
