#!/usr/bin/env python3
"""Hermetic tests for exact, lease-scoped compiler reclamation."""
import fcntl
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from missions.pnp import config, state, watchdog, compile as compiler, assignment, frontier

GAP = "L-meta-1662"
LIVE = "L-meta-1665"


class WatchdogTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.patches = patch.multiple(config, GAPS_DIR=str(self.root / "gaps"),
                                      WORKTREES_DIR=str(self.root / "worktrees"),
                                      CACHE_DIR=str(self.root / "cache"))
        self.patches.start()
        self.addCleanup(self.patches.stop)
        self.stale = self.worktree(GAP, "STALE")
        self.live = self.worktree(LIVE, "RESEARCHING")
        self.unrelated = self.root / "unrelated"
        self.unrelated.mkdir()
        self.binary = self.root / "checklemma"
        # GNU coreutils can be a multicall binary on CI; renaming sleep
        # then fails before the watchdog test has a live process.
        shutil.copyfile(sys.executable, self.binary)
        self.binary.chmod(0o700)

    def worktree(self, gap, status):
        state.create(gap, state=status, lease="lease-" + gap)
        cwd = Path(state.gap_dir(gap), "path", "lean")
        cwd.mkdir(parents=True)
        return cwd

    def spawn(self, cwd, executable=None, env=None):
        p = subprocess.Popen(
            [str(executable), "90"] if executable else
            [str(self.binary), "-c", "import time; time.sleep(90)"],
            cwd=cwd, env=(env or os.environ) | {"PYTHONHOME": sys.base_prefix})
        def cleanup():
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()
        self.addCleanup(cleanup)
        end = time.monotonic() + 3
        while time.monotonic() < end:
            try:
                if Path("/proc", str(p.pid), "exe").resolve(strict=True) == (executable or self.binary):
                    break
            except OSError:
                pass
            time.sleep(.02)
        return p

    def test_exact_stale_compiler_only(self):
        stale = self.spawn(self.stale)
        live = self.spawn(self.live)
        unrelated = self.spawn(self.unrelated)
        ordinary = self.spawn(self.stale, Path(shutil.which("sleep")).resolve())
        watchdog.scan()
        self.assertEqual(stale.wait(timeout=3), -signal.SIGTERM)
        for child in (live, unrelated, ordinary):
            self.assertIsNone(child.poll())

    def test_reacquisition_before_signal(self):
        p = self.spawn(self.stale)
        entry = Path("/proc", str(p.pid))
        ident = watchdog.identity(entry)
        self.assertEqual(ident[0], GAP)
        state.reacquire(GAP, lease="new-lease")
        with patch.object(watchdog, "send") as send:
            self.assertIsNone(watchdog.stop_if_terminal(entry, ident, {}, 0))
            send.assert_not_called()
        self.assertIsNone(p.poll())

    def test_orphaned_managed_compiler_on_superseded_lease(self):
        env = dict(os.environ, PNP_MANAGED_COMPILER="1",
                   PNP_PUBLISH_GAP=GAP, PNP_PUBLISH_LEASE="lease-" + GAP)
        old = self.spawn(self.stale, env=env)
        state.reacquire(GAP, lease="new-lease")
        current = self.spawn(self.stale, env=dict(env, PNP_PUBLISH_LEASE="new-lease"))
        watchdog.scan()
        self.assertEqual(old.wait(timeout=3), -signal.SIGTERM)
        self.assertIsNone(current.poll())

    def test_unreadable_state_and_busy_lock(self):
        p = self.spawn(self.stale)
        lock = os.open(Path(state.gap_dir(GAP), ".lock"), os.O_RDWR)
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertEqual(watchdog.scan(), {})
            self.assertIsNone(p.poll())
        finally:
            os.close(lock)
        Path(state.state_path(GAP)).write_text("{broken")
        self.assertEqual(watchdog.scan(), {})
        self.assertIsNone(p.poll())

    def test_term_grace_and_kill_only_if_still_obsolete(self):
        p = self.spawn(self.stale)
        entry = Path("/proc", str(p.pid))
        ident = watchdog.identity(entry)
        with patch.object(watchdog, "send") as send:
            first = watchdog.stop_if_terminal(entry, ident, {}, 10)
            self.assertEqual(send.call_args.args[1], signal.SIGTERM)
            send.reset_mock()
            watchdog.stop_if_terminal(entry, ident, dict([first]), 11)
            send.assert_not_called()
            watchdog.stop_if_terminal(entry, ident, dict([first]), 14)
            self.assertEqual(send.call_args.args[1], signal.SIGKILL)
            send.reset_mock()
            state.reacquire(GAP, lease="new-lease")
            watchdog.stop_if_terminal(entry, ident, dict([first]), 15)
            send.assert_not_called()

    def test_mismatched_identity_never_signalled(self):
        p = self.spawn(self.stale)
        entry = Path("/proc", str(p.pid))
        gap, start = watchdog.identity(entry)
        with patch.object(watchdog, "send") as send:
            self.assertIsNone(watchdog.stop_if_terminal(entry, (gap, start + 1), {}, 0))
            send.assert_not_called()

    def test_requires_exact_local_assignment_for_managed_build(self):
        original = Path.cwd()
        try:
            os.chdir(self.live)
            with patch.object(compiler, "run") as run:
                self.assertEqual(compiler.main(["--", "lean", "test.lean"]), 75)
                self.assertEqual(compiler.main(["--gap", GAP, "--lease", "lease-" + GAP,
                                                "--", "lean", "test.lean"]), 75)
                self.assertEqual(compiler.main(["--gap", LIVE, "--lease", "wrong",
                                                "--", "lean", "test.lean"]), 75)
                run.assert_not_called()
        finally:
            os.chdir(original)

    def test_bound_root_lake_command_uses_project_directory(self):
        root = self.live.parent
        (self.live / "lakefile.toml").touch()
        (self.live / "Inner.lean").touch()
        (root / "Outer.lean").touch()
        self.assertEqual(compiler.project_command(["lake", "build", "+PEqualNP.Defs"], root),
                         (["lake", "build", "+PEqualNP.Defs"], self.live))
        for cmd, source in ((["lake", "env", "lean"], "lean/Inner.lean"),
                            (["lake", "lean"], "Outer.lean")):
            self.assertEqual(compiler.project_command(cmd + [source], root),
                             (cmd + [str(root / source)], self.live))
        self.assertEqual(compiler.project_command(["lake", "env", "lean", "Inner.lean"], root),
                         (["lake", "env", "lean", "Inner.lean"], self.live))
        self.assertEqual(compiler.project_command(["lean", "Outer.lean"], root),
                         (["lean", "Outer.lean"], root))
        self.assertEqual(compiler.project_command(["lake", "build"], self.live),
                         (["lake", "build"], self.live))
        self.assertEqual(compiler.project_command(["lake", "build"], self.unrelated),
                         (["lake", "build"], self.unrelated))

    def test_unprepared_workspace_cache_only_guidance(self):
        path = self.live / "Candidate.lean"
        path.write_text("import PEqualNP.Defs\n")
        args = ["lake", "env", "lean", str(path)]
        msg = compiler.unprepared_workspace(args, self.live)
        self.assertIn("UNPREPARED WORKSPACE", msg)
        self.assertIn("not a proof defect", msg)
        self.assertIn("python3 -m missions.pnp.compile --light -- lake build --no-build +PEqualNP.Defs", msg)
        self.assertIn("not a proof check", msg)
        self.assertIn("Do not use --light for a full build", msg)
        # A diagnostic is not evidence, and must not launch a compiler.
        original = Path.cwd()
        try:
            os.chdir(self.live)
            with patch.object(compiler, "run") as run:
                self.assertEqual(compiler.main(["--", *args]), 75)
                run.assert_not_called()
        finally:
            os.chdir(original)
        path.write_text("import Mathlib\n")
        self.assertIsNone(compiler.unprepared_workspace(args, self.live))
        path.write_text("import PEqualNP.Defs\n")
        (self.live / ".lake/build/lib/lean/PEqualNP").mkdir(parents=True)
        self.assertIsNone(compiler.unprepared_workspace(args, self.live))

    def test_normalized_root_command_still_requires_binding(self):
        root = self.live.parent
        (self.live / "lakefile.toml").touch()
        original = Path.cwd()
        try:
            os.chdir(root)
            with patch.object(compiler, "run") as run:
                self.assertEqual(compiler.main(["--", "lake", "build", "+PEqualNP.Defs"]), 75)
                run.assert_not_called()
        finally:
            os.chdir(original)

    def test_binding_survives_reacquisition_without_adopting_new_lease(self):
        state.event(LIVE, "acquired")
        prepared = assignment.prepare(LIVE, checkout=False)
        cwd = Path(prepared["cwd"])
        self.assertEqual(cwd, self.live.parent)
        self.assertEqual(assignment.resolve(cwd=cwd), (LIVE, "lease-" + LIVE))
        self.assertEqual(assignment.resolve(LIVE, LIVE, cwd=cwd), (LIVE, "lease-" + LIVE))
        state.transition(LIVE, "STALE")
        state.reacquire(LIVE, lease="new-lease", lease_expires_at=time.time()+900)
        new = Path(assignment.prepare(LIVE, checkout=False)["cwd"])
        self.assertNotEqual(cwd, new)
        self.assertEqual(assignment.resolve(cwd=cwd), (LIVE, "lease-" + LIVE))
        self.assertEqual(assignment.resolve(cwd=new), (LIVE, "new-lease"))
        self.assertEqual(frontier.checkpoint(*assignment.resolve(cwd=cwd))["decision"], "stop")
        self.assertEqual(frontier.checkpoint(*assignment.resolve(cwd=new))["decision"], "continue")
        self.assertEqual(watchdog.assignment(new), LIVE)

    def test_missing_or_placeholder_identity_is_not_supersession(self):
        with self.assertRaises(ValueError):
            assignment.resolve(LIVE, LIVE, cwd=self.unrelated)
        with self.assertRaises(ValueError):
            assignment.resolve(cwd=self.live)

    def test_singleton_ensure(self):
        os.makedirs(config.CACHE_DIR, exist_ok=True)
        lock = os.open(watchdog.lock_path(), os.O_CREAT | os.O_RDWR, 0o600)
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with patch.object(watchdog.subprocess, "Popen") as launch:
                watchdog.ensure()
                launch.assert_not_called()
        finally:
            os.close(lock)


if __name__ == "__main__":
    unittest.main()
