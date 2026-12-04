"""Bounded candidate-only research routes; no desk, stock, or publication I/O."""
import argparse,json,sys,time
from pathlib import Path
from missions.pnp import value,value_research,validate
from missions.pnp.lbcert.research.residual5 import emit,equiv,library
from missions.pnp.lbcert.research.value_factor import factoring,rewrite

HERE=Path(__file__).resolve().parent

def witness(t,n,paid,goal,seconds):
    start=time.monotonic()
    w=(factoring.decreasing if paid else factoring.synthesize)(
        t,n,seconds=min(.15,seconds/3),trials=48)
    if w:
        w=rewrite.rewrite(n,*w,seconds=min(.1,seconds/4))
        if len(w[0])<=goal:return w
    left=seconds-(time.monotonic()-start)
    if left<.05:return w
    from missions.pnp.lbcert.research.microcircuits import library as micro
    from missions.pnp.lbcert.research.value_interval import interval
    f=t^(((1<<(1<<n))-1) if paid else 0)
    # Direct five-input witnesses improve recursive cofactor synthesis.
    # Preserve the old portfolio: a different DAG may share more structure.
    for solver,cap in ((micro.Solver(width=4,interpolation=False,max_splits=7),.35),
                       (interval.Solver(width=2,interpolation=False,max_splits=5),float('inf'))):
        left=seconds-(time.monotonic()-start)
        if left<.05:break
        other=solver.witness(n,f,seconds=min(left,cap))
        if other:
            if paid:
                g,o=other;other=(g+[('not',[o])],n+len(g))
            other=rewrite.rewrite(n,*other,seconds=min(.08,max(0,seconds-(time.monotonic()-start))))
            if w is None or len(other[0])<len(w[0]):w=other
            if len(w[0])<=goal:break
    return w

def value_candidate(p,revision,seconds=.8):
    p=value.packet(p)
    if 'PEqualNP.Defs' not in p['imports'] or seconds<=0:return None
    try:t=value_research.table_of(p,6);n=6
    except ValueError:
        try:t=value_research.table_of(p,7);n=7
        except ValueError:return None
    lib=library.default()
    if library.polarity(t,n) is None:return None
    B,f,paid=lib.bound(t,n);k=B+paid
    if B<=library.b.lower(f)[0] or k>p['value_max']:return None
    w=witness(t,n,paid,k,seconds)
    if w is None or len(w[0])!=k:return None
    try:meta,raw,digest=emit.build_value(p,n,w,lib)
    except (ValueError,validate.InvalidCandidate):return None
    return dict(status='candidate',method='residual-five',value=k,upper=k,lower=k,
                revision=revision,sha256=digest,bytes=len(raw),local_lean_checked=False),raw

def equivalence_candidate(gap,seconds=.8):
    m=equiv.parse(gap['statement'])
    if m is None or 'PEqualNP.Defs' not in gap['imports'] or seconds<=0:return None
    n,t,_=m;lib=library.default();B,f,_=lib.bound(t,n)
    if B<=library.b.lower(f)[0]:return None
    w=witness(t,n,0,B+1,seconds)
    if w is None or not library.b.lower(f)[0]+1<len(w[0])<=B+1:return None
    try:raw,digest=equiv.build(gap,w,lib)
    except (ValueError,validate.InvalidCandidate):return None
    return dict(status='candidate',method='residual-five',upper=len(w[0]),binary_lower=B,
                sha256=digest,bytes=len(raw),local_lean_checked=False),raw

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('packet',type=Path,help='exact desk metadata JSON, not a lease token')
    p.add_argument('output',type=Path)
    p.add_argument('--seconds',type=float,default=.8)
    a=p.parse_args()
    if not .1<=a.seconds<=10:p.error('seconds must be 0.1..10')
    gap=json.loads(a.packet.read_text())
    res=(value_candidate(gap,None,a.seconds) if gap.get('kind')=='value'
         else equivalence_candidate(gap,a.seconds))
    if res is None:
        print(json.dumps({'status':'unknown'}));return 3
    report,raw=res;a.output.write_bytes(raw)
    print(json.dumps(report,sort_keys=True));return 0
if __name__=='__main__':sys.exit(main())
