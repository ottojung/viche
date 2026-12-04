"""One source of truth for short, executable role onboarding."""
from pathlib import Path
import json
import os
import subprocess

from .. import assignment, config, focus, state, support
from . import knowledge

P = "PYTHONPATH=/var/lib/lubko/wd/viche python3 -m missions.pnp."
CLI = "pnp-research"
ROLES = {
    "general": ("Own the exact leased theorem; explore promising routes, reuse knowledge and share concrete results.",
        "Use the existing checked corpus before inventing a proof. For compatible graph constructions run pnp-research certificate --output Candidate.lean from the bound workspace. If complete and reasonably confident, submit immediately through the normal pipeline; verification runs concurrently. Preserve your results when focus changes."),
    "integrator": ("Own the proof dependency graph and eventual exact submission, not another independent full-theorem search.",
        "Request exact missing types, assign through Executive, reuse checked bodies. When the root is complete, assemble --candidate and submit immediately."),
    "specialist": ("Solve the assigned distinct approach or exact obligation, not every part of the theorem.",
        "Publish a checked helper or a precise counterexample; do not duplicate another worker's assigned node."),
    "knowledge": ("Make mathematical results cumulative across attempts.",
        "Search exact sources; promote findings into typed knowledge objects and link their dependencies. A worker report is not a kernel receipt."),
    "methods": ("Find new reusable mathematical arguments applicable to the focus.",
        "Look for reductions, transferable techniques, finite witnesses and false premises. Deliver concrete evidence to the focus workers."),
    "method": ("Prove a reusable theorem for a family, independently of any desk lease.",
        "Use a cached public revision and exact mathematical hypotheses; test multiple applications. Record checked lemmas and failed generalizations."),
    "tool": ("Turn mathematical techniques into reusable proof-generating software.",
        "Use the existing star/circuit search and corpus tools. Benchmark holdout families, independently audit certificates, and statically validate exact Lean output. Kernel verification requires a live bound assignment. Work in your own workspace."),
    "flow": ("Eliminate measurable bottlenecks in actual proof production.",
        "Use adoption evidence, queue latency and outcomes; propose concrete corrections rather than reports or extra gates."),
    "portfolio": ("Choose the best focus using actual remaining mathematical work and expected yield.",
        "Compare actual generator readiness and runtime, exact checked/ready/blocked obligations, compatible techniques, and fresh competing PR counts. A ready candidate goes to the publisher; prefer focus on a small number of unresolved, complementary obligations. Use the existing portfolio switch if justified."),
    "lease-evaluation": ("Evaluate whether to continue or release a live lease.",
        "Use concrete remaining dependencies and competing opportunities, including the eligible checked proof stock and its advertised points. Compare likely remaining slot time against immediate checked work. Age alone, temporary compile contention or raw family scores do not justify release. Preserve reusable knowledge."),
    "transport": ("Improve local managed proof generation and verification throughput.",
        "Measure bounded billy-dev CPU/memory use and managed compiler queue outcomes; do not use out-of-host compute."),
    "adapter": ("Automate application of checked proof families to new statements.",
        "Prefer exact source transformations, validate final statements, and test independent holdouts."),
    "benchmark": ("Measure mathematical throughput, verified outputs and resource use.",
        "Do not substitute invocation counts for checked proof output or credited results."),
}
BOUND = {"general", "integrator", "specialist"}
DECISIONS = {"portfolio", "lease-evaluation"}
METHOD = {"method", "tool", "adapter", "benchmark"}

def role_for(label, general=False):
    return "general" if general else "integrator" if label and "integrat" in label.lower() else "specialist"

def guide(role):
    if role not in ROLES:
        raise ValueError("unknown role")
    purpose, guidance = ROLES[role]
    lines = [f"YOUR ROLE: {role}. {purpose}",
             "FIRST: run ~/.local/bin/pnp-research start --role " + role +
             " (a small current work packet, not a documentation reading task).",
             guidance,
              "CONCRETE CIRCUIT-SIZE STEPS (statement `∀ t, HasCircuitSize n f t → K ≤ t`, `¬HasCircuitSize n f S`, or a `¬ (...)` twin): "
              "use local bounded candidate generation; PNP_STATE_ROOT/lbcert/cands/GAP.lean is source only, not a compiler receipt. "
              "No relay client, hidden fallback or remote proof transport is permitted. Exact Lean checks run only through the "
              "managed compiler from the exact bound workspace: PYTHONPATH=/var/lib/lubko/wd/viche python3 -m missions.pnp.compile -- lake env lean FILE.",
              "SIBLING PROOFS: use the local merged-corpus skeleton index and adapt source as candidate data only. "
              "Sibling indexing/adaptation never asserts compilation; validate and use the managed compiler from the exact bound workspace.",
              "ONE-NOT STEPS (\"At fan-in two, one NOT gate saves nothing on edges ...\"): local candidate generation remains available; "
              "the allocator can target only candidates with a genuine exact checked receipt; "
             "an instance the generator refuses (status `unsupported`: monotone size >= 12) needs the gate-elimination "
             "method of the merged L-meta-14412 file. See missions/pnp/lbcert/README.md."]
    if role in BOUND:
        lines += [
          "In your workspace, pnp-research obligations ready --current shows open dependencies; obligations show ID gives the exact type. Request with obligations request --statement TYPE --requires ID; solve with obligations solve ID BODY --local from the exact bound workspace. BODY is a Lean term beginning with by. Async solve/collect transport is disabled; existing pending rows are preserved without polling.",
          "Out-of-host proof checks and every async relay lane are disabled. NEVER launch raw `lake`, `lake env lean`, `lean` or `checklemma` yourself: a single unmanaged lean/lake process in a pnp worktree makes build_control.legacy_compilers() defer EVERY managed compile (exit 75), blocking kernel receipts for the whole swarm. Use ONLY PYTHONPATH=/var/lib/lubko/wd/viche python3 -m missions.pnp.compile -- lake env lean FILE from the exact bound workspace (or --light for narrow scratch). Do not build the same file twice.",
          "Use pnp-research knowledge find QUERY; knowledge show ID retrieves artifacts. Share findings through the existing support channel. Complete exact proof: use the normal submit command immediately.",
          "Research checkouts omit the upstream Outside proof corpus, not your new files. Create lean/PEqualNP/Outside with mkdir -p only when you actually write a proof there; otherwise keep it absent to retain the sparse index. Search the pinned full corpus with git grep PATTERN HEAD -- lean/PEqualNP/Outside; read exact source with git show HEAD:lean/PEqualNP/Outside/NAME.lean. Only if a physical tracked file is needed, check git config --get core.sparseCheckoutCone. If false, use git sparse-checkout add /lean/PEqualNP/Outside/NAME.lean. If true, the workspace has no pinned Outside imports: convert to file-level selection with git sparse-checkout set --no-cone --no-sparse-index '/*' '!/lean/PEqualNP/Outside/' '/lean/PEqualNP/Outside/NAME.lean', then use add for additional files. Never materialize the entire corpus routinely."
        ]
    elif role in METHOD:
        lines += [
          "Use pnp-research obligations request --base SHA --family FAMILY --provenance SOURCE --statement TYPE to preserve method research. Independent unbound Lean checks are disabled; do not create async checks or use a relay. A check requires an exact active bound workspace.",
          "Run pnp-research knowledge find QUERY; store exact reusable objects with knowledge add. Use pnp-research certificate GRAPH.json --base SHA --output FILE to generate and semantically audit a standalone candidate. Unbound kernel checks are disabled; do not pass --check."
        ]
    elif role in DECISIONS:
        lines += ["Use pnp-research yield (empirical baseline; not calibrated) and " + P + "portfolio inspect. Read current proof artifacts before deciding."]
    elif role in {"knowledge","methods"}:
        lines += ["Use pnp-research knowledge find QUERY and knowledge show ID; knowledge add KIND --family FAMILY --statement TEXT --provenance SOURCE --file FILE. Link evidence with knowledge link SOURCE TARGET RELATION; --help lists valid relation names. Deliver actionable evidence via support advise."]
    elif role in {"flow","transport"}:
        lines += ["Use pnp-research knowledge reuse; pnp-research adoption; inspect local managed compile outcomes and timings, not merely reports. GitHub-hosted CI may independently build and verify; it is not an agent compute host."]
    lines += ["Detailed examples on demand: pnp-research guide " + role + ". No separate onboarding gate."]
    return "\n".join(lines)

def pinned_base(cwd):
    w = assignment.workspace(cwd)
    if w:
        path = w[1]
        try:
            return subprocess.check_output(["git","-C",str(path),"rev-parse","HEAD"],text=True,timeout=3).strip()
        except (OSError,subprocess.SubprocessError):return None
    from .. import gitctl
    try:
        return subprocess.check_output(["git","--git-dir="+gitctl.MIRROR,"rev-parse","refs/remotes/upstream/main"],text=True,timeout=3).strip()
    except (OSError,subprocess.SubprocessError):return None

def compatible_public_base(latest):
    # Never negotiate a base with an out-of-host compiler or relay.
    return latest

def details(role):
    text=guide(role)
    if role in BOUND:
        return text+"""
EXACT WORKFLOW (run from the bound workspace):
  PYTHONPATH=/var/lib/lubko/wd/viche python3 -m missions.pnp.cli guard
  pnp-research start
  pnp-research knowledge find 'specific mathematical terms'
  pnp-research obligations ready --current
  pnp-research obligations show NODE_ID
  pnp-research obligations request --statement '∀ n : Nat, n + 0 = n' --import Mathlib
  # write a file proof.body containing: by intro n; exact Nat.add_zero n
  pnp-research obligations solve NODE_ID proof.body --local
  # Lean compilation is managed locally from this exact bound workspace.
  pnp-research obligations assemble ROOT_ID --candidate --output Candidate.lean
  # submit through the ordinary exact-lease command; no extra approval gate.
For a different exact base: obligations fork NODE_ID; use obligations body OLD_ID
--for-node NEW_ID --output proof.body, then recheck each dependency in order.
A ready node is mathematically OPEN; a checked node has an exact kernel receipt.
"""
    if role in METHOD:
        return text+"""
INDEPENDENT METHOD WORKFLOW:
  pnp-research start --role """+role+"""
  pnp-research knowledge find --kind technique
  # BASE is the exact public revision printed in the work packet.
  pnp-research obligations request --base BASE --family graph-circuit \
    --provenance 'exact general Boolean identity' --import Mathlib \
    --statement '∀ a b : Bool, a && b = b && a'
  # proof.body: by intro a b; exact Bool.and_comm a b
  # Unbound independent method checks are disabled; preserve source only.
  pnp-research certificate GRAPH.json --base BASE --output Candidate.lean
Keep reusable lemmas and counterexamples in the graph, not only in your transcript.
"""
    if role in {"knowledge","methods"}:
        return text+"""
  pnp-research knowledge find 'obstruction cross tree'
  pnp-research knowledge show OBJECT_ID
  pnp-research knowledge add counterexample --family graph-circuit \
    --statement 'exact failed inference' --detail 'why it fails' \
    --provenance 'source and revision' --file witness.json
  pnp-research knowledge link COUNTEREXAMPLE_ID OBSTRUCTION_ID counterexample_to
Use actual precise evidence, not generic summaries. Link typed objects to the
proof graph; only kernel receipts justify checked status.
"""
    if role in DECISIONS:
        return text+"""
  pnp-research yield
  PYTHONPATH=/var/lib/lubko/wd/viche python3 -m missions.pnp.portfolio inspect
Compare family-level empirical baseline with actual generator readiness, unresolved
obligations, and current competition. A submitted PR is not a credited step. An unresolved obligation
is not proof that the whole theorem is false. Use only the existing allocator
decision mechanism; record your concrete rationale.
"""
    return text+"\nInspect pnp-research adoption and the actual mathematical artifacts.\n"

def guide_main():
    import argparse
    p=argparse.ArgumentParser(description="Detailed role-specific commands")
    p.add_argument("role",choices=sorted(ROLES))
    a=p.parse_args();print(details(a.role));return 0


def packet(role, cwd=None):
    cwd=Path(cwd or Path.cwd()).resolve()
    b=assignment.binding(cwd)
    rec=state.load(b[0]) if b else None
    if not rec or rec.get("lease")!=b[1]:rec=None
    base=pinned_base(cwd)
    latest=base
    if not rec and role in METHOD:base=compatible_public_base(latest)
    out={"role":role,"base":base,"instructions":"YOUR ROLE: "+role+". "+ROLES[role][0]+"\nCurrent task context:\n"+ROLES[role][1]+"\nFull instructions: pnp-research guide "+role}
    if latest!=base:out["latest_public_base"]=latest
    if role in BOUND:
        if not rec or not focus.eligible(rec):
            out["gap"]=b[0] if b else None
            out["assignment_current"]=False
            out["instructions"]="YOUR ROLE: "+role+". This is not a live research assignment.\nFIRST: preserve existing artifacts.\nDo not run bound proof checks, edit a new lease, or submit. If a check was already submitted, collect its immutable receipt. Notify Executive and finish this invocation.\nOnly Executive may assign independent method work.\nNo onboarding gate."
            out["next_commands"]=["pnp-research obligations pending","pnp-research knowledge find QUERY"]
            return out
        if focus.correction(rec):
            out["gap"]=rec["gap_id"]
            out["assignment_current"]=True
            out["correction"]=True
            out["instructions"]="YOUR ROLE: "+role+". Repair the exact published proof.\nFIRST: inspect guard and checker diagnostics.\nUse the existing correction workspace, the remote scratch compiler when available, and checked reusable evidence. Do not request lease-only obligations for a published correction. Submit the corrected exact proof through the normal publisher immediately.\nNo onboarding gate."
            out["next_commands"]=[P+"cli guard","pnp-research knowledge find QUERY"]
            return out
    if rec:
        out["gap"]=rec["gap_id"]
        out["assignment_current"]=support.active(rec)
        out["attempt"]=support.attempt(rec)
        out["family"]=knowledge.family((rec.get("gap_title") or "")+" "+rec.get("statement",""))
        out["cumulative_research"]=knowledge.relevant(rec,base)
        try:
            from .. import preflight
            report=preflight.read(rec)
            if report and report.get("result")=="candidate":
                out["preflight_candidate"]={"path":report["candidate"],"generator":report.get("generator"),
                                            "sha256":report["sha256"],"kernel_checked":False}
        except (OSError,ValueError,ImportError,KeyError):pass
        label=assignment.worker_label(cwd)
        if label and label.startswith("ob-"):
            out["assigned_obligation"]=label[3:]
        out["next_commands"]=[
            "pnp-research obligations ready --current",
            "pnp-research knowledge find --family "+out["family"],
        ]
    elif role in METHOD:
        out["next_commands"]=["pnp-research knowledge find --kind technique",
            "pnp-research obligations ready --base "+base if base else "pnp-research obligations ready"]
        if role=="tool":
            out["next_commands"].insert(0,"pnp-research certificate GRAPH.json --base "+(base or "BASE")+" --check")
            out["source_locations"]=[str(Path(__file__).resolve().parent/f) for f in ("certificate.py","star.py","certificate_bench.py","dnf_reflection.py","README.md")]
            out["source_locations"].append("/var/lib/lubko/wd/viche/missions/pnp/proofs")
        with knowledge.db() as c:
            from . import obligations
            out["open_method_nodes"]=[{"id":x["id"],"family":x["family"],"base":x["base"],"statement":x["statement"][:250]}
                for x in obligations.ready(c) if x["status"]=="ready" and not x["assignments"]][:6]
        c.close()
    elif role in DECISIONS:
        out["next_commands"]=["pnp-research yield",P+"portfolio inspect"]
    else:
        out["next_commands"]=["pnp-research knowledge stats",P+"support targets"]
        # Unbound roles (notably flow) open 300+ packets a day but rarely run a
        # separate `knowledge find`: 24 h adoption 2026-11-27 had 314 flow starts
        # against 16 finds and 3 reuses.  Surface the current target's relevant
        # checked objects in the packet itself; no new gate or extra command.
        try:
            from .. import support as _support
            targets = _support.targets()
            if targets:
                t = targets[0]
                rec = {"gap_id": t.get("gap"),
                       "gap_title": ((t.get("desk_notes") or {}).get("title") or t.get("gap") or ""),
                       "statement": t.get("statement") or ""}
                out["gap"] = t.get("gap")
                ctx = knowledge.relevant(rec,base)
                out["cumulative_research"] = ctx
                if ctx.get("family"):
                    out["next_commands"].insert(0, "pnp-research knowledge find --family " + ctx["family"])
        except (OSError, ValueError, TypeError, KeyError, ImportError):
            pass
    return out

def main():
    import argparse
    from . import adoption
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--role",choices=sorted(ROLES))
    p.add_argument("--json",action="store_true")
    a=p.parse_args()
    role=a.role or adoption.current_role() or role_for(assignment.worker_label(),assignment.general())
    data=packet(role)
    if a.json:
        print(json.dumps(data,ensure_ascii=False,indent=2))
    else:
        print("CURRENT WORK PACKET — "+role)
        print("Purpose:",ROLES[role][0])
        print("\n".join(data["instructions"].splitlines()[2:-1]))
        for key in ("gap","family","base","latest_public_base","assignment_current","correction","assigned_obligation"):
            if key in data:print(key+":",data[key])
        context=data.get("cumulative_research") or {}
        if context.get("obligations"):
            print("\nExact-gap obligations (show ID for full statement; fork/recheck if base differs):")
            for o in context["obligations"]:
                print(o["id"],"CHECKED" if o.get("verified") else o.get("status","OPEN"),("same-base" if o.get("base")==data.get("base") else "other-base"),o["statement"][:220].replace("\n"," "))
        if context.get("knowledge"):
            print("\nRelevant knowledge:")
            for x in context["knowledge"]:
                print(x["id"],x["kind"],x["statement"][:200].replace("\n"," "))
        if data.get("preflight_candidate"):
            print("\nGenerated candidate (not yet kernel-checked):",data["preflight_candidate"]["path"])
        if data.get("open_method_nodes"):
            print("\nOpen mathematical methods (coordinate ownership before reuse):")
            for x in data["open_method_nodes"]:print(x["id"],x["family"],x["statement"].replace("\n"," "))
        if data.get("source_locations"):print("Sources:",", ".join(data["source_locations"]))
        print("\nUseful next commands:")
        if data.get("assigned_obligation"):print("pnp-research obligations show "+data["assigned_obligation"])
        print("\n".join(data["next_commands"]))
        print("Detailed examples: pnp-research guide "+role)
    return 0

if __name__=="__main__":raise SystemExit(main())
