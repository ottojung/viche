"""Seven-input candidate construction with independently screened six-input residuals."""
import argparse,json
from pathlib import Path
from missions.pnp import value,value_research,validate
from missions.pnp.lbcert.research.residual5 import library as five,route,emit,equiv
from missions.pnp.lbcert.research.residual6 import library

def value_candidate(p,revision,seconds=.8):
    p=value.packet(p)
    if seconds<=0 or 'PEqualNP.Defs' not in p['imports']:return None
    try:t=value_research.table_of(p,7)
    except ValueError:return None
    if five.polarity(t,7) is None:return None
    lib=library.default();B,f,paid=lib.bound(t,7);k=B+paid
    if B<=five.default().bound(t,7)[0] or k>p['value_max']:return None
    w=route.witness(t,7,paid,k,seconds)
    if w is None or len(w[0])!=k:return None
    try:m,raw,digest=emit.build_value(p,7,w,lib)
    except (ValueError,validate.InvalidCandidate):return None
    return dict(status='candidate',method='residual-six',value=k,upper=k,lower=k,
                revision=revision,sha256=digest,bytes=len(raw),local_lean_checked=False),raw

def equivalence_candidate(gap,seconds=.8):
    m=equiv.parse(gap['statement'])
    if not m or m[0]!=7 or 'PEqualNP.Defs' not in gap['imports'] or seconds<=0:return None
    n,t,_=m;lib=library.default();B,f,_=lib.bound(t,n);A=five.default().bound(t,n)[0]
    if B<=A:return None
    w=route.witness(t,n,0,B+1,seconds)
    if w is None or not A+1<len(w[0])<=B+1:return None
    try:raw,digest=equiv.build(gap,w,lib)
    except (ValueError,validate.InvalidCandidate):return None
    return dict(status='candidate',method='residual-six',upper=len(w[0]),binary_lower=B,
                sha256=digest,bytes=len(raw),local_lean_checked=False),raw

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('packet',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--seconds',type=float,default=.8)
    a=p.parse_args()
    if not .1<=a.seconds<=10:p.error('seconds must be 0.1..10')
    gap=json.loads(a.packet.read_text())
    res=value_candidate(gap,None,a.seconds) if gap.get('kind')=='value' else equivalence_candidate(gap,a.seconds)
    if not res:print('{"status":"unknown"}');return 3
    r,raw=res;a.output.write_bytes(raw);print(json.dumps(r,sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
