#!/usr/bin/env python3
"""Bounded postcheck deferrals must open the same-PR correction path.

A PR_OPEN proof whose local check cannot complete (worktree timeout or a
memory-deferred build) used to stay ``local_check_status == "pending"``
forever.  ``jobs.submit`` only accepts a corrected proof on the same PR when
that status is ``"failed"``, so the correction path was unreachable.  These
fixtures pin the bounded-retry repair without any external side effects.
"""
import os
import shutil
import sys
import tempfile
import time
import unittest
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
TMP_DIR = tempfile.TemporaryDirectory(prefix="pnp-tests-")
TEST_ROOT = os.path.join(TMP_DIR.name, "state")

from missions.pnp import build_control, gitctl, jobs, postcheck, state  # noqa: E402


def setUpModule():
    sys.path.insert(0, os.path.dirname(__file__))
    import pnp_test_scope
    scope = pnp_test_scope.enter(TEST_ROOT)
    unittest.addModuleCleanup(scope.close)


GAP = "L-meta-90001"
PATH = "lean/PEqualNP/Outside/L_meta_90001.lean"
MODULE = "PEqualNP.Outside.L_meta_90001"
STATEMENT = "1 + 1 = 2"
SHA = "a" * 40
OTHER_SHA = "b" * 40


def new_pr_open(retries=0, retry_sha=SHA, **extra):
    fields = dict(state="PR_OPEN", statement=STATEMENT, module=MODULE,
                  path=PATH, imports=[], lease="lease-1",
                  lease_expires_at=time.time() + 1200,
                  commit_sha=SHA, pr_number=42, pr_url="https://example/pr/42",
                  worktree=os.path.join(TEST_ROOT, "worktrees", "pnp-postcheck-x"),
                  local_check_status="pending",
                  local_check_retries=retries,
                  local_check_retry_sha=retry_sha,
                  external_verdict=None)
    fields.update(extra)
    return state.create(GAP, **fields)


class FailingGit:
    def __init__(self, error=None):
        self.error = error or gitctl.GitError("git worktree add timed out after 90 sec")
        self.calls = 0

    def run(self, args, **kwargs):
        self.calls += 1
        raise self.error


class BoundedDeferralTests(unittest.TestCase):
    def tearDown(self):
        shutil.rmtree(state.gap_dir(GAP), ignore_errors=True)

    def _run(self, git):
        with mock.patch.object(postcheck.earlycheck, "inflight", return_value=False), \
             mock.patch.object(build_control, "resource_ready", return_value=True):
            postcheck.run(GAP, git=git)

    def test_deferrals_below_bound_stay_pending(self):
        new_pr_open(retries=postcheck.MAX_DEFER_RETRIES - 2, retry_sha=SHA)
        self._run(FailingGit())
        rec = state.load(GAP)
        self.assertEqual(rec["local_check_status"], "pending")
        self.assertEqual(rec["local_check_retries"], postcheck.MAX_DEFER_RETRIES - 1)
        self.assertIsNotNone(rec["local_check_retry_at"])

    def test_bound_reached_opens_correction_path(self):
        new_pr_open(retries=postcheck.MAX_DEFER_RETRIES - 1, retry_sha=SHA)
        self._run(FailingGit())
        rec = state.load(GAP)
        self.assertEqual(rec["local_check_status"], "failed")
        self.assertEqual(rec["local_check_retries"], postcheck.MAX_DEFER_RETRIES)
        self.assertIsNone(rec["local_check_retry_at"])
        self.assertIsNone(rec["publisher_memory_required"])
        self.assertIn("not a kernel proof rejection", rec["local_check_log"])
        # The jobs.submit guard accepts a different digest only once status is
        # "failed" and the verdict is not ACCEPTED (unchanged guard).
        self.assertNotEqual(rec["candidate_digest"] if "candidate_digest" in rec else None,
                            "corrected")
        self.assertEqual(rec["external_verdict"], None)

    def test_memory_deferral_records_reason_and_is_bounded(self):
        new_pr_open(retries=0, retry_sha=SHA)
        err = build_control.MemoryDeferred("host memory reserve threatened", 14 * 1024 ** 3)
        self._run(FailingGit(err))
        rec = state.load(GAP)
        self.assertEqual(rec["local_check_status"], "pending")
        self.assertEqual(rec["publisher_memory_required"], 14 * 1024 ** 3)

    def test_new_revision_resets_retry_budget(self):
        new_pr_open(retries=postcheck.MAX_DEFER_RETRIES - 1, retry_sha=OTHER_SHA)
        self._run(FailingGit())
        rec = state.load(GAP)
        self.assertEqual(rec["local_check_status"], "pending")
        self.assertEqual(rec["local_check_retries"], 1)
        self.assertEqual(rec["local_check_retry_sha"], SHA)

    def _run_resource_deferred(self):
        # A check that cannot even be admitted is the production case on a
        # memory/disk-constrained host; run() must still count the deferral.
        with mock.patch.object(postcheck.earlycheck, "inflight", return_value=False), \
             mock.patch.object(build_control, "resource_ready", return_value=False):
            postcheck.run(GAP, git=FailingGit())

    def test_resource_deferral_in_run_is_bounded(self):
        new_pr_open(retries=postcheck.MAX_DEFER_RETRIES - 1, retry_sha=SHA,
                    publisher_memory_required=14 * 1024 ** 3)
        self._run_resource_deferred()
        rec = state.load(GAP)
        self.assertEqual(rec["local_check_status"], "failed")
        self.assertEqual(rec["local_check_retries"], postcheck.MAX_DEFER_RETRIES)
        self.assertIsNone(rec["local_check_retry_at"])
        self.assertIsNone(rec["publisher_memory_required"])
        self.assertIn("not a kernel proof rejection", rec["local_check_log"])

    def test_reconciler_resource_deferral_is_counted_without_launch(self):
        # reconcile.py only calls resume_postcheck; when the resource gate is
        # closed, no verifier is launched but the budget must still advance.
        new_pr_open(retries=0, retry_sha=SHA)
        with mock.patch.object(postcheck.earlycheck, "inflight", return_value=False), \
             mock.patch.object(build_control, "resource_ready", return_value=False), \
             mock.patch.object(jobs, "claim", side_effect=AssertionError("must not launch")):
            jobs.resume_postcheck(GAP, state.load(GAP))
        rec = state.load(GAP)
        self.assertEqual(rec["local_check_retries"], 1)
        self.assertEqual(rec["local_check_status"], "pending")
        self.assertIsNotNone(rec["local_check_retry_at"])


if __name__ == "__main__":
    unittest.main()
