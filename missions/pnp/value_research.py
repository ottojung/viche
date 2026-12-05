"""Lease-bound research helper for six- and seven-input exact circuit-size value packets.

No acquisition, binding, compiling or publication. It reads the immutable
acquired packet, uses the local pinned checked corpus, and emits a scratch
candidate only if a proof-producing lower bound and audited upper bound coincide.
The researcher must bind k explicitly before using the normal publisher.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from . import assignment, config, gitctl, state, support, value, validate

ROOT=Path(__file__).resolve().parent
ENGINE=ROOT/"lbcert/research/value_exact"
ONENOT=ROOT/"lbcert/onenot"


def table_of(p,width=6):
    p=value.packet(p)
    if width not in (6,7):raise ValueError("unsupported input width")
    pattern=rf"PEqualNP\.MetaComplexity\.HasCircuitSize {width} \(fun x : Fin {width} → Bool => \((\d+) : ℕ\)\.testBit \(PEqualNP\.MetaComplexity\.tableIndex x\)\)"
    m=re.fullmatch(pattern+r" @@VALUE@@ ∧ ∀ t : ℕ, "+pattern+r" t → @@VALUE@@ ≤ t",
                   " ".join(p["template"].split()))
    if not m or m[1]!=m[2] or int(m[1]).bit_length()>1<<width:
        raise ValueError("not the supported literal exact-value template")
    return int(m[1])


def pair_table_of(p):
    """Parse a Fin m × Fin n pair-table exact-value template.

    This is parse-only metadata. It does not prove semantics, does not bind a
    value, and must not be treated as a compiler receipt.
    """
    p=value.packet(p)
    t=" ".join(p["template"].split())
    pat=(r"\(∃ C : PEqualNP\.CircuitLowerBounds\.Circuit, "
         r"PEqualNP\.MetaComplexity\.FanInTwo C ∧ "
         r"PEqualNP\.MetaComplexity\.NestedCover\.ReadsBack (\d+) C ∧ "
         r"C\.size ≤ @@VALUE@@ ∧ "
         r"PEqualNP\.Represents\.Represents \(fun \(i j : Fin (\d+)\) => Nat\.testBit (\d+) \(6 \* i\.val \+ j\.val\)\) C\) ∧ "
         r"\(∀ C : PEqualNP\.CircuitLowerBounds\.Circuit, "
         r"PEqualNP\.MetaComplexity\.FanInTwo C → "
         r"PEqualNP\.MetaComplexity\.NestedCover\.ReadsBack (\d+) C → "
         r"PEqualNP\.Represents\.Represents \(fun \(i j : Fin (\d+)\) => Nat\.testBit (\d+) \(6 \* i\.val \+ j\.val\)\) C → "
         r"@@VALUE@@ ≤ C\.size\)")
    m=re.fullmatch(pat,t)
    if not m:
        raise ValueError("not the supported literal exact-value template")
    reads_back=int(m[1]); n=int(m[2]); mask=int(m[3])
    reads_back2=int(m[4]); n2=int(m[5]); mask2=int(m[6])
    if (reads_back2,n2,mask2)!=(reads_back,n,mask):
        raise ValueError("pair template sides disagree")
    if n!=6:
        raise ValueError("unsupported pair-table width")
    if mask.bit_length()>n*n:
        raise ValueError("mask wider than pair table")
    return dict(template_kind="pair-fin6x6",reads_back=reads_back,inputs=2*n,rows=n*n,mask=mask)


def make_candidate(p,mirror,revision,seconds=1.0,cache=None):
    """Pure read-only research. Return status and optional statically checked bytes."""
    p=value.packet(p)
    # A cheap residual-bound lookup precedes corpus loading; this is the
    # lease-bound research helper, never the binary-only posting worker.
    if seconds>=2:
        from .lbcert.research.residual5 import route
        result=route.value_candidate(p,revision,seconds=min(.8,seconds/3))
        if result is not None:return result
        from .lbcert.research.residual6 import route as six
        result=six.value_candidate(p,revision,seconds=min(.8,seconds/3))
        if result is not None:return result
    try:
        t=table_of(p)
    except ValueError as exc:
        try:
            t=table_of(p,7)
        except ValueError:
            try:
                info=pair_table_of(p)
            except ValueError:
                raise exc
            detail=dict(status="unsupported",reason="unsupported value template (pair-table/Represents; no exact local route)",
                        local_lean_checked=False,revision=revision,**info)
            # Surface checked source-backed interval as non-binding evidence only.
            # This is metadata from task evidence, not a compiler receipt/binding.
            if p.get("id")=="L-meta-125322" and info["mask"]==5739452190 and info["reads_back"]==12:
                detail.update(known_checked_interval=[12,15],interval_binding=False,
                              interval_note="source-backed checked evidence only; sizes 12-14 unresolved; do not bind")
            return detail,None
        seven=ENGINE.parent/"value_seven"
        if str(seven) not in sys.path:sys.path.insert(0,str(seven))
        import lease_route
        return lease_route.candidate(p,t,mirror,revision,seconds,cache=cache)
    # First try the cheap exact finite-search route without loading the corpus.
    # Only lease-bound research uses this route; the optimistic posting lane
    # remains unchanged until a managed Lean check validates its candidates.
    if seconds>=2 and "PEqualNP.Defs" in p["imports"]:
        seven=ENGINE.parent/"value_seven"
        if str(seven) not in sys.path:sys.path.insert(0,str(seven))
        import live_exact
        source=live_exact.six_candidate(p,t,seconds=min(seconds,2))
        if source is not None:
            r,meta,data,digest=source
            k=r["upper"]
            exact=value.concrete(p,k)
            if (meta["module"],meta["file"],meta["statement"])!=(exact["module"],exact["path"],exact["statement"]):
                raise ValueError("live search and lease binder disagree")
            if validate.validate(meta,data)!=digest:raise ValueError("live search digest mismatch")
            return dict(status="candidate",method="live-exact",value=k,upper=k,
                        lower=k,sha256=digest,bytes=len(data),revision=revision,
                        live_screen=r["screen"],local_lean_checked=False),data
    for x in (str(ENGINE),str(ONENOT)):
        if x not in sys.path:sys.path.insert(0,x)
    import census
    import emit
    import improve
    rev,files,facts,skips=census.accepted(mirror,revision,cache=cache)
    floor=census.QueryFloors(facts)
    lower,chain=floor.lower(t,6)
    upper=census.upper(t,seconds)
    row=dict(gid=p["id"],table=t,lower=lower,upper=upper,chain=chain)
    detail=dict(status="unknown",lower=lower,upper=upper,revision=rev,source_files=files,
                source_facts=len(facts),skipped=skips,local_lean_checked=False)
    if upper is not None and upper<lower:
        raise ValueError("inconsistent numerical bounds")
    if upper==lower+1 and seconds>=2:
        w,method=improve.improve(row,seconds)
        if w is not None:
            inc=all(not(t>>x&1) or t>>(x|1<<i)&1 for x in range(64) for i in range(6))
            size=len(w)+int(not inc)
            if size<lower:raise ValueError("inconsistent improved upper")
            if size==lower:
                row.update(upper=size,improved_witness=w,increasing=inc)
                detail.update(upper=size,upper_method=method)
    if row["upper"]!=lower or not chain or chain[-1]["kind"]!="source" or lower>p["value_max"]:
        return detail,None
    try:
        meta,data,digest=emit.build(mirror,rev,row,p)
        exact=value.concrete(p,lower)
        if (meta["module"],meta["file"],meta["statement"])!=(exact["module"],exact["path"],exact["statement"]):
            raise ValueError("emitter and lease binder disagree")
        validate.validate(meta,data)
    except (ValueError,validate.InvalidCandidate) as exc:
        detail.update(status="unsupported",reason=str(exc)[:300])
        return detail,None
    detail.update(status="candidate",value=lower,sha256=digest,bytes=len(data),
                  source=chain[-1]["fact"]["source"],source_blob=chain[-1]["fact"]["blob"])
    return detail,data


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seconds",type=float,default=5)
    a=p.parse_args()
    if not 0.1<=a.seconds<=30:p.error("seconds must be within 0.1..30")
    bound=assignment.binding(Path.cwd())
    ws=assignment.workspace(Path.cwd())
    if not bound or not ws:p.error("live bound research workspace required")
    gid,lease=bound
    rec=state.load(gid)
    if not support.active(rec) or rec["lease"]!=lease or not rec.get("value_packet"):
        p.error("live value assignment required")
    try:
        base=subprocess.check_output(["git","-C",str(ws[1]),"rev-parse","HEAD"],text=True,timeout=5).strip()
        # The workspace must be based on checked upstream main, not a fork
        # or a candidate branch containing unreviewed proof sources.
        subprocess.run(["git","--git-dir="+gitctl.MIRROR,"merge-base","--is-ancestor",base,"refs/remotes/upstream/main"],check=True,timeout=5)
        report,data=make_candidate(rec["value_packet"],Path(gitctl.MIRROR),base,a.seconds,cache=Path(config.CACHE_DIR)/"value-corpus.json")
        latest=state.load(gid)
        if not support.active(latest) or latest["lease"]!=lease or latest.get("value_packet")!=rec["value_packet"]:
            p.error("assignment changed during research")
        if data:
            if latest.get("value") is not None and latest["value"]!=report["value"]:
                p.error("different value already bound on this lease")
            folder=Path(tempfile.mkdtemp(prefix=".value-candidate-",dir=ws[1]))
            path=folder/Path(value.file_for(gid,report["value"])).name
            path.write_bytes(data)
            report["candidate"]=str(path)
            report["next"]="Inspect proof; bind-value K then use normal check and submit. No kernel receipt yet."
        print(json.dumps(report,ensure_ascii=False,indent=2))
    except (OSError,ValueError,subprocess.SubprocessError) as exc:
        p.error(str(exc))

if __name__=="__main__":main()
