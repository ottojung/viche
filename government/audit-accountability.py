#!/usr/bin/env python3
"""Deterministic oversight of randomized audit coverage and recorded findings.

Auditor submissions are claims with evidence references, not independently verified
facts. The controller never declares an issue solved from agent completion alone.
"""
import argparse
import fcntl
import hashlib
from datetime import datetime
import random
import secrets
import importlib.util
import re
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def json_file(path, fallback=None):
    return json.loads(path.read_text()) if path.exists() else fallback


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
    os.replace(temp, path)


def base():
    return Path(os.environ.get("VICHE_STATE_ROOT", "/var/lib/lubko/wd/viche-state")) / "oversight" / "random"


def records_dir():
    # Authoritative, Git-anchored append-only trail (Act 17 §2.2). Lives in the
    # town repository, which the audit office does not solely control.
    return Path(os.environ.get("VICHE_TOWN_ROOT", "/var/lib/lubko/wd/viche")) / "records" / "oversight" / "corrections"


def combined_path():
    return records_dir() / "ledger.jsonl"


def cycle_checkpoint(raw):
    """A historical identity floor, never a live dispatched cycle."""
    checkpoint = None
    for line in raw.splitlines(keepends=True):
        row = json.loads(line)
        if isinstance(row, dict) and row.get("type") == "cycle_registry_checkpoint":
            if (checkpoint is not None or set(row) != {"type", "entries"}
                    or not isinstance(row["entries"], list) or not line.endswith(b"\n")):
                raise ValueError("invalid historical cycle registry checkpoint")
            entries = {}
            for pair in row["entries"]:
                if (not isinstance(pair, list) or len(pair) != 2
                        or not isinstance(pair[0], str) or not pair[0].isdigit()
                        or not valid_cycle_token(pair[1]) or pair[1] in entries):
                    raise ValueError("invalid historical cycle identity")
                entries[pair[1]] = pair[0]
            checkpoint = entries
    return checkpoint


def select_case(raw, case_id):
    # Preserve original physical row bytes, including trailing LF. The Act 27
    # legacy-marker hashes bind those bytes and their positions within a case.
    cycle_checkpoint(raw)
    selected = []
    for number, line in enumerate(raw.splitlines(keepends=True), 1):
        try:
            row = json.loads(line)
        except (ValueError, TypeError) as exc:
            raise ValueError(f"combined correction row {number} malformed") from exc
        if isinstance(row, dict) and row.get("type") == "cycle_registry_checkpoint":
            continue
        if (not isinstance(row, dict) or
                not isinstance(row.get("case_id"), str) or
                not re.fullmatch(r"[0-9a-f]{18}", row["case_id"]) or
                not line.endswith(b"\n")):
            raise ValueError(f"combined correction row {number} invalid")
        if row["case_id"] == case_id:
            selected.append(line)
    return b"".join(selected)


def correction_trail(case_id):
    path = records_dir() / f"{case_id}.jsonl"
    ledger = combined_path()
    if ledger.exists() or ledger.is_symlink():
        if ledger.is_symlink() or not ledger.is_file():
            raise ValueError("combined correction trail must be a regular file")
        # Older writers are not allowed to silently shadow the new ledger.
        if any(p != ledger for p in records_dir().glob("*.jsonl")):
            raise ValueError("legacy correction trails coexist with combined ledger")
        raw = select_case(ledger.read_bytes(), case_id)
    else:
        if not path.exists():
            return []
        raw = path.read_bytes()
    rows = []
    for number, line in enumerate(raw.splitlines(), 1):
        try:
            row = json.loads(line)
        except (ValueError, TypeError) as exc:
            raise ValueError(f"authoritative correction trail is malformed at line {number}") from exc
        if not isinstance(row, dict):
            raise ValueError(f"authoritative correction trail row {number} is not an object")
        if row.get("correction") and row.get("case_id") != case_id:
            raise ValueError(f"authoritative correction trail case mismatch at line {number}")
        rows.append(row)
    return rows


def committed_confirmed_correction(case_id):
    """Only rows committed in HEAD are effective under Act17 §2.2.

    This NEVER reads untracked or modified worktree bytes as legal authority.
    Fail closed on malformed committed rows, duplicate cycles or unpaired
    confirmations. Returns the latest confirmed FILING (not its procedural
    confirmation reference), or None when no correction has taken effect.
    """
    town = os.environ.get("VICHE_TOWN_ROOT", "/var/lib/lubko/wd/viche")
    rel = f"records/oversight/corrections/{case_id}.jsonl"
    combined = "records/oversight/corrections/ledger.jsonl"
    def show(path):
        return subprocess.run(["git", "-C", town, "show", f"HEAD:{path}"],
                              capture_output=True, timeout=15)
    p = show(combined)
    if p.returncode == 0:
        tree = subprocess.check_output(["git", "-C", town, "ls-tree", "-r", "--name-only",
                                        "HEAD", "--", "records/oversight/corrections/"])
        if any(name.endswith(b".jsonl") and name != combined.encode() for name in tree.splitlines()):
            raise ValueError("legacy committed correction trails coexist with combined ledger")
        raw = select_case(p.stdout, case_id)
    else:
        p = show(rel)
        if p.returncode:
            return None
        raw = p.stdout
    pending = {}
    confirmed = set()
    effective = None
    marker = None
    marker_reviewed = False
    rows = []
    decoded = []
    for idx, raw_line in enumerate(raw.splitlines(keepends=True), 1):
        line = raw_line.rstrip(b"\r\n")
        try:
            item = json.loads(line)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"committed correction row {idx} malformed") from exc
        decoded.append((idx, line, raw_line, item))
    marker_rows = [item for _, _, _, item in decoded
                   if isinstance(item, dict) and item.get("type") == "legacy_no_identity"]
    if len(marker_rows) > 1:
        raise ValueError("duplicate legacy markers")
    marker = marker_rows[0] if marker_rows else None
    if marker is not None:
        marker_reviewed = _effective_legacy_review(marker, case_id, town)
    for idx, line, raw_line, row in decoded:
        if not isinstance(row, dict):
            raise ValueError(f"committed correction row {idx} wrong case or type")
        rows.append(row)
        if row.get("type") == "legacy_no_identity":
            if len(marker_rows) != 1 or marker is not row:
                raise ValueError("duplicate or misplaced legacy marker")
            _validate_legacy_marker(row, case_id, idx, decoded, town)
            continue
        if row.get("case_id") != case_id:
            raise ValueError(f"committed correction row {idx} wrong case")
        if row.get("correction") is not True:
            raise ValueError(f"committed correction row {idx} wrong case or type")
        token = row.get("cycle_id")
        if not valid_cycle_token(token):
            if marker is not None and marker_reviewed:
                cited = marker.get("rows")
                item = next((x for x in cited if isinstance(x, dict) and
                             x.get("position") == idx), None) if isinstance(cited, list) else None
                if item and item.get("introducing_commit", "").startswith("2c6d695"):
                    blob = subprocess.run(["git", "-C", town, "show",
                        f"{item['introducing_commit']}:records/oversight/corrections/{case_id}.jsonl"],
                        capture_output=True, timeout=15)
                    source = blob.stdout.splitlines(keepends=True)
                    headline = raw_line
                    if (blob.returncode == 0 and idx <= len(source) and
                            hashlib.sha256(source[idx - 1]).hexdigest() == item.get("sha256_row_bytes_including_LF") and
                            source[idx - 1] == headline):
                        continue
            raise ValueError(f"committed correction row {idx} missing valid cycle identity")
        if not cycle_registered(token):
            raise ValueError(f"committed correction row {idx} cycle identity unregistered")
        if row.get("confirmed") is False:
            if token in pending or token in confirmed:
                raise ValueError("more than one correction filing in committed cycle")
            pending[token] = row
        elif row.get("confirmed") is True:
            filed = pending.get(token)
            if filed is None or token in confirmed or filed.get("verdict") != row.get("verdict"):
                raise ValueError("orphan or mismatched committed correction confirmation")
            confirmed.add(token)
            effective = filed
        else:
            raise ValueError(f"committed correction row {idx} lacks confirmed status")
    return effective


def _validate_legacy_marker(marker, case_id, marker_position, decoded, town):
    """Validate the enacted Act 27 §3 marker schema against introducing bytes."""
    allowed = {"7750b56b775ed8959a", "edb67f8a646f569b5a"}
    anchor_commit = "2c6d695298b855f1aebf42f3a972f2007eed31f8"
    if case_id not in allowed or marker.get("case_id", case_id) != case_id:
        raise ValueError("out-of-scope legacy marker")
    signature = marker.get("signature")
    if (not isinstance(signature, dict) or signature.get("filing_office") not in
            {"judiciary", "auditor"} or not signature.get("officer")):
        raise ValueError("legacy marker lacks filing-office signature attribution")
    statement = marker.get("statement")
    if (not isinstance(statement, str) or "no cycle identity" not in statement.lower()
            or marker.get("verdict") is not None or marker.get("correction") is True
            or marker.get("confirmed") is True):
        raise ValueError("malformed legacy marker")
    cited = marker.get("rows")
    prior_rows = decoded[:marker_position - 1]
    if not isinstance(cited, list) or len(cited) != len(prior_rows) or not cited:
        raise ValueError("legacy marker must enumerate every prior row")
    seen = set()
    for (position, _, raw, item), citation in zip(prior_rows, cited):
        if not isinstance(citation, dict):
            raise ValueError("malformed legacy row citation")
        source_commit = citation.get("introducing_commit")
        if (citation.get("position") != position or position in seen or
                source_commit != anchor_commit):
            raise ValueError("legacy row citation does not cover ordered prior rows")
        if (not isinstance(item, dict) or item.get("case_id") != case_id or
                item.get("correction") is not True or valid_cycle_token(item.get("cycle_id"))):
            raise ValueError("post-anchor or malformed row cannot be marked legacy")
        ref = f"{source_commit}:records/oversight/corrections/{case_id}.jsonl"
        source = subprocess.run(["git", "-C", town, "show", ref],
                               capture_output=True, timeout=15)
        if source.returncode:
            raise ValueError("legacy introducing commit unavailable")
        source_lines = source.stdout.splitlines(keepends=True)
        digest = citation.get("sha256_row_bytes_including_LF")
        if (position > len(source_lines) or not isinstance(digest, str) or
                hashlib.sha256(source_lines[position - 1]).hexdigest() != digest or
                source_lines[position - 1] != raw):
            raise ValueError("legacy row hash mismatch or row was modified")
        seen.add(position)


def _effective_legacy_review(marker, case_id, town):
    """Check the durable Clerk review against the exact marker bytes it reviewed."""
    review_path = "records/reviews/CLERK-ACT27-LEGACY-MARKER-INDEPENDENT-REVIEW-20261120.md"
    review_result = subprocess.run(
        ["git", "-C", town, "show", f"HEAD:{review_path}"],
        capture_output=True, text=True, timeout=15)
    if review_result.returncode:
        # The immutable review may be explicitly indexed in canonical history.
        # Never trust a detached or mutable worktree copy of the review.
        try:
            spec = importlib.util.spec_from_file_location(
                "viche_history", Path(__file__).with_name("history.py"))
            history = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(history)
            review_text = history.read_record(Path(town), review_path).decode("utf-8")
        except (OSError, ValueError, KeyError, subprocess.CalledProcessError):
            return False
    else:
        review_text = review_result.stdout
    reviewer_match = re.search(r"Reviewer: Clerk `([^`]+)`", review_text)
    marker_commit_match = re.search(r"marker commit `([0-9a-f]{40})`", review_text)
    if not reviewer_match or not marker_commit_match:
        return False
    reviewer = reviewer_match.group(1)
    marker_commit = marker_commit_match.group(1)
    signature = marker.get("signature", {}) if isinstance(marker, dict) else {}
    if (reviewer != "c1a00001" or reviewer == signature.get("officer") or
            reviewer == "c1a00007" or "**APPROVE the narrow marker-integrity review.**" not in review_text or
            "independently derives hashes" not in review_text or
            "different office from the Judiciary filer" not in review_text or
            "Hashing includes each row's trailing LF" not in review_text or
            "markers remain ineffective until the Executive implements Act 27 §6" not in review_text):
        return False
    marker_path = f"records/oversight/corrections/{case_id}.jsonl"
    exact = subprocess.run(["git", "-C", town, "show", f"{marker_commit}:{marker_path}"],
                           capture_output=True, timeout=15)
    if exact.returncode:
        return False
    exact_rows = exact.stdout.splitlines(keepends=True)
    matching = []
    for line in exact_rows:
        try:
            candidate = json.loads(line)
        except (TypeError, ValueError):
            return False
        if isinstance(candidate, dict) and candidate.get("type") == "legacy_no_identity":
            matching.append((candidate, line))
    if len(matching) != 1 or matching[0][0] != marker:
        return False
    return all(citation.get("sha256_row_bytes_including_LF") in review_text
               for citation in marker.get("rows", []) if isinstance(citation, dict))


def append_correction(case_id, record):
    # Append-only: never overwrite or rewrite a committed entry (Act 17 §2.2, §2.7).
    d = records_dir()
    d.mkdir(parents=True, exist_ok=True)
    path = combined_path()
    if path.exists():
        # Existing per-case lock serializes the decision. A shared ledger
        # lock also serializes the physical append across different cases.
        with (base() / "correction-ledger.lock").open("a+") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            correction_trail(case_id)
            if record.get("case_id") != case_id:
                raise ValueError("correction identity mismatch")
            with path.open("ab") as fh:
                fh.write((json.dumps(record, sort_keys=True) + "\n").encode())
                fh.flush()
                os.fsync(fh.fileno())
        return path
    if path.is_symlink():
        raise ValueError("invalid combined correction trail")
    path = d / f"{case_id}.jsonl"
    with path.open("a") as fh:
        fh.write(json.dumps(record, sort_keys=True) + "\n")
    return path


def valid_cycle_token(token):
    return isinstance(token, str) and re.fullmatch(r"[0-9a-f]{32}", token) is not None


def read_cycle_registry(raw):
    entries = {}
    for line in raw.decode("ascii").splitlines():
        fields = line.split("\t")
        if (len(fields) != 2 or not fields[0].isdigit()
                or not valid_cycle_token(fields[1]) or fields[1] in entries):
            raise ValueError("malformed or duplicate audit cycle registration")
        entries[fields[1]] = fields[0]
    return entries


def cycle_registered(token):
    state = Path(os.environ.get("VICHE_STATE_ROOT", "/var/lib/lubko/wd/viche-state")) / "oversight"
    town = Path(os.environ.get("VICHE_TOWN_ROOT", "/var/lib/lubko/wd/viche"))
    rel = "records/oversight/audit-cycle-identities.tsv"
    try:
        live = state / "audit-cycle-identities.tsv"
        current = read_cycle_registry(live.read_bytes()) if live.exists() else {}
        # Only committed checkpoint bytes are historical authority. A missing
        # checkpoint is supported in old checkouts and isolated fixtures.
        result = subprocess.run(["git", "-C", str(town), "show", "HEAD:" + rel],
                                capture_output=True, timeout=15)
        combined = "records/oversight/corrections/ledger.jsonl"
        combined_result = subprocess.run(["git", "-C", str(town), "show", "HEAD:" + combined],
                                         capture_output=True, timeout=15)
        checkpoint = cycle_checkpoint(combined_result.stdout) if combined_result.returncode == 0 else None
        if checkpoint is not None:
            if result.returncode == 0 or (town / rel).exists() or (town / rel).is_symlink():
                raise ValueError("mixed historical cycle registry formats")
            frozen = checkpoint
        elif result.returncode != 0:
            if (town / rel).exists() or (town / rel).is_symlink():
                return False
            return token in current
        else:
            frozen = read_cycle_registry(result.stdout)
        if any(t in current and current[t] != at for t, at in frozen.items()):
            return False
        return token in current or token in frozen
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return False


def used_cycle_tokens(prior, case_id):
    """Read only explicit identities; legacy rows are deliberately unclassified."""
    tokens = set()
    trail = correction_trail(case_id)
    has_legacy_marker = any(row.get("type") == "legacy_no_identity" for row in trail)
    if has_legacy_marker:
        # This exact-HEAD read validates the marker, its independent review,
        # every cited source-row hash and the prospective-token rules. A marker
        # merely present in the mutable worktree cannot authorize a filing.
        committed_confirmed_correction(case_id)
    for item in prior.get("history", []):
        if item.get("correction") and valid_cycle_token(item.get("cycle_id")):
            tokens.add(item["cycle_id"])
    for item in trail:
        if item.get("correction"):
            token = item.get("cycle_id")
            if not valid_cycle_token(token):
                if has_legacy_marker:
                    continue
                raise ValueError("authoritative correction trail has a correction without a valid cycle_id")
            tokens.add(token)
    return tokens


def current_cycle_token():
    state = Path(os.environ.get("VICHE_STATE_ROOT", "/var/lib/lubko/wd/viche-state")) / "oversight"
    path = state / "current-audit-cycle"
    try:
        token = path.read_text().strip()
    except OSError:
        return ""
    if not valid_cycle_token(token):
        return ""
    # Cross-check active identity against the durable dispatch ledger. An
    # environment value alone is not proof that audit-cycle.sh dispatched it.
    ledger = state / "audit-cycle-identities.tsv"
    try:
        entries = [line.split("\t", 1)[1] for line in ledger.read_text().splitlines()
                   if "\t" in line]
    except OSError:
        return ""
    if entries.count(token) != 1:
        return ""
    return token


def report(args):
    root = base()
    if not re.fullmatch(r"[0-9a-f]{18}", args.case):
        raise ValueError("invalid audit case identifier")
    case = json_file(root / "cases" / f"{args.case}.json")
    if case is None:
        raise ValueError("unknown audit case")
    if not args.evidence or not args.evidence.strip():
        raise ValueError("durable evidence reference is required")
    path = root / "outcomes" / f"{args.case}.json"
    prior = json_file(path)
    now = int(os.environ.get("VICHE_OVERSIGHT_NOW", time.time()))

    if args.confirm:
        # Second procedural pass (Act 17 §2.4): same office, same pinned model.
        # Explicitly NOT independent verification (Constitution X single substrate).
        if prior is None:
            raise ValueError("no prior outcome to confirm against")
        if not prior.get("correction_pending"):
            raise ValueError("no pending correction to confirm")
        pending = None
        for h in prior.get("history", []):
            if h.get("correction") and not h.get("confirmed"):
                pending = h
        if pending is None:
            raise ValueError("no pending correction to confirm")
        pending_cycle = pending.get("cycle_id")
        trail = correction_trail(args.case)
        matching = [row for row in trail if row.get("correction")
                    and row.get("cycle_id") == pending_cycle]
        if not valid_cycle_token(pending_cycle) or len(matching) != 1 or matching[0].get("confirmed") is not False:
            raise ValueError("pending correction is not bound to a valid authoritative trail entry")
        if args.cycle_id and args.cycle_id != pending.get("cycle_id"):
            raise ValueError("confirmation cycle_id does not match pending correction")
        pending["confirmed"] = True
        pending["confirmed_at"] = now
        pending["confirm_evidence_ref"] = args.evidence
        append_correction(args.case, {
            "at": now, "case_id": args.case, "verdict": pending["verdict"],
            "evidence_ref": args.evidence, "auditor": pending.get("auditor", ""),
            "correction": True, "supersedes": pending["supersedes"],
            "reason_code": pending.get("reason_code", ""),
            "why_stronger": pending.get("why_stronger", ""),
            "cycle_id": pending_cycle,
            "confirmed": True, "phase": "second_procedural_pass_not_independent",
        })
        prior["verdict"] = pending["verdict"]
        prior["at"] = now
        prior["evidence_ref"] = pending["evidence_ref"]
        prior["details"] = pending.get("details", prior.get("details", ""))
        prior["correction_pending"] = False
        prior.pop("correction_cycle_id", None)
        # Durable finality: a correction confirmed in this cycle may not be
        # followed by another correction on the same cycle (Act 17 §2.6.1).
        # Record the confirming cycle identity for the correction-path check.
        prior["correction_finality_cycle_id"] = pending_cycle
        prior["correction_finality_at"] = now
        if pending["verdict"] == "finding":
            prior.pop("corrected_from_finding", None)
        else:
            prior["corrected_from_finding"] = True
        if pending["supersedes"] == "finding" and pending["verdict"] != "finding":
            prior["corrected_from_finding"] = True
        atomic(path, prior)
        print(json.dumps(prior))
        return

    if args.correction:
        # File a superseding verdict (Act 17 §2.1-2.2, §2.5-2.6).
        if prior is None:
            raise ValueError("no prior verdict; file an ordinary verdict first")
        if not valid_cycle_token(args.cycle_id):
            raise ValueError("correction requires a valid current audit cycle token")
        current_cycle = current_cycle_token()
        if not current_cycle or args.cycle_id != current_cycle:
            raise ValueError("cycle_id is not the current audit dispatch token")
        if not args.supersedes or args.supersedes != prior["verdict"]:
            raise ValueError("correction must state the verdict it supersedes")
        if prior.get("correction_pending"):
            raise ValueError("one correction per case per cycle (finality)")
        if args.cycle_id in used_cycle_tokens(prior, args.case):
            raise ValueError("one correction per case per cycle (cycle_id already used)")
        # Act 17 §2.6.1 ("finality"): confirmation clears correction_pending,
        # so a second excess correction in the same cycle must be refused by
        # durable cycle identity, not by the transient pending flag. A case
        # whose earlier correction lacks a valid cycle identity is refused
        # fail-closed: until a new registered dispatch records durable
        # identity, an excess correction on an unidentified cycle is refused.
        prior_corrections = [h for h in prior.get("history", []) if h.get("correction")]
        if any(not valid_cycle_token(h.get("cycle_id")) for h in prior_corrections):
            raise ValueError("one correction per case per cycle (durable cycle identity required)")
        finality = prior.get("correction_finality_cycle_id")
        if finality is not None and not valid_cycle_token(finality):
            raise ValueError("one correction per case per cycle (durable cycle identity required)")
        if finality is not None and args.cycle_id == finality:
            raise ValueError("one correction per case per cycle (finality)")
        if args.evidence == prior.get("evidence_ref"):
            raise ValueError("correction evidence must be distinct from the original reference")
        if not args.why_stronger or not args.why_stronger.strip():
            raise ValueError("correction must state why the new evidence is stronger")
        if not args.reason_code or not args.reason_code.strip():
            raise ValueError("correction requires a reason_code")
        if not args.auditor or not args.auditor.strip():
            raise ValueError("correction requires auditor identity")
        if args.verdict == "verified_fixed" and prior["verdict"] != "finding":
            raise ValueError("verified_fixed requires a previous finding")
        held = [h.get("verdict") for h in prior.get("history", [])]
        if args.verdict in held:
            raise ValueError("bare re-flip: target verdict already held by this case")
        # Preserve the original verdict and evidence for a Git-unanchored
        # correction's effective-state fallback and future independent audit.
        prior.setdefault("original_verdict", prior.get("verdict"))
        prior.setdefault("original_evidence_ref", prior.get("evidence_ref"))
        prior.setdefault("original_at", prior.get("at"))
        rec = {
            "at": now, "case_id": args.case, "verdict": args.verdict,
            "evidence_ref": args.evidence, "auditor": args.auditor,
            "correction": True, "supersedes": args.supersedes,
            "reason_code": args.reason_code, "why_stronger": args.why_stronger[:1000],
            "details": args.details[:1000], "confirmed": False,
            "phase": "correction_filed",
            "cycle_id": args.cycle_id,
        }
        append_correction(args.case, rec)
        hist = prior.get("history", [])
        hist.append(rec)
        prior["history"] = hist
        prior["correction_pending"] = True
        prior["correction_cycle_id"] = args.cycle_id
        atomic(path, prior)
        print(json.dumps(prior))
        return

    if prior and any(item.get("correction") for item in prior.get("history", [])):
        raise ValueError("outcome changes after a correction require the correction workflow")
    if prior and prior["verdict"] != "finding":
        raise ValueError("case already has a final verdict")
    if args.verdict == "verified_fixed" and (not prior or prior["verdict"] != "finding"):
        raise ValueError("verified_fixed requires a previous finding")
    result = {"case_id": args.case, "population": case["population"],
              "subject": case["id"], "verdict": args.verdict, "at": now,
              "evidence_ref": args.evidence, "details": args.details[:1000],
              "caveat": "auditor_report_not_independent_proof"}
    atomic(path, result)
    print(json.dumps(result))


def listed_agents():
    all_agents = []
    for page in range(1, 101):
        p = subprocess.run(["antonina", "agent", "list", "--running",
                            "--page", str(page), "--json"], capture_output=True,
                           text=True, timeout=30)
        if p.returncode:
            raise RuntimeError(f"agent list failed: {p.stderr[-160:]}")
        data = json.loads(p.stdout)
        if isinstance(data, dict):
            if data.get("unreadable", 0):
                raise RuntimeError("unreadable agent inventory entries")
            items = data.get("agents")
        else:
            items = data
        if not isinstance(items, list):
            raise RuntimeError("invalid agent list response")
        all_agents.extend(items)
        if len(items) < 50:
            return all_agents
    raise RuntimeError("incomplete agent list")


def check(args):
    root = base()
    now = int(os.environ.get("VICHE_OVERSIGHT_NOW", time.time()))
    deadline = int(os.environ.get("VICHE_AUDIT_EVIDENCE_DEADLINE", "21600"))
    if deadline <= 0:
        raise ValueError("invalid deadline")
    signals = []
    cases = list((root / "cases").glob("*.json")) if (root / "cases").exists() else []
    findings = {}
    overdue = 0
    for path in cases:
        case = json_file(path)
        verdict = json_file(root / "outcomes" / path.name)
        if verdict is None and now - int(case["at"]) > deadline:
            overdue += 1
            signals.append({"type": "unreported_sample", "case_id": case["case_id"]})
        if verdict is not None:
            # State-dir verdicts are a derived cache, NOT the legal correction
            # trail. A confirmed procedural recheck does not make a correction
            # effective until Git HEAD contains its filed+confirmed rows.
            effective = verdict.get("verdict")
            effective_ref = verdict.get("evidence_ref")
            effective_at = verdict.get("at", now)
            corrected_from_finding = bool(verdict.get("corrected_from_finding"))
            history = [h for h in verdict.get("history", [])
                       if isinstance(h, dict) and h.get("correction")]
            if history:
                original = verdict.get("original_verdict", history[0].get("supersedes"))
                anchored = None
                try:
                    anchored = committed_confirmed_correction(case["case_id"])
                except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
                    signals.append({"type": "correction_anchor_invalid",
                                    "case_id": case["case_id"], "detail": str(exc)[:180]})
                if anchored is None:
                    effective = original if original in (
                        "finding", "verified", "not_assigned", "inconclusive", "verified_fixed") else None
                    effective_ref = verdict.get("original_evidence_ref")
                    effective_at = verdict.get("original_at", effective_at)
                    corrected_from_finding = False
                    signals.append({"type": "correction_not_effective",
                                    "case_id": case["case_id"],
                                    "reason": "no valid confirmed correction committed in Git HEAD"})
                else:
                    effective = anchored.get("verdict")
                    effective_ref = anchored.get("evidence_ref")
                    effective_at = anchored.get("at", effective_at)
                    corrected_from_finding = (
                        effective != "finding" and
                        (original == "finding" or
                         any(h.get("supersedes") == "finding" for h in history)))
                    if effective != verdict.get("verdict"):
                        signals.append({"type": "correction_not_effective",
                                        "case_id": case["case_id"],
                                        "reason": "state cache ahead of committed correction"})
            if verdict.get("correction_pending"):
                signals.append({"type": "correction_pending", "case_id": case["case_id"]})
            if effective == "finding":
                subject = f"{case['population']}:{case['id']}"
                findings[subject] = findings.get(subject, 0) + 1
                signals.append({"type": "unresolved_finding", "case_id": case["case_id"],
                                "evidence_ref": effective_ref,
                                "caveat": "source_not_independently_verified"})
            elif corrected_from_finding:
                signals.append({"type": "corrected_finding", "case_id": case["case_id"],
                                "evidence_ref": effective_ref,
                                "git_anchored": True})
            if effective == "inconclusive" and now - effective_at > deadline:
                signals.append({"type": "unresolved_inconclusive", "case_id": case["case_id"]})
    for subject, count in findings.items():
        if count >= 2:
            signals.append({"type": "repeated_finding", "subject": subject,
                            "count": count})
    agents = 0
    try:
        inventory = listed_agents()
        agents = len(inventory)
        for agent in inventory:
            agent_id = str(agent.get("id", ""))
            p = subprocess.run(["antonina", "agent", "status", "--id", agent_id, "--json"],
                               capture_output=True, text=True, timeout=25)
            if p.returncode:
                signals.append({"type": "agent_status_unavailable", "agent_id": agent_id})
                continue
            metadata = json.loads(p.stdout)
            # Model choice belongs to Antonina. An idle agent with no model
            # history is normal; avoid inventing a compliance incident.
            if metadata.get("state") not in ("idle", "running", "clearexit", "failed", "stopped", "killed"):
                signals.append({"type": "agent_state_unrecognized", "agent_id": agent_id})
    except Exception as e:
        signals.append({"type": "agent_inventory_unavailable", "detail": str(e)[:180]})
    evidence = {"at": now, "cases_total": len(cases), "cases_unreported_overdue": overdue,
                "running_agents_checked": agents, "signals": signals,
                "finding_count": sum(findings.values()),
                "assessment": "requires_investigation_not_a_guilt_verdict"}
    atomic(root / "health.json", evidence)
    incident = root / "incident.json"
    if signals:
        atomic(incident, evidence)
    elif incident.exists():
        os.replace(incident, root / f"cleared-{now}.json")
    print(json.dumps(evidence))


# Independent audit sampling, before any verdict is filed.
def command(*argv):
    p = subprocess.run(argv, text=True, capture_output=True, timeout=40)
    if p.returncode:
        raise RuntimeError(f"{argv[:3]} failed: {p.stderr[-250:]}")
    return p.stdout


def board(state):
    found, ids = [], set()
    for page in range(1, 101):
        data = json.loads(command("antonina", "board", "list", "--state",
                                  state, "--page", str(page), "--json"))
        if not isinstance(data, list):
            raise RuntimeError("unexpected board response")
        for issue in data:
            if issue["number"] in ids:
                raise RuntimeError("duplicate issue in board snapshot")
            ids.add(issue["number"])
            found.append(issue)
        if len(data) < 50:
            return found
    raise RuntimeError("incomplete board snapshot")


def choose(rng, items, size, now, root, kind):
    chosen = []
    items = items[:]
    for _ in range(min(size, len(items))):
        weights = []
        for item in items:
            key = hashlib.sha256(f"{kind}:{item['id']}".encode()).hexdigest()
            previous = root / "seen" / key
            last = int(previous.read_text()) if previous.exists() else 0
            age = now - last if last else now
            try:
                created = datetime.fromisoformat(item.get("createdAt", "").replace("Z", "+00:00")).timestamp()
                issue_age = max(0, now - created)
            except (ValueError, TypeError):
                issue_age = 0
            # Persistently old issues grow harder to neglect even if somebody
            # comments on them. No project title or executive report is used.
            weights.append(1.0 + min(8.0, max(0, age) / (3 * 86400))
                           + (min(6.0, issue_age / (7 * 86400)) if kind == "ignored_work" else 0))
        threshold = rng.random() * sum(weights)
        for i, weight in enumerate(weights):
            threshold -= weight
            if threshold < 0:
                break
        chosen.append(items.pop(i))
    return chosen


def select():
    now = int(os.environ.get("VICHE_OVERSIGHT_NOW", time.time()))
    root = base()
    town = os.environ.get("VICHE_TOWN_ROOT", "/var/lib/lubko/wd/viche")
    open_issues = board("open")
    closed = board("closed")
    decisions = []
    log = command("git", "-C", town, "log", "-40", "--format=%H%x09%s",
                  "--", "government/", "records/bills/")
    for line in log.splitlines():
        sha, _, title = line.partition("\t")
        if len(sha) == 40:
            decisions.append({"id": sha, "title": title})
    pools = {
        "ignored_work": [{"id": str(i["number"]), "title": i["title"], "createdAt": i.get("createdAt", "")} for i in open_issues],
        "claimed_delivery": [{"id": str(i["number"]), "title": i["title"]} for i in closed],
        "government_decision": decisions,
    }
    # The board/git universe is captured before the random seed exists.
    digest = hashlib.sha256(json.dumps(pools, sort_keys=True).encode()).hexdigest()
    seed = secrets.token_hex(32)
    rng = random.Random(int(seed, 16))
    sample = []
    for name, count in (("ignored_work", 2), ("claimed_delivery", 1),
                        ("government_decision", 1)):
        for entry in choose(rng, pools[name], count, now, root, name):
            case = {"population": name, **entry}
            case["case_id"] = hashlib.sha256(
                f"{now}:{seed}:{name}:{entry['id']}".encode()).hexdigest()[:18]
            if name != "government_decision":
                issue = json.loads(command("antonina", "board", "show", "--id",
                                           entry["id"], "--page", "1", "--json"))
                case["body"] = issue.get("body", "")[:4000]
                case["recent_comments"] = [
                    {"author": c.get("author", ""), "body": c.get("body", "")[:550]}
                    for c in issue.get("messages", [])[-3:]]
            sample.append(case)
    batch = {"at": now, "snapshot_sha256": digest, "seed_after_snapshot": seed,
             "universe": {k: len(v) for k, v in pools.items()},
             "cases": sample, "not_a_compliance_certificate": True}
    atomic(root / "latest.json", batch)
    for case in sample:
        atomic(root / "cases" / f"{case['case_id']}.json", {"at": now, **case})
        key = hashlib.sha256(f"{case['population']}:{case['id']}".encode()).hexdigest()
        seen = root / "seen" / key
        seen.parent.mkdir(parents=True, exist_ok=True)
        seen.write_text(str(now))
    print(json.dumps(batch, sort_keys=True))


def main():
    if sys.argv[1:] == ["select"]:
        return select()
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["check", "report"])
    p.add_argument("--case", default="")
    p.add_argument("--verdict", choices=["verified", "not_assigned",
                                           "finding", "inconclusive", "verified_fixed"])
    p.add_argument("--evidence", default="")
    p.add_argument("--details", default="")
    p.add_argument("--correction", action="store_true",
                   help="file a superseding verdict (Act 17); requires --supersedes, "
                         "--why_stronger, --reason_code, --auditor, --cycle-id")
    p.add_argument("--confirm", action="store_true",
                   help="second procedural pass confirming a pending correction (Act 17 §2.4)")
    p.add_argument("--supersedes", default="")
    p.add_argument("--why_stronger", default="")
    p.add_argument("--reason_code", default="")
    p.add_argument("--auditor", default="")
    p.add_argument("--cycle-id", dest="cycle_id", default="",
                   help="durable audit-dispatch cycle identity (corrections only)")
    args = p.parse_args()
    if args.action == "report":
        if args.correction and args.confirm:
            raise ValueError("--correction and --confirm are mutually exclusive")
        if args.confirm:
            if not args.case:
                raise ValueError("case is required")
        elif not args.case or not args.verdict:
            raise ValueError("case and verdict are required")
        # Correctness of the cycle cap requires an exclusive per-case
        # read/check/append/cache transaction. Two Judiciary CLI invocations
        # must not both pass the one-per-cycle check concurrently.
        if not re.fullmatch(r"[0-9a-f]{18}", args.case):
            raise ValueError("invalid audit case identifier")
        lockdir = base() / "case-locks"
        lockdir.mkdir(parents=True, exist_ok=True)
        with (lockdir / f"{args.case}.lock").open("a+") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            report(args)
    else:
        check(args)


if __name__ == "__main__":
    try:
        main()
    except Exception as err:
        print(f"Audit accountability failed: {err}", file=sys.stderr)
        sys.exit(1)
