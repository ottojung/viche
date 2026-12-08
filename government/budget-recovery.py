#!/usr/bin/env python3
"""Recover the GitHub-published minimum known knowledge-budget liability.

A quiescent checkpoint contains only accounting fields, not native sessions,
credentials, machine paths or private conversation data. Restoring a floor is
NOT proof that no additional spend occurred after capture. A recovered host
remains fail-closed for new dispatch until a complete durable accounting
protocol or independently verified reconciliation establishes that fact.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
import time

SPEC = importlib.util.spec_from_file_location("budget_tool",
    Path(__file__).resolve().with_name("knowledge-budget-tool.py"))
budget = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(budget)
SCHEMA = "viche-budget-recovery-floor-v1"
ROW_SCHEMA = "viche-knowledge-budget-reservation-v1"
MARKER = "recovery-unverified.json"
ID = re.compile(r"r[0-9]+-[A-Za-z0-9_-]+")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def charge_values(row):
    caps = row["caps"]
    require(budget.check_caps(caps, "caps")[0], "invalid reservation caps")
    source = row.get("usage") or {}
    require(isinstance(source, dict), "invalid usage record")
    values = {}
    for key in budget.CAP_KEYS:
        v = source.get(key, caps[key])
        require(type(v) in (int, float) and math.isfinite(v) and v >= 0,
                "invalid charged liability")
        values[key] = float(v) if key == "cpu_seconds" else int(v)
    return values


def project(path):
    require(path.is_file() and not path.is_symlink(), "invalid reservation file")
    raw = path.read_bytes()
    row = json.loads(raw)
    require(isinstance(row, dict) and row.get("schema") == ROW_SCHEMA,
            "invalid reservation schema")
    require(isinstance(row.get("id"), str) and ID.fullmatch(row["id"])
            and path.name == row["id"] + ".json", "invalid reservation identity")
    require(row.get("office") in budget.OFFICES, "unknown reservation office")
    if row.get("state") in ("rolled_back", "rejected"):
        return None
    require(row.get("state") == "closed",
            "checkpoint requires quiescent reservations; unresolved liability must not be omitted")
    require(type(row.get("created_at")) is int and row["created_at"] > 0
            and type(row.get("closed_at")) is int and row["closed_at"] >= row["created_at"],
            "invalid reservation timestamps")
    return {"schema": ROW_SCHEMA, "id": row["id"], "office": row["office"],
            "state": "closed", "created_at": row["created_at"], "closed_at": row["closed_at"],
            "caps": {k: row["caps"][k] for k in budget.CAP_KEYS},
            "usage": charge_values(row), "liability_retained": row.get("liability_retained") is True,
            "source_sha256": row.get("source_sha256") if row.get("recovered_floor") is True
                else hashlib.sha256(raw).hexdigest(),
            "recovered_floor": True}


def aggregate(resdir, now, window):
    value, counted, skipped = budget.charges(resdir, now, window)
    return {**value, "counted": counted, "skipped": skipped}


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".recovery-", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as stream:
            json.dump(obj, stream, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
        directory = os.open(path.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def validate(obj):
    require(isinstance(obj, dict) and obj.get("schema") == SCHEMA, "invalid checkpoint schema")
    require(set(obj) == {"schema", "captured_at", "window", "rows", "aggregate"},
            "unexpected checkpoint field")
    now, window = obj["captured_at"], obj["window"]
    require(type(now) is int and now > 0 and type(window) is int
            and 1 <= window <= budget.MAX_WINDOW, "invalid checkpoint clock/window")
    require(isinstance(obj["rows"], list), "invalid checkpoint rows")
    seen = set()
    with tempfile.TemporaryDirectory(prefix="viche-budget-floor-") as temp:
        folder = Path(temp)
        for row in obj["rows"]:
            require(isinstance(row, dict) and set(row) == {
                "schema", "id", "office", "state", "created_at", "closed_at", "caps",
                "usage", "liability_retained", "source_sha256", "recovered_floor"},
                "invalid checkpoint row shape")
            ident = row["id"]
            require(isinstance(ident, str) and ID.fullmatch(ident) and ident not in seen,
                    "duplicate or invalid checkpoint identity")
            require(row["schema"] == ROW_SCHEMA and row["state"] == "closed"
                    and row["office"] in budget.OFFICES and row["recovered_floor"] is True
                    and type(row["liability_retained"]) is bool, "invalid checkpoint row state")
            require(type(row["created_at"]) is int and type(row["closed_at"]) is int
                    and 0 < row["created_at"] <= row["closed_at"] <= now + 60,
                    "invalid checkpoint row time")
            require(isinstance(row["source_sha256"], str)
                    and re.fullmatch(r"[0-9a-f]{64}", row["source_sha256"]), "invalid source digest")
            require(set(row["caps"]) == set(budget.CAP_KEYS)
                    and set(row["usage"]) == set(budget.CAP_KEYS)
                    and charge_values(row) == row["usage"], "invalid checkpoint charge")
            seen.add(ident)
            write(folder / (ident + ".json"), row)
        require(aggregate(folder, now, window) == obj["aggregate"],
                "checkpoint aggregate does not reconcile")
    return obj


def capture(resdir, now, window):
    require(resdir.is_dir(), "reservation directory missing")
    rows = [r for f in sorted(resdir.glob("*.json")) if (r := project(f)) is not None]
    obj = {"schema": SCHEMA, "captured_at": now, "window": window,
           "rows": rows, "aggregate": aggregate(resdir, now, window)}
    return validate(obj)


def restore(checkpoint, root, now):
    # Caller holds the budget lock. Do not overwrite live or partially recovered
    # state. The marker is durable BEFORE the first recovered reservation.
    data = checkpoint.read_bytes()
    obj = validate(json.loads(data))
    require(now >= obj["captured_at"] - 60, "recovery clock predates checkpoint")
    resdir = root / "reservations"
    require(not resdir.is_symlink(), "unsafe reservation directory")
    resdir.mkdir(parents=True, exist_ok=True)
    marker = root / MARKER
    expected = {"schema": SCHEMA, "captured_at": obj["captured_at"],
                "checkpoint_sha256": hashlib.sha256(data).hexdigest(),
                "reason": "post-checkpoint exposure unknown; refuse new spend"}
    existing = list(resdir.glob("*.json"))
    if marker.exists():
        require(not marker.is_symlink() and json.loads(marker.read_bytes()) == expected,
                "existing recovery marker belongs to a different checkpoint")
        projected = {row["id"] + ".json": row for row in obj["rows"]}
        for path in existing:
            require(not path.is_symlink() and path.name in projected
                    and json.loads(path.read_bytes()) == projected[path.name],
                    "existing recovered reservation conflicts with checkpoint")
    elif existing:
        print("budget recovery: existing reservation state untouched")
        return
    else:
        write(marker, expected)
    for row in obj["rows"]:
        path = resdir / (row["id"] + ".json")
        if not path.exists():
            write(path, row)
    write(root / "aggregate.json", aggregate(resdir, now, obj["window"]))
    print(f"budget recovery: restored {len(obj['rows'])} known liability rows; new spend blocked")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=("capture", "restore", "verify"))
    ap.add_argument("path", type=Path)
    ap.add_argument("target", type=Path, nargs="?")
    ap.add_argument("--now", type=int, default=int(time.time()))
    ap.add_argument("--window", type=int, default=budget.MAX_WINDOW)
    args = ap.parse_args()
    try:
        if args.command == "capture":
            obj = capture(args.path, args.now, args.window)
            print(json.dumps(obj, sort_keys=True, separators=(",", ":")))
        elif args.command == "verify":
            obj = validate(json.loads(args.path.read_text()))
            print(f"budget recovery: {len(obj['rows'])} known liability rows reconcile")
        else:
            require(args.target is not None, "restore needs a destination")
            restore(args.path, args.target, args.now)
        return 0
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print("budget recovery: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
