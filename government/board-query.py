#!/usr/bin/env python3
"""Read-only board queries: bounded activity signatures and eligible work.

signature: one line per issue in input order; a failed fetch is nonzero.
eligible: complete paginated discovery; bounded retries and raw failure receipts.
The callers deliberately have distinct failure policies.
"""
import base64
import concurrent.futures
import json
import os
import re
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

STATE_ROOT = os.environ.get("VICHE_STATE_ROOT", "/var/lib/lubko/wd/viche-state")
ERROR_LOG = os.environ.get(
    "VICHE_ELIGIBILITY_ERROR_LOG",
    os.path.join(STATE_ROOT, "oversight", "eligibility-board-errors.jsonl"),
)
BOARD_TIMEOUT = 35


def _int_env(name, default, low, high):
    """Read a bounded integer knob; bad values fall back to the safe default."""
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return default
    return max(low, min(value, high))


RETRIES = _int_env("VICHE_BOARD_RETRIES", 3, 1, 10)
BACKOFF = _int_env("VICHE_BOARD_RETRY_DELAY", 1, 0, 5)
# Each `antonina board show` is a separate CLI process (~2-3s startup). With a
# growing open-issue set the old serial loop exceeded the 300s executive-cycle
# timeout (observed 4m12s for 89 issues), stalling the cycle and leaving the
# executive health receipt stale. Fetch issues concurrently within a bounded
# worker pool; the bound keeps backend load and memory predictable. 1 preserves
# the historical serial behaviour exactly and is useful for deterministic tests.
FETCH_WORKERS = _int_env("VICHE_BOARD_FETCH_WORKERS", 8, 1, 16)
# Serialise append-only telemetry writes so concurrent failures stay one JSON
# object per line rather than interleaving bytes from several threads.
_telemetry_lock = threading.Lock()


def _as_bytes(value):
    if value is None:
        return b""
    if isinstance(value, bytes):
        return value
    return str(value).encode("utf-8", "replace")


def record_failure(command, last, attempts):
    """Append complete raw stderr/stdout of an exhausted board call to durable storage."""
    stderr = _as_bytes(last.get("stderr"))
    stdout = _as_bytes(last.get("stdout"))
    record = {
        "ts": int(time.time()),
        "utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "command": list(command),
        "attempts": attempts,
        "exit": last.get("exit"),
        "error": last.get("error"),
        "stderr_bytes": len(stderr),
        "stderr_b64": base64.b64encode(stderr).decode("ascii"),
        "stderr_text": stderr.decode("utf-8", "replace"),
        "stdout_bytes": len(stdout),
        "stdout_b64": base64.b64encode(stdout).decode("ascii"),
    }
    try:
        path = Path(ERROR_LOG)
        with _telemetry_lock:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, sort_keys=True) + "\n")
        return str(path)
    except OSError as exc:
        return "telemetry-unavailable:" + str(exc)


def invoke(*args):
    """Run `antonina board ...` with bounded retry; persist full stderr on exhaustion."""
    command = ("antonina", "board", *args)
    last = {"exit": None, "stderr": b"", "stdout": b"", "error": None}
    used = 0
    for attempt in range(1, RETRIES + 1):
        used = attempt
        try:
            done = subprocess.run(command, capture_output=True, timeout=BOARD_TIMEOUT)
        except subprocess.TimeoutExpired as exc:
            last = {"exit": "timeout", "stderr": _as_bytes(exc.stderr),
                    "stdout": _as_bytes(exc.stdout),
                    "error": "timeout after %ds" % BOARD_TIMEOUT}
        else:
            if done.returncode == 0:
                try:
                    return json.loads(done.stdout)
                except ValueError as exc:
                    last = {"exit": 0, "stderr": _as_bytes(done.stderr),
                            "stdout": _as_bytes(done.stdout),
                            "error": "unparseable board JSON: %s" % exc}
                    break
            last = {"exit": done.returncode, "stderr": _as_bytes(done.stderr),
                    "stdout": _as_bytes(done.stdout), "error": None}
        if attempt < RETRIES:
            time.sleep(BACKOFF * attempt)
    reference = record_failure(command, last, used)
    stderr_text = _as_bytes(last["stderr"]).decode("utf-8", "replace")
    if str(last.get("error") or "").startswith("unparseable"):
        raise ValueError("unreadable board output; full stderr at " + reference)
    raise RuntimeError("board command unavailable: " + stderr_text[-180:] +
                       "; full stderr at " + reference)


def explicit(text):
    normalized = re.sub(r"\s+", " ", text.lower()) if isinstance(text, str) else ""
    pats = (
        r"(?:execution|dispatch|assignment|target)[\s-]+(?:host|target|machine|server)\s*[:=]\s*billy-dev",
        r"(?:assign(?:ed|ment)?|route(?:d)?|dispatch(?:ed)?)\s+(?:\S+\s+){0,9}(?:to|on)\s+billy-dev",
        r"(?:agent|worker)(?:\s+\S+){0,13}\s+(?:must|shall|only|exclusively)(?:\s+\S+){0,12}\s+(?:on|at)\s+billy-dev",
        r"(?:agent|worker)\s+execution(?:\s+\S+){0,14}\s+(?:on|at)\s+billy-dev",
        r"billy-dev\s+only",
        r"only\s+(?:on|at)\s+billy-dev",
    )
    return any(re.search(p, normalized.replace(chr(96), "")) for p in pats)


def get_items():
    collected = []
    seen = set()
    for page in range(1, 101):
        batch = invoke("list", "--state", "open", "--page", str(page), "--json")
        if not isinstance(batch, list):
            raise RuntimeError("unreadable board list")
        for entry in batch:
            num = entry.get("number")
            if not isinstance(num, str) or not num or num in seen:
                raise RuntimeError("invalid/duplicate board issue")
            seen.add(num)
            collected.append(entry)
        if len(batch) < 50:
            return collected
    raise RuntimeError("board pagination incomplete")


def _eligible_item(row, issue):
    """Apply the unchanged eligibility rule to one issue; return an item or None."""
    body = issue.get("body", "")
    assigned = explicit(body) or any(
        c.get("author") == "Vitalik"
        and ("this issue" in c.get("body", "").lower()
             or c.get("body", "").lower().lstrip().startswith(("execution host:", "execution-host:")))
        and explicit(c.get("body", ""))
        for c in (issue.get("messages") or []))
    if assigned and "legislature-only" not in body.lower() and not (
        "permanent public conversation" in body.lower()
        and "town hall" in row.get("title", "").lower()):
        return {"number": row["number"], "title": row.get("title", "")}
    return None


def _fetch_all_issues(rows):
    """Fetch all issue bodies within a bounded worker pool, in input order.

    A failed/incomplete fetch still raises (via ``future.result()``) and still
    aborts the whole discovery before any partial file is written, exactly as
    the serial loop did. Only the wall-clock cost of independent CLI startups
    changes; every request, retry and eligibility decision is identical.
    """
    if not rows:
        return []
    workers = min(FETCH_WORKERS, len(rows))
    issues = [None] * len(rows)
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [
            pool.submit(invoke, "show", "--id", str(row["number"]),
                        "--page", "1", "--json")
            for row in rows
        ]
        # Iterate in submission order so output and first-failure semantics
        # stay deterministic regardless of thread completion order.
        for index, future in enumerate(futures):
            issues[index] = future.result()
    return issues


def eligible_main():
    rows = get_items()
    issues = _fetch_all_issues(rows)
    items = []
    for row, issue in zip(rows, issues):
        item = _eligible_item(row, issue)
        if item is not None:
            items.append(item)
    result = {"host": "billy-dev", "eligible": items, "count": len(items),
              "complete": True, "source": "board_description_and_founder_comments"}
    target = Path(STATE_ROOT) / "branches/eligible-issues.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
    tmp.replace(target)
    print(json.dumps(result, sort_keys=True))



WORKERS = _int_env("VICHE_BOARD_SIGNATURE_WORKERS", 8, 1, 16)
TIMEOUT = _int_env("VICHE_BOARD_TIMEOUT", 35, 1, 120)
ISSUE_RE = re.compile(r"[a-zA-Z0-9_-]+\Z")


def _dash(value):
    """Mirror jq's `.x // "-"` (null and false become '-', other values kept)."""
    if value is None or value is False:
        return "-"
    return value if isinstance(value, str) else str(value)


def fetch(issue):
    proc = subprocess.run(
        ["antonina", "board", "show", "--id", issue, "--page", "1", "--json"],
        text=True, capture_output=True, check=False, timeout=TIMEOUT,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"board show {issue} exited {proc.returncode}: {proc.stderr.strip()[:180]}")
    data = json.loads(proc.stdout)
    if not isinstance(data, dict):
        raise ValueError(f"board show {issue} did not return an object")
    messages = data.get("messages")
    latest = messages[0].get("id") if isinstance(messages, list) and messages and isinstance(messages[0], dict) else None
    return f"{issue} {_dash(data.get('updatedAt'))} {_dash(latest)}"


def signature_main(argv):
    if not argv:
        return 2
    for issue in argv:
        if not ISSUE_RE.match(issue):
            print(f"bad issue id {issue}", file=sys.stderr)
            return 2
    results = [None] * len(argv)
    workers = min(WORKERS, len(argv))
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(fetch, issue) for issue in argv]
        for index, future in enumerate(futures):
            try:
                line = future.result()
            except (RuntimeError, ValueError, OSError, subprocess.TimeoutExpired) as exc:
                print(f"board-signature: {exc}", file=sys.stderr)
                return 1
            if not line:
                return 1
            results[index] = line
    sys.stdout.write("\n".join(results) + "\n")
    return 0



if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("signature", "eligible"):
        print("usage: board-query.py signature ISSUE... | eligible", file=sys.stderr)
        sys.exit(2)
    if sys.argv[1] == "signature":
        sys.exit(signature_main(sys.argv[2:]))
    if len(sys.argv) != 2:
        sys.exit(2)
    try:
        eligible_main()
    except (RuntimeError, ValueError, KeyError, subprocess.TimeoutExpired) as e:
        print("ELIGIBILITY_DISCOVERY_UNAVAILABLE: " + str(e), file=sys.stderr)
        sys.exit(1)
