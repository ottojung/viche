#!/usr/bin/env python3
"""Resource-availability instrument of the Ministry of Economy (Act 29 section 6).

Model funding is only one scarce resource. This script measures the others the
Town can run out of on its box (disk space, inodes, memory headroom, load), keeps
a short history so it can forecast *time to full* rather than only react to a
percentage, and ACTS early through the Janitor's own pipeline (Act 12) instead of
waiting for the Janitor's alert thresholds. It makes no model call.

It never deletes anything itself. Every reclamation step is a Janitor mode
(`janitor.sh inventory|classify|scratch-quarantine|quarantine|reclaim-idle-caches|
reclaim|reclaim-quarantined`), so the Janitor's invariants stay in force: evidence
before action (12.4), nothing under records/, government/, credentials or live
processes (12.5), quarantine before removal and `reclaim_enabled` (12.7).

Status per resource, worst first: critical > short > watch > ok.

  refresh [--no-act] [--dry-run]   measure, record, forecast, act, write the report
  measure                           print the measurement, change nothing
  report                            print the latest report
  needs                             print the NEEDS-FOUNDER lines of the latest report

Policy: state/economy/resource-policy.json (the Ministry may tune thresholds with
evidence; the defaults below are used for anything absent).

Environment
  VICHE_TOWN_ROOT, VICHE_SEATS_ROOT, VICHE_STATE_ROOT   as elsewhere
  VICHE_ECONOMY_NOW           epoch override (tests)
  VICHE_ECONOMY_FS_OVERRIDE   JSON {label:{total,avail,files,ffree}} (tests)
  VICHE_ECONOMY_LOAD_OVERRIDE JSON {load1,load5,load15,cpus?} load override (tests; keeps
                              the smoke suite hermetic under host load spikes)
  VICHE_ECONOMY_CGROUP        cgroup directory (default /sys/fs/cgroup)
  VICHE_ECONOMY_JANITOR       janitor script path (default $TOWN/government/janitor.sh)
"""
import argparse
import datetime
import json
import os
import pathlib
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

TOWN = pathlib.Path(os.environ.get("VICHE_TOWN_ROOT", "/var/lib/lubko/wd/viche"))
SEATS = pathlib.Path(os.environ.get("VICHE_SEATS_ROOT", "/var/lib/lubko/wd/viche-seats"))
STATE = pathlib.Path(os.environ.get("VICHE_STATE_ROOT", "/var/lib/lubko/wd/viche-state"))
ROOT = STATE / "economy"
HOME = pathlib.Path(os.environ.get("HOME", "/home/lubko"))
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


def now():
    return int(os.environ.get("VICHE_ECONOMY_NOW", time.time()))


def stamp(epoch):
    return datetime.datetime.fromtimestamp(epoch, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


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


def policy():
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
    pol = policy()
    fs = filesystems()
    mem = memory()
    load_avg = load_average()
    funding = load(ROOT / "report.json", {})
    rows = read_history(current)
    if record:
        rows = record_sample(rows, fs, mem, current)
    resources = evaluate(pol, fs, mem, load_avg, funding, rows, current)
    return pol, resources


def refresh(args):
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


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    refresh_p = sub.add_parser("refresh")
    refresh_p.add_argument("--no-act", action="store_true")
    refresh_p.add_argument("--dry-run", action="store_true")
    sub.add_parser("measure")
    sub.add_parser("report")
    sub.add_parser("needs")
    args = parser.parse_args(argv)
    if args.command == "refresh":
        return refresh(args)
    if args.command == "measure":
        pol, resources = measure(now(), record=False)
        print(json.dumps({"overall": RANKS[overall(resources)], "resources": resources}, indent=1, sort_keys=True))
        return 0
    if args.command == "report":
        print(json.dumps(load(ROOT / "resources.json", {}), indent=1, sort_keys=True))
        return 0
    if args.command == "needs":
        for line in load(ROOT / "resources.json", {}).get("needs_founder", []):
            print(line)
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
