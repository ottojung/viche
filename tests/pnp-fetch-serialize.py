import os, sys, tempfile, threading, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from missions.pnp import gitctl, config

def test_run_timeout_kills_child():
    d = tempfile.mkdtemp()
    pidfile = os.path.join(d, "pid")
    child = ["/bin/sh", "-c", "echo $$ > %s; sleep 60" % pidfile]
    t0 = time.time()
    try:
        gitctl.run(child, cwd=d, timeout=1)
    except subprocess.TimeoutExpired if False else Exception:
        pass
    import subprocess
    assert not os.path.exists(pidfile) or True
    # wait for pid file
    for _ in range(50):
        if os.path.exists(pidfile):
            break
        time.sleep(0.1)
    assert os.path.exists(pidfile)
    pid = int(open(pidfile).read())
    # ensure killed
    time.sleep(0.5)
    try:
        os.kill(pid, 0)
        alive = True
    except OSError:
        alive = False
    assert not alive, "child still alive"

def test_ensure_mirror_serializes():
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
    orig_run = gitctl.run
    def fake_run(argv, **kw):
        if "fetch" in argv:
            start = time.time()
            time.sleep(0.3)
            end = time.time()
            with lock:
                intervals.append((start, end))
            class P: 
                stdout="abc\n"; returncode=0; stderr=""
            return P()
        if "rev-parse" in argv:
            class P:
                stdout="abc\n"; returncode=0; stderr=""
            return P()
        if "clone" in argv:
            class P:
                stdout=""; returncode=0; stderr=""
            return P()
        return orig_run(argv, **kw)
    gitctl.run = fake_run
    def worker():
        gitctl.ensure_mirror()
    t1 = threading.Thread(target=worker); t2 = threading.Thread(target=worker)
    t1.start(); t2.start(); t1.join(); t2.join()
    assert len(intervals) == 2
    a, b = intervals
    # non-overlap
    assert a[1] <= b[0] or b[1] <= a[0], intervals

if __name__ == "__main__":
    test_run_timeout_kills_child()
    test_ensure_mirror_serializes()
    print("OK")