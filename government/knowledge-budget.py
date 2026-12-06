#!/usr/bin/env python3
"""Conservative, durable dispatch reservations for Act 32 knowledge offices.

A reservation is a maximum liability, not a measurement of actual consumption.
No refunds are allowed without separately verified metering and reconciliation.
"""
import json
import os
import sqlite3
import sys
import time
from pathlib import Path

OFFICES = ("statistics", "foresight", "strategy", "spying")
DIMENSIONS = ("tokens", "cpu_seconds", "wall_seconds")


def positive_limits(value):
    if not isinstance(value, dict) or set(value) != set(DIMENSIONS):
        raise ValueError("missing resource dimensions")
    if any(type(value[k]) is not int or value[k] <= 0 for k in DIMENSIONS):
        raise ValueError("invalid resource ceiling")
    return value


def reserve(config_path, db_path, office, key):
    if office not in OFFICES or not key or len(key) > 128:
        raise ValueError("invalid reservation identity")
    cfg = json.loads(Path(config_path).read_text())
    if cfg.get("schema") != "viche-knowledge-budget-v1":
        raise ValueError("unapproved budget schema")
    if set(cfg.get("offices", {})) != set(OFFICES):
        raise ValueError("missing office budget")
    aggregate = positive_limits(cfg["aggregate"])
    limits = {name: positive_limits(cfg["offices"][name]["limit"]) for name in OFFICES}
    claims = {name: positive_limits(cfg["offices"][name]["per_dispatch"]) for name in OFFICES}
    now = int(time.time())
    if type(cfg.get("expires_at")) is not int or now >= cfg["expires_at"]:
        raise ValueError("budget expired")
    db = sqlite3.connect(db_path, timeout=15, isolation_level=None)
    try:
        db.execute("PRAGMA busy_timeout=15000")
        db.execute("PRAGMA synchronous=FULL")
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS reservations (key TEXT PRIMARY KEY, office TEXT NOT NULL, tokens INTEGER NOT NULL, cpu_seconds INTEGER NOT NULL, wall_seconds INTEGER NOT NULL)")
        if db.execute("SELECT 1 FROM reservations WHERE key=?", (key,)).fetchone():
            raise ValueError("duplicate reservation")
        for scope, cap in ((office, limits[office]), (None, aggregate)):
            where = "WHERE office=?" if scope else ""
            params = (scope,) if scope else ()
            sums = db.execute("SELECT COALESCE(SUM(tokens),0),COALESCE(SUM(cpu_seconds),0),COALESCE(SUM(wall_seconds),0) FROM reservations " + where, params).fetchone()
            if any(sums[i] + claims[office][dim] > cap[dim] for i, dim in enumerate(DIMENSIONS)):
                raise ValueError("resource budget exhausted")
        values = [claims[office][dim] for dim in DIMENSIONS]
        db.execute("INSERT INTO reservations VALUES (?,?,?,?,?)", (key, office, *values))
        db.execute("COMMIT")
    except BaseException:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    try:
        if len(sys.argv) != 5 or sys.argv[1] != "reserve":
            raise ValueError("usage: knowledge-budget.py reserve CONFIG DB OFFICE:KEY")
        office, sep, key = sys.argv[4].partition(":")
        if not sep:
            raise ValueError("missing key")
        reserve(sys.argv[2], sys.argv[3], office, key)
    except (OSError, ValueError, sqlite3.Error, KeyError, TypeError) as exc:
        print(f"knowledge budget denied: {exc}", file=sys.stderr)
        sys.exit(1)
