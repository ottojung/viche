import contextlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from missions.pnp import assignment, config, retention, state


def git(path, *args):
    return subprocess.check_output(["git", "-C", str(path), *args],
                                   stderr=subprocess.STDOUT).decode().strip()


class Retention(unittest.TestCase):
    def test_pressure_turn_does_not_reclaim_without_pressure(self):
        with patch.object(retention.build_control,"disk_headroom",return_value=41*1024**3):
            self.assertEqual(retention.pressure_turn()["status"],"no-pressure")

    def test_pressure_turn_reclaims_orphans_under_pressure(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); gaps = root / "gaps"; gaps.mkdir()
            (gaps / "L-meta-1").mkdir()
            with patch.object(config, "GAPS_DIR", str(gaps)), \
                 patch.object(config, "CACHE_DIR", str(root / "cache")), \
                 patch.object(config, "WORKTREES_DIR", str(root / "publish")), \
                 patch.object(retention.build_control, "disk_headroom", return_value=20*1024**3), \
                 patch.object(retention.state, "load", return_value={"state": "ACCEPTED"}), \
                 patch.object(retention, "reclaim_compiled", return_value=0), \
                 patch.object(retention, "reclaim_orphans",
                              return_value={"counts": {"reclaimed": 2}, "saved_kib": 1024}) as rec:
                result = retention.pressure_turn()
            rec.assert_called_once()
            self.assertEqual(result["counts"].get("orphan:reclaimed"), 2)
            self.assertEqual(result["saved_bytes"], 1024 * 1024)

    def test_pressure_cursor_advances_within_gap(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);gaps=root/"gaps";cache=root/"cache";cache.mkdir()
            g=gaps/"L-meta-1"
            for name in ("a","b","c"):
                path=g/"attempts"/name/"path"
                path.mkdir(parents=True);(path/".git").write_text("fixture")
            (cache/"retention-pressure.cursor").write_text(json.dumps({"gap":"L-meta-1","path":"attempts/a/path"}))
            seen=[]
            with patch.object(config,"GAPS_DIR",str(gaps)),patch.object(config,"CACHE_DIR",str(cache)),patch.object(config,"WORKTREES_DIR",str(root/"publish")),patch.object(retention.build_control,"disk_headroom",return_value=20*1024**3),patch.object(retention.state,"load",return_value={"state":"ACCEPTED"}),patch.object(retention,"reclaim_compiled",side_effect=lambda p,**kw:seen.append(p) or 0):
                result=retention.pressure_turn()
            self.assertEqual([p.parent.name for p in seen],["b","c"])
            self.assertEqual(result["cursor"],{"gap":"L-meta-1","path":None})

    def test_pressure_turn_skips_busy_worktree_and_continues(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);gaps=root/"gaps";cache=root/"cache";cache.mkdir()
            g=gaps/"L-meta-1"
            for name in ("a","b","c"):
                path=g/"attempts"/name/"path"
                path.mkdir(parents=True);(path/".git").write_text("fixture")
            seen=[]
            def reclaim(path,**kw):
                seen.append(path.parent.name)
                if path.parent.name=="a":
                    raise BlockingIOError
                return 0
            with patch.object(config,"GAPS_DIR",str(gaps)),patch.object(config,"CACHE_DIR",str(cache)),patch.object(config,"WORKTREES_DIR",str(root/"publish")),patch.object(retention.build_control,"disk_headroom",return_value=20*1024**3),patch.object(retention.state,"load",return_value={"state":"ACCEPTED"}),patch.object(retention,"reclaim_compiled",side_effect=reclaim):
                result=retention.pressure_turn()
            self.assertEqual(seen,["a","b","c"])
            self.assertEqual(result["counts"].get("busy"),1)
            self.assertEqual(result["cursor"],{"gap":"L-meta-1","path":None})

    def test_sweep_respects_deadline(self):
        with tempfile.TemporaryDirectory() as d:
            gaps = Path(d) / "gaps"
            for i in range(5):
                path = gaps / f"L-meta-{i}" / "attempts" / "a" / "path"
                path.mkdir(parents=True)
                (path / ".git").write_text("fixture")
            calls = []
            clock = iter(range(100))
            with patch.object(config, "GAPS_DIR", str(gaps)), \
                 patch.object(retention, "terminal", return_value=True), \
                 patch.object(retention.state, "load", return_value={}), \
                 patch.object(retention, "compact",
                              side_effect=lambda p, deadline=None: calls.append(p) or "in_use"), \
                 patch.object(retention.time, "monotonic", side_effect=lambda: next(clock)):
                result = retention.sweep(seconds=2)
            self.assertEqual(result["counts"].get("time_budget"), 1)
            self.assertLess(len(calls), 5)

    def test_orphaned_worktree_is_skipped_not_errored(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            gaps = root / "gaps"
            path = gaps / "L-meta-1" / "attempts" / "a" / "path"
            path.mkdir(parents=True)
            (path / ".git").write_text("gitdir: /nonexistent/fork.git/worktrees/path1\n")
            with patch.object(config, "GAPS_DIR", str(gaps)), \
                 patch.object(config, "WORKTREES_DIR", str(root / "publish")):
                self.assertTrue(retention.orphaned(path))
                self.assertEqual(retention.compact(path), "orphaned")
                self.assertEqual(retention.reclaim_compiled(path), 0)
            # A surviving gitdir, or a real .git directory, is not orphaned.
            gitdir = root / "fork.git" / "worktrees" / "path2"
            gitdir.mkdir(parents=True)
            (path / ".git").write_text(f"gitdir: {gitdir}\n")
            self.assertFalse(retention.orphaned(path))
            other = root / "repo"
            (other / ".git").mkdir(parents=True)
            self.assertFalse(retention.orphaned(other))

    def test_generated_file_allowlist(self):
        base=Path("/fixture/build")
        self.assertTrue(retention.generated_build_file(base/"lib/x.olean",base))
        self.assertTrue(retention.generated_build_file(base/"ir/x.c",base))
        self.assertFalse(retention.generated_build_file(base/"lib/x.c",base))
        self.assertTrue(retention.generated_build_file(base/"bin/checklemma",base))
        self.assertFalse(retention.generated_build_file(base/"bin/other",base))
        self.assertFalse(retention.generated_build_file(base/"other/checklemma",base))
        self.assertFalse(retention.generated_build_file(base/"notes.txt",base))
        self.assertFalse(retention.generated_build_file(base/"proof.lean",base))

    def test_exited_process_is_not_a_live_reference(self):
        with tempfile.TemporaryDirectory() as d:
            proc = Path(d) / "1"
            proc.mkdir()
            self.assertTrue(retention.exited_process(proc))
            (proc / "stat").write_text("1 (name (with parentheses)) Z 0 0")
            self.assertTrue(retention.exited_process(proc))
            (proc / "stat").write_text("1 (name) S 0 0")
            self.assertFalse(retention.exited_process(proc))
            (proc / "stat").write_text("malformed")
            self.assertFalse(retention.exited_process(proc))

    def test_terminal_only_preserves_unique_and_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            gaps = root / "gaps"
            with patch.object(config, "STATE_ROOT", str(root)), patch.object(config, "GAPS_DIR", str(gaps)):
                rec = state.create("L-meta-7", state="LEASED", lease="fixture")
                path = Path(assignment.prepare("L-meta-7", checkout=False, worker="general")["cwd"])
                path.mkdir()
                git(path, "init", "-q")
                outside = path / retention.OUT
                outside.mkdir(parents=True)
                (outside / "clean.lean").write_text("a" * 1000000)
                (outside / "changed.lean").write_text("old")
                (path / ".gitignore").write_text("*.ignored\n")
                git(path, "add", ".")
                git(path, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                    "-c", "commit.gpgsign=false", "commit", "-qm", "fixture")
                (outside / "changed.lean").write_text("unique change")
                (outside / "new.lean").write_text("new result")
                (outside / "scratch.ignored").write_text("ignored result")
                with patch.object(retention, "idle", return_value=True):
                    self.assertEqual(retention.compact(path), "active_or_unbound")
                    rec["state"] = "RELEASED"
                    state.save(rec)
                    with patch.object(retention, "idle", return_value=False):
                        self.assertEqual(retention.compact(path), "in_use")
                    self.assertGreater(retention.compact(path), 0)
                    self.assertEqual(retention.compact(path), "already")
                self.assertFalse((outside / "clean.lean").exists())
                self.assertEqual((outside / "changed.lean").read_text(), "unique change")
                self.assertEqual((outside / "new.lean").read_text(), "new result")
                self.assertEqual((outside / "scratch.ignored").read_text(), "ignored result")
                self.assertTrue((path.parent / "storage-delta.tar.gz").is_file())
                info = json.loads((path.parent / "storage-compact.json").read_text())
                self.assertEqual(git(path, "rev-parse", info["ref"]), info["base"])
                git(path, "sparse-checkout", "disable")
                self.assertEqual((outside / "clean.lean").stat().st_size, 1000000)


class OrphanReclamation(unittest.TestCase):
    def test_orphan_common_requires_missing_admin(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); common = root / "fork.git"
            (common / "objects").mkdir(parents=True)
            (common / "HEAD").write_text("ref: refs/heads/x\n")
            wt = root / "path"; wt.mkdir()
            (wt / ".git").write_text(f"gitdir: {common}/worktrees/gone\n")
            self.assertEqual(retention.orphan_common(wt), common)
            (wt / ".git").write_text("gitdir: /nonexistent/other/gone\n")
            self.assertIsNone(retention.orphan_common(wt))
            (common / "worktrees" / "live").mkdir(parents=True)
            (wt / ".git").write_text(f"gitdir: {common}/worktrees/live\n")
            self.assertIsNone(retention.orphan_common(wt))

    def test_reclaim_orphan_preserves_all_content(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); gaps = root / "gaps"; state_root = root / "state"
            gap = "L-meta-1"; wt = gaps / gap / "attempts" / "a" / "path"
            wt.mkdir(parents=True)
            common = root / "fork.git"
            subprocess.check_call(["git", "init", "-q", "--bare", str(common)])
            tracked = b"tracked proof\n"
            subprocess.check_output(["git", "--git-dir", str(common), "hash-object",
                                     "-w", "--stdin"], input=tracked)
            (wt / "Proof.lean").write_bytes(tracked)
            (wt / "NOTES.md").write_text("unique research note\n")
            (wt / ".git").write_text(f"gitdir: {common}/worktrees/gone\n")
            with patch.object(config, "GAPS_DIR", str(gaps)), \
                 patch.object(config, "STATE_ROOT", str(state_root)), \
                 patch.object(retention, "idle", return_value=True), \
                 patch.object(retention, "extra_clear", return_value=True), \
                 patch.object(retention.state, "load", return_value={"state": "ACCEPTED"}):
                result = retention.reclaim_orphans(dry_run=False, limit=1)
            self.assertEqual(result["counts"].get("reclaimed"), 1)
            self.assertFalse(wt.exists())
            marker = wt.parent / "storage-orphan.json"
            self.assertTrue(marker.is_file())
            row = json.loads(marker.read_text())
            listed = subprocess.check_output(["git", "--git-dir", str(common),
                                              "ls-tree", "-r", row["commit"]]).decode()
            self.assertIn("Proof.lean", listed)
            self.assertIn("NOTES.md", listed)
            blob = subprocess.check_output(["git", "--git-dir", str(common), "rev-parse",
                                            row["commit"] + ":NOTES.md"]).decode().strip()
            self.assertEqual(subprocess.check_output(
                ["git", "--git-dir", str(common), "cat-file", "-p", blob]),
                b"unique research note\n")

    def test_dir_symlink_is_archived_not_dropped(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); gaps = root / "gaps"; state_root = root / "state"
            wt = gaps / "L-meta-2" / "attempts" / "a" / "path"
            wt.mkdir(parents=True)
            (wt / "target.d").mkdir()
            (wt / "target.d" / "inner.txt").write_text("inner\n")
            (wt / "link.d").symlink_to("target.d")
            common = root / "fork.git"
            subprocess.check_call(["git", "init", "-q", "--bare", str(common)])
            (wt / ".git").write_text(f"gitdir: {common}/worktrees/gone\n")
            with patch.object(config, "GAPS_DIR", str(gaps)), \
                 patch.object(config, "STATE_ROOT", str(state_root)), \
                 patch.object(retention, "idle", return_value=True), \
                 patch.object(retention, "extra_clear", return_value=True), \
                 patch.object(retention.state, "load", return_value={"state": "ACCEPTED"}):
                result = retention.reclaim_orphans(dry_run=False, limit=1)
            self.assertEqual(result["counts"].get("reclaimed"), 1)
            self.assertFalse(wt.exists())
            row = json.loads((wt.parent / "storage-orphan.json").read_text())
            listed = subprocess.check_output(["git", "--git-dir", str(common),
                                              "ls-tree", "-r", row["commit"]]).decode()
            self.assertIn("120000", [line.split()[0] for line in listed.splitlines()
                                     if line.endswith("\tlink.d")])

    def test_busy_gap_does_not_abort_sweep(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); gaps = root / "gaps"; state_root = root / "state"
            common = root / "fork.git"
            subprocess.check_call(["git", "init", "-q", "--bare", str(common)])
            wts = {}
            for gap in ("L-meta-1", "L-meta-2"):
                wt = gaps / gap / "attempts" / "a" / "path"
                wt.mkdir(parents=True)
                (wt / "keep.txt").write_text(gap + "\n")
                (wt / ".git").write_text(f"gitdir: {common}/worktrees/gone\n")
                wts[gap] = wt

            def gap_lock(gap):
                if gap == "L-meta-1":
                    raise BlockingIOError
                return contextlib.nullcontext()

            with patch.object(config, "GAPS_DIR", str(gaps)), \
                 patch.object(config, "STATE_ROOT", str(state_root)), \
                 patch.object(retention, "gap_lock", gap_lock), \
                 patch.object(retention, "idle", return_value=True), \
                 patch.object(retention, "extra_clear", return_value=True), \
                 patch.object(retention.state, "load", return_value={"state": "ACCEPTED"}):
                result = retention.reclaim_orphans(dry_run=False, limit=2)
            self.assertEqual(result["counts"].get("busy_gap"), 1)
            self.assertEqual(result["counts"].get("reclaimed"), 1)
            self.assertTrue(wts["L-meta-1"].exists())
            self.assertFalse(wts["L-meta-2"].exists())

    def test_unreadable_dir_fails_closed(self):
        if os.geteuid() == 0:
            self.skipTest("root bypasses directory permissions")
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); gaps = root / "gaps"; state_root = root / "state"
            wt = gaps / "L-meta-3" / "attempts" / "a" / "path"
            wt.mkdir(parents=True)
            (wt / "keep.txt").write_text("keep\n")
            blocked = wt / "blocked"
            blocked.mkdir()
            (blocked / "hidden.txt").write_text("hidden\n")
            blocked.chmod(0)
            common = root / "fork.git"
            subprocess.check_call(["git", "init", "-q", "--bare", str(common)])
            (wt / ".git").write_text(f"gitdir: {common}/worktrees/gone\n")
            try:
                with patch.object(config, "GAPS_DIR", str(gaps)), \
                     patch.object(config, "STATE_ROOT", str(state_root)), \
                     patch.object(retention, "idle", return_value=True), \
                     patch.object(retention, "extra_clear", return_value=True), \
                     patch.object(retention.state, "load", return_value={"state": "ACCEPTED"}):
                    result = retention.reclaim_orphans(dry_run=False, limit=1)
            finally:
                blocked.chmod(0o700)
            self.assertTrue(wt.exists(), "worktree deleted despite unreadable content")
            self.assertNotIn("reclaimed", result["counts"])
            self.assertIn("error", result["counts"])


if __name__ == "__main__":
    unittest.main()
