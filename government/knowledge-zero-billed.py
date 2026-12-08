#!/usr/bin/env python3
"""Exact-ID zero-billed model policy shared by the Act34 wrapper and gate.

A model name containing ``-free`` is never billing evidence.  This module admits
only exact provider/model IDs recorded in a reviewed policy whose published
input, output and cache-read costs are all zero.  The policy expires so a
limited-time free offer cannot silently outlive its evidence.
"""
import datetime
import hashlib
import json
import os
from pathlib import Path
import pathlib
import re
import tempfile
import subprocess

SCHEMA = "viche-zero-billed-model-policy-v1"
MODEL_ID = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
REQUIRED_COST = ("input", "output", "cache_read")
ALLOWED_COST = set(REQUIRED_COST + ("cache_write",))


def _zero(value):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and value == 0)


def _timestamp(value):
    if not isinstance(value, str):
        raise ValueError("review_after must be a UTC timestamp")
    parsed = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("review_after must include a timezone")
    return parsed


def provider_snapshot(policy_path, source, relative, local_path):
    """Provider observations are immutable evidence, not executable policy.
    An explicit committed source pin may refer to the original Git blob.
    Never discover older observations or substitute a different source.
    """
    if "snapshot_commit" not in source:
        return Path(local_path).read_bytes()
    root = Path(policy_path).resolve().parent.parent
    commit = source["snapshot_commit"]
    if (not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit)
            or not isinstance(relative, str)
            or not re.fullmatch(r"records/economy/evidence/[A-Za-z0-9_.-]+[.]json", relative)
            or Path(local_path).absolute() != root / relative):
        raise ValueError("invalid archived provider source pin")
    path = root / relative
    if path.exists() or path.is_symlink():
        raise ValueError("mixed provider source layouts")
    rel_policy = Path(policy_path).resolve().relative_to(root).as_posix()
    if (Path(policy_path).is_symlink()
            or Path(policy_path).read_bytes() != subprocess.check_output(
                ["git", "-C", str(root), "show", "HEAD:" + rel_policy], timeout=8)):
        raise ValueError("archived provider policy must be committed")
    subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", commit, "HEAD"],
                   check=True, capture_output=True, timeout=8)
    listing = subprocess.check_output(["git", "-C", str(root), "ls-tree", "-z", commit, "--", relative], timeout=8)
    meta, sep, name = listing.rstrip(b"\0").partition(b"\t")
    fields = meta.split()
    if (not sep or name != relative.encode() or len(fields) != 3
            or fields[0] not in (b"100644", b"100755") or fields[1] != b"blob"):
        raise ValueError("provider source is not a regular Git blob")
    if subprocess.check_output(["git", "-C", str(root), "ls-tree", "-z", "HEAD", "--", relative], timeout=8):
        raise ValueError("mixed committed provider source layouts")
    return subprocess.check_output(["git", "-C", str(root), "cat-file", "blob", fields[2].decode()], timeout=8)


def load_verified(path, now=None, snapshot_path=None):
    """Load a fresh policy and validate exact IDs against committed provider bytes."""
    path = Path(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ValueError("zero-billed policy schema invalid")
    source = data.get("source")
    if (not isinstance(source, dict) or source.get("url") != "https://opencode.ai/inference/v1/models"
            or not isinstance(source.get("sha256"), str)
            or not re.fullmatch(r"[0-9a-f]{64}", source["sha256"])):
        raise ValueError("zero-billed provider-cost source invalid")
    retrieved_at = _timestamp(source.get("retrieved_at"))
    review_after = _timestamp(data.get("review_after"))
    now = now or datetime.datetime.now(datetime.timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=datetime.timezone.utc)
    if retrieved_at > now or retrieved_at >= review_after:
        raise ValueError("zero-billed provider-cost timestamps invalid")
    if now >= review_after:
        raise ValueError("zero-billed provider-cost evidence expired")
    snapshot_ref = data.get("snapshot_ref")
    snapshot_sha = data.get("snapshot_sha256")
    if (not isinstance(snapshot_ref, str) or not snapshot_ref or
            pathlib.PurePosixPath(snapshot_ref).is_absolute() or
            ".." in pathlib.PurePosixPath(snapshot_ref).parts or
            snapshot_sha != source["sha256"]):
        raise ValueError("zero-billed provider snapshot binding invalid")
    if snapshot_path is None:
        raise ValueError("zero-billed provider snapshot missing")
    snapshot_bytes = provider_snapshot(path, source, snapshot_ref, snapshot_path)
    if hashlib.sha256(snapshot_bytes).hexdigest() != snapshot_sha:
        raise ValueError("zero-billed provider snapshot digest mismatch")
    snapshot = json.loads(snapshot_bytes)
    records = snapshot.get("data") if isinstance(snapshot, dict) else None
    if not isinstance(records, list):
        raise ValueError("zero-billed provider snapshot schema invalid")
    by_id = {"opencode": {row.get("id"): row for row in records if isinstance(row, dict)}}
    go = data.get("go_source")
    if go is not None:
        if (not isinstance(go, dict)
                or go.get("url") != "https://opencode.ai/inference/go/v1/models"
                or not isinstance(go.get("sha256"), str)
                or not re.fullmatch(r"[0-9a-f]{64}", go["sha256"])
                or not isinstance(go.get("snapshot_ref"), str)
                or not re.fullmatch(r"records/economy/evidence/[A-Za-z0-9_.-]+[.]json", go["snapshot_ref"])):
            raise ValueError("zero-billed Go provider-cost source invalid")
        go_time = _timestamp(go.get("retrieved_at"))
        if go_time > now or go_time >= review_after:
            raise ValueError("zero-billed Go provider-cost timestamps invalid")
        # The two source snapshots share the evidence directory. Do not
        # accept path traversal or a different provider's endpoint.
        go_path = Path(snapshot_path).parent / pathlib.PurePosixPath(go["snapshot_ref"]).name
        go_bytes = provider_snapshot(path, go, go["snapshot_ref"], go_path)
        if hashlib.sha256(go_bytes).hexdigest() != go["sha256"]:
            raise ValueError("zero-billed Go snapshot digest mismatch")
        go_data = json.loads(go_bytes)
        if not isinstance(go_data, dict) or not isinstance(go_data.get("data"), list):
            raise ValueError("zero-billed Go snapshot schema invalid")
        by_id["opencode-go"] = {row.get("id"): row for row in go_data["data"] if isinstance(row, dict)}
    models = data.get("models")
    if not isinstance(models, dict) or not models:
        raise ValueError("zero-billed exact-ID policy empty")
    for mid, row in models.items():
        if not isinstance(mid, str) or not MODEL_ID.fullmatch(mid):
            raise ValueError("malformed zero-billed model id")
        provider, provider_model = mid.split("/", 1)
        if (not isinstance(row, dict) or row.get("provider") != provider
                or row.get("provider_model") != provider_model):
            raise ValueError("zero-billed provider/model identity mismatch: " + mid)
        cost = row.get("cost")
        if not isinstance(cost, dict) or any(k not in cost for k in REQUIRED_COST):
            raise ValueError("zero-billed cost dimensions missing: " + mid)
        if any(k not in ALLOWED_COST for k in cost):
            raise ValueError("unknown billing dimension: " + mid)
        if any(not _zero(cost[k]) for k in cost):
            raise ValueError("nonzero provider cost: " + mid)
        rec = by_id.get(provider, {}).get(provider_model)
        # Both first-party endpoints report the model owner as opencode;
        # the route-specific source above binds which provider can use it.
        if not isinstance(rec, dict) or rec.get("owned_by") != "opencode":
            raise ValueError("provider snapshot exact model missing: " + mid)
        provider_cost = rec.get("cost")
        if not isinstance(provider_cost, dict) or set(provider_cost) != {"text"}:
            raise ValueError("unknown provider billing dimension: " + mid)
        text = provider_cost.get("text", {})
        inp = text.get("input", {}) if isinstance(text, dict) else {}
        out = text.get("output", {}) if isinstance(text, dict) else {}
        cache = inp.get("cache", {}) if isinstance(inp, dict) else {}
        observed = {"input": inp.get("price") if isinstance(inp, dict) else None,
                    "output": out.get("price") if isinstance(out, dict) else None,
                    "cache_read": cache.get("read") if isinstance(cache, dict) else None}
        if any(not _zero(observed[key]) for key in REQUIRED_COST):
            raise ValueError("provider snapshot shows nonzero cost: " + mid)
        if "write" in cache and not _zero(cache.get("write")):
            raise ValueError("provider snapshot shows nonzero cache-write cost: " + mid)
        if provider == "opencode-go":
            # Economy's common four-office scope may include internal
            # institutional context. Do not admit training, non-ZDR or
            # region-restricted Go models without a distinct reviewed scope.
            privacy = rec.get("go")
            if (not isinstance(privacy, dict)
                    or privacy.get("training") is not False
                    or privacy.get("zdr") is not True
                    or privacy.get("limited_regions") is not False):
                raise ValueError("Go data-handling scope not approved: " + mid)
    return data


def verified_subset(policy_path, ids, catalogue_models=None, snapshot_path=None):
    """Return the exact, fresh, zero-cost subset in caller order.

    IDs absent from provider-cost evidence are omitted, not admitted. An empty
    result fails closed. This lets the general free rotation retain secondary-
    only offers while the Act34 path uses the primary-confirmed subset.
    """
    data = load_verified(policy_path, snapshot_path=snapshot_path)
    if not isinstance(ids, list):
        raise ValueError("model allowlist missing")
    selected = []
    for mid in ids:
        if not isinstance(mid, str):
            raise ValueError("malformed model id")
        if mid not in data["models"]:
            continue
        if catalogue_models is not None:
            if not isinstance(catalogue_models, dict) or catalogue_models.get(mid, {}).get("tier") != "free":
                raise ValueError("model not catalogued in Economy rotation: " + mid)
        selected.append(mid)
    if not selected:
        raise ValueError("no primary-confirmed zero-cost model in active policy")
    return selected


def negative_acceptance_digest(paths):
    """Digest the exact rejected-ID vector and control bytes.

    The vector includes a paid-looking ID that a name-derived catalogue marks
    free.  Passing the smoke test therefore proves the exact-ID cost policy,
    not the old suffix/tier inference, made the rejection decision.
    """
    names = (
        "provider/paid-free-trial",
        "provider/paid-free",
        "openai/gpt-6-luna",
        "opencode/hy4-flash-free:nonzero-cost",
        "opencode/hy4-flash-free:expired-evidence",
        "opencode/hy4-flash-free:unknown-billing-dimension",
        "opencode-go/hy4-flash-free:missing-or-wrong-go-source",
        "opencode-go/iceman-contributor-free:training-enabled",
        "opencode-go/beam-free:non-zdr-or-region-restricted")
    payload = {"rejected_ids": names,
               "controls": {name: hashlib.sha256(Path(path).read_bytes()).hexdigest()
                            for name, path in sorted(paths.items())}}
    return hashlib.sha256(json.dumps(payload, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


def global_config_path(env=None):
    """Same host/config resolution as Antonina model-config.js."""
    env = os.environ if env is None else env
    service = env.get("ANTONINA_OPENCODE_XDG_CONFIG_HOME")
    host = env.get("ANTONINA_HOST_XDG_CONFIG_HOME")
    xdg = env.get("XDG_CONFIG_HOME")
    base = host if service and xdg == service and host else xdg
    return Path(base or (Path(env.get("HOME", str(Path.home()))) / ".config")) / "antonina/config.json"


def authorized_models(path):
    """Read the durable authorized ladder, with no catalogue dependency."""
    config = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(config, dict) or not isinstance(config.get("models"), list):
        raise ValueError("authorized Antonina config is malformed")
    ids = []
    for entry in config["models"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("comment"), str):
            raise ValueError("authorized Antonina model entry is malformed")
        mid = entry.get("model")
        if not isinstance(mid, str) or not MODEL_ID.fullmatch(mid) or mid in ids:
            raise ValueError("authorized Antonina model identity is malformed")
        ids.append(mid)
    return ids


def build_allowlist(policy_path, global_path, output_path, snapshot_path=None):
    """Intersect the reviewed exact-ID policy and durable authorization."""
    ids = verified_subset(policy_path, authorized_models(global_path), snapshot_path=snapshot_path)
    entries = [{"model": mid, "variant": "low",
                "comment": "Economy exact-ID zero-cost policy; source-attested provider metadata"}
               for mid in ids]
    output = Path(output_path)
    output.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(output.parent, 0o700)
    fd, tmp = tempfile.mkstemp(prefix=".free-allow-", dir=str(output.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump({"models": entries}, handle, indent=2)
            handle.write("\n")
        os.chmod(tmp, 0o600)
        os.replace(tmp, output)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return ids


# Practical accounting bounds (distinct from provider enforcement).
"""Act 29 Economy — practical, HONEST operational cost ceilings for broad model offices.

This module implements the tiered controls the Founder asked for on 2026-11-23,
so the four adaptive knowledge offices can actually dispatch under bounded risk
instead of being vetoed by an unattainable strict-hard-cap proof.

It is INERT until a lawfully enacted amendment (Act 34 or successor) and a
signed Executive permit exist. It does NOT edit activation.json, does NOT enable
any office, and does NOT reset or rebrand the accrued 45-day UPPER_BOUND ledger.

Honesty rules (deliberate, not a caveat to be hidden):
  * A -free provider tier has cost == 0 by provider contract. Verified live on
    billy-dev 2026-11-23: hy4-flash-free session cost=0.0 with real token use.
    The binding limits there are provider usage quotas (HTTP 429 time windows)
    and HOST resources (CPU/wall/inodes/concurrency), not money.
  * ENFORCEMENT OF THE FREE TIER IS NOT A STRING CHECK. `billing_tier()` below
    only classifies an id from Economy's audited policy for ACCOUNTING. The real
    prelaunch constraint is `government/knowledge-free-dispatch.sh`, which pins
    XDG_CONFIG_HOME to an allowlist config for the exact `antonina agent run`
    invocation. Verified from installed Antonina aeb1ffb source
    (agent-runtime/model-config.js + backend.js + cli/agent.js spawnRunner) and
    by live test: allowlist {opencode-go/hy4-flash-free} -> agent models_used was
    exactly that id, session cost=0.0; a cooling sole allowed model REFUSED
    dispatch with NO fallback to the global ladder. This module does NOT itself
    constrain which model Antonina launches.
  * OpenCode's 20-second token poll is STOP-ON-DETECTION only. It is never
    represented as a strict in-flight hard cap. cap_kind is always explicit.
  * A paid/provider-billed model is refused unless a provider-enforced hard
    ceiling (prepaid key or gateway limit) is configured and independently
    verified. No fabricated numeric "proof" is accepted.
  * Per-request input/output ceilings REDUCE exposure; OpenCode auto-continuation
    can overshoot them, so the accounting charge uses a continuation multiplier.
    No claim is made that generation stops exactly at the ceiling.

Usage:
  knowledge-practical-bounds.py validate PROFILE_JSON
  knowledge-practical-bounds.py exposure PROFILE_JSON MODEL_ID
  knowledge-practical-bounds.py admit PROFILE_JSON AGG_JSON OFFICE OPEN_COUNT
  knowledge-practical-bounds.py ambiguous PROFILE_JSON RESERVATION_JSON
"""
import json
import sys

CAP_KEYS = ("tokens_total", "cpu_seconds", "wall_seconds")
LEDGER_NOTE = "45-day cumulative UPPER_BOUND ledger; never reset or rebranded"

# Honest defaults. All ceilings are ACCOUNTING/exposure bounds, not provider guarantees.
DEFAULT_PROFILE = {
    "schema": "viche-knowledge-practical-bounds-v1",
    "cap_kind": "stop_on_detection",
    "strict_hard_cap_claimed": False,
    "monitor_interval_seconds": 20,
    "max_concurrent_per_office": 1,
    "max_input_tokens_per_request": 8192,
    "max_output_tokens_per_request": 4096,
    "max_continuations": 2,
    "max_wall_seconds_per_invocation": 900,
    "max_cpu_seconds_per_invocation": 300,
    "per_office_caps": {"tokens_total": 400000, "cpu_seconds": 1800, "wall_seconds": 3600},
    "aggregate_caps": {"tokens_total": 1600000, "cpu_seconds": 7200, "wall_seconds": 14400},
    "accounting_window_seconds": 3888000,
    "zero_billing_tiers": ["-free"],
    "provider_hard_ceiling": None,
    "enabled_offices": [],
}


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0


def validate(profile):
    """Fail closed on a malformed or dishonest profile."""
    problems = []
    if profile.get("schema") != DEFAULT_PROFILE["schema"]:
        problems.append("wrong schema")
    if profile.get("cap_kind") != "stop_on_detection":
        problems.append("cap_kind must be stop_on_detection (no strict hard cap claim)")
    if profile.get("strict_hard_cap_claimed") is not False:
        problems.append("strict hard cap may not be claimed")
    for key in ("monitor_interval_seconds", "max_concurrent_per_office",
                "max_input_tokens_per_request", "max_output_tokens_per_request",
                "max_continuations", "max_wall_seconds_per_invocation",
                "max_cpu_seconds_per_invocation", "accounting_window_seconds"):
        if not is_number(profile.get(key)) or profile[key] <= 0:
            problems.append("invalid positive integer field: %s" % key)
    if profile.get("accounting_window_seconds") != 3888000:
        problems.append("45-day accounting window changed")
    for scope in ("per_office_caps", "aggregate_caps"):
        caps = profile.get(scope)
        if not isinstance(caps, dict):
            problems.append("%s missing" % scope)
            continue
        for key in CAP_KEYS:
            if not is_number(caps.get(key)) or caps[key] <= 0:
                problems.append("%s.%s invalid" % (scope, key))
    agg = profile.get("aggregate_caps", {})
    office = profile.get("per_office_caps", {})
    for key in CAP_KEYS:
        if isinstance(agg.get(key), (int, float)) and isinstance(office.get(key), (int, float)):
            if agg[key] < office[key]:
                problems.append("aggregate.%s < office.%s" % (key, key))
    tiers = profile.get("zero_billing_tiers")
    if not isinstance(tiers, list) or not tiers or not all(isinstance(t, str) and t for t in tiers):
        problems.append("zero_billing_tiers invalid")
    if not isinstance(profile.get("enabled_offices"), list):
        problems.append("enabled_offices must be a list (empty means inert)")
    return problems


def billing_tier(profile, model_id):
    """zero_free_tier when the model id carries a configured free component."""
    mid = str(model_id)
    free = any(t in mid.split("/") or mid.endswith(t) or ("-" + t.lstrip("-")) in mid
               for t in profile.get("zero_billing_tiers", []))
    if free:
        return {"tier": "zero_free_tier", "billing_exposure": 0,
                "binding_limits": ["provider usage quota (429 time window)",
                                   "host CPU/wall", "concurrency", "inodes"]}
    if profile.get("provider_hard_ceiling"):
        return {"tier": "paid_with_provider_ceiling",
                "billing_exposure": profile["provider_hard_ceiling"],
                "binding_limits": ["provider-enforced hard ceiling (must be independently verified)"]}
    return {"tier": "paid_unbounded", "billing_exposure": None,
            "binding_limits": [], "admit": False,
            "reason": "paid model requires a provider-enforced hard ceiling; none configured"}


def exposure(profile, model_id):
    """Conservative per-request exposure and honest cap labeling."""
    tier = billing_tier(profile, model_id)
    inp = profile["max_input_tokens_per_request"]
    out = profile["max_output_tokens_per_request"]
    mult = 1 + profile["max_continuations"]
    return {
        "model": str(model_id),
        "cap_kind": profile["cap_kind"],
        "strict_hard_cap": False,
        "billing_enforcement": "government/knowledge-free-dispatch.sh XDG allowlist at prelaunch (NOT this string check)",
        "per_request_input_ceiling": inp,
        "per_request_output_ceiling": out,
        "continuation_multiplier": mult,
        "worst_case_charge_tokens": inp + out * mult,
        "charge_is_accounting_bound_only": True,
        "billing": tier,
        "ledger": LEDGER_NOTE,
    }


def admit(profile, agg, office, open_count):
    """Admit a dispatch under practical bounds: concurrency + cumulative caps."""
    problems = validate(profile)
    if problems:
        return {"admit": False, "reason": "invalid profile: %s" % "; ".join(problems)}
    if office not in profile.get("enabled_offices", []):
        return {"admit": False, "reason": "office not enabled by a lawful permit"}
    if open_count >= profile["max_concurrent_per_office"]:
        return {"admit": False, "reason": "concurrency ceiling reached for %s" % office}
    by = agg.get("by_office", {}) if isinstance(agg, dict) else {}
    office_used = by.get(office, {}) if isinstance(by, dict) else {}
    # Charge uses the configured maximum exposure (no model id at admission).
    charge = profile["max_input_tokens_per_request"] + \
             profile["max_output_tokens_per_request"] * (1 + profile["max_continuations"])
    for key in CAP_KEYS:
        off_cap = profile["per_office_caps"][key]
        agg_cap = profile["aggregate_caps"][key]
        unit = charge if key == "tokens_total" else (
            profile["max_cpu_seconds_per_invocation"] if key == "cpu_seconds"
            else profile["max_wall_seconds_per_invocation"])
        if not is_number(agg.get(key)) or not is_number(office_used.get(key)):
            return {"admit": False, "reason": "missing/invalid cumulative %s accounting" % key}
        if office_used[key] + unit > off_cap:
            return {"admit": False, "reason": "%s office cap would be exceeded" % key}
        if agg[key] + unit > agg_cap:
            return {"admit": False, "reason": "%s aggregate cap would be exceeded" % key}
    return {"admit": True, "reason": "within practical bounds",
            "charge": {"tokens_total": charge,
                       "cpu_seconds": profile["max_cpu_seconds_per_invocation"],
                       "wall_seconds": profile["max_wall_seconds_per_invocation"]},
            "cap_kind": profile["cap_kind"], "ledger": LEDGER_NOTE}


def ambiguous(profile, reservation):
    """Fail closed on kill/overrun/ambiguous exit: hold the FULL prepaid charge."""
    caps = reservation.get("caps", {}) if isinstance(reservation, dict) else {}
    held = {k: caps.get(k, profile["per_office_caps"][k]) for k in CAP_KEYS}
    return {"state": "held", "charge": held, "released": 0,
            "reason": "ambiguous exit: full prepaid exposure retained, never released",
            "cap_kind": profile["cap_kind"], "ledger": LEDGER_NOTE}


def main(argv):
    if len(argv) < 2:
        print("usage: knowledge-practical-bounds.py validate|exposure|admit|ambiguous ...", file=sys.stderr)
        return 2
    cmd = argv[1]
    profile = load(argv[2])
    if cmd == "validate":
        out = {"ok": not validate(profile), "problems": validate(profile)}
    elif cmd == "exposure":
        out = exposure(profile, argv[3])
    elif cmd == "admit":
        out = admit(profile, load(argv[3]), argv[4], int(argv[5]))
    elif cmd == "ambiguous":
        out = ambiguous(profile, load(argv[3]))
    else:
        print("unknown command", file=sys.stderr)
        return 2
    print(json.dumps(out, sort_keys=True))
    return 0 if (cmd != "validate" or out["ok"]) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
