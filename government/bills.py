#!/usr/bin/env python3
"""Where every bill stands, derived from evidence (Founder directive 2026-11-18).

Measured problem: a bill's state existed only in the prose at the top of its file,
and that prose is stale (most enacted bills still begin "DRAFT ... NOT ENACTED").
The daily plenary therefore guessed from file times and summoned nine seats two
days running to vote on three bills that were withdrawn or never sponsored.

This module reads state from the records that actually decide it, so nothing has
to be kept in sync by hand:

  enacted    government/LAWS.md cites the bill id as the enacted bill
             ("on bill ID", "bill ID", "bill `ID`" or "tally.sh ID` PASSED")
  withdrawn  the bill's title line begins "# WITHDRAWN" (its sponsor's act)
  open       ballots were solicited: records/ballots/ID-vote-instructions.md
             (or the older records/ballots/ID-UPPERCASE-VOTE.md) exists,
             the bill is neither enacted nor withdrawn, and the bill, its
             instructions or its ballots changed in the last LAPSE_DAYS (14)
  superseded a later version of the same bill exists ("ID-v2", "ID-v3", ...
             is the Town's own versioning convention) and that later version is
             enacted, open or withdrawn: ballots go to the latest version only
  lapsed     solicited, but nothing happened for LAPSE_DAYS (Act 31 §8);
             re-soliciting (recording new vote instructions) reopens it
  draft      anything else; not vote business

Activity dates come from Git history (commit time of the last change to those
files), falling back to file times only when Git is unavailable.

For an open bill, the ballots that count are the rows of records/ballots/ID.tsv
whose digest equals the bill file's current sha256 (the rule tally.sh enforces).

  bills.py list [--json]     every bill and its state (enacted, withdrawn,
                             superseded, open, lapsed or draft)
  bills.py open [--json]     open bills, with the seats that have not yet voted
  bills.py status ID         one bill as JSON
"""
import functools
import datetime
import tempfile
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import time

TOWN = pathlib.Path(os.environ.get("VICHE_TOWN_ROOT", "/var/lib/lubko/wd/viche"))
LAPSE_DAYS = 14

ARCHIVE = "records/bills/enacted.jsonl"
TERMINAL = "records/bills/terminal.jsonl"
DRAFTS = "records/bills/drafts.jsonl"
LEDGER = "records/bills/ledger.jsonl"
LEGACY = {"enacted": ARCHIVE, "terminal": TERMINAL, "draft": DRAFTS}
BILL_ID = re.compile(r"[A-Za-z0-9_-]+")
SHA256 = re.compile(r"[0-9a-f]{64}")
SHA1 = re.compile(r"[0-9a-f]{40}")


def digest_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def regular(path):
    return path.is_file() and not path.is_symlink()


def archive_ballots(row):
    # Store the digest once per bill; expand the three-column voting format
    # only for a single requested tally. No regenerated tracked file tree.
    digest = row["sha256"]
    return "".join(f"{seat}\t{vote}\t{digest}\n"
                   for seat, vote in row["votes"]).encode("ascii")


@functools.lru_cache(maxsize=1)
def legislative_records():
    """One typed ledger. Old checkouts and hermetic tests may still use the
    original split schema; coexistence of the two representations is invalid."""
    path = TOWN / LEDGER
    if not path.exists() and not path.is_symlink():
        return None
    if not regular(path):
        raise ValueError("legislative ledger is not a regular file")
    if any((TOWN / rel).exists() or (TOWN / rel).is_symlink() for rel in LEGACY.values()):
        raise ValueError("mixed legislative ledger formats")
    result = {kind: [] for kind in LEGACY}
    seen = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        if not isinstance(record, dict) or set(record) != {"kind", "record"} or record["kind"] not in result or not isinstance(record["record"], dict):
            raise ValueError("invalid typed legislative row")
        row = record["record"]
        ident = row.get("id")
        if not isinstance(ident,str) or not BILL_ID.fullmatch(ident) or ident in seen:
            raise ValueError("duplicate or invalid typed legislative identity")
        seen.add(ident)
        result[record["kind"]].append(row)
    return result


def source_rows(kind):
    data = legislative_records()
    if data is not None:
        return data[kind]
    path = TOWN / LEGACY[kind]
    if not path.exists() and not path.is_symlink():
        return []
    if not regular(path):
        raise ValueError("legislative source is not a regular file: " + str(path))
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def source_path(kind):
    return LEDGER if legislative_records() is not None else LEGACY[kind]


@functools.lru_cache(maxsize=1)
def archived():
    result = {}
    keys = {"id", "text", "sha256", "votes", "ballots_sha256",
            "source_commit", "last_activity", "first_ballot_at", "solicited"}
    for row in source_rows("enacted"):
        if not isinstance(row, dict) or set(row) != keys:
            raise ValueError("invalid enacted-ledger record shape")
        bill = row["id"]
        if not isinstance(bill, str) or not BILL_ID.fullmatch(bill) or bill in result:
            raise ValueError("duplicate or invalid enacted-ledger bill")
        if (not isinstance(row["text"], str) or not row["text"]
                or not isinstance(row["sha256"], str)
                or not SHA256.fullmatch(row["sha256"])
                or digest_bytes(row["text"].encode("utf-8")) != row["sha256"]):
            raise ValueError("bill text digest mismatch: " + bill)
        if (not isinstance(row["source_commit"], str)
                or not SHA1.fullmatch(row["source_commit"])
                or type(row["last_activity"]) is not int or row["last_activity"] <= 0
                or type(row["first_ballot_at"]) is not int or row["first_ballot_at"] <= 0
                or row["first_ballot_at"] > row["last_activity"]
                or type(row["solicited"]) is not bool):
            raise ValueError("invalid enacted-ledger provenance: " + bill)
        seen = set()
        if not isinstance(row["votes"], list) or not row["votes"]:
            raise ValueError("missing enacted-ledger votes: " + bill)
        for pair in row["votes"]:
            if not isinstance(pair, list) or len(pair) != 2:
                raise ValueError("invalid enacted-ledger vote row: " + bill)
            seat, vote = pair
            if (not isinstance(seat, str) or not re.fullmatch(r"[0-9a-f]+", seat)
                    or seat in seen or vote not in ("yes", "no", "abstain")):
                raise ValueError("invalid or duplicate enacted-ledger vote: " + bill)
            seen.add(seat)
        if digest_bytes(archive_ballots(row)) != row["ballots_sha256"]:
            raise ValueError("enacted-ledger vote digest mismatch: " + bill)
        for rel in (f"records/bills/{bill}.md", f"records/ballots/{bill}.tsv"):
            target = TOWN / rel
            if target.exists() or target.is_symlink():
                raise ValueError("enacted-ledger source shadowed by live file: " + rel)
        result[bill] = row
    return result


def git_blob(commit, rel):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(TOWN), *args],
                                       stderr=subprocess.DEVNULL)
    entry = git("ls-tree", "-z", "--full-tree", commit, "--", rel)
    if not entry:
        return None
    meta, path = entry.rstrip(b"\0").split(b"\t", 1)
    mode, kind, oid = meta.split()
    if path.decode("utf-8") != rel or kind != b"blob" or mode not in (b"100644", b"100755"):
        raise ValueError("not an exact regular legislative source: " + rel)
    return git("cat-file", "blob", oid.decode("ascii"))


@functools.lru_cache(maxsize=1)
def terminal():
    """Older completed legislative proceedings, pinned to reachable Git blobs.

    Unlike enacted.jsonl this ledger needs no repeated text or vote rows. It
    preserves superseded, withdrawn and lapsed drafts as well as enactments.
    """
    rows = {}
    commits = set()
    keys = {"id", "source_commit", "sha256", "ballots_sha256",
            "last_activity", "first_ballot_at", "solicited"}
    for row in source_rows("terminal"):
        if not isinstance(row, dict) or set(row) != keys:
            raise ValueError("invalid terminal legislative index row")
        ident = row["id"]
        if (not isinstance(ident, str) or not BILL_ID.fullmatch(ident)
                or ident in rows or ident in archived()
                or not isinstance(row["source_commit"], str) or not SHA1.fullmatch(row["source_commit"])
                or not isinstance(row["sha256"], str) or not SHA256.fullmatch(row["sha256"])
                or type(row["last_activity"]) is not int or row["last_activity"] <= 0
                or type(row["solicited"]) is not bool):
            raise ValueError("invalid or duplicate terminal legislative identity")
        first, digest = row["first_ballot_at"], row["ballots_sha256"]
        if (first is None) != (digest is None) or (first is not None and (
                type(first) is not int or not 0 < first <= row["last_activity"]
                or not isinstance(digest, str) or not SHA256.fullmatch(digest))):
            raise ValueError("invalid terminal ballot provenance: " + ident)
        for rel in (f"records/bills/{ident}.md", f"records/ballots/{ident}.tsv",
                    f"records/ballots/{ident}-vote-instructions.md", f"records/ballots/{ident.upper()}-VOTE.md"):
            target = TOWN / rel
            if target.exists() or target.is_symlink():
                raise ValueError("terminal legislative source shadowed: " + rel)
        commits.add(row["source_commit"])
        rows[ident] = row
    for commit in commits:
        subprocess.run(["git", "-C", str(TOWN), "merge-base", "--is-ancestor", commit, "HEAD"],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return rows


def terminal_source(ident, ballot=False):
    row = terminal()[ident]
    rel = f"records/ballots/{ident}.tsv" if ballot else f"records/bills/{ident}.md"
    expected = row["ballots_sha256" if ballot else "sha256"]
    raw = git_blob(row["source_commit"], rel)
    if (raw is None) != (expected is None) or (raw is not None and digest_bytes(raw) != expected):
        raise ValueError("terminal legislative source mismatch: " + rel)
    return raw


@functools.lru_cache(maxsize=1)
def drafts():
    """Unsolicited legislative proposals remain live, editable draft data.

    A draft does not become a terminal proceeding by moving into this ledger.
    To solicit ballots, promote only the selected proposal to its ordinary
    immutable ballot-bound path in the same reviewed commit that removes its
    draft row. No automatic re-publication or change of authority occurs.
    """
    rows = {}
    for row in source_rows("draft"):
        if not isinstance(row, dict) or set(row) != {"id", "text", "sha256"}:
            raise ValueError("invalid draft ledger row")
        ident, text, digest = row["id"], row["text"], row["sha256"]
        if (not isinstance(ident, str) or not BILL_ID.fullmatch(ident)
                or ident in rows or ident in archived() or ident in terminal()
                or not isinstance(text, str) or not text
                or digest_bytes(text.encode("utf-8")) != digest):
            raise ValueError("invalid or duplicate draft identity/digest")
        for rel in (f"records/bills/{ident}.md", f"records/ballots/{ident}.tsv",
                    f"records/ballots/{ident}-vote-instructions.md",
                    f"records/ballots/{ident.upper()}-VOTE.md"):
            target = TOWN / rel
            if target.exists() or target.is_symlink():
                raise ValueError("unsolicited draft shadowed or solicited: " + rel)
        rows[ident] = row
    return rows


def bill_ids():
    folder = TOWN / "records/bills"
    return sorted(set(archived()) | set(terminal()) | set(drafts()) | {p.stem for p in folder.glob("*.md") if regular(p)})


def bill_text(bill):
    row = archived().get(bill)
    if row:
        return row["text"].encode("utf-8")
    if bill in terminal():
        return terminal_source(bill)
    if bill in drafts():
        return drafts()[bill]["text"].encode("utf-8")
    path = TOWN / "records/bills" / (bill + ".md")
    return path.read_bytes() if regular(path) else None


def ballot_text(bill):
    row = archived().get(bill)
    if row:
        return archive_ballots(row)
    if bill in terminal():
        return terminal_source(bill, ballot=True)
    path = TOWN / "records/ballots" / (bill + ".tsv")
    return path.read_bytes() if regular(path) else None


def verify_archive():
    """Audit historical source equality, not just self-reported hashes."""
    def git(*args):
        return subprocess.check_output(["git", "-C", str(TOWN), *args],
                                       stderr=subprocess.DEVNULL)
    history = set()
    for commit in git("log", "HEAD", "--format=%H", "--", "government/seats.tsv").splitlines():
        history.update(line.split(b"\t", 1)[0].decode("ascii")
                       for line in git("show", commit.decode() + ":government/seats.tsv").splitlines())
    for bill, row in archived().items():
        commit = row["source_commit"]
        git("merge-base", "--is-ancestor", commit, "HEAD")
        if git("cat-file", "-t", commit).strip() != b"commit":
            raise ValueError("not a historical commit")
        if git("show", f"{commit}:records/bills/{bill}.md") != bill_text(bill):
            raise ValueError("archived bill differs from source: " + bill)
        if git("show", f"{commit}:records/ballots/{bill}.tsv") != ballot_text(bill):
            raise ValueError("archived votes differ from source: " + bill)
        if any(seat not in history for seat, _ in row["votes"]):
            raise ValueError("unknown historical seat: " + bill)
        paths = [f"records/bills/{bill}.md", f"records/ballots/{bill}.tsv",
                 f"records/ballots/{bill}-vote-instructions.md",
                 f"records/ballots/{bill.upper()}-VOTE.md"]
        last = int(git("log", "-1", "--format=%ct", commit, "--", *paths))
        first = int(git("log", "--diff-filter=A", "--format=%ct", commit,
                        "--", paths[1]).splitlines()[0])
        if (last, first) != (row["last_activity"], row["first_ballot_at"]):
            raise ValueError("archived ballot timestamp differs from source: " + bill)
        listed = git("ls-tree", "-r", "--name-only", commit, "--", *paths[2:]).splitlines()
        if bool(listed) != row["solicited"]:
            raise ValueError("archived solicitation differs from source: " + bill)
    for bill, row in terminal().items():
        commit = row["source_commit"]
        raw, ballots = terminal_source(bill), terminal_source(bill, ballot=True)
        if ballots is not None:
            seen = set()
            for line in ballots.decode("utf-8").splitlines():
                seat, vote, digest = line.split("\t")
                if seat in seen or seat not in history or vote not in ("yes", "no", "abstain") or digest != row["sha256"]:
                    raise ValueError("invalid historical terminal ballot: " + bill)
                seen.add(seat)
        paths = [f"records/bills/{bill}.md", f"records/ballots/{bill}.tsv",
                 f"records/ballots/{bill}-vote-instructions.md", f"records/ballots/{bill.upper()}-VOTE.md"]
        last = int(git("log", "-1", "--format=%ct", commit, "--", *paths))
        first = int(git("log", "--diff-filter=A", "--format=%ct", commit,
                        "--", paths[1]).splitlines()[0]) if ballots is not None else None
        if (last, first) != (row["last_activity"], row["first_ballot_at"]):
            raise ValueError("terminal legislative timestamps differ: " + bill)
        listed = git("ls-tree", "-r", "--name-only", commit, "--", *paths[2:]).splitlines()
        if bool(listed) != row["solicited"]:
            raise ValueError("terminal solicitation differs: " + bill)
        if status(bill)["state"] not in ("enacted", "withdrawn", "superseded", "lapsed"):
            raise ValueError("active bill cannot be archived: " + bill)
    print(f"Enacted ledger: {len(archived())} exact bill texts and ballot tables verified")
    print(f"Terminal ledger: {len(terminal())} exact historical proceedings verified")
    print(f"Draft ledger: {len(drafts())} exact unsponsored proposals verified")
    return 0


def now():
    return int(os.environ.get("VICHE_BILLS_NOW", time.time()))


def last_activity(bill):
    row = archived().get(bill) or terminal().get(bill)
    if row:
        return row["last_activity"]
    rel = ["records/bills/%s.md" % bill, "records/ballots/%s.tsv" % bill,
           "records/ballots/%s-vote-instructions.md" % bill,
           "records/ballots/%s-VOTE.md" % bill.upper()]
    try:
        done = subprocess.run(["git", "-C", str(TOWN), "log", "-1", "--format=%ct", "--"] + rel,
                              capture_output=True, text=True, timeout=30)
        if done.returncode == 0 and done.stdout.strip().isdigit():
            return int(done.stdout.strip())
    except (OSError, subprocess.TimeoutExpired):
        pass
    times = []
    for r in rel:
        try:
            times.append(int((TOWN / r).stat().st_mtime))
        except OSError:
            pass
    return max(times) if times else 0


def _laws():
    try:
        return (TOWN / "government" / "LAWS.md").read_text()
    except OSError:
        return ""


def enacted(bill, laws):
    b = re.escape(bill)
    end = r"(?![A-Za-z0-9_-])"
    patterns = (r"\bbill[ :]+`?" + b + end,
                r"tally\.sh " + b + r"`? PASSED")
    return any(re.search(p, laws) for p in patterns)


def withdrawn(bill):
    raw = bill_text(bill)
    if raw is None:
        return False
    for line in raw.decode("utf-8").splitlines():
        if line.strip():
            return bool(re.match(r"#\s*WITHDRAWN\b", line.strip(), re.IGNORECASE))
    return False


def solicited(bill):
    row = archived().get(bill) or terminal().get(bill)
    if row:
        return row["solicited"]
    ballots = TOWN / "records" / "ballots"
    return ((ballots / (bill + "-vote-instructions.md")).is_file()
            or (ballots / (bill.upper() + "-VOTE.md")).is_file())


def seats():
    path = TOWN / "government" / "seats.tsv"
    try:
        return [line.split("\t")[0] for line in path.read_text().splitlines() if line.strip()]
    except OSError:
        return []


def votes(bill, current_digest):
    raw = ballot_text(bill)
    voted = []
    if raw is not None:
        for line in raw.decode("utf-8").splitlines():
            fields = line.split("\t")
            if len(fields) == 3 and fields[2] == current_digest:
                voted.append(fields[0])
    return sorted(set(voted))


def version(bill):
    """(stem, n): "x-act-v3" -> ("x-act", 3); "x-act" -> ("x-act", 1)."""
    match = re.match(r"^(.*)-v(\d+)$", bill)
    return (match.group(1), int(match.group(2))) if match else (bill, 1)


def later_versions(bill):
    stem, n = version(bill)
    return [ident for ident in bill_ids()
            if version(ident)[0] == stem and version(ident)[1] > n]


def status(bill, laws=None):
    laws = _laws() if laws is None else laws
    raw = bill_text(bill)
    if raw is None:
        return None
    if enacted(bill, laws):
        state = "enacted"
    elif withdrawn(bill):
        state = "withdrawn"
    elif any(enacted(later, laws) or withdrawn(later) or solicited(later)
             for later in later_versions(bill)):
        state = "superseded"
    elif solicited(bill):
        state = "open" if now() - last_activity(bill) < LAPSE_DAYS * 86400 else "lapsed"
    else:
        state = "draft"
    row = archived().get(bill) or terminal().get(bill)
    ledger = source_path("terminal" if bill in terminal() else "enacted")
    out = {"id": bill, "state": state,
           "file": ledger if row else source_path("draft") if bill in drafts() else "records/bills/%s.md" % bill}
    if row:
        out["archive_id"] = bill
    if state == "open":
        current = digest_bytes(raw)
        voted = votes(bill, current)
        out.update({"digest": current, "voted": voted,
                    "not_voted": [s for s in seats() if s not in voted]})
    return out


def all_bills():
    laws = _laws()
    return [entry for bill in bill_ids() if (entry := status(bill, laws)) is not None]


def main(argv):
    if argv[:1] == ["plenary"]:
        return plenary_main(argv[1:])
    command = argv[0] if argv else "list"
    as_json = "--json" in argv
    if command == "verify-archive":
        return verify_archive()
    if command in ("read-text", "read-ballots", "ballot-time", "evidence-link"):
        if len(argv) != 2 or not BILL_ID.fullmatch(argv[1]):
            print("invalid bill id", file=sys.stderr)
            return 2
        bill = argv[1]
        if command == "ballot-time":
            row = archived().get(bill) or terminal().get(bill)
            print(row["first_ballot_at"] if row and row["first_ballot_at"] is not None else "none")
            return 0
        if command == "evidence-link":
            row = archived().get(bill) or terminal().get(bill)
            ledger = source_path("terminal" if bill in terminal() else "enacted")
            print(ledger + "#" + bill if row else source_path("draft") + "#" + bill if bill in drafts() else f"records/bills/{bill}.md")
            return 0
        raw = bill_text(bill) if command == "read-text" else ballot_text(bill)
        if raw is None:
            return 1
        sys.stdout.buffer.write(raw)
        return 0
    if command == "status" and len(argv) >= 2:
        entry = status(argv[1])
        if entry is None:
            print("no such bill: " + argv[1], file=sys.stderr)
            return 1
        print(json.dumps(entry, sort_keys=True))
        return 0
    if command not in ("list", "open"):
        print("usage: bills.py list|open [--json] | status ID", file=sys.stderr)
        return 2
    entries = all_bills()
    if command == "open":
        entries = [e for e in entries if e["state"] == "open"]
    if as_json:
        print(json.dumps(entries, sort_keys=True))
    else:
        for e in entries:
            extra = ""
            if e["state"] == "open":
                extra = "  not yet voted: " + (" ".join(e["not_voted"]) or "nobody")
            print("%-10s %s%s" % (e["state"], e["id"], extra))
    return 0


# Daily legislative summons and ballot agenda (no model calls).
STATE = pathlib.Path(os.environ.get("VICHE_STATE_ROOT", "/var/lib/lubko/wd/viche-state"))
ROOT = STATE / "parliament" / "daily"
# Durable state is authoritative; historical Git paths remain readable and are
# never deleted (canonical-checkout principle). See issue 4s1dSoNf5DiizRZ1xXpo4u-cannula.
SUMMONED = STATE / "SUMMONED.txt"
SUMMONED_LEGACY = TOWN / "records" / "SUMMONED.txt"
SUMMONS = STATE / "summons"
SUMMONS_LEGACY = TOWN / "records" / "summons"
MARKER = "<!-- daily-plenary -->"
WINDOW_SECONDS = 6 * 3600


def plenary_now():
    return int(os.environ.get("VICHE_DAILY_NOW", time.time()))


def atomic_write(path, text):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".tmp.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w") as handle:
            handle.write(text)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def seat_ids():
    path = TOWN / "government" / "seats.tsv"
    ids = []
    if path.is_file():
        for line in path.read_text().splitlines():
            if line.strip():
                ids.append(line.split("\t")[0])
    return ids


def summoned_ids():
    # State is authoritative, but a Clerk may still have written the historical
    # Git path by hand; read both and preserve that entry rather than dropping it.
    ids = []
    for path in (SUMMONED, SUMMONED_LEGACY):
        if not path.is_file():
            continue
        for line in path.read_text().splitlines():
            seat = line.strip()
            if seat and seat not in ids:
                ids.append(seat)
    return ids


def summons_path(seat):
    path = SUMMONS / (seat + ".md")
    if not path.exists():
        legacy = SUMMONS_LEGACY / (seat + ".md")
        if legacy.is_file():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(legacy.read_text())
    return path


def write_summoned(ids):
    text = "".join(i + "\n" for i in ids)
    atomic_write(SUMMONED, text)
    # The Founder-controlled bootstrap (constitution/boot.sh) still decides
    # which non-Clerk seats to dispatch by grepping $town/records/SUMMONED.txt.
    # Until that bootstrap reads durable state, keep a compatibility mirror so a
    # real summons still dispatches; state remains the read source above.
    atomic_write(SUMMONED_LEGACY, text)


def record_path(day):
    return ROOT / (day + ".json")


def load(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def release_finished(current):
    """Remove from SUMMONED.txt the seats this script added and that have sat
    (or whose six-hour window expired). Seats the Clerk summoned itself are
    never touched."""
    if not ROOT.is_dir():
        return
    for path in sorted(ROOT.glob("2*.json")):
        data = load(path)
        if not isinstance(data, dict):
            continue
        added = list(data.get("added", []))
        dispatched = set(data.get("dispatched", []))
        convened = int(data.get("convened_at", 0))
        release = [s for s in added if s in dispatched or current - convened > WINDOW_SECONDS]
        if not release:
            continue
        write_summoned([i for i in summoned_ids() if i not in set(release)])
        data["added"] = [s for s in added if s not in release]
        data["released"] = sorted(set(data.get("released", [])) | set(release))
        atomic_write(path, json.dumps(data, sort_keys=True) + "\n")


def open_bills():
    """Open bills from government/bills.py: [{id, not_voted, ...}]. A failure
    to read bill state convenes nobody rather than guessing."""
    import subprocess
    script = TOWN / "government" / "bills.py"
    if not script.is_file():
        return None
    try:
        done = subprocess.run([sys.executable, str(script), "open", "--json"],
                              capture_output=True, text=True, timeout=120,
                              env=dict(os.environ, VICHE_BILLS_NOW=str(plenary_now())))
        if done.returncode != 0:
            return None
        return json.loads(done.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def convene(current):
    day = datetime.datetime.fromtimestamp(current, datetime.timezone.utc)
    try:
        hour = int(os.environ.get("VICHE_PARLIAMENT_HOUR", "17"))
    except ValueError:
        hour = 17
    if day.hour < hour:
        return
    stamp = day.strftime("%Y-%m-%d")
    if record_path(stamp).exists():
        return
    if not (STATE / "inaugurated").exists():
        return
    seats = seat_ids()
    if not seats:
        return
    clerk, others = seats[0], seats[1:]
    limit = os.environ.get("VICHE_PARLIAMENT_SEATS", "all")
    if limit.isdigit():
        others = others[: int(limit)]
    bills = open_bills()
    agenda = ROOT / "plenary-agenda.md"
    if bills is None:
        # Bill state unreadable: record it, summon nobody, try again next cycle.
        print("Viche: daily plenary postponed, bill state unreadable", file=sys.stderr)
        return
    owed = {}
    for bill in bills:
        for seat in bill.get("not_voted", []):
            owed.setdefault(seat, []).append(bill["id"])
    business = [s for s in others if owed.get(s)]
    lines = ["# Daily plenary sitting " + stamp, "",
             "Generated by government/bills.py plenary from its bill reader (Act 31 §8).", "",
             "## Open bills and the seats that have not yet voted on their current text"]
    lines += ["- %s (records/bills/%s.md): %s" % (b["id"], b["id"], " ".join(b.get("not_voted", [])) or "all seats have voted; the Clerk tallies")
              for b in bills] or ["- none"]
    if not business:
        lines += ["", "No seat owes a ballot, so no seat is summoned today."]
    else:
        lines += ["", "## What a summoned seat delivers",
                  "- For each bill listed against you: an independent ballot on its current text, recorded",
                  "  as records/ballots/BILL-SEAT.json plus your row in records/ballots/BILL.tsv, or a recorded",
                  "  reason to abstain or to ask for an amendment.",
                  "- Then land it: commit in your worktree and run",
                  "  `government/propose-delivery.sh --office SEAT SLUG`. The integrator does the rest (Act 31)."]
    lines.append("")
    atomic_write(agenda, "\n".join(lines))
    added = []
    if business:
        summons_dir = SUMMONS
        summons_dir.mkdir(parents=True, exist_ok=True)
        existing = summoned_ids()
        for seat in business:
            file = summons_path(seat)
            if not file.exists() or file.stat().st_size == 0 or MARKER in file.read_text():
                atomic_write(file, "%s\n# Daily plenary sitting %s for seat %s\n\n"
                                   "Your ballot is owed on: %s.\nThe agenda is %s.\n"
                                   "This summons was generated; the Clerk may replace it with a specific assignment.\n"
                             % (MARKER, stamp, seat, ", ".join(owed[seat]), agenda))
            if seat not in existing:
                existing.append(seat)
                added.append(seat)
        write_summoned(existing)
    atomic_write(record_path(stamp), json.dumps(
        {"day": stamp, "clerk": clerk, "convened_at": current, "convened": bool(business),
         "added": added, "dispatched": [], "bills_listed": [b["id"] for b in bills],
         "owed": {s: owed[s] for s in business}}, sort_keys=True) + "\n")
    if business:
        print("Viche: daily plenary convened for %s with %d seat(s)" % (stamp, len(added)), file=sys.stderr)


def dispatched(seat):
    current = plenary_now()
    stamp = datetime.datetime.fromtimestamp(current, datetime.timezone.utc).strftime("%Y-%m-%d")
    path = record_path(stamp)
    data = load(path)
    if not isinstance(data, dict) or seat not in data.get("added", []):
        return
    data["dispatched"] = sorted(set(data.get("dispatched", [])) | {seat})
    atomic_write(path, json.dumps(data, sort_keys=True) + "\n")


def plenary_main(argv):
    command = argv[0] if argv else "run"
    if command == "run":
        if os.environ.get("VICHE_DAILY_SITTING", "on") == "off":
            return 0
        ROOT.mkdir(parents=True, exist_ok=True)
        release_finished(plenary_now())
        convene(plenary_now())
    elif command == "dispatched" and len(argv) == 2:
        dispatched(argv[1])
    elif command == "status":
        stamp = datetime.datetime.fromtimestamp(plenary_now(), datetime.timezone.utc).strftime("%Y-%m-%d")
        data = load(record_path(stamp))
        if data is not None:
            print(json.dumps(data, sort_keys=True, indent=2))
    else:
        print("usage: bills.py plenary run|dispatched SEAT|status", file=sys.stderr)
        return 2
    return 0



if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError) as exc:
        print(f"bills: {exc}", file=sys.stderr)
        sys.exit(2)
