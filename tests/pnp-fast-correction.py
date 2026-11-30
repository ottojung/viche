"""Corrections use bare-mirror plumbing and never materialize the corpus."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from missions.pnp import attribution, config, gitctl  # noqa: E402


def git(*args, cwd=None, env=None):
    p = subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True,
                       text=True)
    if p.returncode:
        raise AssertionError("git %s failed: %s" % (" ".join(args), p.stderr))
    return p.stdout.strip()


class FastCorrectionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="pnp-fast-correction-")
        self.cache = Path(self.tmp, "cache")
        self.cache.mkdir()
        self.mirror = self.cache / "fork.git"
        self.seed = Path(self.tmp, "seed")
        git("init", "--bare", "-q", "-b", "main", str(self.mirror))
        git("init", "-q", "-b", "main", str(self.seed))
        (self.seed / "lean").mkdir()
        (self.seed / "lean" / "Proof.lean").write_text("base\n")
        git("add", ".", cwd=self.seed)
        env = dict(os.environ, GIT_AUTHOR_NAME="Fixture", GIT_AUTHOR_EMAIL="fixture@example.invalid",
                   GIT_COMMITTER_NAME="Fixture", GIT_COMMITTER_EMAIL="fixture@example.invalid")
        git("commit", "-q", "-m", "base", cwd=self.seed, env=env)
        git("remote", "add", "origin", str(self.mirror), cwd=self.seed)
        git("push", "-q", "origin", "main", cwd=self.seed)
        self.base = git("rev-parse", "refs/heads/main", cwd=self.mirror)
        (self.seed / "lean" / "Proof.lean").write_text("rejected\n")
        prior = "Original Researcher <original@example.invalid>"
        message = attribution.build("rejected proof", [prior])
        git("add", ".", cwd=self.seed)
        git("commit", "-q", "-m", message, cwd=self.seed, env=env)
        self.previous = git("rev-parse", "HEAD", cwd=self.seed)
        git("push", "-q", "origin", "main", cwd=self.seed)
        self.branch = "pnp/l_meta_fixture"
        git("branch", self.branch, self.previous, cwd=self.mirror)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _commit(self, data, path="lean/Proof.lean", **kwargs):
        # Signature mechanics have their own real-key smoke coverage. Keep this
        # regression hermetic while exercising real hash/read/update/tree/ref Git.
        real_run = subprocess.run
        real_gitctl_run = gitctl.run

        def fixture_run(argv, **kw):
            if "commit-tree" in argv:
                argv = [a for a in argv if not a.startswith("-S")]
            return real_run(argv, **kw)

        def fixture_gitctl_run(argv, **kw):
            if "verify-commit" in argv:
                return subprocess.CompletedProcess(argv, 0, "", "")
            return real_gitctl_run(argv, **kw)

        with patch.object(config, "CACHE_DIR", str(self.cache)), \
                patch.object(config, "SIGNING_KEY", "fixture-key"), \
                patch.object(gitctl, "MIRROR", str(self.mirror)), \
                patch.object(gitctl, "check_commit_fields"), \
                patch.object(gitctl.subprocess, "run", side_effect=fixture_run), \
                patch.object(gitctl, "run", side_effect=fixture_gitctl_run):
            return gitctl.fast_signed_commit(
                self.base, self.branch, path, data, "corrected proof",
                correction_from=self.previous, **kwargs)

    def _new_commit(self):
        real_run = subprocess.run
        real_gitctl_run = gitctl.run
        def fixture_run(argv, **kw):
            if "commit-tree" in argv:
                argv = [a for a in argv if not a.startswith("-S")]
            return real_run(argv, **kw)
        def fixture_gitctl_run(argv, **kw):
            if "verify-commit" in argv:
                return subprocess.CompletedProcess(argv, 0, "", "")
            return real_gitctl_run(argv, **kw)
        with patch.object(config, "CACHE_DIR", str(self.cache)), \
                patch.object(config, "SIGNING_KEY", "fixture-key"), \
                patch.object(gitctl, "MIRROR", str(self.mirror)), \
                patch.object(gitctl, "check_commit_fields"), \
                patch.object(gitctl.subprocess, "run", side_effect=fixture_run), \
                patch.object(gitctl, "run", side_effect=fixture_gitctl_run):
            return gitctl.fast_signed_commit(
                self.base, "pnp/l_meta_new", "lean/New.lean", b"new\n", "new proof")

    def test_new_proof_path_still_adds_one_file_on_pinned_base(self):
        sha = self._new_commit()
        self.assertEqual(git("rev-parse", "pnp/l_meta_new^", cwd=self.mirror), self.base)
        self.assertEqual(git("diff-tree", "--no-commit-id", "--name-status", "-r",
                             self.base, sha, cwd=self.mirror), "A\tlean/New.lean")

    def test_correction_extends_head_replaces_one_blob_and_preserves_coauthors(self):
        new = "Corrected Researcher <corrected@example.invalid>"
        sha = self._commit(b"corrected\n", contributors=[new])
        self.assertEqual(git("rev-parse", self.branch + "^", cwd=self.mirror), self.previous)
        self.assertEqual(git("diff-tree", "--no-commit-id", "--name-status", "-r",
                             self.previous, sha, cwd=self.mirror), "M\tlean/Proof.lean")
        self.assertEqual(git("show", sha + ":lean/Proof.lean", cwd=self.mirror), "corrected")
        body = git("log", "-1", "--format=%B", sha, cwd=self.mirror)
        self.assertEqual(attribution.parse(body), [
            "Original Researcher <original@example.invalid>", new])
        with patch.object(config, "CACHE_DIR", str(self.cache)), \
                patch.object(gitctl, "MIRROR", str(self.mirror)):
            self.assertEqual(gitctl.new_commits(None, self.base, head=self.branch),
                             [self.previous, sha])
        self.assertFalse((self.cache / "worktrees").exists())

    def test_correction_refuses_missing_file_or_wrong_ancestry(self):
        with self.assertRaises(gitctl.GitError):
            self._commit(b"corrected\n", path="lean/Missing.lean", contributors=[])
        # The target exists; force an unrelated correction head and retain ref.
        unrelated = git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                        "commit-tree", self.base + "^{tree}", "-m", "unrelated", cwd=self.mirror)
        before = git("rev-parse", self.branch, cwd=self.mirror)
        with patch.object(config, "CACHE_DIR", str(self.cache)), \
                patch.object(gitctl, "MIRROR", str(self.mirror)):
            with self.assertRaises(gitctl.GitError):
                gitctl.fast_signed_commit(self.base, self.branch, "lean/Proof.lean",
                                          b"x", "bad", correction_from=unrelated)
        self.assertEqual(git("rev-parse", self.branch, cwd=self.mirror), before)

    def test_correction_refuses_stale_local_head_without_rewriting_it(self):
        git("update-ref", "refs/heads/" + self.branch, self.base, cwd=self.mirror)
        with self.assertRaises(gitctl.GitError):
            self._commit(b"corrected\n", contributors=[])
        self.assertEqual(git("rev-parse", self.branch, cwd=self.mirror), self.base)

    def test_interrupted_before_signed_rewinds_unpublished_local_descendant(self):
        # Simulate death after the signed commit/ref update but before SIGNED
        # state. The remote/PR remains at previous; the next attempt must reset
        # the local descendant and successfully build a fresh correction.
        interrupted = self._commit(b"interrupted\n", contributors=[])
        self.assertEqual(git("rev-parse", self.branch, cwd=self.mirror), interrupted)
        with patch.object(config, "CACHE_DIR", str(self.cache)), \
                patch.object(gitctl, "MIRROR", str(self.mirror)), \
                patch.object(gitctl, "remote_branch_sha", return_value=self.previous):
            self.assertEqual(gitctl.prepare_unpublished_ref(self.branch, self.previous),
                             self.previous)
        self.assertEqual(git("rev-parse", self.branch, cwd=self.mirror), self.previous)
        resumed = self._commit(b"corrected\n", contributors=[])
        self.assertEqual(git("rev-parse", self.branch + "^", cwd=self.mirror), self.previous)
        self.assertEqual(git("show", resumed + ":lean/Proof.lean", cwd=self.mirror), "corrected")

    def test_unpublished_ref_recovery_refuses_remote_change_or_unrelated_local_ref(self):
        with patch.object(config, "CACHE_DIR", str(self.cache)), \
                patch.object(gitctl, "MIRROR", str(self.mirror)), \
                patch.object(gitctl, "remote_branch_sha", return_value="f" * 40):
            with self.assertRaises(gitctl.GitError):
                gitctl.prepare_unpublished_ref(self.branch, self.previous)
        git("update-ref", "refs/heads/" + self.branch, self.base, cwd=self.mirror)
        with patch.object(config, "CACHE_DIR", str(self.cache)), \
                patch.object(gitctl, "MIRROR", str(self.mirror)), \
                patch.object(gitctl, "remote_branch_sha", return_value=self.previous):
            with self.assertRaises(gitctl.GitError):
                gitctl.prepare_unpublished_ref(self.branch, self.previous)
        self.assertEqual(git("rev-parse", self.branch, cwd=self.mirror), self.base)


if __name__ == "__main__":
    unittest.main()
