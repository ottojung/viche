#!/usr/bin/env python3
"""Act 35 §2(1): reconcile institution registries against activation records.

The Executive reconciles ``government/seats.tsv`` and
``government/branch-officers.tsv`` against ``records/knowledge/activation.json``
at least once a day, records the comparison in a dated machine-readable
artifact in the state directory, and reports any discrepancy in the digest.

This is observation and reporting only (Act 35 §8(2)); it is not a gate and it
changes no institution's authority. A body named in a current activation record
is an institution even when its registry row is missing or stale: the registry
is evidence, not the definition of authority.

Usage: institution-registry-reconcile.py [--now EPOCH] [--print]
  --print   write the JSON result to stdout for the daily digest.
Exit status is 0 when the comparison was produced (with or without
discrepancies); unreadable sources are reported as errors, never as clean.
"""
import argparse
import datetime
import json
import os
import pathlib
import sys
import tempfile
import time

TOWN = pathlib.Path(os.environ.get("VICHE_TOWN_ROOT", "/var/lib/lubko/wd/viche"))
STATE = pathlib.Path(os.environ.get("VICHE_STATE_ROOT", "/var/lib/lubko/wd/viche-state"))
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


def reconcile():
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
    directory = STATE / "executive/registry-reconciliation"
    directory.mkdir(parents=True, exist_ok=True)
    day = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    path = directory / (day + ".json")
    fd, tmp = tempfile.mkstemp(dir=str(directory), prefix=".reconcile-")
    try:
        with os.fdopen(fd, "w") as handle:
            json.dump(result, handle, indent=2, sort_keys=True)
            handle.write("\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--now", type=int, default=None,
                        help="reference epoch (accepted for deterministic callers)")
    parser.add_argument("--print", dest="emit", action="store_true",
                        help="write the JSON result to stdout")
    args = parser.parse_args(argv)
    del args.now  # all comparisons are against current durable records
    result = reconcile()
    result["artifact"] = str(write_artifact(result))
    if args.emit:
        json.dump(result, sys.stdout, indent=2, sort_keys=True)
        sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
