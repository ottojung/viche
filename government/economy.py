#!/usr/bin/env python3
"""Act 29 economy: model funding and host resource availability.

Both instruments share the clock, state root, JSON reader and atomic writer.
Model funding is the sole global-ladder writer; resource monitoring never
writes the ladder or deletes data directly. It invokes only Janitor actions.
Run models or resources explicitly; failure in one instrument does not
prevent independent measurement of the other.
"""
import argparse
import datetime
import fcntl
import json
import os
import pathlib
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

# Model funding
#!/usr/bin/env python3

STATE = pathlib.Path(os.environ.get("VICHE_STATE_ROOT", "/var/lib/lubko/wd/viche-state"))
ROOT = STATE / "economy"
HOME = pathlib.Path(os.environ.get("HOME", "/home/lubko"))
CONFIG = pathlib.Path(os.environ.get(
    "VICHE_ANTONINA_CONFIG",
    str(pathlib.Path(os.environ.get("ANTONINA_HOST_XDG_CONFIG_HOME",
        os.environ.get("XDG_CONFIG_HOME", str(HOME / ".config")))) / "antonina" / "config.json")))
COOLDOWNS = pathlib.Path(os.environ.get(
    "VICHE_ANTONINA_COOLDOWNS",
    str(pathlib.Path(os.environ.get("ANTONINA_HOST_XDG_STATE_HOME",
        os.environ.get("XDG_STATE_HOME", str(HOME / ".local" / "state")))) / "antonina" / "model-cooldowns")))
LIVE_TOWN = pathlib.Path("/var/lib/lubko/wd/viche")
LIVE_STATE = pathlib.Path("/var/lib/lubko/wd/viche-state")
# The production ladder lives under the canonical home, never under whatever
# HOME/XDG a caller happens to inherit. These absolute paths are the authority
# for "live" in the noncanonical guard below; deriving it from Path.home() or
# XDG_CONFIG_HOME lets a scratch invocation point VICHE_ANTONINA_CONFIG at the
# real ladder while disguising it as a fixture.
LIVE_HOME = pathlib.Path("/home/lubko")
LIVE_CONFIG = LIVE_HOME / ".config/antonina/config.json"
LIVE_COOLDOWNS = LIVE_HOME / ".local/state/antonina/model-cooldowns"
MAX_MODELS = int(os.environ.get("VICHE_ECONOMY_MAX_MODELS", "32"))
PROBE_FRESH_SECONDS = 14 * 86400
PROBE_DEGRADED_RETRY_SECONDS = 15 * 60
PROBE_HEALTH_EVIDENCE_SECONDS = 6 * 3600
# Explicit route rejections are temporary negative evidence, never revocation.
# A timeout, a generic error, or mere catalogue absence is not a rejection.
ROUTE_REJECTIONS = frozenset({
    "required low variant unavailable", "model deprecated",
    "model not included in plan", "model unavailable",
})
PROBE_TIMEOUT = int(os.environ.get("VICHE_ECONOMY_PROBE_TIMEOUT", "120"))
TIER_NAMES = ["free", "contributor", "luna", "paid"]

# Antonina's runtime rules, mirrored here so Economy's health reporting means
# what the agent will actually do. Sources in the installed release:
# agent-runtime/src/model-config.js, model-failover.js, model-cooldowns.js,
# model-health.js. These are observations of runtime behaviour, not authority
# to add or remove a configured model.
MODEL_ID_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
VARIANT_RE = re.compile(r"^[A-Za-z0-9_.-]+$")
HARD_COOLDOWN_REASONS = {"quota_exhausted", "rate_limited"}
MAX_PROVIDER_COOLDOWN_SECONDS = 7 * 86400
MODEL_HEALTH_WINDOW_SECONDS = 10 * 60
MODEL_HEALTH_DISTINCT_AGENTS = 2
MODEL_HEALTH_EVENT_RE = re.compile(r"^\d{13}-[a-f0-9]{16}\.json$")
MAX_COOLDOWN_FILES = 200
MAX_MODEL_HEALTH_EVENTS = 1500
MODEL_HEALTH = pathlib.Path(os.environ.get(
    "VICHE_ANTONINA_MODEL_HEALTH", str(COOLDOWNS.parent / "model-health")))
RUNTIME_FAILURE_MODES = [
    "quota_exhausted/rate_limited: shared hard cooldown, other configured models are tried",
    "model_unavailable or provider auth/billing failure: permanent per-agent exclusion, invisible in shared cooldown files",
    "unsupported #low variant: provider.no-route marks the model unavailable at launch",
    "stalled request with no tokens: transient penalty, model stays in the last-resort lottery",
    "provider-wide exclusion: every configured model of that provider is skipped together",
    "all configured models excluded: Antonina refuses dispatch; no automatic paid fallback",
]


def now():
    return int(os.environ.get("VICHE_ECONOMY_NOW", time.time()))


def tier_of(model):
    """The tier table. Luna precedes paid fallbacks, after free and contributor."""
    name = model.lower()
    if "luna" in name:
        return 2
    if re.search(r"(^|[-/])free($|[-/])", name):
        return 0
    if "contributor" in name:
        return 1
    return 3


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


def load(path, default):
    try:
        return json.loads(pathlib.Path(path).read_text())
    except (OSError, ValueError):
        return default


def read_config():
    data = load(CONFIG, None)
    if not isinstance(data, dict) or not isinstance(data.get("models"), list):
        raise SystemExit("Antonina config unreadable or has no models list: %s" % CONFIG)
    return data


def entry_model(entry):
    return entry if isinstance(entry, str) else entry.get("model", "") if isinstance(entry, dict) else ""


def config_problems(entries):
    """The exact shape Antonina's configuredModels() accepts from config.json.

    This is checked locally *before* publishing as well as through the installed
    CLI: `antonina agent model select` only prints the first model, so a pass
    there does not prove that later entries are usable at runtime.
    """
    problems = []
    seen = set()
    for index, entry in enumerate(entries):
        model = entry_model(entry)
        if not isinstance(model, str) or not MODEL_ID_RE.match(model):
            problems.append("models[%d] is not a valid Antonina model id: %r" % (index, model))
            continue
        if model in seen:
            problems.append("duplicate configured model: " + model)
        seen.add(model)
        if isinstance(entry, dict):
            if not isinstance(entry.get("comment"), str):
                problems.append("models[%d].comment must be a string" % index)
            variant = entry.get("variant")
            if variant is not None and (not isinstance(variant, str) or not VARIANT_RE.match(variant)):
                problems.append("models[%d].variant is invalid: %r" % (index, variant))
        elif isinstance(entry, str):
            problems.append("models[%d] must be an object with a string comment" % index)
        else:
            problems.append("models[%d] is neither a string nor an object" % index)
    return problems


def repair_entries(entries):
    """Normalize entries without ever changing which models are authorized."""
    repaired = []
    for entry in entries:
        if isinstance(entry, str):
            repaired.append({"model": entry, "comment": ""})
        elif isinstance(entry, dict):
            record = dict(entry)
            if not isinstance(record.get("comment"), str):
                record["comment"] = ""
            repaired.append(record)
        else:
            repaired.append(entry)
    return repaired


def service_env():
    """Use Antonina's authenticated v2 service, never a second CLI server."""
    env = dict(os.environ)
    root = COOLDOWNS.parent / "opencode-service"
    for variable, name in (("XDG_CONFIG_HOME", "config"),
                           ("XDG_DATA_HOME", "data"),
                           ("XDG_STATE_HOME", "state")):
        env[variable] = str(root / name)
    return env


def fetch_catalogue():
    override = os.environ.get("VICHE_OPENCODE_MODELS")
    if override:
        text = pathlib.Path(override).read_text()
    else:
        done = subprocess.run(["opencode", "models"], capture_output=True, text=True, timeout=90, env=service_env())
        if done.returncode != 0:
            raise RuntimeError("opencode models failed: " + done.stderr.strip()[:200])
        text = done.stdout
    ids = [line.strip() for line in text.splitlines() if re.match(r"^[A-Za-z0-9._-]+/[A-Za-z0-9._#:-]+$", line.strip())]
    if len(ids) < 10:
        raise RuntimeError("model catalogue implausibly small (%d); refusing to act on it" % len(ids))
    return sorted(set(ids))


def update_catalogue(ids, current):
    store = load(ROOT / "catalogue.json", {"models": {}})
    models = store.get("models", {})
    stamp = datetime.datetime.fromtimestamp(current, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    new_free = []
    for model in ids:
        entry = models.setdefault(model, {"first_seen": stamp})
        entry["last_seen"] = stamp
        entry["tier"] = TIER_NAMES[tier_of(model)]
        if entry["first_seen"] == stamp and store.get("models") and tier_of(model) == 0 and "fetched_at" in store:
            new_free.append(model)
    gone = sorted(m for m in models if m not in ids)
    store = {"fetched_at": stamp, "models": models, "gone": gone}
    atomic_write(ROOT / "catalogue.json", json.dumps(store, sort_keys=True, indent=1) + "\n")
    return models, new_free, gone


def probe_result(done):
    """Classify structured errors without persisting provider payloads or secrets."""
    errors, texts = [], []
    for line in done.stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        part = event.get("part", {})
        if event.get("type") == "error":
            err = event.get("error", {})
            data = err.get("data", {}) if isinstance(err, dict) else {}
            msg = str(data.get("message", "") if isinstance(data, dict) else "")
            msg += " " + str(err.get("message", "") if isinstance(err, dict) else "")
            msg += " " + str(part.get("message", "") if isinstance(part, dict) else "")
            low = msg.lower()
            if "variant unavailable" in low:
                kind = "required low variant unavailable"
            elif "deprecated" in low:
                kind = "model deprecated"
            elif "not included" in low or "isn't included" in low:
                kind = "model not included in plan"
            elif "unavailable" in low:
                kind = "model unavailable"
            elif "quota" in low or "rate limit" in low:
                kind = "quota or rate limit"
            else:
                kind = "provider error event"
            errors.append(kind)
        if event.get("type") == "text" and isinstance(part, dict) and isinstance(part.get("text"), str):
            texts.append(part["text"])
    if errors:
        return False, "; ".join(dict.fromkeys(errors))[:160]
    if done.returncode != 0:
        return False, "exit %d without classified provider event" % done.returncode
    if any(t.strip().upper() == "OK" for t in texts):
        return True, "answered OK"
    return False, "no usable answer"


def probe(model):
    prompt = "Reply with the single word OK and nothing else."
    try:
        done = subprocess.run(["opencode", "run", "-m", model + "#low", "--format", "json", prompt],
                              capture_output=True, text=True, timeout=PROBE_TIMEOUT, cwd="/tmp", env=service_env())
    except subprocess.TimeoutExpired as error:
        # A route may reject immediately while the CLI keeps retrying until the
        # deadline. Preserve classified structured errors in partial stdout;
        # never treat a partial OK as a completed probe.
        partial = error.stdout or ""
        if isinstance(partial, bytes):
            partial = partial.decode("utf-8", errors="replace")
        _, detail = probe_result(subprocess.CompletedProcess([], 1, partial, ""))
        if detail != "exit 1 without classified provider event":
            return False, detail
        return False, "timeout after %ds" % PROBE_TIMEOUT
    return probe_result(done)


def probe_age(probes, model, current):
    row = probes.get(model, {}) if isinstance(probes, dict) else {}
    at = row.get("at") if isinstance(row, dict) else None
    if isinstance(at, bool) or not isinstance(at, (int, float)):
        return float("inf")
    return current - at if 0 <= at <= current else float("inf")


def route_rejected(probes, model, current):
    if probe_age(probes, model, current) >= PROBE_HEALTH_EVIDENCE_SECONDS:
        return False
    row = probes.get(model, {})
    detail = row.get("detail")
    return row.get("ok") is False and isinstance(detail, str) and bool(
        set(detail.split("; ")) & ROUTE_REJECTIONS)


def run_probes(candidates, limit, current, configured=()):
    probes = load(ROOT / "probes.json", {})
    cooling, _ = cooldown_state(set(candidates), current)
    soft = soft_unhealthy(set(candidates), current)
    configured = set(configured)
    if not isinstance(probes, dict):
        probes = {}
    def age(m):
        return probe_age(probes, m, current)
    def due(m):
        return (age(m) >= (PROBE_HEALTH_EVIDENCE_SECONDS if m in configured
                           else PROBE_FRESH_SECONDS)
                or (m in soft and age(m) >= PROBE_DEGRADED_RETRY_SECONDS))
    stale = [m for m in candidates if tier_of(m) == 0
             and MODEL_ID_RE.fullmatch(m) and m not in cooling and due(m)]
    # First investigate active fleet failures, then re-establish evidence for
    # currently authorized routes, then discover newcomers. The existing
    # global probe limit remains unchanged; do not retry hard cooldowns.
    stale.sort(key=lambda m: (m not in soft, m not in configured, -age(m), m))
    ran = []
    for model in stale[:limit]:
        ok, detail = probe(model)
        probes[model] = {"ok": ok, "at": current, "detail": detail}
        ran.append(model)
    atomic_write(ROOT / "probes.json", json.dumps(probes, sort_keys=True, indent=1) + "\n")
    return probes, ran


def models_policy():
    data = load(ROOT / "model-policy.json", {})
    exclude = {}
    for item in data.get("exclude", []):
        if isinstance(item, dict) and item.get("model"):
            if int(item.get("until", 0)) > now():
                exclude[item["model"]] = item
    # Explicit operator retirement is the ONLY policy input that may remove a
    # configured model. It is not health evidence and has no expiry: a model
    # that permanently cannot serve the mandatory low variant stays out until
    # the operator reverses the decision. An entry without a model and a
    # recorded authorization is ignored.
    retire = {}
    for item in data.get("retire", []):
        if (isinstance(item, dict) and isinstance(item.get("model"), str)
                and str(item.get("reason", "")).strip()
                and str(item.get("authorized_by", "")).strip()):
            retire[item["model"]] = item
    return {"exclude": exclude,
            "prefer": [m for m in data.get("prefer", []) if isinstance(m, str)],
            "retire": retire}


def plan_order(cfg, catalogue_ids, probes, pol, current):
    problems = config_problems(repair_entries(cfg["models"]))
    if problems:
        raise SystemExit("Invalid authorized model config: " + "; ".join(problems))
    configured = [entry_model(e) for e in cfg["models"] if entry_model(e)]
    if not isinstance(probes, dict):
        probes = {}
    in_catalogue = set(catalogue_ids)
    wanted = {0: [], 1: [], 2: [], 3: []}
    dropped = []
    seen = set()
    retired = pol.get("retire", {})

    def consider(model, grandfathered):
        if model in seen:
            return
        seen.add(model)
        tier = tier_of(model)
        # An explicit operator retirement is the only thing that may remove a
        # configured model, and it also keeps the model from being re-added.
        if model in retired:
            dropped.append((model, "retired by explicit operator decision: "
                            + str(retired[model].get("reason", ""))))
            return
        # Authorization is durable. Discovery, failed probes, temporary policy
        # and capacity limits may never remove any configured model.
        if grandfathered:
            wanted[tier].append(model)
            return
        # Catalogue ids may carry : or # suffixes that Antonina's config
        # rejects outright. Never publish a config the runtime cannot load.
        if not MODEL_ID_RE.match(model):
            dropped.append((model, "not a valid Antonina config id"))
            return
        if model not in in_catalogue:
            dropped.append((model, "not in catalogue"))
            return
        if model in pol["exclude"]:
            dropped.append((model, "excluded by policy: " + str(pol["exclude"][model].get("reason", ""))))
            return
        if tier == 0:
            result = probes.get(model)
            age = probe_age(probes, model, current)
            if isinstance(result, dict) and result.get("ok") is False and age < PROBE_FRESH_SECONDS:
                dropped.append((model, "probe failed: " + str(result.get("detail", ""))))
                return
            if not isinstance(result, dict) or result.get("ok") is not True or age >= PROBE_FRESH_SECONDS:
                return  # unprobed or stale newcomers wait for their probe
        elif not grandfathered:
            return  # contributor/paid/luna models are only ever kept, never auto-added
        wanted[tier].append(model)

    for model in configured:
        consider(model, True)
    for model in catalogue_ids:
        if tier_of(model) == 0:
            consider(model, False)

    def rank(model):
        prefer = pol["prefer"]
        p = prefer.index(model) if model in prefer else len(prefer)
        c = configured.index(model) if model in configured else len(configured)
        return (model in pol["exclude"], route_rejected(probes, model, current), p, c, model)

    fallback = [m for tier in (1, 2, 3) for m in sorted(wanted[tier], key=rank)]
    # The size limit applies to additions, never existing authorization.
    existing_free = [m for m in wanted[0] if m in configured]
    additions = [m for m in wanted[0] if m not in configured]
    room = max(0, MAX_MODELS - len(existing_free) - len(fallback))
    final = sorted(existing_free + sorted(additions, key=rank)[:room], key=rank) + fallback
    if not final:
        raise SystemExit("plan would leave Antonina with no models; refusing")
    return configured, final, dropped


def violations(models):
    tiers = [tier_of(m) for m in models]
    return [(models[i], models[i + 1]) for i in range(len(models) - 1) if tiers[i] > tiers[i + 1]]


def apply_order(cfg, final, probes, dropped, current, retired=None):
    repaired = repair_entries(cfg["models"])
    problems = config_problems(repaired)
    if problems:
        raise SystemExit("Refusing to publish an invalid Antonina config: " + "; ".join(problems))
    existing = {entry_model(e): e for e in repaired}
    stamp = datetime.datetime.fromtimestamp(current, datetime.timezone.utc).strftime("%Y-%m-%d")
    new_entries = []
    for model in final:
        entry = existing.get(model)
        if entry is None:
            entry = {"model": model, "comment": "Ministry of Economy %s: free model, probe answered OK." % stamp}
        elif isinstance(entry, str):
            entry = {"model": entry, "comment": ""}
        new_entries.append({**entry, "variant": "low"})
    updated = dict(cfg)
    updated["models"] = new_entries
    if not set(existing).issubset(set(final) | set(retired or ())):
        raise SystemExit("Refusing to revoke an authorized model")
    # Validate a candidate outside the live configuration. A failed or hung
    # validator must never transiently publish a candidate or restore stale bytes.
    with tempfile.TemporaryDirectory(prefix=".model-candidate-", dir=CONFIG.parent) as scratch:
        candidate = pathlib.Path(scratch) / "antonina" / "config.json"
        atomic_write(candidate, json.dumps(updated, indent=2) + "\n")
        env = dict(os.environ, VICHE_ANTONINA_CONFIG=str(candidate),
                   XDG_CONFIG_HOME=scratch, ANTONINA_HOST_XDG_CONFIG_HOME=scratch)
        try:
            listed = subprocess.run(["antonina", "agent", "model", "select"],
                                    capture_output=True, text=True, timeout=60, env=env)
            ok = listed.returncode == 0 and final[0] in listed.stdout.splitlines()
        except (OSError, subprocess.TimeoutExpired):
            ok = False
        if not ok and os.environ.get("VICHE_ECONOMY_SKIP_VALIDATE") != "1":
            raise SystemExit("Antonina rejected candidate; live config untouched")
    with CONFIG.with_name(CONFIG.name + ".write.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if read_config() != cfg:
            raise SystemExit("Configuration changed during discovery; live config untouched")
        backup = CONFIG.with_name(CONFIG.name + ".bak-" + str(time.time_ns()))
        shutil.copy2(CONFIG, backup)
        atomic_write(CONFIG, json.dumps(updated, indent=2) + "\n")
    return str(backup)


def cooldown_state(models, current):
    """Hard cooldowns Antonina actually honours, plus entries it ignores.

    Antonina's model-cooldowns.js refuses files with the wrong reason, name,
    model id, size or an implausibly distant `until`. Counting one of those as
    a real cooldown would understate funding; counting a soft transient
    penalty as hard would misstate failover, because the runtime still uses
    softly penalised models in its last-resort lottery.
    """
    active = {}
    ignored = []
    if COOLDOWNS.is_dir():
        for path in sorted(COOLDOWNS.glob("*.json"))[:MAX_COOLDOWN_FILES]:
            data = load(path, {})
            model = data.get("model") if isinstance(data, dict) else None
            if not isinstance(model, str) or model not in models:
                continue
            reason = data.get("reason")
            until = data.get("until")
            why = None
            if not MODEL_ID_RE.match(model) or path.name != model.replace("/", "@") + ".json":
                why = "filename or model id mismatch"
            elif not isinstance(reason, str) or reason not in HARD_COOLDOWN_REASONS:
                why = "not a hard provider cooldown"
            elif isinstance(until, bool) or not isinstance(until, (int, float)):
                why = "until is not a number"
            elif not current < until <= current + MAX_PROVIDER_COOLDOWN_SECONDS + 60:
                why = "until outside the runtime bound"
            try:
                size = path.stat().st_size
            except OSError:
                size = None
            if size is None or size > 1024:
                why = "unreadable or oversized"
            if why:
                ignored.append({"model": model, "file": path.name, "why": why})
                continue
            active[model] = {"reason": reason, "until": int(until)}
    return active, ignored


def soft_unhealthy(models, current):
    """Fleet-wide soft signal from Antonina model-health observations.

    Two distinct agents failing unrecognisedly on one model within ten minutes
    put it in the runtime's last-resort lottery. It is health evidence, never
    a reason to revoke authorization or to change the funding ladder.
    """
    by_model = {}
    if MODEL_HEALTH.is_dir():
        events = [p for p in MODEL_HEALTH.glob("*.json") if MODEL_HEALTH_EVENT_RE.match(p.name)]
        for path in sorted(events, reverse=True)[:MAX_MODEL_HEALTH_EVENTS]:
            try:
                if path.stat().st_size > 1024:
                    continue
            except OSError:
                continue
            data = load(path, {})
            if not isinstance(data, dict):
                continue
            model = data.get("model")
            agent = data.get("agent_id")
            at = data.get("at")
            if not isinstance(model, str) or model not in models:
                continue
            if not isinstance(agent, str) or not agent:
                continue
            if isinstance(at, bool) or not isinstance(at, (int, float)):
                continue
            if not current - MODEL_HEALTH_WINDOW_SECONDS <= at <= current + 5:
                continue
            by_model.setdefault(model, set()).add(agent)
    return {m: sorted(agents) for m, agents in by_model.items()
            if len(agents) >= MODEL_HEALTH_DISTINCT_AGENTS}


def build_report(final, cfg_before, dropped, new_free, ran, changed, backup, current, catalogue_ids):
    cooling, ignored_cooldowns = cooldown_state(set(final), current)
    soft = soft_unhealthy(set(final), current)
    free = [m for m in final if tier_of(m) == 0]
    probes = load(ROOT / "probes.json", {})
    if not isinstance(probes, dict):
        probes = {}
    free_catalogue_eligible = [m for m in free if m in catalogue_ids and m not in cooling]
    rejected = [m for m in free_catalogue_eligible if route_rejected(probes, m, current)]
    free_available = [m for m in free_catalogue_eligible if m not in rejected]
    fallback_eligible = [m for m in final if tier_of(m) != 0 and m in catalogue_ids and m not in cooling]
    missing_fallback = [m for m in final if tier_of(m) != 0 and m not in catalogue_ids]
    returns = sorted(v["until"] for m, v in cooling.items() if m in free)
    failover_depth = len(free_available) + len(fallback_eligible)
    providers = sorted({m.split("/", 1)[0] for m in free_available})
    fresh_probes = [m for m in free_available
                    if probe_age(probes, m, current) < PROBE_HEALTH_EVIDENCE_SECONDS]
    recent_success = [m for m in fresh_probes
                      if probes[m].get("ok") is True and m not in soft]
    return {
        "at": datetime.datetime.fromtimestamp(current, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "order": [{"model": m, "tier": TIER_NAMES[tier_of(m)]} for m in final],
        "free_models": len(free),
        "free_missing_from_catalogue": [m for m in free if m not in catalogue_ids],
        "free_available_now": len(free_available),
        "free_catalogue_eligible_now": len(free_catalogue_eligible),
        "free_recent_route_rejections": rejected,
        "free_recently_probed_now": len(fresh_probes),
        "free_recent_successes": recent_success,
        "free_health_evidence_risk": ("high" if not recent_success else
                                      "elevated" if len(recent_success) == 1 else "none"),
        "free_health_evidence_window_seconds": PROBE_HEALTH_EVIDENCE_SECONDS,
        "free_health_evidence_note": "Recent successful probes without current soft degradation are evidence, not a guarantee; authorization and tier ordering are unchanged.",
        "fallback_eligible_now": len(fallback_eligible),
        "fallback_eligible_models": fallback_eligible,
        "fallback_missing_from_catalogue": missing_fallback,
        "model_eligibility_note": "Eligible free routes exclude recent explicit low-variant or route rejections. Unknown or stale evidence is not proof of health; authorization is unchanged.",
        "next_free_returns_at": returns[0] if (returns and not free_available) else None,
        "cooling": cooling,
        "cooldown_ignored": ignored_cooldowns,
        "soft_unhealthy": {m: {"agents": a} for m, a in sorted(soft.items())},
        "failover_depth_now": failover_depth,
        "free_providers_now": providers,
        "provider_concentration": len(providers) <= 1 and len(free_available) > 0,
        "runtime_failure_modes": RUNTIME_FAILURE_MODES,
        "changed": changed,
        "previous_order": cfg_before,
        "dropped": [{"model": m, "why": why} for m, why in dropped],
        "new_free_models_seen": new_free,
        "probes_run": ran,
        "backup": backup,
        "paid_before_free_violations": [list(v) for v in violations(final)],
        "funding_risk": "none" if len(free_available) >= 2 else ("high" if not free_available else "elevated"),
        "failover_risk": ("high" if failover_depth < 2 else
                          ("elevated" if len(providers) <= 1 else "none")),
    }


def noncanonical_refusal():
    """Reason string when a noncanonical invocation would touch live state, else None.

    Pure: reads module constants and the environment only. It performs no
    discovery and no writes, so callers (including tests) can check the gate
    safely before any refresh can publish a ladder.
    """
    canonical = (pathlib.Path(__file__).resolve().parent.parent == LIVE_TOWN
                 and STATE.resolve() == LIVE_STATE
                 and pathlib.Path(os.environ.get("VICHE_TOWN_ROOT", str(LIVE_TOWN))).resolve() == LIVE_TOWN)
    if canonical:
        return None
    fixture = all(os.environ.get(k) for k in (
        "VICHE_ANTONINA_CONFIG", "VICHE_ANTONINA_COOLDOWNS", "VICHE_OPENCODE_MODELS"))
    # Compare against BOTH the fixed production paths and the caller's
    # HOME-derived paths. An inherited real HOME or XDG_CONFIG_HOME must never
    # make the real ladder look like a scratch fixture (and a scratch HOME must
    # never hide a VICHE_ANTONINA_CONFIG that points at live).
    live_configs = (LIVE_CONFIG.resolve(),
                    (pathlib.Path.home() / ".config/antonina/config.json").resolve())
    live_cooldowns = (LIVE_COOLDOWNS.resolve(),
                      (pathlib.Path.home() / ".local/state/antonina/model-cooldowns").resolve())
    if (not fixture or CONFIG.resolve() in live_configs
            or COOLDOWNS.resolve() in live_cooldowns
            or STATE.resolve() == LIVE_STATE):
        return "noncanonical refresh skipped before discovery or writes"
    return None


def models_refresh(args):
    # Smoke tests and temporary checkouts must never probe or rewrite the
    # production Antonina service, even when inherited HOME is real.
    refusal = noncanonical_refusal()
    if refusal is not None:
        print("economy: " + refusal, file=sys.stderr)
        return 1
    current = now()
    ROOT.mkdir(parents=True, exist_ok=True)
    cfg = read_config()
    try:
        ids = fetch_catalogue()
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as error:
        atomic_write(ROOT / "report.json", json.dumps({"at": current, "error": str(error),
                     "note": "catalogue unavailable; model list left untouched"}, sort_keys=True) + "\n")
        print("economy: " + str(error), file=sys.stderr)
        return 1
    models, new_free, gone = update_catalogue(ids, current)
    pol = models_policy()
    free_candidates = [m for m in ids if tier_of(m) == 0
                       and m not in pol["exclude"] and m not in pol["retire"]]
    probes, ran = run_probes(free_candidates, args.probe_limit, current,
                              (entry_model(e) for e in cfg["models"]))
    before, final, dropped = plan_order(cfg, ids, probes, pol, current)
    repaired = repair_entries(cfg["models"])
    changed = (before != final or repaired != cfg["models"]
               or any(not isinstance(e, dict) or e.get("variant") != "low" for e in repaired))
    backup = None
    if changed and not args.no_apply:
        backup = apply_order(cfg, final, probes, dropped, current, pol.get("retire", {}))
    report = build_report(before if args.no_apply else final, before, dropped, new_free, ran, changed and not args.no_apply, backup, current, ids)
    if args.no_apply:
        report["proposed_order"] = final
    atomic_write(ROOT / "report.json", json.dumps(report, sort_keys=True, indent=1) + "\n")
    print(json.dumps({"changed": report["changed"], "free_available_now": report["free_available_now"],
                      "funding_risk": report["funding_risk"]}, sort_keys=True))
    return 0


def models_main(argv):
    parser = argparse.ArgumentParser(description="models economy instrument")
    sub = parser.add_subparsers(dest="command", required=True)
    refresh_p = sub.add_parser("refresh")
    refresh_p.add_argument("--probe-limit", type=int, default=3)
    refresh_p.add_argument("--no-apply", action="store_true")
    sub.add_parser("plan")
    sub.add_parser("check")
    sub.add_parser("report")
    args = parser.parse_args(argv)
    if args.command == "refresh":
        return models_refresh(args)
    if args.command == "check":
        entries = read_config()["models"]
        problems = config_problems(entries)
        if problems:
            for problem in problems:
                print("invalid Antonina config: " + problem)
            return 1
        bad = violations([entry_model(e) for e in entries])
        for first, second in bad:
            print("tier violation: %s (%s) is ahead of %s (%s)" % (
                first, TIER_NAMES[tier_of(first)], second, TIER_NAMES[tier_of(second)]))
        missing_low = [entry_model(e) for e in entries if not isinstance(e, dict) or e.get("variant") != "low"]
        for model in missing_low:
            print("low reasoning variant required: " + model)
        return 1 if bad or missing_low else 0
    if args.command == "plan":
        cfg = read_config()
        ids = fetch_catalogue()
        before, final, dropped = plan_order(cfg, ids, load(ROOT / "probes.json", {}), models_policy(), now())
        print(json.dumps({"before": before, "after": final,
                          "dropped": [{"model": m, "why": w} for m, w in dropped]}, indent=1))
        return 0
    if args.command == "report":
        print(json.dumps(load(ROOT / "report.json", {}), indent=1, sort_keys=True))
        return 0
    return 2

# Host resources
#!/usr/bin/env python3

TOWN = pathlib.Path(os.environ.get("VICHE_TOWN_ROOT", "/var/lib/lubko/wd/viche"))
SEATS = pathlib.Path(os.environ.get("VICHE_SEATS_ROOT", "/var/lib/lubko/wd/viche-seats"))
CGROUP = pathlib.Path(os.environ.get("VICHE_ECONOMY_CGROUP", "/sys/fs/cgroup"))
JANITOR = pathlib.Path(os.environ.get("VICHE_ECONOMY_JANITOR", str(TOWN / "government" / "janitor.sh")))
RANKS = ["ok", "watch", "short", "critical"]
GIB = 1024 ** 3
# Zero-yield pressure walks cannot free anything until quarantine grace
# expires; back off geometrically after this many unchanged attempts.
PRESSURE_BACKOFF_AFTER = 3
PRESSURE_BACKOFF_CAP = 6 * 3600
# Ordinary filesystem activity moves free bytes on nearly every sample, so a
# raw inequality can never accumulate a zero-yield streak. Treat sub-band
# changes as noise; only a real reclaim or loss resets the backoff.
PRESSURE_YIELD_TOLERANCE = 256 * 1024 ** 2


def pressure_retry_seconds(level, zero_yield):
    """Retry interval for destructive-walk pressure runs at a disk level."""
    base = 300 if level >= 3 else 900
    if zero_yield < PRESSURE_BACKOFF_AFTER:
        return base
    return min(PRESSURE_BACKOFF_CAP,
               base * 2 ** (zero_yield - PRESSURE_BACKOFF_AFTER + 1))
HISTORY_KEEP = 14 * 86400
SAMPLE_EVERY = 300
# Adjacent samples on this box are ~10 minutes apart while the allocator/checkpoint
# cycle frees and refills several GiB every ~13 minutes. A net-loss rate over one
# such short gap reads an oscillation dip as a sustained ~16 GiB/h drain and can
# produce a false "full in about 1 h". Rates are only taken between samples at
# least this far apart (Act 29 s.6 instrument accuracy).
MIN_RATE_SAMPLE_SECONDS = 1800
# Observed peak-to-trough free-space swing of that oscillation. A time-to-full is
# only credible when free space actually fell by more than one swing over the
# analysis window; otherwise there is no sustained drain to forecast.
OSCILLATION_SWING_GIB = 8.0
RECENT_SWING_GIB = 4.0  # half a swing, for the corroborating short window

DEFAULT_POLICY = {
    "disk_used_pct": [70, 80, 90],          # watch, short, critical
    "disk_hours_to_full": [168, 72, 24],    # watch, short, critical (shorter is worse)
    "inode_used_pct": [80, 90, 95],
    "memory_headroom_bytes": [3 * GIB, 2 * GIB, 1 * GIB],   # Act 13 floor is 2 GiB, critical 1 GiB
    "load_per_cpu": [1.5, 3.0, 6.0],
    "min_free_bytes_critical": 5 * GIB,
    "action_interval_seconds": 21600,
}




def stamp(epoch):
    return datetime.datetime.fromtimestamp(epoch, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")






def resources_policy():
    merged = dict(DEFAULT_POLICY)
    custom = load(ROOT / "resource-policy.json", {})
    if isinstance(custom, dict):
        for key, value in custom.items():
            if key in merged and type(value) == type(merged[key]):
                if isinstance(value, list) and len(value) != len(merged[key]):
                    continue
                merged[key] = value
    return merged


def rank_up(value, limits):
    """Rank of a 'higher is worse' value against [watch, short, critical]."""
    return sum(1 for limit in limits if value >= limit)


def rank_down(value, limits):
    """Rank of a 'lower is worse' value against [watch, short, critical]."""
    return sum(1 for limit in limits if value <= limit)


def worst(*ranks):
    return max(ranks) if ranks else 0


# ---- measurement ------------------------------------------------------------

def filesystems():
    override = os.environ.get("VICHE_ECONOMY_FS_OVERRIDE")
    if override:
        data = load(override, {})
        return {label: dict(values, mount=label) for label, values in data.items()}
    out = {}
    seen = {}
    for label, path in (("state", STATE), ("seats", SEATS), ("town", TOWN), ("home", HOME), ("tmp", pathlib.Path("/tmp"))):
        try:
            dev = os.stat(path).st_dev
            vfs = os.statvfs(path)
        except OSError:
            continue
        if dev in seen:
            out[seen[dev]].setdefault("also", []).append(label)
            continue
        seen[dev] = label
        used = (vfs.f_blocks - vfs.f_bfree) * vfs.f_frsize
        avail = vfs.f_bavail * vfs.f_frsize
        out[label] = {"mount": str(path), "total": vfs.f_blocks * vfs.f_frsize, "used": used, "avail": avail,
                      "files": vfs.f_files, "ffree": vfs.f_ffree}
    return out


def memory():
    try:
        maximum = (CGROUP / "memory.max").read_text().strip()
        if maximum == "max" or not maximum.isdigit():
            return {"status": "unknown", "note": "no cgroup memory limit"}
        stat = {}
        for line in (CGROUP / "memory.stat").read_text().splitlines():
            key, _, value = line.partition(" ")
            stat[key] = int(value) if value.strip().isdigit() else 0
        unreclaimable = sum(stat.get(k, 0) for k in ("anon", "slab", "kernel_stack", "sock"))
        events = {}
        try:
            for line in (CGROUP / "memory.events").read_text().splitlines():
                key, _, value = line.partition(" ")
                events[key] = int(value) if value.strip().isdigit() else 0
        except OSError:
            pass
        return {"max": int(maximum), "unreclaimable": unreclaimable, "headroom": int(maximum) - unreclaimable,
                "oom_kill": events.get("oom_kill", 0), "max_hits": events.get("max", 0)}
    except (OSError, ValueError):
        return {"status": "unknown", "note": "cgroup memory unreadable"}


def load_average():
    override = os.environ.get("VICHE_ECONOMY_LOAD_OVERRIDE")
    if override:
        try:
            data = json.loads(override)
            one, five, fifteen = (float(data[k]) for k in ("load1", "load5", "load15"))
        except (ValueError, TypeError, KeyError, json.JSONDecodeError):
            return {"status": "unknown"}
        cpus = int(data.get("cpus", os.cpu_count() or 1))
    else:
        try:
            one, five, fifteen = os.getloadavg()
        except OSError:
            return {"status": "unknown"}
        cpus = os.cpu_count() or 1
    return {"load1": round(one, 2), "load5": round(five, 2), "load15": round(fifteen, 2), "cpus": cpus,
            "per_cpu": round(five / cpus, 2)}


def cpu_counter():
    """Cgroup CPU usage, not load average; respect affinity and CPU quota."""
    try:
        fields = dict(line.split() for line in (CGROUP / "cpu.stat").read_text().splitlines())
        quota, period = (CGROUP / "cpu.max").read_text().split()
        cpus = float(len(os.sched_getaffinity(0)))
        effective = (CGROUP / "cpuset.cpus.effective").read_text().strip()
        if effective:
            count = sum(int(part.split("-")[-1]) - int(part.split("-")[0]) + 1
                        for part in effective.split(","))
            cpus = min(cpus, count)
        if quota != "max":
            cpus = min(cpus, int(quota) / int(period))
        st = CGROUP.stat()
        if cpus <= 0:
            return None
        return {"usage_usec": int(fields["usage_usec"]), "cpus": cpus,
                "identity": "%s:%s" % (st.st_dev, st.st_ino)}
    except (OSError, ValueError, KeyError, ZeroDivisionError, AttributeError):
        return None


def pressure():
    """Cgroup pressure-stall measurements; unavailable is not zero."""
    result = {}
    for resource in ("cpu", "memory", "io"):
        try:
            values = {}
            for line in (CGROUP / (resource + ".pressure")).read_text().splitlines():
                kind, *fields = line.split()
                fields = dict(field.split("=", 1) for field in fields)
                values[kind] = float(fields["avg60"])
            result[resource] = values
        except (OSError, ValueError, KeyError):
            result[resource] = None
    return result


def capacity_assessment(resources, counter, previous, current, pol):
    """Report potential resource waste separately from scarcity/safety status.

    A time-window delta is evidence, not a worker quota. Never fill memory
    for its own sake; prefer productive, bounded, independent work.
    """
    old = previous.get("capacity", {})
    before = old.get("cpu_sample") or {}
    elapsed = current - before.get("epoch", current)
    sample = dict(counter, epoch=current) if counter else None
    cpu = None
    if (sample and 60 <= elapsed <= 3600 and
            before.get("identity") == sample["identity"] and
            before.get("cpus") == sample["cpus"] and
            isinstance(before.get("usage_usec"), int)):
        delta = sample["usage_usec"] - before["usage_usec"]
        if 0 <= delta <= elapsed * 1e6 * sample["cpus"] * 1.05:
            cpu = min(sample["cpus"], delta / (elapsed * 1e6))
    mem = resources.get("memory", {})
    headroom = mem.get("headroom_gib")
    reserve = max(3.0, pol["memory_headroom_bytes"][0] / GIB)
    spare_mem = max(0.0, headroom - reserve) if isinstance(headroom, (int, float)) else None
    spare_cpu = sample["cpus"] - cpu if cpu is not None else None
    previous_oom = previous.get("resources", {}).get("memory", {}).get("oom_kills")
    oom = mem.get("oom_kills")
    new_oom = isinstance(previous_oom, int) and isinstance(oom, int) and oom > previous_oom
    funding = resources.get("model_funding", {})
    disks = [v for k, v in resources.items() if k.startswith("disk:")]
    disk_mode = ("unknown" if not disks else "blocked" if any(v["status"] == "critical" for v in disks)
                 else "disk-light-only" if any(v["status"] in ("short", "watch") for v in disks) else "normal")
    # Distinct resources constrain distinct workloads. This summary is
    # not an admission decision, an agent quota, or a global stop signal.
    reasons = []
    if disk_mode in ("blocked", "unknown"):
        reasons.append("disk safety or visibility")
    if mem.get("status") != "ok" or new_oom:
        reasons.append("memory safety or recent OOM")
    if resources.get("load", {}).get("status") in ("short", "critical"):
        reasons.append("load pressure")
    free = funding.get("free_available_now")
    fallback = funding.get("fallback_eligible_now")
    if not isinstance(free, int) or free < 1:
        reasons.append("free model availability")
    if reasons:
        status = "constrained"
    elif spare_cpu is None or spare_mem is None:
        status = "unmeasured"
    elif spare_cpu >= 1.0 and spare_mem >= 2.0 and cpu / sample["cpus"] <= .70:
        status = "underused"
    else:
        status = "no_clear_spare_capacity"
    cpu_state = ("unknown" if cpu is None else
                 "spare" if spare_cpu >= 1.0 and cpu / sample["cpus"] <= .70 else
                 "busy")
    if resources.get("load", {}).get("status") in ("short", "critical"):
        cpu_state = "contended"
    memory_state = ("unknown" if spare_mem is None else
                    "pressure" if new_oom or mem.get("status") != "ok" else
                    "spare" if spare_mem >= 2.0 else "limited")
    funding_state = ("available" if isinstance(free, int) and free > 0 else
                     "fallback_eligible" if isinstance(fallback, int) and fallback > 0 else
                     "unavailable" if isinstance(free, int) and free == 0 and fallback == 0 else
                     "unknown")
    stalls = pressure()
    dimensions = {"cpu": cpu_state, "memory": memory_state,
                  "disk": disk_mode, "model_funding": funding_state}
    signal = {"status": status, "dimensions": dimensions,
              "spare_cpu_band": int(spare_cpu) if spare_cpu is not None else None,
              "spare_memory_band": int(spare_mem // 2) if spare_mem is not None else None,
              "constraints": reasons}
    return {"status": status, "cpu_sample": sample, "window_seconds": elapsed if cpu is not None else None,
            "cpu_used_cores": round(cpu, 2) if cpu is not None else None,
            "cpu_spare_cores": round(spare_cpu, 2) if spare_cpu is not None else None,
            "memory_headroom_gib": headroom, "memory_reserve_gib": reserve,
            "memory_spare_gib": round(spare_mem, 2) if spare_mem is not None else None,
            "disk_mode": disk_mode, "constraints": reasons,
            "dimensions": dimensions, "pressure_avg60_pct": stalls,
            "recent_oom": new_oom, "dispatch_signal": signal,
            "interpretation": "Resource observations only. Each constraint is specific to the resource; the Executive determines workload allocation. Neither saturation nor free capacity implies a worker count."}


def growth_sizes(current, urgent):
    """Sizes of the Town-owned top-level directories, cached; du is slow on a big box."""
    cache = load(ROOT / "sizes.json", {})
    age = current - int(cache.get("at", 0))
    if age < (3600 if urgent else 21600) and cache.get("dirs"):
        return cache
    dirs = []
    skipped = []
    budget_end = time.time() + 150
    # A 24 GiB tree can exceed a fixed 60 s du under heavy load; scale with urgency
    # rather than silently dropping the largest consumer.
    per_child_timeout = 180 if urgent else 60
    for base in (STATE, SEATS):
        if not base.is_dir():
            continue
        try:
            children = sorted(p for p in base.iterdir() if p.is_dir() and not p.is_symlink())
        except OSError:
            continue
        for child in children:
            if time.time() > budget_end:
                skipped.append({"path": str(child), "kb": None, "reason": "budget"})
                continue
            try:
                done = subprocess.run(["du", "-sk", str(child)], capture_output=True, text=True,
                                      timeout=per_child_timeout)
                kb = int(done.stdout.split()[0])
            except subprocess.TimeoutExpired:
                skipped.append({"path": str(child), "kb": None, "reason": "timeout"})
                continue
            except (OSError, ValueError, IndexError):
                skipped.append({"path": str(child), "kb": None, "reason": "error"})
                continue
            dirs.append({"path": str(child), "kb": kb})
    dirs.sort(key=lambda d: -d["kb"])
    result = {"at": current, "dirs": dirs[:12], "skipped": skipped[:12],
              "total_kb": sum(d["kb"] for d in dirs)}
    atomic_write(ROOT / "sizes.json", json.dumps(result, sort_keys=True) + "\n")
    return result


# ---- history and forecast ---------------------------------------------------

def read_history(current):
    path = ROOT / "resource-history.jsonl"
    rows = []
    try:
        for line in path.read_text().splitlines():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict) and current - int(row.get("at", 0)) <= HISTORY_KEEP:
                rows.append(row)
    except OSError:
        pass
    return rows


def record_sample(rows, fs, mem, current):
    if rows and current - int(rows[-1].get("at", 0)) < SAMPLE_EVERY:
        return rows
    row = {"at": current, "fs": {label: {"avail": v["avail"]} for label, v in fs.items() if "avail" in v}}
    if "headroom" in mem:
        row["mem_headroom"] = mem["headroom"]
    rows = rows + [row]
    atomic_write(ROOT / "resource-history.jsonl", "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))
    return rows


def _net_loss_rates(rows, label):
    """Positive net-loss rates between samples at least MIN_RATE_SAMPLE_SECONDS apart.

    Each sample is compared with the most recent earlier sample far enough behind
    it (downsampling), so a ~13-minute oscillation cycle cannot by itself be read
    as a sustained drain. Reclaim jumps, where free space rises, are excluded.
    """
    rates = []
    ordered = sorted(rows, key=lambda r: int(r.get("at", 0)))
    for j, b in enumerate(ordered):
        tb = int(b["at"])
        for i in range(j - 1, -1, -1):
            span = tb - int(ordered[i]["at"])
            if span < MIN_RATE_SAMPLE_SECONDS:
                continue
            lost = int(ordered[i]["fs"][label]["avail"]) - int(b["fs"][label]["avail"])
            if lost > 0:
                rates.append(lost / (span / 3600.0))
            break
    return rates


def _robust_rate(rows, label):
    """Median positive downsampled net-loss rate, or None if not corroborated."""
    rates = _net_loss_rates(rows, label)
    if len(rates) >= 2:
        rate = statistics.median(rates)
        if rate > 0:
            return rate
    return None


def _window_rate(rows, label, avail_now, current, swing_gib):
    """Sustained net-loss rate, gated on a real swing-sized fall across the window."""
    then = min(rows, key=lambda r: int(r["at"]))
    hours = (current - int(then["at"])) / 3600.0
    net = int(then["fs"][label]["avail"]) - avail_now
    if hours <= 0 or net < swing_gib * GIB:
        return None
    rate = _robust_rate(rows, label)
    return rate if rate is not None else net / hours


def _rapid_rate(rows, label, avail_now, current):
    """Rate of a fresh multi-GiB fall that is still a new window low.

    The short-window detector must not wait hours of history to notice a real
    incident, but an oscillation dip recovers: when any recent sample had no
    more free space than today, today is not a new low and the drop is treated
    as oscillation rather than a sustained fall.
    """
    recent = [r for r in rows
              if 300 <= current - int(r.get("at", 0)) <= 2700 and label in r.get("fs", {})]
    if not recent:
        return None
    lookback = [r for r in rows
                if 0 < current - int(r.get("at", 0)) <= 7200 and label in r.get("fs", {})]
    if any(int(r["fs"][label]["avail"]) <= avail_now for r in lookback):
        return None
    rate = None
    for row in recent:
        age = current - int(row["at"])
        loss = int(row["fs"][label]["avail"]) - avail_now
        if loss >= GIB:
            candidate = loss / (age / 3600.0)
            rate = candidate if rate is None else max(rate, candidate)
    return rate


def forecast_hours(rows, label, avail_now, current):
    """Hours until full at a corroborated, oscillation-robust net-loss rate.

    A one-off reclaim leaves the oldest endpoint close to today's free space, so
    the naive endpoint rate inflates the forecast; a median of positive downsampled
    sub-window rates is used instead (Act 29 s.6). A short allocator/checkpoint
    oscillation frees and refills several GiB every ~13 minutes, so a forecast is
    emitted only when free space genuinely fell by more than one observed swing
    across the window; a shorter corroborating window is gated on half a swing.
    Status thresholds, the used_pct status and the min_free floor are unchanged.
    """
    candidates = []
    window = [r for r in rows if 7200 <= current - int(r.get("at", 0)) <= 86400 and label in r.get("fs", {})]
    if not window:
        window = [r for r in rows if 3600 <= current - int(r.get("at", 0)) <= 7200 and label in r.get("fs", {})]
    if window:
        for cutoff in (6 * 3600, None):
            subset = ([r for r in window if current - int(r.get("at", 0)) <= cutoff]
                      if cutoff is not None else window)
            if not subset:
                continue
            rate = _window_rate(subset, label, avail_now, current, OSCILLATION_SWING_GIB)
            if rate is not None and rate > 0:
                candidates.append(round(avail_now / rate, 1))
                break
    # Corroborate a fresh rapid fall without re-reading an oscillation dip.
    recent = [r for r in rows
              if MIN_RATE_SAMPLE_SECONDS <= current - int(r.get("at", 0)) <= 5400
              and label in r.get("fs", {})]
    if len(recent) >= 2:
        rate = _window_rate(recent + [{"at": current, "fs": {label: {"avail": avail_now}}}],
                            label, avail_now, current, RECENT_SWING_GIB)
        if rate is not None and rate > 0:
            candidates.append(round(avail_now / rate, 2))
    # A fresh, still-falling incident must not wait for hours of history, but an
    # oscillation dip that has recovered must not masquerade as one.
    rate = _rapid_rate(rows, label, avail_now, current)
    if rate is not None and rate > 0:
        candidates.append(round(avail_now / rate, 2))
    return round(min(candidates), 2) if candidates else None


# ---- evaluation -------------------------------------------------------------

def evaluate(pol, fs, mem, load_avg, funding, rows, current):
    resources = {}
    for label, v in fs.items():
        if "total" not in v:
            continue
        used = v.get("used")
        if used is None:
            used = v["total"] - v["avail"]
        pct = round(100.0 * used / max(used + v["avail"], 1), 1)
        hours = forecast_hours(rows, label, v["avail"], current)
        rank = rank_up(pct, pol["disk_used_pct"])
        if hours is not None:
            rank = worst(rank, rank_down(hours, pol["disk_hours_to_full"]))
        if v["avail"] < pol["min_free_bytes_critical"]:
            rank = 3
        inode_pct = None
        if v.get("files"):
            inode_pct = round(100.0 * (v["files"] - v.get("ffree", 0)) / v["files"], 1)
            rank = worst(rank, rank_up(inode_pct, pol["inode_used_pct"]))
        resources["disk:" + label] = {
            "status": RANKS[rank], "used_pct": pct, "avail_gib": round(v["avail"] / GIB, 1),
            "avail_bytes": v["avail"],
            "total_gib": round(v["total"] / GIB, 1), "inode_used_pct": inode_pct,
            "hours_to_full": hours, "mount": v.get("mount"), "also": v.get("also", [])}
    if "headroom" in mem:
        rank = rank_down(mem["headroom"], pol["memory_headroom_bytes"])
        resources["memory"] = {"status": RANKS[rank], "headroom_gib": round(mem["headroom"] / GIB, 2),
                               "oom_kills": mem["oom_kill"], "max_hits": mem["max_hits"]}
    else:
        resources["memory"] = {"status": "ok", "note": mem.get("note", "unmeasured")}
    if "per_cpu" in load_avg:
        resources["load"] = dict(load_avg, status=RANKS[rank_up(load_avg["per_cpu"], pol["load_per_cpu"])])
    risk = funding.get("funding_risk") if isinstance(funding, dict) else None
    resources["model_funding"] = {"status": {"none": "ok", "elevated": "watch", "high": "critical"}.get(risk, "ok"),
                                  "funding_risk": risk or "unknown",
                                  "free_available_now": (funding or {}).get("free_available_now"),
                                  "fallback_eligible_now": (funding or {}).get("fallback_eligible_now")}
    return resources


def overall(resources):
    return max((RANKS.index(r["status"]) for r in resources.values()), default=0)


# ---- action -----------------------------------------------------------------

def janitor_budget_seconds(mode):
    """Bounded, load-aware wall-clock budget for a Janitor mode.

    The whole-box inventory issues one `du -s -k` probe per top-level directory.
    A fixed short cap repeatedly killed that scan under load (2026-11-30: eight
    `inventory begin` lines with no matching `end`, inventory frozen for hours).
    Scale ONLY the inventory budget with the load this instrument already
    measures, with a hard ceiling so a stuck scan cannot own the box; every
    other mode keeps its original cap.
    """
    seconds = {"inventory": 120, "classify": 60, "archive-suite": 80,
               "reclaim-quarantined": 120, "reclaim-idle-caches": 90,
               "reclaim": 120, "quarantine": 90}.get(mode, 60)
    if mode != "inventory":
        return seconds
    measured = load_average()
    if measured.get("status") == "unknown":
        return seconds
    try:
        load1 = max(0.0, float(measured.get("load1", 0)))
        cpus = int(measured.get("cpus", 1)) or 1
    except (TypeError, ValueError):
        return seconds
    return max(120, min(900, int(120 * (1 + load1 / cpus))))


def janitor(mode, dry_run):
    if not JANITOR.is_file():
        return {"mode": mode, "ok": False, "detail": "janitor.sh not found"}
    # A single slow inventory must not consume the entire emergency window.
    seconds = janitor_budget_seconds(mode)
    command = ["timeout", "-k", "5", str(seconds), "/bin/sh", str(JANITOR), mode]
    if dry_run:
        command.append("--dry-run")
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=seconds+10)
    except (subprocess.TimeoutExpired, OSError):
        return {"mode": mode, "ok": False, "detail": "timeout or launch failure"}
    combined = done.stdout + "\n" + done.stderr
    deferred = "another janitor run holds" in combined or "deferred reason=" in combined
    last = (done.stdout.strip().splitlines() or [""])[-1][:200]
    return {"mode": mode, "ok": done.returncode == 0 and not deferred,
            "deferred": deferred, "detail": last or done.stderr.strip()[:200]}


def disk_level(resources):
    return max((RANKS.index(r["status"]) for k, r in resources.items() if k.startswith("disk:")), default=0)


ADMISSION_SCHEMA = "viche-disk-admission-v1"


def admission(pol, resources, need_bytes, kind="bulk"):
    """Pressure-gate a bulky allocation (checkout, build, seat) before it starts.

    Headroom-based, using the Economy disk policy: the requested allocation
    must fit on top of the minimum free reserve. The status rank is reported
    for the caller's record but does not by itself refuse a small allocation
    on a large disk; the measured reserve is the safety boundary. A caller
    that cannot measure the disk is refused (``disk-unmeasured``), never
    silently admitted.
    """
    disks = {k: v for k, v in resources.items()
             if k.startswith("disk:") and v.get("avail_bytes") is not None}
    reserve = int(pol["min_free_bytes_critical"])
    need = max(0, int(need_bytes))
    if not disks:
        return {"schema": ADMISSION_SCHEMA, "allowed": False, "kind": kind,
                "need_bytes": need, "reserve_bytes": reserve,
                "reason": "disk-unmeasured", "retry_after_s": 300}
    label, worst = min(disks.items(), key=lambda kv: kv[1]["avail_bytes"])
    avail = int(worst["avail_bytes"])
    required = reserve + need
    level = RANKS.index(worst["status"])
    allowed = avail >= required
    return {"schema": ADMISSION_SCHEMA, "allowed": allowed, "kind": kind,
            "disk": label.split(":", 1)[1], "need_bytes": need,
            "avail_bytes": avail, "reserve_bytes": reserve,
            "required_bytes": required, "used_pct": worst["used_pct"],
            "level": worst["status"],
            "reason": "ok" if allowed else "insufficient-headroom",
            "retry_after_s": 0 if allowed else pressure_retry_seconds(level, 0)}


def act(pol, resources, current, dry_run):
    """Fast pressure response, independently throttled slow inventory.

    Record attempts separately from completions. A busy Janitor is not a
    completed reclamation and never earns a multi-hour cooldown.
    """
    state_path = ROOT / "action-state.json"
    state = load(state_path, {})
    taken = []
    level = disk_level(resources)
    previous_level = RANKS.index(state.get("last_disk_level","ok")) if state.get("last_disk_level","ok") in RANKS else 0

    def step(mode, lane):
        result = janitor(mode, dry_run)
        result.update(at=stamp(current), level=RANKS[level], lane=lane)
        taken.append(result)
        return result["ok"]

    # Adaptive backoff for zero-yield pressure runs (approved P-1796618736-2fa7).
    # A destructive walk that frees nothing cannot free anything until the
    # quarantine grace expires, so repeating it every five minutes only burns
    # launches. Count consecutive attempts whose free space stayed within the
    # measurement band and grow the interval geometrically to a six-hour cap;
    # a real reclaim, a fresh loss or a higher disk level resets to the base.
    # The 8 GiB/critical escalation is untouched.
    avail = min((r.get("avail_bytes") for k, r in resources.items()
                 if k.startswith("disk:") and r.get("avail_bytes") is not None), default=None)
    zero_yield = int(state.get("pressure_zero_yield", 0))
    baseline_avail = state.get("last_pressure_avail")
    level_increased = level > previous_level
    if baseline_avail is None:
        # First observation in a streak: establish the baseline and count it.
        baseline_avail = avail
        yielded = False
    elif level_increased or (avail is not None and
                             abs(avail - baseline_avail) >= PRESSURE_YIELD_TOLERANCE):
        baseline_avail = avail
        yielded = True
    else:
        yielded = False
    if yielded:
        zero_yield = 0
    pressure_interval = pressure_retry_seconds(level, zero_yield)
    if level >= 2 and (level_increased or
            current-int(state.get("last_pressure_attempt",0)) >= pressure_interval):
        complete = True
        for mode in ("reclaim-quarantined","archive-suite","reclaim-idle-caches"):
            complete = step(mode,"pressure") and complete
        if not dry_run:
            state["last_pressure_attempt"] = current
            # Only a change beyond the measurement band is a yield or a fresh
            # loss; sub-band drift is another zero-yield run, not a reset.
            if not yielded:
                zero_yield += 1
            state["pressure_zero_yield"] = zero_yield
            state["last_pressure_avail"] = baseline_avail
            pressure_interval = pressure_retry_seconds(level, zero_yield)
            state["pressure_interval"] = pressure_interval
            for item in taken:
                if item.get("lane") == "pressure":
                    item["pressure_interval"] = pressure_interval
                    item["zero_yield"] = zero_yield
            if complete:
                state["last_pressure_complete"] = current

    # Inventory/classify remain useful, but they run AFTER pressure relief and
    # cannot delay its retry. Never quarantine based on a failed/stale scan.
    slow_interval = pol["action_interval_seconds"]
    slow_due = current-int(state.get("last_disk_action",0)) >= slow_interval
    retry_due = current-int(state.get("last_inventory_attempt",0)) >= 900
    if level >= 1 and slow_due and retry_due:
        complete = step("inventory","inventory")
        if complete:
            complete = step("classify","inventory")
        if complete and level >= 2:
            for mode in ("scratch-quarantine","quarantine","reclaim"):
                complete = step(mode,"inventory") and complete
        if not dry_run:
            state["last_inventory_attempt"] = current
            if complete:
                state["last_disk_action"] = current
    if not dry_run:
        state["last_disk_level"] = RANKS[level]
        atomic_write(state_path, json.dumps(state, sort_keys=True) + "\n")
        if taken:
            with open(ROOT / "actions.log", "a") as log:
                for item in taken:
                    log.write(json.dumps(item, sort_keys=True) + "\n")
    return taken


def needs_founder(resources, taken, previous):
    """One line per resource that is still short or critical after acting; the Founder is told what to do."""
    lines = []
    for key, r in sorted(resources.items()):
        if RANKS.index(r["status"]) < 2:
            continue
        if key.startswith("disk:"):
            persisted = previous.get(key, {}).get("status") in ("short", "critical")
            if r["status"] == "critical" or persisted:
                maintenance = ("after completed Janitor steps" if taken and all(a.get("ok") for a in taken)
                               else "with deferred or failed Janitor steps" if taken else "with no completed Janitor step this pass")
                lines.append("NEEDS-FOUNDER: disk %s is %s (%.1f%% used, %.1f GiB free%s) %s; "
                             "free space on this box or approve removing a named directory."
                             % (key.split(":", 1)[1], r["status"], r["used_pct"], r["avail_gib"],
                                "" if r["hours_to_full"] is None else ", full in about %.0f h" % r["hours_to_full"], maintenance))
        elif key == "memory" and r["status"] == "critical":
            lines.append("NEEDS-FOUNDER: memory headroom is %.2f GiB (critical, Act 13); more memory or fewer concurrent seats."
                         % r["headroom_gib"])
        elif key == "model_funding" and r["status"] == "critical":
            if (r.get("fallback_eligible_now") or 0) > 0:
                lines.append("NEEDS-FOUNDER: no free model is available now; previously authorized fallback models are eligible (invocation not verified).")
            else:
                lines.append("NEEDS-FOUNDER: no free model is available now and no eligible fallback is confirmed.")
    return lines


# ---- commands ---------------------------------------------------------------

def measure(current, record=True):
    pol = resources_policy()
    fs = filesystems()
    mem = memory()
    load_avg = load_average()
    funding = load(ROOT / "report.json", {})
    rows = read_history(current)
    if record:
        rows = record_sample(rows, fs, mem, current)
    resources = evaluate(pol, fs, mem, load_avg, funding, rows, current)
    return pol, resources


def resources_refresh(args):
    current = now()
    ROOT.mkdir(parents=True, exist_ok=True)
    previous_report = load(ROOT / "resources.json", {})
    previous = previous_report.get("resources", {})
    pol, resources = measure(current)
    taken = []
    initial = dict(previous_report, at=stamp(current), epoch=current,
                   overall=RANKS[overall(resources)], resources=resources,
                   actions_this_pass=[], action_state="measured-before-action",
                   needs_founder=needs_founder(resources, [], previous))
    atomic_write(ROOT / "resources.json", json.dumps(initial, sort_keys=True, indent=1) + "\n")
    if not args.no_act:
        taken = act(pol, resources, current, args.dry_run)
        if taken and not args.dry_run:
            # Re-measure: reclaiming may already have moved the numbers.
            pol, resources = measure(current)
    level = overall(resources)
    sizes = growth_sizes(current, level >= 2) if not os.environ.get("VICHE_ECONOMY_NO_DU") else {}
    report = {
        "at": stamp(now()), "epoch": now(), "overall": RANKS[level], "resources": resources,
        "actions_this_pass": taken, "action_state": "measured-after-action", "needs_founder": needs_founder(resources, taken, previous),
        "town_owned_largest": sizes.get("dirs", [])[:8], "town_owned_total_kb": sizes.get("total_kb"),
        "town_owned_unmeasured": sizes.get("skipped", [])[:8],
        "policy": pol,
        "capacity": capacity_assessment(resources, cpu_counter(), previous_report, now(), pol),
    }
    atomic_write(ROOT / "resources.json", json.dumps(report, sort_keys=True, indent=1) + "\n")
    summary = {"overall": report["overall"], "actions": len(taken), "needs_founder": len(report["needs_founder"])}
    print(json.dumps(summary, sort_keys=True))
    return 0


def resources_main(argv):
    parser = argparse.ArgumentParser(description="resources economy instrument")
    sub = parser.add_subparsers(dest="command", required=True)
    refresh_p = sub.add_parser("refresh")
    refresh_p.add_argument("--no-act", action="store_true")
    refresh_p.add_argument("--dry-run", action="store_true")
    sub.add_parser("measure")
    sub.add_parser("report")
    sub.add_parser("needs")
    admission_p = sub.add_parser("admission")
    admission_p.add_argument("--need-bytes", type=int, required=True)
    admission_p.add_argument("--kind", default="bulk")
    args = parser.parse_args(argv)
    if args.command == "refresh":
        return resources_refresh(args)
    if args.command == "measure":
        pol, resources = measure(now(), record=False)
        print(json.dumps({"overall": RANKS[overall(resources)], "resources": resources}, indent=1, sort_keys=True))
        return 0
    if args.command == "admission":
        pol, resources = measure(now(), record=False)
        result = admission(pol, resources, args.need_bytes, args.kind)
        print(json.dumps(result, sort_keys=True))
        return 0 if result["allowed"] else 75
    if args.command == "report":
        print(json.dumps(load(ROOT / "resources.json", {}), indent=1, sort_keys=True))
        return 0
    if args.command == "needs":
        for line in load(ROOT / "resources.json", {}).get("needs_founder", []):
            print(line)
        return 0
    return 2

def main(argv):
    if not argv or argv[0] not in ("models", "resources"):
        print("usage: economy.py models|resources COMMAND ...", file=sys.stderr)
        return 2
    return (models_main if argv[0] == "models" else resources_main)(argv[1:])

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
