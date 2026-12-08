#!/usr/bin/env python3
"""Validate a self-directed Statistics Bureau inquiry, not a fixed metric list.

Questions and their methodologies are authored by the Bureau. This program
validates epistemic provenance and the life cycle of arbitrary inquiries;
it NEVER selects a question, computes predefined metrics, or declares value.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = "viche-statistics-inquiry-v1"
LEDGER = "records/statistics/inquiries/ledger.json"
STAGES = {"candidate", "investigating", "measured", "challenged", "retired"}
ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SHA = re.compile(r"^[0-9a-f]{64}$")


def text(obj, field, errors, required=True):
    val = obj.get(field)
    if required and (not isinstance(val, str) or not val.strip()):
        errors.append(f"{field}: meaningful text required")
    elif val is not None and not isinstance(val, str):
        errors.append(f"{field}: must be text")


def frozen_git_source(root, commit, name):
    """Read an exact historical blob reachable from the checked-out Git tree.

    No network, arbitrary refs, external archives, symlink resolution, or
    fallback from a changed current file. Full clones retain audit evidence.
    """
    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("invalid full commit ID")
    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args],
                                       stderr=subprocess.DEVNULL)
    if git("cat-file", "-t", commit).strip() != b"commit":
        raise ValueError("not a commit")
    git("merge-base", "--is-ancestor", commit, "HEAD")
    entry = git("ls-tree", "-z", "--full-tree", commit, "--", name)
    meta, actual = entry.rstrip(b"\0").split(b"\t", 1)
    mode, kind, oid = meta.split()
    if actual.decode("utf-8") != name or mode not in (b"100644", b"100755") or kind != b"blob":
        raise ValueError("not an exact regular file")
    return git("cat-file", "blob", oid.decode("ascii"))


def source(root, item, errors, index):
    if not isinstance(item, dict) or set(item) not in (
            {"path", "sha256"}, {"path", "sha256", "commit"}):
        errors.append(f"evidence[{index}]: use exact path and sha256, optionally a reachable historical commit")
        return
    name, digest = item["path"], item["sha256"]
    if not isinstance(name, str) or not name.startswith(("records/", "government/")):
        errors.append(f"evidence[{index}]: only frozen project source paths accepted")
        return
    if (name.startswith("records/statistics/inquiries/")
            or "\\" in name or ".." in Path(name).parts or Path(name).is_absolute()):
        errors.append(f"evidence[{index}]: own inquiry or unsafe path not primary evidence")
        return
    if not isinstance(digest, str) or not SHA.fullmatch(digest):
        errors.append(f"evidence[{index}]: invalid digest")
        return
    if "commit" in item:
        try:
            data = frozen_git_source(root, item["commit"], name)
        except (subprocess.CalledProcessError, OSError, ValueError, UnicodeError):
            errors.append(f"evidence[{index}]: historical source not reachable or missing")
            return
    else:
        path = root / name
        if (path.is_symlink() or not path.resolve().is_relative_to(root.resolve())
                or not path.is_file()):
            errors.append(f"evidence[{index}]: original source missing")
            return
        try:
            data = path.read_bytes()
        except OSError:
            errors.append(f"evidence[{index}]: original source missing")
            return
    if hashlib.sha256(data).hexdigest() != digest:
        errors.append(f"evidence[{index}]: source missing or changed after measurement")


def validate(path, root):
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError) as exc:
        return None, [f"invalid inquiry file: {type(exc).__name__}"]
    return validate_entry(obj, path.stem, root)


def validate_entry(obj, key, root):
    problems = []
    if not isinstance(obj, dict):
        return None, ["inquiry must be a JSON object"]
    if obj.get("schema") != SCHEMA:
        problems.append("unsupported inquiry schema")
    ident = obj.get("id")
    if not isinstance(ident, str) or not ID.fullmatch(ident) or key != ident:
        problems.append("id must match ledger key or slug filename")
    stage = obj.get("stage")
    if not isinstance(stage, str) or stage not in STAGES:
        problems.append("invalid inquiry stage")
        stage = None
    # The Bureau selects questions, decision relevance, and priorities freely.
    # This validator deliberately contains NO catalog or predefined metric names.
    for field in ("question", "why_now", "decision_use"):
        text(obj, field, problems)
    for field in ("method", "population", "missingness", "limitations",
                  "source_dependence", "negative_controls", "revisit_when"):
        text(obj, field, problems, required=False)
    evidence = obj.get("evidence", [])
    if not isinstance(evidence, list):
        problems.append("evidence must be an array")
        evidence = []
    for ix, item in enumerate(evidence):
        source(root, item, problems, ix)
    if stage in {"measured", "challenged"}:
        for field in ("method", "population", "missingness", "limitations",
                      "source_dependence", "negative_controls"):
            text(obj, field, problems)
        # The measured quantity can be a distribution, category, interval,
        # qualitative observation or any future schema: NO fixed metric menu.
        if "result" not in obj or obj["result"] is None:
            problems.append("measured claim requires a result")
        if not evidence:
            problems.append("measured claim requires at least one primary evidence root")
        if obj.get("independently_verified") is True:
            problems.append("self-declared independent verification is not authority")
    if stage == "retired":
        text(obj, "retirement_reason", problems)
        text(obj, "revisit_when", problems)
    return obj, problems


def read_ledger(root):
    path = root / LEDGER
    if not path.exists():
        return {}
    if path.is_symlink() or not path.is_file():
        raise ValueError("ledger must be a regular file")
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON key: " + key)
            result[key] = value
        return result
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    if not isinstance(data, dict):
        raise ValueError("inquiry ledger must map IDs to inquiry objects")
    return data


def collect(root):
    index = []
    problems = False
    try:
        entries = read_ledger(root)
    except (OSError, ValueError, UnicodeError) as exc:
        return [{"file": LEDGER, "errors": [str(exc)]}], True
    for key, obj in sorted(entries.items()):
        obj, errors = validate_entry(obj, key, root)
        if errors:
            problems = True
            index.append({"id": key, "errors": errors})
        else:
            index.append({k: obj[k] for k in ("id", "stage", "question", "why_now", "decision_use")})
    # Accept older worktree-local draft files during transition, but never
    # allow them to shadow or replace a canonical ledger entry.
    folder = root / "records/statistics/inquiries"
    for file in sorted(folder.glob("*.json")):
        if file.name == "ledger.json":
            continue
        if file.stem in entries:
            problems = True
            index.append({"file": file.name, "errors": ["duplicate ledger inquiry ID"]})
            continue
        obj, errors = validate(file, root)
        if errors:
            problems = True
            index.append({"file": file.name, "errors": errors})
        else:
            index.append({k: obj[k] for k in ("id", "stage", "question", "why_now", "decision_use")})
    return index, problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["check", "agenda", "show"])
    parser.add_argument("files", nargs="*")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    root = args.root.resolve()
    if args.command == "show":
        if len(args.files) != 1:
            parser.error("show requires exactly one inquiry ID")
        try:
            key = args.files[0]
            obj, errors = validate_entry(read_ledger(root)[key], key, root)
            if errors:
                raise ValueError("; ".join(errors))
        except (OSError, ValueError, KeyError) as exc:
            print(str(exc), file=sys.stderr)
            return 1
        print(json.dumps(obj, indent=2))
        return 0
    if args.command == "check":
        if len(args.files) != 1:
            parser.error("check requires exactly one inquiry file or ledger")
        file = Path(args.files[0]).resolve()
        if not file.is_relative_to(root / "records/statistics/inquiries"):
            print("inquiry must live in records/statistics/inquiries", file=sys.stderr)
            return 1
        if file == root / LEDGER:
            if not file.is_file():
                print("missing inquiry ledger", file=sys.stderr)
                return 1
            index, problems = collect(root)
            print(json.dumps({"count": len(index), "valid": not problems, "inquiries": index}))
            return 1 if problems else 0
        obj, problems = validate(file, root)
        for problem in problems:
            print(problem, file=sys.stderr)
        if problems:
            return 1
        print(json.dumps({"id": obj["id"], "stage": obj["stage"], "valid": True}))
        return 0
    index, problems = collect(root)
    print(json.dumps({"inquiries": index, "count": len(index)}, indent=2))
    return 1 if problems else 0


import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

STATE=Path(os.environ.get("VICHE_STATE_ROOT","/var/lib/lubko/wd/viche-state"))
TOWN=Path(os.environ.get("VICHE_TOWN_ROOT","/var/lib/lubko/wd/viche"))
SOURCES={
    "outcomes":STATE/"institutional-outcomes/latest.json",
    "resources":STATE/"economy/resources.json",
    "judiciary":STATE/"branches/judiciary-measurements.json",
}

def freeze(day):
    snapshot=STATE/"knowledge"/"statistics"/("snapshot-"+day+".json")
    if snapshot.exists():
        return json.loads(snapshot.read_text())
    entries={}
    for name,path in SOURCES.items():
        try:
            raw=path.read_bytes()
            entries[name]={"data":json.loads(raw),"source":
                "file:"+str(path)+"#sha256="+hashlib.sha256(raw).hexdigest()}
        except (OSError,ValueError) as exc:
            entries[name]={"missing":type(exc).__name__}
    data={"day":day,"entries":entries,"scope":"observations_only_not_verification"}
    snapshot.parent.mkdir(parents=True,exist_ok=True)
    tmp=snapshot.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
    os.replace(tmp,snapshot)
    return data

def gap_source(d):
    """Derived, frozen evidence of unavailability; NEVER a primary outcome."""
    path=STATE/"knowledge"/"statistics"/("snapshot-"+d["day"]+".json")
    try:
        raw=path.read_bytes()
    except OSError:
        return []
    return ["file:"+str(path)+"#sha256="+hashlib.sha256(raw).hexdigest()]

def report(d,kind):
    e=d["entries"]
    if kind=="outcomes":
        o=e["outcomes"].get("data",{})
        a=o.get("agents",{})
        g=o.get("git",{})
        b=o.get("board",{})
        lines=[
            "DIAGNOSTIC ONLY — not an adaptive Bureau measurement or verified value.",
            "UTC day: "+d["day"],
            "Snapshot at epoch: "+str(o.get("observed_at","unknown")),
            "Agent executions (24h): "+str(a.get("total","unknown")),
            "Main commits (24h): "+str(g.get("main_commits","unknown")),
            "Independently verified effect by this probe: "+str(o.get("delivery_verified_by_this_probe","unknown")),
            "Open board issues (first page only): "+str(b.get("open_first_page","unknown")),
            "Caveat: clean agent exits and merged commits are NOT verified useful outcomes.",
            "Caveat: board first page is NOT an exhaustive issue count.",
            "Judiciary measurement source: "+str(e["judiciary"].get("source","missing")),
        ]
        topic="statistics/outcomes"
        sources=[e[x]["source"] for x in ("outcomes","judiciary") if "source" in e[x]]
        if "source" not in e["outcomes"]:
            lines += [
                "Genuine outcome collector: UNAVAILABLE (not zero and not healthy).",
                "Missing source reason: "+str(e["outcomes"].get("missing","unknown")),
                "The frozen Statistics snapshot is derived missingness evidence only.",
            ]
            sources+=gap_source(d)
    else:
        r=e["resources"].get("data",{})
        lines=[
            "DIAGNOSTIC ONLY — not an adaptive Bureau measurement or verified value.",
            "UTC day: "+d["day"],
            "Resource overall: "+str(r.get("overall","unknown")),
            "Sample time: "+str(r.get("at","unknown")),
            "Resource statuses: "+json.dumps({k:v.get("status","unknown")
                    for k,v in r.get("resources",{}).items()},sort_keys=True),
            "Caveat: status thresholds are leading warnings, NOT outcome verification.",
        ]
        topic="statistics/resources"
        sources=[e["resources"]["source"]] if "source" in e["resources"] else []
        if not sources:
            lines += [
                "Resource collector: UNAVAILABLE (not zero and not healthy).",
                "Missing source reason: "+str(e["resources"].get("missing","unknown")),
                "The frozen Statistics snapshot is derived missingness evidence only.",
            ]
            sources=gap_source(d)
    return topic,"\n".join(lines),sources

def publish(d,kind,dry_run):
    topic,body,sources=report(d,kind)
    if not sources:
        raise RuntimeError("no observed sources for "+kind+"; refusing to fabricate")
    # A legacy diagnostic must never impersonate the adaptive institution.
    args=[sys.executable,str(TOWN/"government/post.py"),"publish",
          "--sender","telemetry","--topic",topic,"--kind","observation",
          "--subject","Auxiliary diagnostic "+kind.title()+" snapshot "+d["day"],
          "--body",body,"--condition","Legacy diagnostic ONLY, NOT a Bureau inquiry. Frozen UTC daily snapshot from named collectors; "
          "source digest identifies the exact input. Missingness and selection caveats are explicit.",
          "--key","statistics:"+kind+":"+d["day"]]
    for src in sources:
        args.extend(["--source",src])
    if dry_run:
        return {"topic":topic,"body":body,"sources":sources}
    result=subprocess.run(args,capture_output=True,text=True)
    if result.returncode:
        raise RuntimeError("statistics publication failed: "+result.stderr)
    return json.loads(result.stdout)

def report_main():
    p=argparse.ArgumentParser()
    p.add_argument("--dry-run",action="store_true")
    p.add_argument("--day",default=datetime.datetime.now(datetime.timezone.utc).date().isoformat())
    args=p.parse_args()
    if not args.dry_run:
        law=(TOWN/"government/LAWS.md").read_text()
        if "Institutional Knowledge and Communications Act (enacted " not in law:
            print("statistics-report: institution not enacted",file=sys.stderr)
            return 2
    d=freeze(args.day) if not args.dry_run else {"day":args.day,"entries":{}}
    if args.dry_run:
        d["entries"]={}
        for name,path in SOURCES.items():
            try:
                raw=path.read_bytes()
                d["entries"][name]={"data":json.loads(raw),"source":
                    "file:"+str(path)+"#sha256="+hashlib.sha256(raw).hexdigest()}
            except (OSError,ValueError) as exc:
                d["entries"][name]={"missing":type(exc).__name__}
    try:
        print(json.dumps({kind:publish(d,kind,args.dry_run)
                         for kind in ("outcomes","resources")},sort_keys=True))
    except RuntimeError as exc:
        print(str(exc),file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["report"]:
        del sys.argv[1]
        sys.exit(report_main())
    sys.exit(main())
