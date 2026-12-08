#!/usr/bin/env python3
"""Read the canonical terminal Act 30 ledger and reconcile local request views.

A terminal disposition records an answer or audit, not proof that an approved
external action was executed. Never reopen it by default after host loss.
The public checkpoint deliberately omits newly encountered private action text.
"""
import csv
import fcntl
import os
import secrets
import tempfile
import time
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
            previous = result.get(row["id"])
            if previous and any(previous[k] != row[k] for k in
                               ("requester", "addressee", "class", "created", "deadline")):
                raise ValueError("local request conflicts with prior identity: " + row["id"])
            result[row["id"]] = row
    return terminal, result


def iso(epoch):
    return dt.datetime.fromtimestamp(epoch, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def one_line(parts):
    return " ".join(" ".join(parts).replace("\t", " ").replace("\r", " ").splitlines())


def atomic_write(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".request-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
        fd = os.open(path.parent, os.O_DIRECTORY)
        try: os.fsync(fd)
        finally: os.close(fd)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)


def locate(town, state, ident):
    if not ID.fullmatch(ident):
        raise ValueError("invalid request identity")
    for directory in (state / "proceed", town / "records/proceed"):
        path = directory / (ident + ".txt")
        if path.is_symlink():
            raise ValueError("symlink request record")
        if path.is_file():
            return path
    raise ValueError("no such request: " + ident)


def change(town, state, row, status, key, note, now):
    ident = row["id"]
    source = locate(town, state, ident)
    raw = source.read_text(encoding="utf-8")
    if parse(raw.encode()) != row:
        raise ValueError("request changed during transaction")
    updated, count = re.subn(r"(?m)^status: .*$", "status: " + status, raw)
    if count != 1:
        raise ValueError("ambiguous request status")
    updated = updated.rstrip("\n") + "\n" + key + ": " + note + "\n" + key + "-at: " + iso(now) + "\n"
    atomic_write(state / "proceed" / (ident + ".txt"), updated.encode())


def brief(town, rows, office, now):
    if not OFFICE.fullmatch(office):
        raise ValueError("invalid office")
    may, waiting, audit = [], [], []
    for row in sorted(rows.values(), key=lambda r:r["id"]):
        line = f'{row["id"]} | {row["requester"]} -> {row["addressee"]} | deadline {row["deadline"]} | {row.get("action","")}'
        if row["status"] in {"pending", "due"}:
            if row["requester"] == office and row["class"] == "reversible" and row["deadline"] <= iso(now):
                may.append(line)
            elif row["addressee"] == office:
                waiting.append(line + " [class " + row["class"] + "]")
        elif row["status"] == "proceeded" and office in {row["addressee"], "judiciary"}:
            audit.append(line + " | proceeded: " + row.get("proceed-note",""))
    if not (may or waiting or audit):
        return
    print("=== PROCEED-BY-DEFAULT LEDGER (state/proceed/ with legacy records/proceed/ fallback; Act 30) ===")
    if may:
        print("DEADLINE PASSED, NO ANSWER: you may now proceed on these reversible requests. Do the work, then run")
        print(f"python3 government/proceed-ledger.py proceed {town} ID NOTE   (do not wait any longer):")
        print(*may,sep="\n")
    if waiting:
        print("WAITING ON YOU: answer before the deadline, or the requester proceeds without you and you audit afterwards")
        print(f"(python3 government/proceed-ledger.py answer {town} ID approved|declined NOTE):")
        print(*waiting,sep="\n")
    if audit:
        print("PROCEEDED BY DEFAULT, AWAITING YOUR AFTER-THE-FACT AUDIT")
        print(f"(python3 government/proceed-ledger.py audit {town} ID upheld|reversed|concern NOTE):")
        print(*audit,sep="\n")
    print("=== END PROCEED-BY-DEFAULT LEDGER ===")


def checkpoint(town, state, terminal, rows):
    # Publish only the terminal identity, disposition and source hash.
    # New private notes and action text are never exported by this command.
    result = dict(terminal)
    for ident, row in rows.items():
        if ident in result or row["status"] not in TERMINAL:
            continue
        raw = locate(town,state,ident).read_bytes()
        if parse(raw) != row: raise ValueError("request changed during checkpoint")
        result[ident] = {**{k:row[k] for k in HEADER[:-2]},
                         "source_sha256":hashlib.sha256(raw).hexdigest(),
                         "public_action":"[terminal history; nonpublic action omitted]"}
    writer = csv.DictWriter(sys.stdout,fieldnames=HEADER,delimiter="\t",lineterminator="\n")
    writer.writeheader()
    for ident in sorted(result): writer.writerow(result[ident])
    print(f"checkpoint: {len(result)} terminal; {sum(r['status'] in ACTIVE for r in rows.values())} active NOT captured",file=sys.stderr)


def execute(cmd, town, state, args):
    now = int(time.time())
    terminal, rows = merged(town,state)
    if cmd == "verify":
        print(f"Act 30 terminal ledger: {len(terminal)} dispositions, {len(rows)} merged requests")
    elif cmd == "ids":
        print("\n".join(sorted(terminal)))
    elif cmd == "list":
        which = args[0] if args else "all"
        if len(args)>1 or which not in ACTIVE | TERMINAL | {"all"}: raise ValueError("invalid list filter")
        for row in sorted(rows.values(), key=lambda r: r["id"]):
            if which == "all" or row["status"] == which:
                fields = (row["id"], row["status"], row["requester"] + ">" + row["addressee"],
                          row["class"], row["deadline"], row.get("action", ""))
                print("\t".join(v.replace("\t", " ").replace("\n", " ") for v in fields))
    elif cmd == "brief" and len(args)==1:
        brief(town, rows, args[0], now)
    elif cmd == "checkpoint" and not args:
        checkpoint(town,state,terminal,rows)
    elif cmd == "request" and len(args)>=5:
        requester,addressee,hours,kind = args[:4]
        action = one_line(args[4:])
        if not hours.isascii() or not hours.isdigit() or not 1<=int(hours)<=72 or not action.strip():
            raise ValueError("request requires action and 1–72 hours")
        while True:
            ident = f"P-{now}-{secrets.token_hex(4)}"
            if ident not in rows: break
        row = validate(dict(id=ident,status="pending",requester=requester,addressee=addressee,
                            **{"class":kind},created=iso(now),deadline=iso(now+int(hours)*3600),action=action))
        atomic_write(state / "proceed" / (ident+".txt"), "".join(f"{k}: {v}\n" for k,v in row.items()).encode())
        print(ident)
    elif cmd == "sweep" and not args:
        for ident,row in rows.items():
            if ident not in terminal and row["status"]=="pending" and row["deadline"]<=iso(now):
                change(town,state,row,"due","due-note","deadline passed without an answer",now)
    elif cmd in {"answer","proceed","audit"} and len(args)>=2:
        ident = args[0]
        if not ID.fullmatch(ident) or ident not in rows:
            raise ValueError("invalid or unknown request")
        if ident in terminal: raise ValueError("canonical terminal disposition; refusing replay")
        row = rows[ident]
        status = row["status"]
        if cmd == "proceed":
            if row["class"]!="reversible":
                print("Irreversible requests never proceed by default",file=sys.stderr); return 3
            if status=="approved": return 0
            if status not in {"pending","due"} or row["deadline"]>iso(now):
                raise ValueError("request cannot proceed before deadline or after disposition")
            change(town,state,row,"proceeded","proceed-note",one_line(args[1:]),now)
        elif cmd == "answer" and len(args)>=3 and args[1] in {"approved","declined"} and status in {"pending","due"}:
            change(town,state,row,args[1],"answer",one_line(args[2:]),now)
        elif cmd == "audit" and len(args)>=3 and args[1] in {"upheld","reversed","concern"} and status=="proceeded":
            change(town,state,row,"audited-"+args[1],"audit-note",one_line(args[2:]),now)
        else: raise ValueError("invalid request transition")
    else:
        raise ValueError("invalid command or arguments")
    return 0


def main():
    if len(sys.argv)<3:
        raise ValueError("usage: proceed-ledger.py COMMAND TOWN [ARGS]")
    cmd,town,*args=sys.argv[1:]
    town=pathlib.Path(town)
    state=pathlib.Path(os.environ.get("VICHE_STATE_ROOT","/var/lib/lubko/wd/viche-state"))
    # Preserve explicit state argument for the historical reader API.
    if cmd in {"verify","ids"} and len(args)==1:
        state=pathlib.Path(args.pop(0))
    if cmd=="list" and args and args[0] not in ACTIVE | TERMINAL | {"all"}:
        state=pathlib.Path(args.pop(0))
    if cmd in {"list","brief","ids","verify","checkpoint"} and not (state/"proceed").exists():
        return execute(cmd,town,state,args)
    directory=state/"proceed"
    directory.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (directory/".lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        return execute(cmd,town,state,args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError) as exc:
        print("proceed ledger: " + str(exc), file=sys.stderr)
        sys.exit(1)
