#!/usr/bin/env python3
"""Read the canonical terminal Act 30 ledger and reconcile local request views.

A terminal disposition records an answer or audit, not proof that an approved
external action was executed. Never reopen it by default after host loss.
The public checkpoint deliberately omits newly encountered private action text.
"""
import csv
import datetime as dt
import hashlib
import pathlib
import re
import sys

HEADER = ("id", "status", "requester", "addressee", "class", "created",
          "deadline", "source_sha256", "public_action")
TERMINAL = {"approved", "declined", "audited-upheld", "audited-reversed",
            "audited-concern", "withdrawn"}
ACTIVE = {"pending", "due", "proceeded"}
ID = re.compile(r"P-[A-Za-z0-9_-]+")
OFFICE = re.compile(r"[A-Za-z0-9_-]+")


def parse(raw):
    data = {}
    for line in raw.decode("utf-8").splitlines():
        key, sep, value = line.partition(":")
        if sep:
            data.setdefault(key, value.strip())
    return data


def validate(row):
    if not ID.fullmatch(row.get("id", "")):
        raise ValueError("invalid request identity")
    if row.get("status") not in ACTIVE | TERMINAL:
        raise ValueError("invalid request status: " + row["id"])
    for k in ("requester", "addressee"):
        if not OFFICE.fullmatch(row.get(k, "")):
            raise ValueError("invalid office in " + row["id"])
    if row.get("class") not in ("reversible", "irreversible"):
        raise ValueError("invalid request class")
    for k in ("created", "deadline"):
        dt.datetime.strptime(row[k], "%Y-%m-%dT%H:%M:%SZ")
    if row["created"] > row["deadline"]:
        raise ValueError("inverted request deadline")
    return row


def archive(town):
    path = town / "records/proceed/terminal.tsv"
    if not path.exists():
        return {}
    if not path.is_file() or path.is_symlink():
        raise ValueError("invalid terminal ledger path")
    result = {}
    with path.open(newline="", encoding="utf8") as f:
        reader = csv.DictReader(f, delimiter="\t")
        if tuple(reader.fieldnames or ()) != HEADER:
            raise ValueError("invalid terminal ledger schema")
        for row in reader:
            if None in row or any(v is None for v in row.values()):
                raise ValueError("malformed terminal ledger row")
            validate(row)
            if (row["id"] in result or row["status"] not in TERMINAL or
                    not re.fullmatch(r"[0-9a-f]{64}", row["source_sha256"])):
                raise ValueError("invalid terminal disposition: " + row["id"])
            result[row["id"]] = row
    return result


def merged(town, state):
    terminal = archive(town)
    result = {k: dict(v, action=v["public_action"] or
                      "[terminal history; nonpublic action omitted]") for k, v in terminal.items()}
    for folder in (town / "records/proceed", state / "proceed"):
        for path in sorted(folder.glob("P-*.txt")):
            if path.is_symlink():
                raise ValueError("symlink request record")
            row = validate(parse(path.read_bytes()))
            if path.stem != row["id"]:
                raise ValueError("request path identity mismatch")
            old = terminal.get(row["id"])
            if old:
                if any(row[k] != old[k] for k in ("requester", "addressee",
                        "class", "created", "deadline")):
                    raise ValueError("request identity conflicts with terminal ledger")
                if row["status"] != old["status"]:
                    if folder == state / "proceed":
                        raise ValueError("local request conflicts with terminal disposition: " + row["id"])
                    continue
            result[row["id"]] = row
    return terminal, result


def main():
    if len(sys.argv) not in (4, 5):
        raise ValueError("usage: proceed-ledger.py list|ids|verify TOWN STATE [STATUS]")
    cmd, town, state = sys.argv[1:4]
    terminal, rows = merged(pathlib.Path(town), pathlib.Path(state))
    if cmd == "verify":
        print(f"Act 30 terminal ledger: {len(terminal)} dispositions, {len(rows)} merged requests")
    elif cmd == "ids":
        print("\n".join(sorted(terminal)))
    elif cmd == "list":
        which = sys.argv[4] if len(sys.argv) == 5 else "all"
        for row in sorted(rows.values(), key=lambda r: r["id"]):
            if which == "all" or row["status"] == which:
                fields = (row["id"], row["status"], row["requester"] + ">" + row["addressee"],
                          row["class"], row["deadline"], row.get("action", ""))
                print("\t".join(v.replace("\t", " ").replace("\n", " ") for v in fields))
    else:
        raise ValueError("unknown command")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError) as exc:
        print("proceed ledger: " + str(exc), file=sys.stderr)
        sys.exit(1)
