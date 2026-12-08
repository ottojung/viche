#!/usr/bin/env python3
"""Durable cross-branch corrective cases, with evidence-based operational closure.

A case is a monitored obligation, NOT a Judiciary verdict or an authorization
to enact law. Observation and routing remain deterministic even if every model
is down. Existing independent Judiciary/Parliament/Executive powers remain.

Two closures exist.

1. Automatic (Founder directive, 2026-11-16): a case whose signal has been
   absent for VICHE_CASE_AUTOCLOSE_CLEAR consecutive observations (default 20,
   about an hour at the three-minute cycle) is closed as `auto_closed` with a
   machine-written closure record naming exactly that evidence. Cases had
   sat open for days at hundreds of clean checks waiting on a Judiciary
   sign-off that consumed model quota and verified nothing the probe had not.
   A re-fire after auto-closure opens a new case and archives the old one.
2. Manual: the Clerk records `verified_closed` after an independent Judiciary
   disposition, with a case-bound closure_evidence artifact; the mechanical
   check below only verifies that artifact is complete and attributed.

Auto-closure is an observation ("the signal stayed clear"), not a finding that
the underlying cause was repaired. The Judiciary may still review any
auto-closed case; it stays listed in the index for that purpose.
"""
import argparse
import datetime
import sys
import fcntl
import hashlib
import json
import os
import pathlib
import re
import subprocess
import tempfile
import time

ROOT = pathlib.Path(os.environ.get("VICHE_STATE_ROOT", "/var/lib/lubko/wd/viche-state"))
STORE = ROOT / "institutional-cases"
CLOSED_STATES = ("verified_closed", "auto_closed")


def autoclose_threshold():
    try:
        value = int(os.environ.get("VICHE_CASE_AUTOCLOSE_CLEAR", "20"))
    except ValueError:
        return 20
    return value if value > 0 else 0  # 0 disables automatic closure


def read(path):
    try:
        return json.loads(path.read_text())
    except (FileNotFoundError, ValueError):
        return {}


def atomic(path, item):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".case-", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as handle:
            json.dump(item, handle, sort_keys=True, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


CHECKPOINT = "records/oversight/cases.json"
SCHEMA = "viche-institutional-case-checkpoint-v1"
SIGNAL = re.compile(r"[A-Za-z0-9_-]+")
CASE_FIELDS = {"id", "signal", "state", "owner", "first_seen", "last_seen",
               "observations", "clear_observations", "last_clear_observed_at",
               "closed_at", "verified_at", "archived_at", "archive_reason",
               "closure_rule", "judiciary", "legislature", "executive"}
EVIDENCE_FIELDS = {"disposition", "recorded_by", "authority", "basis", "scope",
                   "closure_eligible", "evidence_ref", "recorded_at",
                   "verified_by", "verifier"}


def project_case(name, case):
    if not isinstance(case, dict):
        raise ValueError("case must be an object")
    signal, first = case.get("signal"), case.get("first_seen")
    if (not isinstance(signal, str) or not SIGNAL.fullmatch(signal)
            or signal.startswith("archive-") or type(first) is not int or first < 0
            or case.get("id") != f"{signal}:{first}"
            or name not in (signal + ".json", f"archive-{signal}-{first}.json")
            or case.get("state") not in ("open", *CLOSED_STATES)
            or case.get("owner") not in ("executive", "judiciary", "legislature")):
        raise ValueError("invalid case identity or state: " + name)
    row = {k: case[k] for k in CASE_FIELDS if k in case}
    for k in ("first_seen", "last_seen", "observations", "clear_observations",
              "last_clear_observed_at", "closed_at", "verified_at", "archived_at"):
        if k in row and (type(row[k]) is not int or row[k] < 0):
            raise ValueError("invalid case observation counter: " + name)
    if not all(k in row for k in ("last_seen", "observations", "clear_observations")):
        raise ValueError("missing case observation fields")
    if row["last_seen"] < first:
        raise ValueError("inverted case observation time")
    if name.startswith("archive-") and row["state"] == "open":
        raise ValueError("archived case cannot remain active")
    if "closure_evidence" in case:
        evidence = case["closure_evidence"]
        if not isinstance(evidence, dict):
            raise ValueError("invalid closure evidence")
        row["closure_evidence"] = {k: evidence[k] for k in EVIDENCE_FIELDS if k in evidence}
        for k, value in row["closure_evidence"].items():
            if k == "closure_eligible":
                if type(value) is not bool:
                    raise ValueError("invalid closure eligibility")
            elif not isinstance(value, str) or len(value) > 8192:
                raise ValueError("invalid closure evidence field")
    # Recovery preserves the exact mechanical completeness predicate. It does
    # not manufacture a valid closure from an incomplete historical artifact.
    if closure_unsubstantiated(row) != closure_unsubstantiated(case):
        raise ValueError("case projection changed closure completeness")
    return row


def capture_cases(store):
    if (store / "recovery-floor.json").exists():
        raise ValueError("recovered case floor must be reconciled before recapture")
    def snapshot():
        out = {}
        for path in sorted(store.glob("*.json")):
            if path.name == "index.json":
                continue
            if path.is_symlink() or not path.is_file():
                raise ValueError("case source is not a regular file")
            raw = path.read_bytes()
            row = project_case(path.name, json.loads(raw))
            out[path.name] = {"case": row, "sha256": hashlib.sha256(raw).hexdigest()}
        return out
    records = snapshot()
    if not records or records != snapshot():
        raise ValueError("case registry absent or changed during capture")
    return {"schema": SCHEMA, "captured_at": int(time.time()), "records": records}


def validate_checkpoint(data):
    if (not isinstance(data, dict) or set(data) != {"schema", "captured_at", "records"}
            or data["schema"] != SCHEMA or type(data["captured_at"]) is not int
            or data["captured_at"] <= 0 or not isinstance(data["records"], dict)):
        raise ValueError("invalid institutional case checkpoint")
    seen = set()
    for name, item in data["records"].items():
        if (not isinstance(item, dict) or set(item) != {"case", "sha256"}
                or not isinstance(item["sha256"], str)
                or not re.fullmatch(r"[0-9a-f]{64}", item["sha256"])):
            raise ValueError("invalid case checkpoint record")
        row = project_case(name, item["case"])
        if row != item["case"] or row["id"] in seen:
            raise ValueError("duplicate case or unexpected case field")
        seen.add(row["id"])
    return data


def restore_cases():
    town = pathlib.Path(os.environ.get("VICHE_TOWN_ROOT", "/var/lib/lubko/wd/viche"))
    bundle = town / "records/recovery.json"
    typed = bundle.exists() or bundle.is_symlink()
    checkpoint = bundle if typed else town / CHECKPOINT
    if not checkpoint.exists() and not checkpoint.is_symlink():
        return
    ROOT.mkdir(parents=True, exist_ok=True)
    with (ROOT / "institutional-case-recovery.lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if STORE.is_symlink():
            raise ValueError("case store must not be a symlink")
        if STORE.exists() and any(STORE.iterdir()):
            return
        if typed:
            raw = subprocess.check_output([sys.executable, str(pathlib.Path(__file__).with_name("history.py")),
                "recovery", "cases", "--root", str(town)])
        else:
            if checkpoint.is_symlink() or not checkpoint.is_file():
                raise ValueError("case checkpoint is not a regular file")
            raw = checkpoint.read_bytes()
            committed = subprocess.check_output(
                ["git", "-C", str(town), "show", "HEAD:" + CHECKPOINT], stderr=subprocess.DEVNULL)
            if raw != committed:
                raise ValueError("case checkpoint differs from committed bytes")
        data = validate_checkpoint(json.loads(raw))
        # Write the entire recovered store before exposing it. Do not
        # overwrite existing state, and do not restore a live observation
        # index with a fabricated freshness timestamp.
        with tempfile.TemporaryDirectory(prefix=".case-recovery-", dir=ROOT) as temp:
            staged = pathlib.Path(temp) / "cases"
            staged.mkdir()
            for name, item in data["records"].items():
                row = dict(item["case"])
                if row["state"] == "open":
                    row["clear_observations"] = 0
                atomic(staged / name, row)
            atomic(staged / "recovery-floor.json", {
                "schema": SCHEMA, "captured_at": data["captured_at"],
                "sha256": hashlib.sha256(raw).hexdigest(),
                "record_count": len(data["records"]),
                "reason": "known historical floor; later obligations and source evidence need reconciliation",
            })
            # rename is atomic on this filesystem and cannot replace a
            # nonempty destination. The recovery lock serializes callers.
            os.rename(staged, STORE)
            fd = os.open(ROOT, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            try:
                os.fsync(fd)
            finally:
                os.close(fd)


def collect():
    incident = read(ROOT / "branches/incident.json")
    signals = set(incident.get("signals", []))
    # A stale health file must NEVER be treated as current proof of operation.
    town = pathlib.Path(os.environ.get("VICHE_TOWN_ROOT", "/var/lib/lubko/wd/viche"))
    laws = (town / "government/LAWS.md").read_text() if (town / "government/LAWS.md").exists() else ""
    import re
    executive = bool(re.search(r"^## Act \d+ — Executive Innovation Office Act \((re-)?enacted ", laws, re.M))
    innovation_path = ("executive/innovation-office/health.json" if executive
                       else "legislature/innovation-centre/health.json")
    innovation = read(ROOT / innovation_path)
    now = int(os.environ.get("VICHE_CASE_NOW", time.time()))
    if innovation and now - innovation.get("observed_at", 0) > 1800:
        signals.add("innovation_stale")
    # A failed office may be masked by a stale or missing branch-health probe;
    # its terminal continuity record remains an independently observable case.
    for office in ("executive", "judiciary", "innovation-centre", "c1a00001"):
        receipt = read(ROOT / ("continuity/reconciliation-" + office + ".json"))
        if receipt.get("state") in ("preparing", "awaiting_reconciliation"):
            verified = read(ROOT / ("continuity/verified-" + office + ".json"))
            valid = (receipt.get("state") == "awaiting_reconciliation"
                and verified.get("previous_agent") == receipt.get("previous_agent")
                and verified.get("successor_agent") == receipt.get("successor_agent")
                and verified.get("verified_by") == "judiciary"
                and verified.get("verification_scope") == "external_effect_reconciled"
                and isinstance(verified.get("evidence_ref"), str)
                and bool(verified["evidence_ref"].strip()))
            if not valid:
                signals.add("continuity_unverified_" + office)
    return now, signals


def owner(signal):
    # The law already authorizes operational continuity under Acts 2/5.
    if signal == "judiciary_mailbox_pending":
        return "judiciary"
    # Changing the offices or statutes requires actual parliamentary action.
    if signal.startswith("innovation_") or signal.startswith("continuity_"):
        return "executive"
    if signal.endswith("_unhealthy") or signal.endswith("_missing") or signal.endswith("_stale"):
        return "executive"
    return "legislature"


def archive_superseded(path, case, now, reason):
    """Keep the old case independently visible when its signal re-fires.

    Use a separate case-bound JSON file rather than a sidecar ledger that the
    existing index cannot see. Never silently overwrite an earlier archive.
    The ordinary index already counts any artifact-less historical closure.
    """
    case_id = case.get("id")
    if not isinstance(case_id, str) or not case_id:
        raise ValueError(f"Cannot archive case without original ID: {path}")
    archived = path.with_name("archive-" + case_id.replace(":", "-") + ".json")
    if archived.exists():
        # A crash after the archive is durable but before the live-case swap
        # must not erase history OR permanently block safe resumption.
        previous = read(archived)
        if previous.get("archive_reason") == reason and all(
            previous.get(key) == value for key, value in case.items()
        ):
            return
        raise FileExistsError(f"Conflicting case archive: {archived}")
    entry = dict(case)
    entry["archived_at"] = now
    entry["archive_reason"] = reason
    atomic(archived, entry)


def reconcile():
    restore_cases()
    now, signals = collect()
    STORE.mkdir(parents=True, exist_ok=True)
    # Archived cases remain indexed but are not probed as fresh signal names.
    existing = [p for p in sorted(STORE.glob("*.json"))
                if not p.name.startswith("archive-") and p.name not in ("index.json", "recovery-floor.json")]
    names = set(signals) | {p.stem for p in existing}
    for signal in sorted(names):
        if (signal.startswith("archive-")
                or not signal.replace("_", "").replace("-", "").isalnum()):
            continue
        path = STORE / (signal + ".json")
        case = read(path)
        # Addendum/evidence files live beside case objects; preserve them but
        # never treat a list-shaped record as a case.
        if not isinstance(case, dict):
            case = {}
        # Refresh the owner on every reconcile. A case created under an older
        # routing map must not keep surfacing to the wrong office after the
        # mapping changes.
        if case:
            case["owner"] = owner(signal)
        if signal in signals:
            if not case or case.get("state") in CLOSED_STATES:
                if case and case.get("state") in CLOSED_STATES:
                    # Archive first: the re-fired instance replaces the live
                    # object, and the prior history must survive the swap.
                    archive_superseded(path, case, now, "re-fire after close")
                case = {
                    "id": f"{signal}:{now}", "signal": signal,
                    "first_seen": now, "state": "open",
                    "clear_observations": 0,
                    "judiciary": "independent_fact_finding_required",
                    "legislature": "consider_evidence_and_legislation_if_needed",
                    "executive": "investigate_and_repair_within_existing_authority",
                    "owner": owner(signal),
                    "closure_rule": CLOSURE_RULE,
                }
            case["last_seen"] = now
            case["observations"] = case.get("observations", 0) + 1
            case["clear_observations"] = 0
        elif case.get("state") == "open":
            # Signal absence is observational data, NEVER a recovery verdict.
            # Keep the obligation visible for an Executive investigation and
            # an independent evidence-based Judiciary disposition. Authorized
            # agents, not this collector, must determine whether it is closed.
            case["clear_observations"] = case.get("clear_observations", 0) + 1
            case["last_clear_observed_at"] = now
            case["closure_rule"] = CLOSURE_RULE
            threshold = autoclose_threshold()
            # A recovered floor alone is not fresh sensor evidence. Preserve
            # any restored open obligations until independent reconciliation.
            if threshold and not (STORE / "recovery-floor.json").exists() and case["clear_observations"] >= threshold:
                case["state"] = "auto_closed"
                case["closed_at"] = now
                case["closure_evidence"] = {
                    "disposition": "auto_clear",
                    "recorded_by": "institutional-cases.py",
                    "basis": "signal absent for %d consecutive observations "
                             "(threshold %d), last seen %s" % (
                                 case["clear_observations"], threshold, case.get("last_seen")),
                    "scope": "observation that the signal stayed clear; not a finding "
                             "that the cause was repaired; Judiciary may still review",
                    "authority": "Founder directive 2026-11-16",
                }
        elif not case:
            continue
        atomic(path, case)
    records = [x for x in (read(p) for p in sorted(STORE.glob("*.json")))
               if isinstance(x, dict) and x.get("id")]
    active = [x for x in records if x.get("state") == "open"]
    # A closed label without a case-bound closure artifact is not resolution.
    # Historical cases closed by the removed absent-signal path stay visible
    # to monitoring and to the responsible office until an authorized
    # reconciliation supplies the evidence. This does not reopen or rewrite
    # any case object, and it does not change open-case dispatch.
    unresolved = [x for x in records if closure_unsubstantiated(x)]
    auto = [x for x in records if x.get("state") == "auto_closed"]
    atomic(STORE / "index.json", {
        "observed_at": now,
        "active": [x["id"] for x in active],
        "count": len(active),
        "unresolved_without_closure_evidence": [
            {"id": x.get("id"), "signal": x.get("signal"), "state": x.get("state"),
             "reason": "verified_closed without a case-bound closure artifact"}
            for x in unresolved],
        "unresolved_without_closure_evidence_count": len(unresolved),
        "auto_closed": [{"id": x.get("id"), "closed_at": x.get("closed_at")} for x in auto],
        "auto_closed_count": len(auto),
        "total_obligations": len(active) + len(unresolved),
        "caveat": "operational health, not proof of delivery; a closed label "
                  "without a case-bound closure artifact is listed as unresolved",
    })
    return active


CLOSURE_RULE = ("closes automatically after %s consecutive clear observations, or "
                "earlier by Clerk record of an independent Judiciary disposition"
                % os.environ.get("VICHE_CASE_AUTOCLOSE_CLEAR", "20"))


def nonempty_text(value):
    return isinstance(value, str) and bool(value.strip())


def closure_unsubstantiated(case):
    """True for a closed case whose closure is not backed by a complete artifact.

    Historical closures from the absent-signal path carry no closure_evidence.
    Closure is a recorded manual decision by the Clerk after an independent
    Judiciary disposition; this is a mechanical completeness check, not proof
    of the disposition's truth. An incomplete or self-declared artifact is not
    resolution.
    """
    if case.get("state") != "verified_closed":
        return False
    evidence = case.get("closure_evidence")
    if not isinstance(evidence, dict) or not evidence:
        return True
    if evidence.get("closure_eligible") is not True:
        return True
    if evidence.get("verified_by") != "judiciary":
        return True
    if evidence.get("recorded_by") != "clerk":
        return True
    if evidence.get("disposition") not in ("confirmed_resolved", "superseded", "withdrawn"):
        return True
    return not all(nonempty_text(evidence.get(key))
                   for key in ("verifier", "evidence_ref"))


def records():
    restore_cases()
    return [x for x in (read(p) for p in sorted(STORE.glob("*.json")))
            if isinstance(x, dict) and x.get("id")]


def report():
    return [x for x in records() if x.get("state") == "open"]


def unresolved():
    """Closed cases whose closure is not backed by a complete artifact.

    This is the same mechanical predicate that reconcile writes into
    index.json, exposed on the command output as well. A caller that reads
    only `open_cases` must not be able to mistake an empty list for "every
    obligation is resolved", because these historical closures remain
    visible obligations until an authorized reconciliation supplies evidence.
    """
    return [x for x in records() if closure_unsubstantiated(x)]


# Registry evidence is independent of corrective case closure.
TOWN = pathlib.Path(os.environ.get("VICHE_TOWN_ROOT", "/var/lib/lubko/wd/viche"))
KNOWLEDGE_OFFICES = ("statistics", "foresight", "strategy", "spying")
FIXED_OFFICES = ("Clerk", "Executive", "Ministry of Economy",
                 "Innovation Office", "Recovery Steward")


def read_rows(path, minimum, label, discrepancies):
    """Parse a tab-separated registry, recording malformed and duplicate rows."""
    rows = []
    try:
        text = path.read_text()
    except OSError as exc:
        discrepancies.append({"kind": "unreadable-registry", "institution": label,
                              "detail": "%s unreadable: %s" % (label, exc.strerror or exc)})
        return rows
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        cols = [c.strip() for c in line.split("\t")]
        if len(cols) < minimum or any(not c for c in cols[:minimum]):
            discrepancies.append({"kind": "malformed-registry-row", "institution": label,
                                  "detail": "%s line %d is malformed" % (label, number)})
            continue
        rows.append(cols)
    seen = {}
    for cols in rows:
        key = cols[0]
        if key in seen:
            discrepancies.append({"kind": "duplicate-registry-row", "institution": key,
                                  "detail": "%s lists %s more than once" % (label, key)})
        seen[key] = cols
    return rows


def load_activation(discrepancies):
    path = TOWN / "records/knowledge/activation.json"
    try:
        data = json.loads(path.read_text())
    except OSError as exc:
        discrepancies.append({"kind": "unreadable-activation", "institution": "activation",
                              "detail": "activation.json unreadable: %s" % (exc.strerror or exc)})
        return {}
    except ValueError:
        discrepancies.append({"kind": "malformed-activation", "institution": "activation",
                              "detail": "activation.json is not valid JSON"})
        return {}
    offices = data.get("offices") if isinstance(data, dict) else None
    if not isinstance(offices, dict):
        discrepancies.append({"kind": "malformed-activation", "institution": "activation",
                              "detail": "activation.json has no offices object"})
        return {}
    return {k: v for k, v in offices.items() if isinstance(v, dict)}


def registry_reconcile():
    discrepancies = []
    seats = read_rows(TOWN / "government/seats.tsv", 3, "seats.tsv", discrepancies)
    officers = read_rows(TOWN / "government/branch-officers.tsv", 2,
                         "branch-officers.tsv", discrepancies)
    activation = load_activation(discrepancies)
    officer_ids = {cols[0]: cols[1] for cols in officers}
    seat_ids = {cols[0]: cols[1] for cols in seats}

    enabled = {office: rec for office, rec in activation.items()
               if rec.get("enabled") is True}
    for office in sorted(enabled):
        if office not in officer_ids:
            discrepancies.append({
                "kind": "activation-without-registry-row", "institution": office,
                "detail": "%s is activated but has no branch-officers.tsv row" % office})
        elif not officer_ids[office]:
            discrepancies.append({
                "kind": "activation-without-officer", "institution": office,
                "detail": "%s is activated but its registry officer id is empty" % office})
    for office in KNOWLEDGE_OFFICES:
        if office in officer_ids and office not in activation:
            discrepancies.append({
                "kind": "registry-without-activation-record", "institution": office,
                "detail": "%s has a registry row but no activation record" % office})

    return {
        "schema": "viche-institution-registry-reconciliation-v1",
        "at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "sources": {
            "seats": sorted(seat_ids),
            "branch_officers": sorted(officer_ids),
            "activation_offices": sorted(activation),
            "activation_enabled": sorted(enabled),
            "fixed_offices": list(FIXED_OFFICES),
        },
        "counts": {
            "seats": len(seat_ids),
            "branch_officers": len(officer_ids),
            "activation_records": len(activation),
            "activation_enabled": len(enabled),
        },
        "discrepancies": discrepancies,
        "status": "discrepant" if discrepancies else "consistent",
    }


def write_artifact(result):
    directory = ROOT / "executive/registry-reconciliation"
    directory.mkdir(parents=True, exist_ok=True)
    day = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    path = directory / (day + ".json")
    atomic(path, result)
    return path


def registry_main(argv=None):
    parser = argparse.ArgumentParser(description="Act 35 institution registry comparison (observation only)")
    parser.add_argument("--now", type=int, default=None,
                        help="reference epoch (accepted for deterministic callers)")
    parser.add_argument("--print", dest="emit", action="store_true",
                        help="write the JSON result to stdout")
    args = parser.parse_args(argv)
    del args.now  # all comparisons are against current durable records
    result = registry_reconcile()
    result["artifact"] = str(write_artifact(result))
    if args.emit:
        json.dump(result, sys.stdout, indent=2, sort_keys=True)
        sys.stdout.write("\n")
    return 0



# Historical appointment evidence is not a replacement for a live registry.
# Preserve the typed identity transitions and the exact source digests. A
# malformed old row is recorded as an omission with position and hash, never
# published as arbitrary text or silently made into an appointment.
APPOINTMENT_HISTORY = "records/oversight/appointments.json"
APPOINTMENT_SCHEMA = "viche-appointment-history-v1"


def appointment_summary(registry, transitions):
    last, prior_time, gaps = {}, {}, []
    for number, row in enumerate(transitions, 1):
        if not isinstance(row, list) or len(row) != 4:
            raise ValueError("invalid appointment transition")
        stamp, key, old, new = row
        if not all(isinstance(v, str) and SIGNAL.fullmatch(v) for v in (key, old, new)):
            raise ValueError("invalid appointment identity")
        t = datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        if t.tzinfo is None:
            raise ValueError("appointment time missing timezone")
        if key in prior_time and t < prior_time[key]:
            raise ValueError("appointment times not monotone")
        if key in last and old != last[key]:
            gaps.append({"transition": number, "office": key})
        last[key], prior_time[key] = new, t
    return {"gaps": gaps, "current_mismatches": sorted(k for k,v in registry.items() if last.get(k) != v)}


def validate_appointment_history(doc):
    if not isinstance(doc, dict) or set(doc) != {"schema", "captured_at", "registry", "transitions", "omitted", "source_sha256", "summary"} or doc["schema"] != APPOINTMENT_SCHEMA:
        raise ValueError("invalid appointment history checkpoint")
    if type(doc["captured_at"]) is not int or doc["captured_at"] <= 0:
        raise ValueError("invalid appointment capture time")
    registry = doc["registry"]
    if not isinstance(registry, dict) or not registry or not all(isinstance(k,str) and isinstance(v,str) and SIGNAL.fullmatch(k) and SIGNAL.fullmatch(v) for k,v in registry.items()):
        raise ValueError("invalid appointment registry")
    if len(set(registry.values())) != len(registry):
        raise ValueError("duplicate current appointment identity")
    if not isinstance(doc["transitions"], list) or not doc["transitions"]:
        raise ValueError("missing appointment history")
    omitted = doc["omitted"]
    if not isinstance(omitted, list):
        raise ValueError("invalid omissions")
    seen = set()
    for row in omitted:
        if (not isinstance(row, dict) or set(row) != {"line", "sha256"}
                or type(row["line"]) is not int or not 1 <= row["line"] <= len(doc["transitions"]) + len(omitted)
                or row["line"] in seen or not re.fullmatch(r"[0-9a-f]{64}", row["sha256"])):
            raise ValueError("invalid omitted appointment row")
        seen.add(row["line"])
    hashes = doc["source_sha256"]
    if not isinstance(hashes, dict) or set(hashes) != {"appointments.tsv", "appointments.log"} or not all(isinstance(v,str) and re.fullmatch(r"[0-9a-f]{64}",v) for v in hashes.values()):
        raise ValueError("invalid appointment source digests")
    if appointment_summary(registry, doc["transitions"]) != doc["summary"]:
        raise ValueError("appointment summary differs from transitions")
    return doc


def capture_appointment_history():
    directory = ROOT / "appointments"
    def snapshot():
        result = {}
        for name in ("appointments.tsv", "appointments.log"):
            path = directory / name
            if path.is_symlink() or not path.is_file():
                raise ValueError("appointment source is not regular")
            result[name] = path.read_bytes()
        return result
    raw = snapshot()
    registry = {}
    for line in raw["appointments.tsv"].decode("utf-8").splitlines():
        key, value = line.split("\t")
        if key in registry:
            raise ValueError("duplicate appointment office")
        registry[key] = value
    transitions, omitted = [], []
    for number, line in enumerate(raw["appointments.log"].splitlines(keepends=True), 1):
        try:
            row = line.decode("utf-8").rstrip("\r\n").split("\t")
            if len(row) != 4:
                raise ValueError("malformed row")
            appointment_summary({}, [row])
            transitions.append(row)
        except (UnicodeError, ValueError, TypeError):
            omitted.append({"line": number, "sha256": hashlib.sha256(line).hexdigest()})
    if raw != snapshot():
        raise ValueError("appointment registry changed during capture")
    return validate_appointment_history({"schema": APPOINTMENT_SCHEMA, "captured_at": int(time.time()),
        "registry": registry, "transitions": transitions, "omitted": omitted,
        "source_sha256": {k: hashlib.sha256(v).hexdigest() for k,v in raw.items()},
        "summary": appointment_summary(registry, transitions)})


def historical_appointments():
    """Read only committed evidence; do not seed live assignment or resume."""
    town = pathlib.Path(os.environ.get("VICHE_TOWN_ROOT", "/var/lib/lubko/wd/viche"))
    bundle = town / "records/recovery.json"
    if bundle.exists() or bundle.is_symlink():
        raw = subprocess.check_output([sys.executable, str(pathlib.Path(__file__).with_name("history.py")),
            "recovery", "appointments", "--root", str(town)])
        return validate_appointment_history(json.loads(raw))
    listing = subprocess.check_output(["git", "-C", str(town), "ls-tree", "-z", "HEAD", "--", APPOINTMENT_HISTORY])
    meta, sep, name = listing.rstrip(b"\0").partition(b"\t")
    fields = meta.split()
    if not sep or name.decode("utf-8") != APPOINTMENT_HISTORY or len(fields) != 3 or fields[:2] != [b"100644", b"blob"]:
        raise ValueError("missing regular committed appointment history")
    raw = subprocess.check_output(["git", "-C", str(town), "cat-file", "blob", fields[2].decode("ascii")])
    return validate_appointment_history(json.loads(raw))


if __name__ == "__main__":
    if sys.argv[1:2] == ["registry"]:
        raise SystemExit(registry_main(sys.argv[2:]))
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=("reconcile", "report", "checkpoint", "checkpoint-appointments", "appointment-history"))
    args = parser.parse_args()
    if args.operation == "checkpoint-appointments":
        print(json.dumps(capture_appointment_history(), sort_keys=True, separators=(",", ":")))
        raise SystemExit(0)
    if args.operation == "appointment-history":
        data = historical_appointments()
        print(json.dumps({"schema": APPOINTMENT_SCHEMA, "historical_only": True,
            "captured_at": data["captured_at"], "registry_count": len(data["registry"]),
            "transition_count": len(data["transitions"]), "omitted_count": len(data["omitted"]),
            "summary": data["summary"], "authority": "not a live appointment or permission to replay"}, sort_keys=True))
        raise SystemExit(0)
    if args.operation == "checkpoint":
        print(json.dumps(validate_checkpoint(capture_cases(STORE)), sort_keys=True, separators=(",", ":")))
        raise SystemExit(0)
    cases = reconcile() if args.operation == "reconcile" else report()
    unsubstantiated = unresolved()
    print(json.dumps({
        "open_cases": cases,
        "recovery_review_required": (STORE / "recovery-floor.json").exists(),
        "unresolved_without_closure_evidence": [
            {"id": x.get("id"), "signal": x.get("signal"), "state": x.get("state"),
             "reason": "verified_closed without a case-bound closure artifact"}
            for x in unsubstantiated],
        "unresolved_without_closure_evidence_count": len(unsubstantiated),
        "rule": "Judiciary independently investigates; Parliament decides legal changes; "
                "Executive repairs within existing authority and implements ratified changes. "
                "Never close for agent activity, a comment, or a PR. A case whose "
                "signal stays clear for the configured number of observations closes "
                "automatically (Founder directive 2026-11-16).",
    }, separators=(",", ":")))
