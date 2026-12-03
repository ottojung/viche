import pathlib
import subprocess
import tempfile
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from missions.pnp import research_workspace as w


def git(path, *args):
    return subprocess.check_output(["git", "-C", str(path), *args],
                                   stderr=subprocess.STDOUT).decode().strip()


class SparseWorkspace(unittest.TestCase):
    def test_pinned_outside_and_isolation(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            repo = root / "repo"
            repo.mkdir()
            git(repo, "init", "-q")
            out = repo / w.OUTSIDE
            out.mkdir(parents=True)
            (repo / "lean/lean-toolchain").write_text("test")
            (out / "A.lean").write_text("import PEqualNP.Outside.B\n")
            (out / "B.lean").write_text("def b := 1\n")
            (out / "Huge.lean").write_text("a" * 1000000)
            git(repo, "add", ".")
            git(repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "-c", "commit.gpgsign=false", "commit", "-qm", "fixture")
            head = git(repo, "rev-parse", "HEAD")
            dest = root / "worker"
            w.create(str(repo / ".git"), dest, head, ["PEqualNP.Outside.A"])
            self.assertTrue((dest / w.OUTSIDE / "A.lean").exists())
            self.assertTrue((dest / w.OUTSIDE / "B.lean").exists())
            self.assertFalse((dest / w.OUTSIDE / "Huge.lean").exists())
            self.assertTrue((repo / w.OUTSIDE / "Huge.lean").exists())
            self.assertEqual(git(dest, "status", "--porcelain"), "")
            self.assertEqual(len(git(dest, "show", "HEAD:" + w.OUTSIDE + "Huge.lean")), 1000000)
            (dest / w.OUTSIDE / "New.lean").write_text("unique")
            with self.assertRaises(Exception):
                w.restore_incomplete(str(repo / ".git"), dest, head, [])
            self.assertEqual((dest / w.OUTSIDE / "New.lean").read_text(), "unique")
            second = root / "partial"
            git(repo, "worktree", "add", "--detach", "--no-checkout", str(second), head)
            w.restore_incomplete(str(repo / ".git"), second, head, [])
            self.assertTrue((second / "lean/lean-toolchain").exists())
            self.assertFalse((second / w.OUTSIDE / "A.lean").exists())
            git(second, "sparse-checkout", "add", "/" + w.OUTSIDE + "A.lean")
            self.assertTrue((second / w.OUTSIDE / "A.lean").exists())
            self.assertEqual(git(second, "status", "--porcelain"), "")
            git(dest, "sparse-checkout", "disable")
            self.assertEqual((dest / w.OUTSIDE / "Huge.lean").stat().st_size, 1000000)

    def test_cone_sparse_index_matches_noncone_and_file_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            repo = root / "repo"
            repo.mkdir()
            git(repo, "init", "-q")
            files = {
                "README": "root", "lean/lean-toolchain": "toolchain",
                "lean/PEqualNP/Defs.lean": "root module",
                "lean/PEqualNP/Defs/X.lean": "def x := 0",
                "lean/PEqualNP/Library/Y.lean": "def y := 1",
                "tools/run": "script", "lean/tests/T.lean": "test",
                w.OUTSIDE + "A.lean": "import PEqualNP.Outside.B",
                w.OUTSIDE + "B.lean": "def b := 1",
                ".gitignore": "*.ignored",
            }
            files.update({w.OUTSIDE + f"Large{i:05d}.lean": str(i) for i in range(3000)})
            for name, text in files.items():
                path = repo / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
            git(repo, "add", ".")
            git(repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "-c", "commit.gpgsign=false", "commit", "-qm", "fixture")
            head = git(repo, "rev-parse", "HEAD")
            mirror = str(repo / ".git")
            dest = root / "worker"
            w.create(mirror, dest, head, ["PEqualNP.Defs"])
            self.assertEqual(git(dest, "config", "--get", "core.sparseCheckoutCone"), "true")
            self.assertEqual(git(dest, "config", "--get", "index.sparse"), "true")
            self.assertTrue("040000 " in git(dest, "ls-files", "--sparse", "--stage"), "expected sparse directory entry")
            self.assertIn(w.OUTSIDE, git(dest, "ls-files", "--sparse", "--stage"))
            materialized = {str(p.relative_to(dest)) for p in dest.rglob("*")
                            if p.is_file() and p.name != ".git"}
            self.assertEqual(materialized, {f for f in files if not f.startswith(w.OUTSIDE)})
            self.assertEqual(git(dest, "status", "--porcelain"), "")
            self.assertEqual(git(dest, "show", "HEAD:" + w.OUTSIDE + "Large02999.lean"), "2999")
            # Actual agent instructions: a new local proof and ignored data
            # survive switching to a precise file-level selection.
            (dest / w.OUTSIDE).mkdir(parents=True, exist_ok=True)
            (dest / w.OUTSIDE / "New.lean").write_text("unique")
            (dest / w.OUTSIDE / "local.ignored").write_text("retained")
            git(dest, "sparse-checkout", "set", "--no-cone", "--no-sparse-index",
                *w.PATTERNS, "/" + w.OUTSIDE + "A.lean")
            git(dest, "sparse-checkout", "add", "/" + w.OUTSIDE + "B.lean")
            self.assertEqual((dest / w.OUTSIDE / "New.lean").read_text(), "unique")
            self.assertEqual((dest / w.OUTSIDE / "local.ignored").read_text(), "retained")
            self.assertTrue((dest / w.OUTSIDE / "A.lean").is_file())
            self.assertTrue((dest / w.OUTSIDE / "B.lean").is_file())
            self.assertFalse((dest / w.OUTSIDE / "Large02999.lean").exists())
            self.assertEqual(git(dest, "config", "--get", "core.sparseCheckoutCone"), "false")
            # Explicit pinned imports still get their transitive file closure.
            pinned = root / "pinned"
            w.create(mirror, pinned, head, ["PEqualNP.Outside.A"])
            self.assertTrue((pinned / w.OUTSIDE / "A.lean").is_file())
            self.assertTrue((pinned / w.OUTSIDE / "B.lean").is_file())
            self.assertFalse((pinned / w.OUTSIDE / "Large02999.lean").exists())
            self.assertEqual(git(pinned, "config", "--get", "core.sparseCheckoutCone"), "false")


if __name__ == "__main__":
    unittest.main()
