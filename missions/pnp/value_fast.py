"""Cheap, exact held-value route for the existing posting worker.

Only the known seven-input monotone/antitone template is selected. The
result is complete proof source, not a checked receipt or a desk mutation.
Unsolved cases return to the normal research lane.
"""
from pathlib import Path
import sys
from . import ledger, value_research, value, validate

def supports(packet):
    try:
        t=value_research.table_of(packet,7)
    except (ValueError,TypeError,KeyError):
        return False
    full=(1<<128)-1
    if t in (0,full) or "PEqualNP.Defs" not in packet["imports"]:
        return False
    return all(not(t>>x&1) or t>>(x|1<<i)&1 for x in range(128) for i in range(7)) or all(not(t>>(x|1<<i)&1) or t>>x&1 for x in range(128) for i in range(7))

def generate(rec,work):
    p=rec["value_packet"]
    from . import exact_target
    stocked=exact_target.value_source(p)
    if stocked is not None:
        k,data=stocked
        if rec.get("value") is not None and rec["value"]!=k:return "unknown",None,None
        from . import publication_history
        if publication_history.replayed(rec,data):return "unknown",None,None
        path=work/"candidate.lean";path.write_bytes(data)
        ledger.mark("posting_route",rec["gap_id"],engine="value-target-stock",rc=0)
        return "generated",path,k
    if not supports(p):
        return "unsupported",None,None
    seven=value_research.ENGINE.parent/"value_seven"
    if str(seven) not in sys.path:sys.path.insert(0,str(seven))
    import lease_route
    t=value_research.table_of(p,7)
    report,data=lease_route.candidate(p,t,None,None,.6,binary_only=True,fallback_seconds=.9)
    if data is None:
        ledger.mark("posting_route",rec["gap_id"],engine="value-binary",rc=3)
        return "unknown",None,None
    k=report["value"]
    if rec.get("value") is not None and rec["value"]!=k:
        return "unknown",None,None
    exact=value.concrete(p,k)
    meta=dict(id=rec["gap_id"],file=exact["path"],module=exact["module"],
              statement=exact["statement"],imports=p["imports"])
    if validate.validate(meta,data)!=report["sha256"]:
        raise ValueError("value proof digest mismatch")
    from . import publication_history
    if publication_history.replayed(rec,data):
        return "unknown",None,None
    path=work/"candidate.lean"
    path.write_bytes(data)
    ledger.mark("posting_route",rec["gap_id"],engine="value-binary",rc=0)
    return "generated",path,k
