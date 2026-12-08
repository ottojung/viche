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



# Act 18 originating-issue index.
TOWN = Path(os.environ.get("VICHE_TOWN_ROOT", "/var/lib/lubko/wd/viche"))
STATE = Path(os.environ.get("VICHE_STATE_ROOT", "/var/lib/lubko/wd/viche-state"))
INDEX = Path(os.environ.get(
    "VICHE_BOARD_TRAIL_INDEX", str(TOWN / "records" / "board-trail" / "index.json")))
ORIGINATING = TOWN / "records" / "board-trail" / "originating.tsv"

STAGE_MARKERS = ("proposal", "enactment", "deployment", "verification")
TERMINAL_STATES = (
    "verification:confirmed",
    "verification:blocked",
    "enactment:not_enacted",
    "deferred",
)
BOARD_PAGE_SIZE = 50
MAX_BOARD_PAGES = 20

# Act 18 §3.4 content standard: a terminal update carries exactly one stage
# marker AND a DECLARED terminal state. Both the §5 lens
# (government/board-trail.sh) and this §7 generator use the SAME rules so
# the two instruments cannot disagree. A terminal token counts only in a
# declaration position — start of line, after a sentence/clause terminator, or
# after a declaration label — never as a bare prose/quoted mention.
STAGE_MARKER_RE = re.compile(
    r"(?i)stage\s*marker[^\n]{0,12}\b(proposal|enactment|deployment|verification)\b")
TERMINAL_DECLARATION_RE = re.compile(
    r"(?m)(^|[.:;—-]\s*|(?i:state|status|terminal|result|outcome|transition)\s+)"
    r"(verification:confirmed|verification:blocked|enactment:not_enacted|deferred)"
    r"([.\s,;:]|$)")

# Act 18 §3.3.4: automated scheduler/agent status lines are not updates.
AUTOMATED_RE = re.compile(
    r"(?i)\[(scheduler-turn|terminal-handoff|progress-checkpoint)\]")
# A terminal token counts only when DECLARED, never inside an inline-code or
# quoted span: strip those before matching so a comment that merely QUOTES a
# declaration (or the classifier's own fixture) cannot false-positive.
INLINE_CODE_RE = re.compile(r"`[^`]*`")
QUOTED_RE = re.compile(r'"[^"\n]*"')


def unquote(text):
    """Remove inline-code and double-quoted spans (Act 18 §3.3/§3.4: a terminal
    token must be DECLARED, not a quoted/prose mention)."""
    return QUOTED_RE.sub(" ", INLINE_CODE_RE.sub(" ", text))


def read(path):
    try:
        return Path(path).read_text()
    except OSError:
        return ""


def env_int(name, default):
    try:
        value = int(os.environ.get(name, str(default)))
    except (TypeError, ValueError):
        return default
    return value if value >= 1 else default


def board_invoke(*args):
    """Run a read-only board command, retrying a bounded number of times.

    A transient board/network error (nonzero exit, timeout, or unparsable
    output) is retried with a short backoff; only after every attempt fails does
    it raise. This keeps a single transient failure from becoming a false
    `git_only_gap` (Act 18 §2/§7)."""
    attempts = env_int("VICHE_BOARD_TRAIL_RETRIES", 3)
    backoff = env_int("VICHE_BOARD_TRAIL_BACKOFF", 1)
    last = None
    for attempt in range(1, attempts + 1):
        try:
            done = subprocess.run(("antonina", "board", *args),
                                  capture_output=True, text=True, timeout=35)
            if done.returncode:
                raise RuntimeError(done.stderr[-160:])
            return json.loads(done.stdout)
        except Exception as err:
            last = err
            if attempt < attempts:
                time.sleep(backoff)
    raise last


def fetch_issue(num):
    """Return the issue with all bounded comment pages, or raise if incomplete.

    The board-trail lens scans every page. The generated Founder-facing index
    must use the same complete history: a terminal update can fall beyond page
    one on a high-traffic originating issue, and treating a partial read as
    complete creates a false Git-only gap. Histories beyond the shared 20-page
    ceiling are unreadable rather than silently truncated.
    """
    first = board_invoke("show", "--id", str(num), "--page", "1", "--json")
    issue = dict(first)
    messages = list(first.get("messages") or [])
    page = 1
    while len(first.get("messages") or []) >= BOARD_PAGE_SIZE:
        if page >= MAX_BOARD_PAGES:
            raise RuntimeError(
                f"issue {num} exceeds the {MAX_BOARD_PAGES}-page board history limit")
        page += 1
        next_page = board_invoke("show", "--id", str(num), "--page", str(page), "--json")
        page_messages = list(next_page.get("messages") or [])
        messages.extend(page_messages)
        first = next_page
        if len(page_messages) < BOARD_PAGE_SIZE:
            break
    issue["messages"] = messages
    return issue


def issue_title(issue):
    return (issue.get("title", "") or "") if issue is not None else ""


def issue_terminal_state(issue):
    """Return the DECLARED terminal state of an issue object, or None.

    Act 18 §3.3/§3.4: a terminal update carries a stage marker AND a declared
    terminal state — a terminal token in a declaration position, not a
    quoted/prose mention. Automated scheduler/agent status lines are not
    updates (Act 18 §3.3.4). Inline-code and quoted spans are stripped first so
    a comment that merely QUOTES a declaration (or the classifier's own test
    fixture) cannot false-positive. Mirrors the §5 lens exactly (same rules) so
    §5 and §7 agree. A None issue (board unreadable) is handled by the caller,
    which records board_readable=false rather than a gap."""
    if issue is None:
        return None
    for msg in issue.get("messages") or []:
        body = msg.get("body") or ""
        if AUTOMATED_RE.search(body):
            continue
        clean = unquote(body)
        if not STAGE_MARKER_RE.search(clean):
            continue
        declared = TERMINAL_DECLARATION_RE.search(clean)
        if declared:
            return declared.group(2)
    return None


def parse_issue(raw):
    """Return an originating issue id as an int when it is all digits (keeping
    the existing numeric JSON form), else the opaque string id unchanged.

    Antonina issue ids may be opaque strings (e.g.
    `ErkrX8EKQJXF6fCQv5fzYl-cannon`); a numeric-only parser silently dropped
    them from the Act 18 §5/§7 universe."""
    raw = raw.strip()
    if raw.isdigit():
        return int(raw)
    return raw


def issue_sort_key(issue):
    """Deterministic order: numeric issues ascending by value, then opaque
    string ids lexically, so the generated index is stable across runs."""
    if isinstance(issue, int):
        return (0, issue, "")
    if str(issue).isdigit():
        return (0, int(issue), "")
    return (1, 0, str(issue))


def parse_originating():
    """Return list of {issue, work_id, act, enacted_epoch, type} from the
    curated mapping file. Accepts opaque-string issue ids, not only numeric.
    Skips comments/blank/header rows and rows with an empty issue id."""
    rows = []
    for line in read(ORIGINATING).splitlines():
        line = line.rstrip("\n")
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        cols = line.split("\t")
        if len(cols) < 5 or cols[0].strip() == "issue":
            continue
        issue = parse_issue(cols[0])
        if issue == "":
            continue
        rows.append({
            "issue": issue,
            "work_id": cols[1].strip(),
            "act": cols[2].strip(),
            "enacted_epoch": int(cols[3]) if cols[3].strip().isdigit() else 0,
            "type": cols[4].strip(),
        })
    return rows


def bill_evidence(bid, command):
    """Resolve archived bills through the canonical legislative reader."""
    if any((TOWN / rel).exists() or (TOWN / rel).is_symlink() for rel in ("records/bills/ledger.jsonl", "records/bills/enacted.jsonl")):
        result = subprocess.run([sys.executable, str(TOWN / "government/bills.py"),
                                 command, bid], capture_output=True, text=True,
                                env={**os.environ, "VICHE_TOWN_ROOT": str(TOWN)}, timeout=20)
        if result.returncode == 0:
            return result.stdout.strip() if command == "evidence-link" else result.stdout
        if result.returncode != 1:
            raise ValueError("legislative archive unreadable")
    return f"records/bills/{bid}.md" if command == "evidence-link" else read(TOWN / "records" / "bills" / f"{bid}.md")


def work_title(row):
    """Human-readable work description: the bill's title if available, else id."""
    bid = row["work_id"]
    if row["act"] not in ("-", ""):
        law = re.search(
            r"(?m)^## Act " + re.escape(row["act"]) + r" — (.+)$",
            read(TOWN / "government" / "LAWS.md"))
        if law:
            title = law.group(1).strip()
            title = re.sub(r"\s*\(enacted.*$", "", title)
            return f"Act {row['act']} — {title}"
    hm = re.search(r"(?m)^# (.+)$", bill_evidence(bid, "read-text"))
    if hm:
        return hm.group(1).strip()
    return bid


def owning_office(row):
    # Act 18 §3.2: Clerk owns legislative items (bills, drafts, mandates,
    # proceedings); Executive owns task items.
    return "Executive" if row["type"] == "task" else "Clerk"


def build_index():
    rows = parse_originating()
    by_issue = {}
    for row in rows:
        by_issue.setdefault(row["issue"], []).append(row)

    entries = []
    for num in sorted(by_issue, key=issue_sort_key):
        work_list = by_issue[num]
        enacted = any(w["type"] == "law" and w["enacted_epoch"] > 0 for w in work_list)
        try:
            issue = fetch_issue(num)
            board_readable = True
        except Exception:
            issue = None
            board_readable = False
        title = issue_title(issue)
        declared = issue_terminal_state(issue)
        has_terminal = declared is not None
        # git_only_gap: work enacted/completed in Git but no terminal board update.
        # Only decidable when the board was read: a failed board call MUST NOT
        # fabricate a gap (Act 18 §2/§7).
        git_only_gap = enacted and board_readable and not has_terminal
        stage = "enactment" if enacted else "proposal"
        if enacted and has_terminal:
            terminal = declared
        elif enacted:
            terminal = None  # enacted but not yet a terminal board update
        elif any(w["type"] == "draft" for w in work_list):
            terminal = "enactment:not_enacted"
        else:
            terminal = None
        entries.append({
            "issue": num,
            "title": title,
            "work": "; ".join(work_title(w) for w in work_list),
            "owning_office": owning_office(work_list[0]),
            "stage": stage,
            "terminal_status": terminal,
            "board_readable": board_readable,
            "git_only_gap": git_only_gap,
            "transition_history": [
                {"transition": "enacted" if (w["type"] == "law" and w["enacted_epoch"] > 0) else "proposed",
                 "stage": "enactment" if (w["type"] == "law" and w["enacted_epoch"] > 0) else "proposal",
                 "timestamp": w["enacted_epoch"],
                 "evidence_link": bill_evidence(w["work_id"], "evidence-link")}
                for w in work_list
            ],
        })

    return {
        "generated_at": int(os.environ.get("VICHE_BOARD_TRAIL_NOW", time.time())),
        "generator": "government/board-query.py trail",
        "mapping_source": "records/board-trail/originating.tsv",
        "issues": entries,
    }


def trail_main():
    index = build_index()
    text = json.dumps(index, sort_keys=True, indent=2) + "\n"
    # Act 18 §7 regenerates this derived index continuously. Do not rewrite it
    # when only the generation timestamp differs: an otherwise-identical index
    # must not dirty the canonical checkout (Founder issue
    # 4s1dSoNf5DiizRZ1xXpo4u-cannula). Keep the existing file, and its
    # timestamp, until the substantive content actually changes.
    same = False
    try:
        old = json.loads(INDEX.read_text())
    except (OSError, ValueError):
        old = None
    if isinstance(old, dict):
        new = json.loads(text)
        old.pop("generated_at", None)
        new.pop("generated_at", None)
        same = old == new
    if not same:
        INDEX.parent.mkdir(parents=True, exist_ok=True)
        tmp = INDEX.with_suffix(".json.tmp")
        tmp.write_text(text)
        os.replace(tmp, INDEX)
    print(f"board-trail-index: {len(index['issues'])} originating issue(s) -> {INDEX}")
    return 0



if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("signature", "eligible", "trail"):
        print("usage: board-query.py signature ISSUE... | eligible | trail", file=sys.stderr)
        sys.exit(2)
    if sys.argv[1] == "signature":
        sys.exit(signature_main(sys.argv[2:]))
    if len(sys.argv) != 2:
        sys.exit(2)
    if sys.argv[1] == "trail":
        try:
            sys.exit(trail_main())
        except Exception as err:
            print(f"board-trail-index failed: {err}", file=sys.stderr)
            sys.exit(1)
    try:
        eligible_main()
    except (RuntimeError, ValueError, KeyError, subprocess.TimeoutExpired) as e:
        print("ELIGIBILITY_DISCOVERY_UNAVAILABLE: " + str(e), file=sys.stderr)
        sys.exit(1)
