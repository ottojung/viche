import json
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

    def test_source_pressure_is_bounded_and_reserve_gated(self):
        from missions.pnp import terminal_source
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);gaps=root/"gaps";cache=root/"cache";cache.mkdir()
            g=gaps/"L-meta-1"
            for name in ("a","b","c"):
                path=g/"attempts"/name/"path"
                (path/terminal_source.DROP[0]).mkdir(parents=True)
                (path/".git").write_text("fixture")
            with patch.object(config,"GAPS_DIR",str(gaps)),patch.object(config,"CACHE_DIR",str(cache)),patch.object(config,"WORKTREES_DIR",str(root/"publish")),patch.object(retention.state,"load",return_value={"state":"ACCEPTED"}),patch.object(retention,"reclaim_compiled",return_value=0),patch.object(terminal_source,"compact",return_value={"status":"compacted","estimated_bytes":123}) as compact:
                with patch.object(retention.build_control,"disk_headroom",return_value=20*1024**3):
                    retention.pressure_turn();compact.assert_not_called()
                with patch.object(retention.build_control,"disk_headroom",return_value=2*1024**3):
                    result=retention.pressure_turn()
                    self.assertEqual(result["saved_bytes"],123)
                    self.assertEqual(result["counts"]["source_compacted"],1)
                    compact.assert_called_once()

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


if __name__ == "__main__":
    unittest.main()
