#!/usr/bin/env python3
"""Act34 broad adaptive office authorization, no first-sample or value gate.

Enactment + reviewed written Executive permit + actual Economy config must be
valid before a model-using office dispatches. Judiciary inspects real work
WITHIN 48h after start, and any HOLD/STOP blocks immediately. The gate itself
is pure: no model, bills, file writes or mutable session side-effects.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

sys.dont_write_bytecode = True

OFFICES = ("statistics", "foresight", "strategy", "spying")
TITLE = "## Act 34 — Rapid Full Institutional Activation and Continuous Improvement Act (enacted "
WINDOW = 45 * 86400
REVIEW = 48 * 3600


def fail(reason):
    print("Act34 %s: HOLD: %s" % (sys.argv[1] if len(sys.argv) > 1 else "?", reason),
          file=sys.stderr)
    return 1


def unique_json(pairs):
    data = {}
    for key, item in pairs:
        if key in data:
            raise ValueError("ambiguous permit JSON")
        data[key] = item
    return data


def reject_constant(value):
    raise ValueError("nonfinite permit JSON value")


def load(path):
    return json.loads(path.read_text(), object_pairs_hook=unique_json,
                      parse_constant=reject_constant)


def on_main(root, path):
    rel = path.relative_to(root).as_posix()
    if not path.is_file() or path.is_symlink():
        raise ValueError("not a regular canonical artifact: " + rel)
    actual = path.read_bytes()
    committed = subprocess.run(["git", "-C", str(root), "show", "HEAD:" + rel],
                               check=True, capture_output=True, timeout=8).stdout
    if hashlib.sha256(actual).digest() != hashlib.sha256(committed).digest():
        raise ValueError("unreviewed canonical bytes: " + rel)
    return hashlib.sha256(actual).hexdigest()


def source_commit(root, ref, commit, expected_sha):
    """Match the office-authored Git object to the reviewed current bytes."""
    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{7,40}", commit):
        raise ValueError("no verifiable original officer source commit")
    path = root / ref
    current = on_main(root, path)
    if current != expected_sha:
        raise ValueError("current officer artifact digest differs")
    blob = subprocess.run(
        ["git", "-C", str(root), "show", commit + ":" + ref],
        check=True, capture_output=True, timeout=8).stdout
    if hashlib.sha256(blob).hexdigest() != current:
        raise ValueError("original officer commit and reviewed main differ")
    return current


def embedded_permit(root, ref, commit, expected_sha, document):
    """Current activation explicitly contains an unchanged reviewed permit.
    Compare typed content to the exact original Git bytes and digest. Never
    infer authority merely because a missing file used to exist in history.
    """
    path = root / ref
    if path.exists() or path.is_symlink():
        raise ValueError("mixed embedded and standalone permit layouts")
    if (not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit)
            or not isinstance(expected_sha, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_sha)
            or not isinstance(document, dict)):
        raise ValueError("invalid embedded permit provenance")
    subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", commit, "HEAD"],
                   check=True, capture_output=True, timeout=8)
    listing = subprocess.check_output(["git", "-C", str(root), "ls-tree", "-z", commit, "--", ref], timeout=8)
    meta, sep, name = listing.rstrip(b"\0").partition(b"\t")
    fields = meta.split()
    if (not sep or name != ref.encode() or len(fields) != 3
            or fields[0] not in (b"100644", b"100755") or fields[1] != b"blob"):
        raise ValueError("original permit is not a regular Git blob")
    if subprocess.check_output(["git", "-C", str(root), "ls-tree", "-z", "HEAD", "--", ref], timeout=8):
        raise ValueError("mixed committed permit layouts")
    raw = subprocess.check_output(["git", "-C", str(root), "cat-file", "blob", fields[2].decode()], timeout=8)
    if hashlib.sha256(raw).hexdigest() != expected_sha:
        raise ValueError("original embedded permit digest mismatch")
    original = json.loads(raw, object_pairs_hook=unique_json,
                          parse_constant=reject_constant)
    if json.dumps(original, sort_keys=True, allow_nan=False) != json.dumps(document, sort_keys=True, allow_nan=False):
        raise ValueError("embedded permit differs from reviewed content")
    return expected_sha


def institutionally_attested(root, role, officer, ref, commit, digest,
                             attestation, gate_id, document=None):
    """Act32's existing genuine multi-channel officer authenticity check.

    This is attribution of Executive/Economy/Judiciary ACTUAL actions, not
    pre-launch Judiciary efficacy certification or a serial trial gate.
    A self-labelled JSON signer is NEVER a signature on shared UID.
    """
    if document is None:
        source_commit(root, ref, commit, digest)
    else:
        embedded_permit(root, ref, commit, digest, document)
    if os.environ.get("VICHE_PHASE_ATTESTATION_JSON") and not str(root).startswith("/tmp/"):
        raise ValueError("production must not accept caller-provided offline approval")
    module = root / "government/knowledge-phase-verifier.py"
    on_main(root, module)
    spec = importlib.util.spec_from_file_location("act34_phase_verifier", module)
    if spec is None or spec.loader is None:
        raise ValueError("independent institutional verifier unavailable")
    vmod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(vmod)
    errors = vmod.Verifier(str(root)).validate_attestation(
        attestation, gate_id=gate_id, officer_id=officer,
        role=role, artifact_commit=commit, historical=True)
    if errors:
        raise ValueError("unverified " + role + " action: " + "; ".join(errors)[:320])


def require_audited_free_tier(root, permit):
    """Only a verified FREE provider route has a demonstrated $0 exposure.

    Act 36 keeps this free-only allowlist pin and the exact-ID zero-cost
    verification, but repeals the shared certification, its raw-byte control
    repetition and the ``negative_acceptance_digest`` dispatch condition.
    Model tokens still count against Economy's cumulative budget. Stop-on-
    detection is NOT a hard in-flight token cap, and cannot license paid models.
    """
    mode = permit.get("provider_budget_mode")
    if (mode != "zero-billed-runtime-allowlist" or
            permit.get("inflight_overrun_risk_disclosed") is not True or
            permit.get("provider_tier") != "free_only"):
        raise ValueError("paid/unknown providers held; audited free tier only")
    billing_path = root / "government/knowledge-zero-billed-policy.json"
    billing = load(billing_path)
    snapshot_ref = billing.get("snapshot_ref")
    if not isinstance(snapshot_ref, str) or not re.fullmatch(
            r"records/economy/evidence/[A-Za-z0-9_.-]+[.]json", snapshot_ref):
        raise ValueError("zero-billed provider snapshot ref invalid")
    # Exact provider/model cost evidence, not the name-derived rotation tier,
    # decides whether the live policy is admissible. The shared verifier also
    # enforces the evidence freshness deadline and the Go data-handling scope.
    module = root / "government/knowledge-zero-billed.py"
    spec = importlib.util.spec_from_file_location("act34_zero_billed", module)
    if spec is None or spec.loader is None:
        raise ValueError("zero-billed policy verifier unavailable")
    zmod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(zmod)
    # Economy discovery and optimization are not funding authorization.
    # Intersect independently reviewed zero-price models with the durable
    # configured ladder, never a volatile catalogue or preference subset.
    allowed = zmod.authorized_models(zmod.global_config_path())
    zmod.verified_subset(billing_path, allowed, snapshot_path=root / snapshot_ref)


def prior_deleted_review(root, rel, permit_sha):
    """A committed deletion must not reset the after-start Judiciary window."""
    deletion = subprocess.run(
        ["git", "-C", str(root), "log", "--first-parent", "--no-renames",
         "--diff-filter=D", "-1", "--format=%H", "HEAD", "--", rel],
        check=True, capture_output=True, text=True, timeout=8).stdout.strip()
    if not deletion:
        return False
    raw = subprocess.run(
        ["git", "-C", str(root), "show", deletion + "^:" + rel],
        check=True, capture_output=True, timeout=8).stdout
    old = json.loads(raw)
    if not isinstance(old, dict) or not isinstance(old.get("permit_sha256"), str):
        raise ValueError("deleted historical Judiciary evidence unreadable")
    return old["permit_sha256"] == permit_sha


def check(office, root):
    if office not in OFFICES:
        raise ValueError("unknown office")
    laws = (root / "government/LAWS.md").read_text()
    if sum(line.startswith(TITLE) for line in laws.splitlines()) != 1:
        raise ValueError("exactly one enacted Act34 required")
    on_main(root, root / "government/LAWS.md")
    activation = root / "records/knowledge/activation.json"
    budget = root / "government/knowledge-budget.conf"
    on_main(root, activation)
    budget_hash = on_main(root, budget)
    record = load(activation)
    if record.get("schema") != "viche-knowledge-activation-v1":
        raise ValueError("malformed activation schema")
    a = record.get("offices", {}).get(office, {})
    now = int(time.time())
    values = (a.get("not_before"), a.get("expires_at"))
    if (a.get("enabled") is not True or a.get("authorized_by") != "act:34:" + office
            or a.get("trial_mode") != "adaptive-v1" or a.get("signer") != "c1e00002"
            or any(type(x) is not int for x in values)
            or not values[0] <= now < values[1]
            or not 0 < values[1] - values[0] <= WINDOW):
        raise ValueError("missing/expired Executive adaptive office permit")
    ref = a.get("permit_ref")
    if not isinstance(ref, str) or not re.fullmatch(
            r"records/knowledge/permits/(statistics|foresight|strategy|spying)[.]json", ref):
        raise ValueError("operating permit ref missing or malformed")
    if ref != "records/knowledge/permits/" + office + ".json":
        raise ValueError("permit belongs to another office")
    permit_path = root / ref
    embedded = a.get("permit_storage") == "embedded-reviewed-v1"
    if embedded:
        permit = a.get("written_permit")
        permit_hash = embedded_permit(root, ref, a.get("permit_origin_commit"),
                                      a.get("permit_sha256"), permit)
    else:
        if "permit_storage" in a or "written_permit" in a:
            raise ValueError("unknown or incomplete permit storage layout")
        permit_hash = on_main(root, permit_path)
        if a.get("permit_sha256") != permit_hash:
            raise ValueError("written Executive permit digest mismatch")
        permit = load(permit_path)
    cfg = load(budget)
    caps = cfg.get("offices", {}).get(office, {})
    if (caps.get("enabled") is not True
            or permit.get("schema") != "viche-act34-operating-permit-v1"
            or permit.get("office") != office
            or permit.get("signer") != "c1e00002"
            or permit.get("authorized_by") != "act:34:" + office
            or permit.get("not_before") != values[0]
            or permit.get("expires_at") != values[1]
            or permit.get("budget_sha256") != budget_hash
            or permit.get("caps") != caps.get("caps")
            or permit.get("per_run_caps") != caps.get("per_run_caps", caps.get("caps"))
            or permit.get("signature_status") != "signed"
            or permit.get("provider_budget_mode") != "zero-billed-runtime-allowlist"
            or permit.get("provider_tier") != "free_only"
            or permit.get("inflight_overrun_risk_disclosed") is not True
            or permit.get("cancellation") != "stop-agent-and-hold-budget"
            or permit.get("reboot_recovery") != "reconcile-held-liability"):
        raise ValueError("Executive permit is not bound to real active Economy budget")
    institutionally_attested(
        root, "executive", "c1e00002", ref, a.get("permit_origin_commit"),
        permit_hash, a.get("permit_attestation"), "act34-executive-" + office,
        document=permit if embedded else None)
    require_audited_free_tier(root, permit)
    review_path = root / ("records/knowledge/pilot-reviews/" + office + ".json")
    # An early adverse Judiciary decision is immediately binding.
    if review_path.exists():
        on_main(root, review_path)
        rev = load(review_path)
        reviewed = rev.get("reviewed_at")
        if (rev.get("schema") != "viche-act34-judiciary-review-v1"
                or rev.get("office") != office or rev.get("reviewer") != "c1e00008"
                or rev.get("permit_sha256") != permit_hash
                or type(reviewed) is not int
                or not values[0] <= reviewed < values[0] + REVIEW
                or reviewed > now):
            raise ValueError("uncorroborated or stale Judiciary disposition")
        review_auth = root / ("records/knowledge/pilot-reviews/" + office + "-attestation.json")
        on_main(root, review_auth)
        auth = load(review_auth)
        institutionally_attested(
            root, "judiciary", "c1e00008",
            "records/knowledge/pilot-reviews/" + office + ".json",
            auth.get("artifact_commit"), hashlib.sha256(review_path.read_bytes()).hexdigest(),
            auth.get("attestation"), "act34-judiciary-" + office)
        if rev.get("decision") != "proceed":
            raise ValueError("Judiciary HOLD/STOP")
    else:
        if prior_deleted_review(
                root, "records/knowledge/pilot-reviews/" + office + ".json",
                permit_hash):
            raise ValueError("same-permit Judiciary disposition was deleted")
        if now >= values[0] + REVIEW:
            raise ValueError("Judiciary review missing 48h after initial start")
    if office == "spying":
        # The caller separately runs the source-bundle preflight. A missing
        # bundle is never made a green result by this authorization gate.
        if not (root / "records/knowledge/spying-source-scope.json").is_file():
            raise ValueError("Spying permitted source-scope bundle absent")


def main():
    if len(sys.argv) != 3:
        return fail("usage: knowledge-act34-gate.py OFFICE TOWN_ROOT")
    try:
        check(sys.argv[1], Path(sys.argv[2]).resolve())
        return 0
    except Exception as exc:  # every missing/corrupt institutional channel fails closed
        return fail(str(exc)[:300])


if __name__ == "__main__":
    raise SystemExit(main())
