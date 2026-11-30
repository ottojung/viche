"""Publisher checkout robustness: locked worktrees and branch detection.

Regression for a publication stall where a prior attempt left a locked
worktree on the deterministic branch. `git branch --list` then prints the
branch with a '+ ' prefix, which broke the exact-name comparison in
fresh_worktree and forced a `worktree add -b` that fails because the branch
already exists. Freezing a correction then retried the same failure forever.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from missions.pnp import config, gitctl  # noqa: E402


def git(*args, cwd=None):
    proc = subprocess.run(["git", *args], cwd=cwd, capture_output=True,
                          text=True)
    if proc.returncode != 0:
        raise AssertionError("git %s failed: %s" %
                             (" ".join(args), proc.stderr.strip()))
    return proc.stdout.strip()


class FreshWorktreeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="pnp-fresh-wt-")
        self.mirror = os.path.join(self.tmp, "fork.git")
        self.wtroot = os.path.join(self.tmp, "worktrees")
        os.makedirs(self.wtroot)
        git("init", "--bare", "--quiet", "-b", "main", self.mirror)
        seed = os.path.join(self.tmp, "seed")
        git("init", "--quiet", "-b", "main", seed)
        with open(os.path.join(seed, "README"), "w") as handle:
            handle.write("seed\n")
        git("add", "README", cwd=seed)
        git("-c", "user.name=T", "-c", "user.email=t@example.invalid",
            "commit", "-q", "-m", "seed", cwd=seed)
        git("remote", "add", "origin", self.mirror, cwd=seed)
        git("push", "-q", "origin", "main", cwd=seed)
        self.base = git("rev-parse", "refs/heads/main", cwd=self.mirror)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _patch(self):
        return (patch.object(gitctl, "MIRROR", self.mirror),
                patch.object(config, "WORKTREES_DIR", self.wtroot))

    def test_new_branch_created_when_absent(self):
        a, b = self._patch()
        with a, b:
            path = gitctl.fresh_worktree("L-meta-new", self.base,
                                         "pnp/l_meta_new")
            self.assertEqual(git("rev-parse", "HEAD", cwd=path), self.base)
            self.assertTrue(os.path.isfile(os.path.join(path, "README")))

    def test_locked_worktree_does_not_block_reuse(self):
        a, b = self._patch()
        with a, b:
            branch = "pnp/l_meta_locked"
            first = gitctl.fresh_worktree("L-meta-locked", self.base, branch)
            # Simulate a prior publisher attempt that left the worktree locked
            # and its branch registered as checked out elsewhere ('+ ' prefix).
            subprocess.run(["git", "--git-dir=" + self.mirror, "worktree",
                            "lock", first], capture_output=True)
            listed = git("branch", "--list", branch, cwd=self.mirror)
            self.assertIn("+", listed)
            # A retry must unlock, remove, prune and reuse the existing branch
            # instead of failing on a duplicate `worktree add -b`.
            second = gitctl.fresh_worktree("L-meta-locked", self.base, branch)
            self.assertEqual(first, second)
            self.assertEqual(git("rev-parse", "HEAD", cwd=second), self.base)
            self.assertTrue(os.path.isfile(os.path.join(second, "README")))

    def test_worktree_add_uses_extended_timeout(self):
        from missions.pnp import mirror
        a, b = self._patch()
        seen = []
        real = mirror.command

        def spy(argv, **kwargs):
            if "worktree" in argv and "add" in argv:
                seen.append(kwargs.get("seconds"))
            return real(argv, **kwargs)

        with a, b, patch.object(mirror, "command", side_effect=spy):
            gitctl.fresh_worktree("L-meta-timeout", self.base,
                                  "pnp/l_meta_timeout")
        self.assertTrue(seen, "no worktree add observed")
        self.assertGreaterEqual(seen[0], 600)


if __name__ == "__main__":
    unittest.main()
