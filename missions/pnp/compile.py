"""One supervised entry point for research and publisher Lean compilation."""
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

from . import build_control as control, watchdog, state, assignment, evidence


def command(args):
    # No use of the upstream mkdir queue from managed builds. Both research
    # and publisher share the kernel locks above; retain the Lake artifact cache.
    tool = args[0] if args else ""
    if tool not in ("lake", "lean"):
        raise ValueError("expected lake or lean")
    if tool == "lake" and (len(args) < 2 or args[1] not in ("build", "env", "lean")):
        raise ValueError("expected lake build, lake env lean or lake lean")
    if args[:2] == ["lake", "env"] and (len(args) < 3 or args[2] != "lean"):
        raise ValueError("lake env must run lean")
    return [os.path.join(os.path.expanduser("~/.elan/bin"), tool)] + args[1:]


def run(args, cwd=None, heavy=True, publication=False,
        output=None, inherited=(), prelease=None):
    argv = command(args)
    # Avoid inheriting a researcher's custom path/options in publication.
    env = {k: v for k, v in os.environ.items()
           if not ((publication or prelease or os.environ.get("PNP_EVIDENCE_BUILD") == "1") and (k.startswith("LEAN_") or k.startswith("LAKE_")
                                    or k in ("PEQUALNP_IN_QUEUE", "PEQUALNP_REAL_LAKE")))}
    env.update(PNP_MANAGED_COMPILER="1", LEAN_NUM_THREADS="1", LAKE_ARTIFACT_CACHE="true",
               LAKE_RESTORE_ARTIFACTS="true",
               LAKE_CACHE_DIR=os.path.expanduser("~/.pequalnp/lake-cache"))
    # Admission is bounded; once admitted, a useful build has no wall-clock deadline.
    wait = 600 if publication else 15
    deadline = time.monotonic()+prelease[1] if prelease else None
    with control.slot(timeout=wait, heavy=heavy, publication=publication) as fds:
        if prelease:
            from .lbcert import prelease as private_check
            if not private_check.compiler_authorized(prelease) or time.monotonic()>=deadline:
                raise control.BuildDeferred("pre-lease authorization ended")
        initial = control.headroom()
        oom = control.oom_count()
        proc = subprocess.Popen(argv, cwd=cwd, env=env, stdout=output,
                                stderr=output, start_new_session=True,
                                pass_fds=inherited + fds)
        try:
            while True:
                if prelease and (not private_check.compiler_authorized(prelease) or time.monotonic()>=deadline):
                    raise control.BuildDeferred("pre-lease budget or authorization ended")
                if control.obsolete():
                    raise control.BuildDeferred("compilation assignment ended")
                # A build can grow after admission. Yield only when a fresh
                # measurement proves the emergency reserve is threatened.
                disk = control.disk_headroom()
                if disk is not None and disk < control.DISK_CRITICAL_RESERVE:
                    raise control.BuildDeferred("emergency disk reserve threatened")
                reason = control.memory_reason(proc.pid, heavy=heavy)
                if reason:
                    required = (initial or control.HEAVY_MIN + control.RESERVE) + control.GIB // 2
                    raise control.MemoryDeferred(reason, required)
                try:
                    code = proc.wait(timeout=0.25)
                except subprocess.TimeoutExpired:
                    continue
                after = control.oom_count()
                if code and (code in (-signal.SIGKILL, 137) or
                             (oom is not None and after is not None and after > oom)):
                    required = (initial or control.HEAVY_MIN + control.RESERVE) + control.GIB // 2
                    raise control.MemoryDeferred("compiler killed or host OOM during build", required)
                return code
        except BaseException:
            # Only the child group created by this invocation.
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
            raise


TIMING_PATH = os.path.join(os.environ.get("PNP_STATE_ROOT",
                         "/var/lib/lubko/wd/viche-state/pnp"), "cache", "local-compile-timings.jsonl")


def record_timing(args, elapsed, code, cwd=None):
    """Append-only local compile timing evidence; never a receipt or gate."""
    try:
        import hashlib
        source = next((str(a) for a in args if str(a).endswith(".lean")), None)
        digest = hashlib.sha256((Path(cwd or Path.cwd()) / source).read_bytes()).hexdigest() if source else None
        row = {"at": time.time(), "tool": " ".join(str(a) for a in args[:3]),
               "elapsed_s": round(elapsed, 3), "exit": code, "sha256": digest}
        os.makedirs(os.path.dirname(TIMING_PATH), exist_ok=True)
        with open(TIMING_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, sort_keys=True) + "\n")
    except (OSError, ValueError, TypeError):
        pass


def project_command(args, cwd):
    """Normalize Lake calls at the exact bound checkout root.

    Leave standalone Lean, already-correct cwd and unbound/private jobs alone.
    A source path supplied relative to the original cwd retains its meaning.
    """
    cwd = Path(cwd).resolve()
    found = assignment.workspace(cwd)
    if not found or cwd != found[1].resolve() or not args or args[0] != "lake":
        return args, cwd
    lean = cwd / "lean"
    if not any((lean / f).is_file() for f in ("lakefile.toml", "lakefile.lean")):
        return args, cwd
    if args[:2] == ["lake", "build"]:
        return args, lean
    if args[:3] == ["lake", "env", "lean"] or args[:2] == ["lake", "lean"]:
        adjusted = []
        for arg in args:
            if arg.endswith(".lean") and not arg.startswith("-") and not Path(arg).is_absolute():
                original = cwd / arg
                if original.is_file() or not (lean / arg).is_file():
                    arg = str(original)
            adjusted.append(arg)
        return adjusted, lean
    return args, cwd


def unprepared_workspace(args, cwd=None):
    """Fail before Lake/network work when a PEqualNP proof has no prepared oleans."""
    root = Path(cwd or Path.cwd())
    for arg in args:
        if not str(arg).endswith(".lean"):
            continue
        path = root / str(arg)
        try:
            head = path.read_text(errors="replace")[:4096]
        except OSError:
            continue
        if "import PEqualNP" not in head:
            continue
        if (root / ".lake" / "build" / "lib" / "lean" / "PEqualNP").exists():
            return None
        return ("UNPREPARED WORKSPACE: %s needs PEqualNP oleans absent from %s; "
                "run managed lake build +PEqualNP.Defs (and needed imports) from its lean project before compiling (not a proof defect). "
                "If a full build is deferred for disk pressure, try once from the bound checkout: "
                "python3 -m missions.pnp.compile --light -- lake build --no-build +PEqualNP.Defs "
                "(and explicitly allowed needed imports). This is cache-only preparation, not a proof check; "
                "if artifacts are missing or admission is deferred, wait for resources rather than repeating. "
                "Do not use --light for a full build."
                % (path.name, root))
    return None


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--light", action="store_true")
    p.add_argument("--prelease", action="store_true", help="scoped private checker only")
    p.add_argument("--gap")
    p.add_argument("--lease")
    p.add_argument("args", nargs=argparse.REMAINDER)
    ns = p.parse_args(argv)
    args = ns.args[1:] if ns.args[:1] == ["--"] else ns.args
    cwd = Path.cwd()
    if not ns.prelease:
        args, cwd = project_command(args, cwd)
        reason = unprepared_workspace(args, cwd)
        if reason:
            print(reason, file=sys.stderr, flush=True)
            return 75
    def interrupted(signum, frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, interrupted)
    # The private verifier is not an assignment invocation. Refuse before
    # even resolving a lease or recording ordinary worker tool-use evidence.
    if ns.prelease:
        if ns.light or ns.gap or ns.lease:
            p.error("pre-lease jobs use the shared heavy queue, without lease context")
        try:
            from .lbcert import prelease as private_check
            private = private_check.compiler_context(args, Path.cwd())
            started = time.monotonic()
            code = run(args, heavy=True, prelease=private)
            record_timing(args, time.monotonic() - started, code)
            return code
        except (control.BuildDeferred, KeyboardInterrupt, OSError) as exc:
            print("RESOURCE DEFERRED:", exc, file=sys.stderr, flush=True)
            return 75
        except ValueError as exc:
            p.error(str(exc))
    local = assignment.workspace(Path.cwd())
    if local or ns.gap or ns.lease:
        try:
            gap, lease = assignment.resolve(ns.gap, ns.lease)
            rec = state.load(gap)
            if not isinstance(rec, dict) or rec.get("lease") != lease:
                raise ValueError("assignment unavailable or superseded")
            os.environ["PNP_PUBLISH_GAP"] = gap
            os.environ["PNP_PUBLISH_LEASE"] = lease
        except (OSError, ValueError) as exc:
            print("RESOURCE DEFERRED:", exc, file=sys.stderr)
            return 75
    from . import tools
    tools.record("compile-light" if ns.light else "compile-full")
    try:
        bound = assignment.binding(Path.cwd())
        rec = state.load(bound[0]) if bound else None
        before = evidence.snapshot(rec, cwd, args) if rec and not ns.light else None
        if before:
            os.environ["PNP_EVIDENCE_BUILD"] = "1"
        started = time.monotonic()
        code = run(args, cwd=cwd, heavy=not ns.light)
        record_timing(args, time.monotonic() - started, code, cwd)
        if code == 0 and before:
            try:
                evidence.record(rec, before, evidence.snapshot(rec, cwd, args))
            except (OSError, ValueError) as exc:
                print("build evidence unavailable:", exc, file=sys.stderr)
        return code
    except (control.BuildDeferred, KeyboardInterrupt, OSError) as exc:
        print("RESOURCE DEFERRED:", exc, file=sys.stderr, flush=True)
        return 75
    except ValueError as exc:
        p.error(str(exc))


if __name__ == "__main__":
    sys.exit(main())
