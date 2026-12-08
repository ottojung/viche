#!/usr/bin/env python3
"""Act 22 (Pre-Registered Prediction and Calibration Act) — ledger operations.

The Executive implements the mechanism (Acts 2/6); the Clerk exercises the
gatekeeper (§2), resolver (§3) and publisher (§5) duties. This file is the
deterministic, append-only ledger writer/reader. It records registrations,
rejections (no named evidence source), independent resolutions, and runs the
per-entry content-hash integrity check the Judiciary can run each window (§3.5,
§12). It performs no policy: it applies the recorded rules verbatim.

Ledger: records/predictions/ledger.json — an append-only list of immutable
entries. A correction is a NEW entry citing the original (§3.5); an entry is
never edited or deleted. The file is rewritten only to append.

Resolution records are immutable append-only events too. Their canonical
content hash binds outcome, resolver, evidence citation/timestamp and the
resolution timestamp, so an edit cannot silently change a score. Act 20's P1–P5
are carried as separately hashed review-checkpoint entries, not Brier-scored
registrations; their provenance, original review date and named evidence source
are retained in the same ledger.

Content hash (§3.5): sha256 over the canonical JSON of the registered
prediction's immutable content — bill id, proposition, probability, resolution
date, evidence source, author — computed at registration and committed before
the outcome-establishing evidence exists. Binding the bill id prevents a valid
entry from being reassigned to a different bill. Rejections carry a hash over
their own immutable content so the same integrity check covers them.

Usage:
  predict-ledger.py register --bill ID --proposition TEXT --probability P \
      --resolution-date DATE --evidence SOURCE --author SEAT [--cites ENTRY_ID]
  predict-ledger.py reject   --bill ID --proposition TEXT --author SEAT --reason TEXT
  predict-ledger.py resolve  --id ENTRY_ID --outcome true|false|unresolved \
      --resolver SEAT --evidence CITATION [--evidence-at EPOCH] [--reason TEXT]
  predict-ledger.py verify
  predict-ledger.py show
  predict-ledger.py score [--now EPOCH]
  predict-ledger.py due [--now EPOCH] [--resolver SEAT]

Exit: register/resolve 0 ok, 1 rejected/refused; verify 0 clean, 1 defect(s).
"""
import argparse
import datetime
import hashlib
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

SCHEMA = "act22-ledger-v1"
FALLBACK_RESOLVER = "c1a0000b"


def town_root() -> Path:
    return Path(os.environ.get("VICHE_TOWN_ROOT", str(Path(__file__).resolve().parent.parent)))


def ledger_path() -> Path:
    return Path(os.environ.get(
        "VICHE_PREDICT_LEDGER", str(town_root() / "records/predictions/ledger.json")))


def now_epoch() -> int:
    env = os.environ.get("VICHE_PREDICT_NOW")
    if env is None:
        return int(time.time())
    # This synthetic clock is a TEST FIXTURE only. It must never authenticate
    # backdated production predictions or resolutions (Act 22).
    root = town_root().resolve()
    ledger = ledger_path().resolve()
    temp = Path("/tmp").resolve()
    if (not os.environ.get("VICHE_TOWN_ROOT")
            or not root.is_relative_to(temp)
            or not ledger.is_relative_to(root)):
        raise SystemExit("predict-ledger: REFUSED synthetic clock on a live ledger")
    try:
        return int(env)
    except ValueError as exc:
        raise SystemExit("predict-ledger: invalid synthetic clock") from exc


def iso(epoch: int) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(epoch))


def date_epoch(value: str) -> int:
    day = datetime.datetime.strptime(value, "%Y-%m-%d").replace(
        tzinfo=datetime.timezone.utc)
    return int(day.timestamp())


def load(path: Path) -> dict:
    if not path.exists():
        return {"schema": SCHEMA, "entries": [], "resolutions": []}
    data = json.loads(path.read_text())
    if not isinstance(data, dict):
        raise SystemExit("predict-ledger: ledger is not an object")
    data.setdefault("schema", SCHEMA)
    data.setdefault("entries", [])
    data.setdefault("resolutions", [])
    return data


def save(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
    tmp.replace(path)


def content_hash(entry: dict) -> str:
    """Canonical content hash over the immutable prediction fields (§3.5)."""
    if entry.get("kind") == "rejection":
        canon = {"kind": "rejection", "bill_id": entry.get("bill_id", ""),
                 "proposition": entry.get("proposition", ""),
                 "author": entry.get("author", ""), "reason": entry.get("reason", ""),
                 "registered_at": entry.get("registered_at")}
    elif entry.get("kind") == "review_checkpoint":
        canon = {key: entry.get(key) for key in (
            "kind", "id", "proposition", "resolution_date", "evidence_source",
            "author", "source_ref", "source_registered_on", "recorded_at")}
    else:
        canon = {"bill_id": entry.get("bill_id", ""),
                 "proposition": entry.get("proposition", ""),
                  "probability": entry.get("probability"),
                  "resolution_date": entry.get("resolution_date", ""),
                  "evidence_source": entry.get("evidence_source", ""),
                 "author": entry.get("author", ""),
                 "registered_at": entry.get("registered_at")}
    blob = json.dumps(canon, sort_keys=True, separators=(",", ":")).encode()
    return "sha256:" + hashlib.sha256(blob).hexdigest()


def resolution_hash(resolution: dict) -> str:
    """Hash the immutable resolution event separately from its prediction."""
    canon = {key: resolution.get(key) for key in (
        "id", "outcome", "resolver", "evidence_citation", "evidence_at",
        "resolved_at", "reason")}
    blob = json.dumps(canon, sort_keys=True, separators=(",", ":")).encode()
    return "sha256:" + hashlib.sha256(blob).hexdigest()


def next_id(data: dict, bill_id: str, kind: str) -> str:
    n = 1 + sum(1 for e in data["entries"]
                if e.get("bill_id") == bill_id and e.get("kind") == kind)
    return "%s-%s-%d" % (bill_id, kind, n)


def cmd_register(a) -> int:
    path = ledger_path()
    data = load(path)
    if not (a.evidence or "").strip():
        # §3.1: a prediction lacking a named evidence source is rejected and the
        # rejection recorded (anti-vagueness signal, §3.6).
        entry = {"id": next_id(data, a.bill, "rejection"), "kind": "rejection",
                 "bill_id": a.bill, "proposition": a.proposition, "author": a.author,
                 "reason": "no named evidence source", "status": "rejected",
                 "registered_at": now_epoch()}
        entry["registered_iso"] = iso(entry["registered_at"])
        entry["content_hash"] = content_hash(entry)
        data["entries"].append(entry)
        save(path, data)
        print("predict-ledger: REJECTED (no named evidence source) %s" % entry["id"])
        return 1
    try:
        p = float(a.probability)
    except (TypeError, ValueError):
        print("predict-ledger: probability must be a number in (0,1)", file=sys.stderr)
        return 2
    if not (0.0 < p < 1.0):
        print("predict-ledger: probability must be in (0,1)", file=sys.stderr)
        return 2
    try:
        due_at = date_epoch(a.resolution_date)
    except (TypeError, ValueError):
        print("predict-ledger: resolution date must be YYYY-MM-DD", file=sys.stderr)
        return 2
    registered_at = now_epoch()
    if registered_at >= due_at:
        print("predict-ledger: registration must precede its resolution date",
              file=sys.stderr)
        return 1
    entry = {"id": next_id(data, a.bill, "registration"), "kind": "registration",
             "bill_id": a.bill, "proposition": a.proposition, "probability": p,
             "resolution_date": a.resolution_date, "evidence_source": a.evidence,
             "author": a.author, "self_reference": bool(a.self_reference),
              "status": "registered", "registered_at": registered_at,
              "registered_iso": iso(registered_at)}
    if a.cites:
        entry["cites"] = a.cites
    entry["content_hash"] = content_hash(entry)
    data["entries"].append(entry)
    save(path, data)
    print("predict-ledger: registered %s (hash %s)" % (entry["id"], entry["content_hash"]))
    return 0


def cmd_resolve(a) -> int:
    path = ledger_path()
    data = load(path)
    target = next((e for e in data["entries"] if e.get("id") == a.id), None)
    if target is None:
        print("predict-ledger: no such entry: %s" % a.id, file=sys.stderr)
        return 2
    if target.get("kind") != "registration":
        print("predict-ledger: entry is not a registration: %s" % a.id, file=sys.stderr)
        return 2
    # §3.2: the author may not resolve their own prediction.
    if a.resolver == target.get("author"):
        print("predict-ledger: REFUSED — resolver %s is the author of %s "
              "(fallback resolver is %s)" % (a.resolver, a.id, FALLBACK_RESOLVER),
              file=sys.stderr)
        return 1
    if any(r.get("id") == a.id for r in data["resolutions"]):
        print("predict-ledger: already resolved: %s" % a.id, file=sys.stderr)
        return 1
    if not (a.evidence or "").strip():
        print("predict-ledger: every resolution requires an evidence citation",
              file=sys.stderr)
        return 2
    if a.outcome == "unresolved" and not (a.reason or "").strip():
        print("predict-ledger: unresolved requires a reason", file=sys.stderr)
        return 2
    try:
        due_at = date_epoch(target.get("resolution_date", ""))
    except (TypeError, ValueError):
        print("predict-ledger: invalid registered resolution date", file=sys.stderr)
        return 2
    resolved_at = now_epoch()
    if resolved_at < due_at:
        print("predict-ledger: REFUSED — prediction is not due until %s"
              % target.get("resolution_date"), file=sys.stderr)
        return 2
    evidence_at = None
    if a.outcome in ("true", "false"):
        try:
            evidence_at = int(a.evidence_at)
        except (TypeError, ValueError):
            print("predict-ledger: scored resolution requires --evidence-at EPOCH",
                  file=sys.stderr)
            return 2
        if evidence_at <= int(target.get("registered_at", 0)):
            print("predict-ledger: outcome evidence must follow registration",
                  file=sys.stderr)
            return 2
        if evidence_at > resolved_at:
            print("predict-ledger: outcome evidence timestamp is in the future",
                  file=sys.stderr)
            return 2
    res = {"id": a.id, "outcome": a.outcome, "resolver": a.resolver,
           "evidence_citation": a.evidence, "evidence_at": evidence_at,
           "resolved_at": resolved_at,
           "resolved_iso": iso(resolved_at)}
    if a.reason:
        res["reason"] = a.reason
    res["content_hash"] = resolution_hash(res)
    if res["resolved_at"] < int(target.get("registered_at", 0)):
        res["defect"] = "resolution_timestamp_precedes_registration"
    data["resolutions"].append(res)
    save(path, data)
    print("predict-ledger: resolved %s -> %s by %s" % (a.id, a.outcome, a.resolver))
    return 0


def cmd_verify(a) -> int:
    path = ledger_path()
    data = load(path)
    defects = []
    seen = set()
    for e in data["entries"]:
        eid = e.get("id")
        if eid in seen:
            defects.append({"id": eid, "defect": "duplicate_entry_id"})
        seen.add(eid)
        want = content_hash(e)
        if e.get("content_hash") != want:
            defects.append({"id": eid, "defect": "content_hash_mismatch",
                            "recorded": e.get("content_hash"), "recomputed": want})
        if e.get("kind") == "registration":
            if not str(e.get("evidence_source", "")).strip():
                defects.append({"id": eid, "defect": "missing_evidence_source"})
            try:
                if not (0.0 < float(e.get("probability")) < 1.0):
                    raise ValueError
                date_epoch(e.get("resolution_date", ""))
                int(e.get("registered_at"))
            except (TypeError, ValueError):
                defects.append({"id": eid, "defect": "invalid_registration_fields"})
    # Act 22 §9: Act 20 §7 P1–P5 are carried into the ledger as review_checkpoint
    # entries (not re-registered, in a separate block). They are legitimate
    # targets for their recorded resolutions even though they are not Brier-scored
    # live registrations. Treat them as carried-forward registrations for the
    # limited purpose of resolution validation, mirroring the independent calibration evaluator, which
    # applies Brier integrity only to kind == "registration". Brier-only rules
    # (resolver independence, outcome-evidence timing, due-date) do not apply to
    # carried-forward checkpoints whose evidence predates the checkpoint record.
    # Live registrations keep every check unchanged.
    known = {e.get("id"): e for e in data["entries"]
             if e.get("kind") in ("registration", "review_checkpoint")}
    for r in data["resolutions"]:
        want = resolution_hash(r)
        if r.get("content_hash") != want:
            defects.append({"id": r.get("id"), "defect": "resolution_content_hash_mismatch",
                            "recorded": r.get("content_hash"), "recomputed": want})
        if r.get("defect"):
            defects.append({"id": r.get("id"), "defect": r["defect"]})
        target = known.get(r.get("id"))
        if target is None:
            defects.append({"id": r.get("id"), "defect": "resolution_without_registration"})
            continue
        carried = target.get("kind") == "review_checkpoint"
        reg_at = int(target.get("recorded_at", 0) if carried
                     else target.get("registered_at", 0))
        if not carried and r.get("resolver") == target.get("author"):
            defects.append({"id": r.get("id"), "defect": "author_self_resolved"})
        elif int(r.get("resolved_at", 0)) < reg_at:
            defects.append({"id": r.get("id"), "defect": "resolution_timestamp_precedes_registration"})
        else:
            if not (r.get("evidence_citation") or "").strip():
                defects.append({"id": r.get("id"), "defect": "missing_resolution_evidence"})
            if r.get("outcome") == "unresolved" and not (r.get("reason") or "").strip():
                defects.append({"id": r.get("id"), "defect": "unresolved_without_reason"})
            if r.get("outcome") in ("true", "false") and not carried:
                try:
                    evidence_at = int(r.get("evidence_at"))
                    if evidence_at <= reg_at:
                        defects.append({"id": r.get("id"), "defect": "outcome_evidence_not_after_registration"})
                    if evidence_at > int(r.get("resolved_at", 0)):
                        defects.append({"id": r.get("id"), "defect": "outcome_evidence_after_resolution"})
                except (TypeError, ValueError):
                    defects.append({"id": r.get("id"), "defect": "missing_outcome_evidence_timestamp"})
            if not carried:
                try:
                    if int(r.get("resolved_at", 0)) < date_epoch(target.get("resolution_date", "")):
                        defects.append({"id": r.get("id"), "defect": "resolution_before_due_date"})
                except (TypeError, ValueError):
                    defects.append({"id": r.get("id"), "defect": "invalid_resolution_date"})
    resolution_ids = [r.get("id") for r in data["resolutions"]]
    for eid in set(resolution_ids):
        if resolution_ids.count(eid) > 1:
            defects.append({"id": eid, "defect": "duplicate_resolution"})
    out = {"schema": SCHEMA, "entries": len(data["entries"]),
           "resolutions": len(data["resolutions"]), "defects": defects}
    print(json.dumps(out, sort_keys=True))
    if defects:
        print("predict-ledger: INTEGRITY DEFECTS: %d" % len(defects), file=sys.stderr)
        return 1
    print("predict-ledger: integrity clean (%d entries, %d resolutions)"
          % (len(data["entries"]), len(data["resolutions"])))
    return 0


def cmd_show(a) -> int:
    print(json.dumps(load(ledger_path()), sort_keys=True, indent=2))
    return 0


def main() -> int:
    # Preserve the enacted writer/verify CLI. Read-only agenda and scoring
    # are explicit operations of the same prediction domain.
    if len(sys.argv) > 1 and sys.argv[1] == "score":
        return score_main(sys.argv[2:])
    if len(sys.argv) > 1 and sys.argv[1] == "due":
        return due_main(sys.argv[2:])
    ap = argparse.ArgumentParser(description="Act 22 prediction ledger", epilog="Additional operations: score [--now EPOCH]; due [--now EPOCH] [--resolver SEAT].")
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("register")
    r.add_argument("--bill", required=True)
    r.add_argument("--proposition", required=True)
    r.add_argument("--probability", required=True)
    r.add_argument("--resolution-date", required=True)
    r.add_argument("--evidence", default="")
    r.add_argument("--author", required=True)
    r.add_argument("--self-reference", action="store_true")
    r.add_argument("--cites", default="")
    r.set_defaults(fn=cmd_register)

    j = sub.add_parser("reject")
    j.add_argument("--bill", required=True)
    j.add_argument("--proposition", required=True)
    j.add_argument("--author", required=True)
    j.add_argument("--reason", required=True)
    j.set_defaults(fn=lambda a: _reject(a))

    s = sub.add_parser("resolve")
    s.add_argument("--id", required=True)
    s.add_argument("--outcome", required=True, choices=["true", "false", "unresolved"])
    s.add_argument("--resolver", required=True)
    s.add_argument("--evidence", default="")
    s.add_argument("--evidence-at", default=None,
                   help="outcome evidence timestamp (Unix epoch); required for true/false")
    s.add_argument("--reason", default="")
    s.set_defaults(fn=cmd_resolve)

    c = sub.add_parser("add-review-checkpoint")
    c.add_argument("--id", required=True)
    c.add_argument("--proposition", required=True)
    c.add_argument("--resolution-date", required=True)
    c.add_argument("--evidence", required=True)
    c.add_argument("--author", required=True)
    c.add_argument("--source-ref", required=True)
    c.add_argument("--source-registered-on", required=True)
    c.set_defaults(fn=cmd_add_review_checkpoint)

    sub.add_parser("verify").set_defaults(fn=cmd_verify)
    sub.add_parser("show").set_defaults(fn=cmd_show)

    a = ap.parse_args()
    return a.fn(a)


def _reject(a) -> int:
    path = ledger_path()
    data = load(path)
    entry = {"id": next_id(data, a.bill, "rejection"), "kind": "rejection",
             "bill_id": a.bill, "proposition": a.proposition, "author": a.author,
             "reason": a.reason, "status": "rejected",
             "registered_at": now_epoch(), "registered_iso": iso(now_epoch())}
    entry["content_hash"] = content_hash(entry)
    data["entries"].append(entry)
    save(path, data)
    print("predict-ledger: REJECTED %s (%s)" % (entry["id"], a.reason))
    return 0


def cmd_add_review_checkpoint(a) -> int:
    """Carry a pre-existing statutory checkpoint forward without rescoring it."""
    path = ledger_path()
    data = load(path)
    if any(e.get("kind") == "review_checkpoint" and e.get("id") == a.id
           for e in data["entries"]):
        print("predict-ledger: review checkpoint already present: %s" % a.id,
              file=sys.stderr)
        return 1
    try:
        date_epoch(a.resolution_date)
        datetime.datetime.strptime(a.source_registered_on, "%Y-%m-%d")
    except ValueError:
        print("predict-ledger: checkpoint dates must be YYYY-MM-DD", file=sys.stderr)
        return 2
    entry = {"id": a.id, "kind": "review_checkpoint", "instrument": "act20-review",
             "proposition": a.proposition, "resolution_date": a.resolution_date,
             "evidence_source": a.evidence, "author": a.author,
             "source_ref": a.source_ref,
             "source_registered_on": a.source_registered_on,
             "recorded_at": now_epoch(), "status": "carried_forward_not_brier_scored"}
    entry["content_hash"] = content_hash(entry)
    data["entries"].append(entry)
    save(path, data)
    print("predict-ledger: carried review checkpoint %s from %s" %
          (a.id, a.source_ref))
    return 0


# ---- Independent calibration evaluator ----

CALIBRATION_SCHEMA = "act22-calibration-v1"
ACT20_CHECKPOINTS = [
    {"id": "P1", "label": "at least one instrument fails a known answer (detector test P1a)"},
    {"id": "P2", "label": "aggregate measured FP > 0 and TP < 1.0 over a non-trivial archive"},
    {"id": "P3", "label": "a material rate change is detected after an instrument change (drift)"},
    {"id": "P4", "label": "the archive grows >=1 verified case per measurement window"},
    {"id": "P5", "label": "the report->measurement interface is delivered"},
]


def score_content_hash(entry: dict) -> str:
    if entry.get("kind") == "rejection":
        canon = {"kind": "rejection", "bill_id": entry.get("bill_id", ""),
                 "proposition": entry.get("proposition", ""),
                 "author": entry.get("author", ""), "reason": entry.get("reason", ""),
                 "registered_at": entry.get("registered_at")}
    elif entry.get("kind") == "review_checkpoint":
        canon = {key: entry.get(key) for key in (
            "kind", "id", "proposition", "resolution_date", "evidence_source",
            "author", "source_ref", "source_registered_on", "recorded_at")}
    else:
        canon = {"bill_id": entry.get("bill_id", ""),
                 "proposition": entry.get("proposition", ""),
                  "probability": entry.get("probability"),
                  "resolution_date": entry.get("resolution_date", ""),
                  "evidence_source": entry.get("evidence_source", ""),
                 "author": entry.get("author", ""),
                 "registered_at": entry.get("registered_at")}
    blob = json.dumps(canon, sort_keys=True, separators=(",", ":")).encode()
    return "sha256:" + hashlib.sha256(blob).hexdigest()


def score_resolution_hash(resolution: dict) -> str:
    canon = {key: resolution.get(key) for key in (
        "id", "outcome", "resolver", "evidence_citation", "evidence_at",
        "resolved_at", "reason")}
    blob = json.dumps(canon, sort_keys=True, separators=(",", ":")).encode()
    return "sha256:" + hashlib.sha256(blob).hexdigest()


def mean(xs):
    return (sum(xs) / len(xs)) if xs else None


def due_epoch(value):
    return int(datetime.datetime.strptime(value, "%Y-%m-%d").replace(
        tzinfo=datetime.timezone.utc).timestamp())


def score_main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--now", type=int, default=None)
    a = ap.parse_args(argv)
    now = a.now if a.now is not None else int(time.time())

    root = town_root()
    pred = root / "records/predictions"
    ledger_p = Path(os.environ.get("VICHE_PREDICT_LEDGER", str(pred / "ledger.json")))
    out_p = Path(os.environ.get("VICHE_PREDICT_CALIBRATION", str(pred / "calibration.json")))
    rc_p = pred / "review-checkpoint.json"

    ledger_bytes = ledger_p.read_bytes() if ledger_p.exists() else b""
    ledger = json.loads(ledger_bytes) if ledger_bytes else {"entries": [], "resolutions": []}
    entries = ledger.get("entries", [])
    resolutions = ledger.get("resolutions", [])
    res_by_id = {}
    for r in resolutions:
        res_by_id.setdefault(r.get("id"), r)

    defects = []
    seen = set()
    invalid_entry_ids = set()
    for e in entries:
        if e.get("id") in seen:
            defects.append({"id": e.get("id"), "defect": "duplicate_entry_id"})
            invalid_entry_ids.add(e.get("id"))
        seen.add(e.get("id"))
        if e.get("content_hash") != score_content_hash(e):
            defects.append({"id": e.get("id"), "defect": "content_hash_mismatch"})
            invalid_entry_ids.add(e.get("id"))
    duplicate_resolution_ids = set()
    for eid in set(r.get("id") for r in resolutions):
        if sum(r.get("id") == eid for r in resolutions) > 1:
            defects.append({"id": eid, "defect": "duplicate_resolution"})
            duplicate_resolution_ids.add(eid)
    invalid_resolution_ids = set()
    for r in resolutions:
        want = score_resolution_hash(r)
        if r.get("content_hash") != want:
            defects.append({"id": r.get("id"),
                            "defect": "resolution_content_hash_mismatch",
                            "recorded": r.get("content_hash"),
                            "recomputed": want})
            invalid_resolution_ids.add(r.get("id"))

    registered = [e for e in entries if e.get("kind") == "registration" and e.get("status") == "registered"]
    rejected = [e for e in entries if e.get("kind") == "rejection"]

    scored, unresolved, due, due_unresolved = [], [], [], []
    scored_ids, unresolved_ids = set(), set()
    for e in registered:
        if (e.get("id") in invalid_entry_ids
                or e.get("id") in duplicate_resolution_ids):
            continue
        r = res_by_id.get(e.get("id"))
        rd = str(e.get("resolution_date", ""))
        try:
            is_due = due_epoch(rd) <= now
        except (TypeError, ValueError):
            defects.append({"id": e.get("id"), "defect": "invalid_resolution_date"})
            continue
        if not (e.get("evidence_source") or "").strip():
            defects.append({"id": e.get("id"), "defect": "missing_evidence_source"})
            continue
        if is_due:
            due.append(e)
        if e.get("id") in invalid_resolution_ids:
            if is_due:
                due_unresolved.append(e.get("id"))
            continue
        if r is None:
            if is_due:
                due_unresolved.append(e.get("id"))
            continue
        resolved_at = int(r.get("resolved_at", 0))
        if resolved_at < due_epoch(rd):
            defects.append({"id": e.get("id"), "defect": "resolution_before_due_date"})
            continue
        if r.get("resolver") == e.get("author"):
            defects.append({"id": e.get("id"), "defect": "author_self_resolved"})
        elif resolved_at < int(e.get("registered_at", 0)):
            defects.append({"id": e.get("id"), "defect": "resolution_timestamp_precedes_registration"})
        elif not (r.get("evidence_citation") or "").strip():
            defects.append({"id": e.get("id"), "defect": "missing_resolution_evidence"})
        elif r.get("outcome") == "unresolved":
            if not (r.get("reason") or "").strip():
                defects.append({"id": e.get("id"), "defect": "unresolved_without_reason"})
            else:
                unresolved.append(e)
                unresolved_ids.add(e.get("id"))
        elif r.get("outcome") in ("true", "false"):
            try:
                evidence_at = int(r.get("evidence_at"))
                if evidence_at <= int(e.get("registered_at", 0)):
                    raise ValueError("outcome_evidence_not_after_registration")
                if evidence_at > resolved_at:
                    raise ValueError("outcome_evidence_after_resolution")
                scored.append((e, r))
                scored_ids.add(e.get("id"))
            except (TypeError, ValueError) as err:
                reason = str(err) or "missing_outcome_evidence_timestamp"
                defects.append({"id": e.get("id"), "defect": reason})
        else:
            defects.append({"id": e.get("id"), "defect": "invalid_resolution_outcome"})

    n_scored = len(scored)
    outcomes = [1.0 if r.get("outcome") == "true" else 0.0 for _, r in scored]
    probs = [float(e.get("probability")) for e, _ in scored]

    brier = [(p - o) ** 2 for p, o in zip(probs, outcomes)]
    brier_agg = mean(brier)
    base_rate = mean(outcomes)
    brier_base = (base_rate * (1 - base_rate)) if base_rate is not None else None
    skill_base = None
    if brier_agg is not None and brier_base is not None:
        # The base-rate predictor is perfect when every observed outcome has
        # the same value (baseline Brier=0). Skill is undefined then; report
        # null rather than divide by zero or imply a finite comparison.
        if brier_base > 0:
            skill_base = 1 - brier_agg / brier_base
    brier_05 = 0.25
    skill_05 = (1 - brier_agg / brier_05) if brier_agg is not None else None

    logs = []
    for p, o in zip(probs, outcomes):
        logs.append(-(o * math.log(p) + (1 - o) * math.log(1 - p)))
    log_agg = mean(logs)

    bins = [[0.0, 0.1], [0.1, 0.2], [0.2, 0.3], [0.3, 0.4], [0.4, 0.5],
            [0.5, 0.6], [0.6, 0.7], [0.7, 0.8], [0.8, 0.9], [0.9, 1.0]]
    reliability = []
    for lo, hi in bins:
        idx = [i for i, p in enumerate(probs) if (p >= lo and (p < hi or (hi == 1.0 and p <= hi)))]
        if not idx:
            continue
        mp = mean([probs[i] for i in idx])
        of = mean([outcomes[i] for i in idx])
        reliability.append({"bin": [lo, hi], "count": len(idx),
                            "mean_predicted": round(mp, 4), "observed_frequency": round(of, 4)})

    high = [o for p, o in zip(probs, outcomes) if p >= 0.8]
    low = [o for p, o in zip(probs, outcomes) if p <= 0.2]
    discrimination = {
        "high_conf_n": len(high), "high_conf_accuracy": (round(mean(high), 4) if high else None),
        "low_conf_n": len(low), "low_conf_accuracy": (round(1 - mean(low), 4) if low else None),
    }

    per_author = {}
    for e in registered:
        au = e.get("author", "?")
        d = per_author.setdefault(au, {"registered": 0, "scored": [], "unresolved": 0,
                                       "due_unresolved": 0})
        d["registered"] += 1
        r = res_by_id.get(e.get("id"))
        if r is None or e.get("id") in invalid_resolution_ids:
            if e.get("resolution_date", "") <= time.strftime("%Y-%m-%d", time.gmtime(now)):
                d["due_unresolved"] += 1
        elif e.get("id") in unresolved_ids:
            d["unresolved"] += 1
        elif e.get("id") in scored_ids:
            d["scored"].append((e, r))

    def score_group(group):
        gp = [float(e.get("probability")) for e, _ in group]
        go = [1.0 if r.get("outcome") == "true" else 0.0 for _, r in group]
        gb = [(p - o) ** 2 for p, o in zip(gp, go)]
        gm = mean(gb)
        gr = mean(go)
        gb_rate = gr * (1 - gr) if gr is not None else None
        gl = mean([-(o * math.log(p) + (1 - o) * math.log(1 - p))
                   for p, o in zip(gp, go)])
        high = [o for p, o in zip(gp, go) if p >= 0.8]
        low = [o for p, o in zip(gp, go) if p <= 0.2]
        rel = []
        for lo, hi in bins:
            ids = [i for i, p in enumerate(gp)
                   if p >= lo and (p < hi or (hi == 1.0 and p <= hi))]
            if ids:
                rel.append({"bin": [lo, hi], "count": len(ids),
                            "mean_predicted": round(mean([gp[i] for i in ids]), 4),
                            "observed_frequency": round(mean([go[i] for i in ids]), 4)})
        return {
            "scored": len(group),
            "brier": round(gm, 6) if gm is not None else None,
            "baselines": {
                "always_0_5": {"brier": 0.25,
                               "skill_vs_ledger": round(1 - gm / 0.25, 6) if gm is not None else None},
                "base_rate": {"p": round(gr, 6) if gr is not None else None,
                              "brier": round(gb_rate, 6) if gb_rate is not None else None,
                              "skill_vs_ledger": (round(1 - gm / gb_rate, 6)
                                                  if gm is not None and gb_rate else None)},
            },
            "log_score": round(gl, 6) if gl is not None else None,
            "reliability": rel,
            "discrimination": {
                "high_conf_n": len(high),
                "high_conf_accuracy": round(mean(high), 4) if high else None,
                "low_conf_n": len(low),
                "low_conf_accuracy": round(1 - mean(low), 4) if low else None,
            },
        }

    authors = []
    for au, d in sorted(per_author.items()):
        metrics = score_group(d["scored"])
        covered = len(d["scored"]) + d["unresolved"]
        author_due = {e.get("id") for e in due if e.get("author") == au}
        author_done = author_due & (scored_ids | unresolved_ids)
        metrics.update({"author": au, "registered": d["registered"],
                        "unresolved": d["unresolved"],
                        "due": len(author_due),
                        "due_resolved": len(author_done),
                        "due_resolution_coverage": round(len(author_done)/len(author_due), 4)
                        if author_due else None,
                        "due_unresolved": d["due_unresolved"],
                        "coverage": round(covered / d["registered"], 4)
                        if d["registered"] else None,
                        "observed_true_rate": round(mean([
                            1.0 if r.get("outcome") == "true" else 0.0
                            for _, r in d["scored"]]), 4)
                        if d["scored"] else None})
        authors.append(metrics)

    # Legacy coverage counts all registrations, including those whose dates
    # are in the future. Do not use this denominator for Act 32 §I, which
    # specifically requires *DUE*-resolution coverage (future forecasts must
    # not suppress the observed resolution rate).
    coverage = (len(scored) + len(unresolved)) / len(registered) if registered else None
    due_ids = {e.get("id") for e in due}
    due_done_ids = due_ids & (scored_ids | unresolved_ids)
    due_scored_ids = due_ids & scored_ids
    due_coverage = len(due_done_ids) / len(due_ids) if due_ids else None
    due_scored_coverage = len(due_scored_ids) / len(due_ids) if due_ids else None

    # Act 20 §7 checkpoints live in the ledger as carried-forward statutory
    # records but are deliberately excluded from Brier scoring.
    checkpoint_entries = [e for e in entries
                          if e.get("kind") == "review_checkpoint"]
    for e in checkpoint_entries:
        if e.get("content_hash") != score_content_hash(e):
            defects.append({"id": e.get("id"),
                            "defect": "review_checkpoint_content_hash_mismatch"})
    checkpoint_by_id = {e.get("id"): e for e in checkpoint_entries}
    checkpoints = []
    if "review_checkpoint" in ledger:
        if rc_p.exists() or rc_p.is_symlink():
            raise SystemExit("predict-ledger: mixed review-checkpoint layouts")
        rc = ledger["review_checkpoint"]
        if not isinstance(rc, dict) or not isinstance(rc.get("checkpoints"), list):
            raise SystemExit("predict-ledger: invalid review checkpoint")
        definitions = rc["checkpoints"]
    elif rc_p.exists():
        rc = json.loads(rc_p.read_text())
        definitions = rc.get("checkpoints", [])
    else:
        definitions = [dict(c) for c in ACT20_CHECKPOINTS]
    cp_due = 0
    cp_due_unresolved = 0
    for definition in definitions:
        e = checkpoint_by_id.get(definition.get("id"))
        row = dict(definition)
        row["registered"] = e is not None
        res = res_by_id.get(definition.get("id"))
        if res is None or definition.get("id") in invalid_resolution_ids:
            row["resolution"] = "pending"
        else:
            # A recorded resolution must be reported, not hidden behind a
            # hardcoded "pending". An absent resolution stays pending.
            row["resolution"] = res.get("outcome", "pending")
            row["resolved_at"] = res.get("resolved_at")
            row["resolution_reason"] = res.get("reason", "")
            row["resolution_evidence"] = res.get("evidence_citation", "")
        try:
            due_now = due_epoch(str(definition.get("resolution_date", ""))) <= now
        except (TypeError, ValueError):
            due_now = False
        if due_now:
            cp_due += 1
            if res is None or definition.get("id") in invalid_resolution_ids:
                cp_due_unresolved += 1
        if e is not None:
            row.update({"proposition": e.get("proposition"),
                        "resolution_date": e.get("resolution_date"),
                        "evidence_source": e.get("evidence_source"),
                        "author": e.get("author"),
                        "source_ref": e.get("source_ref"),
                        "source_registered_on": e.get("source_registered_on")})
            row["integrity"] = ("clean" if e.get("content_hash") == score_content_hash(e)
                                else "defect")
        checkpoints.append(row)

    payload = {
        "schema": CALIBRATION_SCHEMA, "act": 22, "generated_at": now,
        "generated_iso": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)),
        "generated_by": "government/predict-ledger.py score",
        # Provenance (Act 22 §3.3): name the exact ledger bytes this derived
        # report was computed from. Without it a reader cannot tell a current
        # report from a stale regenerated artifact, and a hash cited from an
        # older generation looks like a citation of bytes that never existed.
        "source": {
            "ledger": "records/predictions/ledger.json",
            "ledger_sha256": hashlib.sha256(ledger_bytes).hexdigest(),
            "ledger_bytes": len(ledger_bytes),
            "ledger_entries": len(entries),
            "ledger_resolutions": len(resolutions),
        },
        "counts": {
            "registered": len(registered), "rejected": len(rejected),
            "resolved_scored": n_scored, "unresolved": len(unresolved),
            "due": len(due), "due_unresolved": len(due_unresolved),
            "due_resolved": len(due_done_ids),
            "due_scored": len(due_scored_ids),
            "review_checkpoint": {
                "total": len(definitions),
                "registered": sum(1 for r in checkpoints if r.get("registered")),
                "due": cp_due,
                "due_unresolved": cp_due_unresolved,
                "scored": False,
                "excluded_from_due": True,
                "note": ("Act 20 §7 review checkpoints are reported separately; they "
                         "are not counted in the registration due/due_unresolved "
                         "totals or coverage"),
            },
        },
        "coverage": (round(coverage, 4) if coverage is not None else None),
        "due_resolution_coverage": (round(due_coverage, 4)
                                    if due_coverage is not None else None),
        "due_scored_coverage": (round(due_scored_coverage, 4)
                               if due_scored_coverage is not None else None),
        "act32_calibration_minimum_gate": {
            "eligible": bool(due_coverage is not None and due_coverage >= 0.8
                             and len(due_scored_ids) >= 2 and not defects),
            "required_due_resolution_coverage": 0.8,
            "required_scored_true_false": 2,
            "note": "Passing numerical thresholds is not evidence of forecast independence or stable calibration."
        },
        "brier": {"aggregate": (round(brier_agg, 6) if brier_agg is not None else None),
                  "per_prediction": [{"id": e.get("id"), "probability": p, "outcome": o,
                                      "brier": round((p - o) ** 2, 6)}
                                     for (e, _), p, o in zip(scored, probs, outcomes)]},
        "baselines": {"always_0_5": {"brier": brier_05,
                                     "skill_vs_ledger": (round(skill_05, 6) if skill_05 is not None else None)},
                      "base_rate": {"p": (round(base_rate, 6) if base_rate is not None else None),
                                    "brier": (round(brier_base, 6) if brier_base is not None else None),
                                    "skill_vs_ledger": (round(skill_base, 6) if skill_base is not None else None)}},
        "log_score": {"aggregate": (round(log_agg, 6) if log_agg is not None else None),
                      "per_prediction": [{"id": e.get("id"), "log": round(v, 6)}
                                         for (e, _), v in zip(scored, logs)]},
        "reliability": reliability,
        "discrimination": discrimination,
        "per_author": authors,
        "review_checkpoint": {
            "instrument": "Act 20 §7",
            "note": ("carried into the Act 22 ledger (Act 22 §9); review checkpoints, "
                     "not Brier predictions — reported separately so the instruments "
                     "do not double-count"),
            "checkpoints": checkpoints,
        },
        "integrity": {"defects": defects, "clean": not defects},
        "limitations": [
            "single substrate (same model) — per-author differences are within-substrate",
            "no causal identification",
            "small samples early in the window",
            "self-fulfilling/self-defeating predictions limited but not eliminated",
            "resolver independence is procedural, not substantive",
            "descriptive of past accuracy, not a guarantee of future accuracy",
        ],
    }
    text = json.dumps(payload, sort_keys=True, indent=2) + "\n"
    # Act 22 §3.3 regenerates this derived report every cycle. Do not rewrite it
    # when only the generation timestamp differs: an otherwise-identical report
    # must not dirty the canonical checkout (Founder issue
    # 4s1dSoNf5DiizRZ1xXpo4u-cannula). Keep the existing file, and its
    # timestamp, until the substantive content actually changes.
    same = False
    try:
        old = json.loads(out_p.read_text())
    except (OSError, ValueError):
        old = None
    if isinstance(old, dict):
        new = json.loads(text)
        for key in ("generated_at", "generated_iso"):
            old.pop(key, None)
            new.pop(key, None)
        same = old == new
    if not same:
        out_p.parent.mkdir(parents=True, exist_ok=True)
        tmp = out_p.with_suffix(".json.tmp")
        tmp.write_text(text)
        tmp.replace(out_p)
    print("predict-scorer: %d registered, %d scored, coverage=%s, Brier=%s, skill(base)=%s"
          % (len(registered), n_scored, payload["coverage"],
             payload["brier"]["aggregate"], payload["baselines"]["base_rate"]["skill_vs_ledger"]))
    return 0


# ---- Read-only due-prediction agenda ----

def due_iso(epoch):
    return datetime.datetime.fromtimestamp(epoch,datetime.timezone.utc).isoformat()


def due_main(argv=None):
    ap=argparse.ArgumentParser(description="Read-only due-prediction agenda")
    ap.add_argument("--now",type=int,default=int(time.time()))
    ap.add_argument("--limit",type=int,default=50)
    ap.add_argument("--offset",type=int,default=0)
    ap.add_argument("--resolver",choices=("all","c1a00001","c1a0000b"),
                    default="all")
    args=ap.parse_args(argv)
    if args.offset < 0:
        raise SystemExit("predict-due: offset cannot be negative")
    if not 1 <= args.limit <= 50:
        raise SystemExit("predict-due: limit must be between 1 and 50")
    town=town_root()
    ledger=Path(os.environ.get("VICHE_PREDICT_LEDGER",
                             str(town/"records/predictions/ledger.json")))
    check=subprocess.run([sys.executable,str(town/"government/predict-ledger.py"),
                          "verify"],text=True,capture_output=True,timeout=15)
    if check.returncode:
        print(json.dumps({"integrity":"failed","alert":"Do not score a compromised ledger."}))
        return 1
    try:
        data=json.loads(ledger.read_text())
        if data.get("schema")!="act22-ledger-v1":
            raise ValueError("unsupported ledger schema")
        entries=data["entries"]
        resolutions={r["id"]:r for r in data["resolutions"]}
        day=datetime.datetime.fromtimestamp(args.now,datetime.timezone.utc).date()
        future=[];due=[];pending=[]
        for r in entries:
            if r.get("kind")!="registration":
                continue
            target=datetime.date.fromisoformat(r["resolution_date"])
            if target>day:
                future.append(target)
                continue
            due.append(r)
            if r["id"] not in resolutions:
                pending.append(r)
        pending.sort(key=lambda r:(r["resolution_date"],r["id"]))
        def resolver(r):
            return "c1a0000b" if r["author"]=="c1a00001" else "c1a00001"
        assigned=[r for r in pending if args.resolver=="all" or
                  resolver(r)==args.resolver]
        page=assigned[args.offset:args.offset+args.limit]
        items=[]
        for r in page:
            bill=town/"records/bills"/(r["bill_id"]+".md")
            withdrawn=False
            if bill.is_file() and not bill.is_symlink():
                withdrawn="WITHDRAWN" in bill.read_text(errors="replace")[:200]
            items.append({
                "id":r["id"],"author":r["author"],
                "required_resolver":resolver(r),
                "due_utc":r["resolution_date"],
                "days_past_due":(day-datetime.date.fromisoformat(r["resolution_date"])).days,
                "proposition":r["proposition"][:240],
                "evidence_source":r["evidence_source"][:180],
                "full_evidence_must_be_read_from_ledger":(
                    len(r["proposition"])>240 or len(r["evidence_source"])>180),
                "conditional_withdrawn_bill":withdrawn,
                "caution":"Examine exact primary evidence. If unavailable or counterfactual, resolve UNRESOLVED with reason, not an invented Brier score."
            })
        scored=sum(1 for r in due if r["id"] in resolutions and
                   resolutions[r["id"]].get("outcome") in ("true","false"))
        unable=sum(1 for r in due if r["id"] in resolutions and
                   resolutions[r["id"]].get("outcome")=="unresolved")
        print(json.dumps({
            "as_of_utc":due_iso(args.now),"integrity":"clean",
            "due":len(due),"scored":scored,"unresolved":unable,
            "awaiting_independent_resolution":len(pending),
            "awaiting_assigned_resolution":len(assigned),
            "resolver_filter":args.resolver,"offset":args.offset,
            "future_registered":len(future),
            "next_due_utc":min(future).isoformat() if future else None,
            "items":items,"truncated":args.offset+len(items)<len(assigned),
            "next_offset":args.offset+len(items)
                if args.offset+len(items)<len(assigned) else None,
            "no_auto_resolution":True,
            "review_note":"Clerk is Act 22 resolver except its own predictions; those require independent Audit c1a0000b. Report calibration coverage even when all cases are unresolved."
        },ensure_ascii=False,sort_keys=True))
        return 0
    except (OSError,ValueError,KeyError,TypeError) as exc:
        print(json.dumps({"integrity":"unreadable",
                          "alert":"Cannot interpret due ledger; no automatic scoring",
                          "error_type":type(exc).__name__}))
        return 1


if __name__ == "__main__":
    sys.exit(main())
