"""Hermetic tests for serialized, timeout-safe mirror fetching.

No live network or canonical state is used: run_group is exercised on a local
throwaway child, and ensure_mirror's git calls are mocked.
"""
import os
import subprocess
import sys
import tempfile
import threading
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from missions.pnp import gitctl, config


def test_run_still_uses_subprocess_run():
    """Ordinary git calls keep the mockable subprocess.run path.

    tests/pnp-pipeline.py::TestGitRunCwd patches gitctl.subprocess.run; routing
    every call through Popen broke that contract. Only the fetch uses run_group.
    """
    seen = {}

    class FakeResult:
        returncode = 0
        stdout = ""
        stderr = ""

    def fake_run(argv, cwd=None, **kw):
        seen["called"] = True
        return FakeResult()

    orig = gitctl.subprocess.run
    gitctl.subprocess.run = fake_run
    try:
        gitctl.run(["git", "ls-remote", "--heads", "url", "refs/heads/x"])
    finally:
        gitctl.subprocess.run = orig
    assert seen.get("called"), "run() no longer uses subprocess.run"


def test_run_group_timeout_kills_child():
    """run_group kills the entire process group on timeout (no orphan child)."""
    d = tempfile.mkdtemp()
    pidfile = os.path.join(d, "pid")
    child = ["/bin/sh", "-c", "echo $$ > %s; sleep 60" % pidfile]
    try:
        gitctl.run_group(child, cwd=d, timeout=1)
    except subprocess.TimeoutExpired:
        pass
    for _ in range(50):
        if os.path.exists(pidfile):
            break
        time.sleep(0.1)
    assert os.path.exists(pidfile), "child never started"
    pid = int(open(pidfile).read().strip())
    time.sleep(0.3)
    try:
        os.kill(pid, 0)
        alive = True
    except OSError:
        alive = False
    assert not alive, "child process group survived run_group timeout"


def test_ensure_mirror_serializes():
    """Concurrent ensure_mirror() fetches do not overlap (cross-process lock)."""
    d = tempfile.mkdtemp()
    config.CACHE_DIR = d
    gitctl.MIRROR = os.path.join(d, "fork.git")
    os.makedirs(gitctl.MIRROR, exist_ok=True)
    with open(os.path.join(gitctl.MIRROR, "HEAD"), "w") as f:
        f.write("ref: refs/heads/main\n")
    gitctl.upstream_url = lambda: "https://example/upstream.git"
    gitctl.fork_url = lambda: "https://example/fork.git"
    intervals = []
    lock = threading.Lock()

    class P:
        stdout = "abc\n"
        returncode = 0
        stderr = ""

    def record_fetch(argv, **kw):
        start = time.time()
        time.sleep(0.3)
        end = time.time()
        with lock:
            intervals.append((start, end))
        return P()

    orig_run, orig_group = gitctl.run, gitctl.run_group
    gitctl.run = lambda argv, **kw: P()       # clone / rev-parse
    gitctl.run_group = record_fetch           # the fetch
    try:
        threads = [threading.Thread(target=gitctl.ensure_mirror) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    finally:
        gitctl.run, gitctl.run_group = orig_run, orig_group
    assert len(intervals) == 2, intervals
    a, b = intervals
    assert a[1] <= b[0] or b[1] <= a[0], "fetches overlapped: %r" % (intervals,)


if __name__ == "__main__":
    test_run_still_uses_subprocess_run()
    test_run_group_timeout_kills_child()
    test_ensure_mirror_serializes()
    print("OK")
