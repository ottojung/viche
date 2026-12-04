"""Evaluate care-aware rewrites against the same fresh cohort, pinned source."""
from pathlib import Path
import json,sys,time,collections
from missions.pnp import value_research,gitctl,validate
R=value_research.ENGINE.parent
sys.path[:0]=[str(R/'value_seven'),str(R/'value_interval'),str(R/'restriction_extension')]
import lease_route as lr
from census import QueryFloors,accepted
from census7 import low,audit,unate
from interval import Solver
import odc
import argparse
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("input",type=Path)
parser.add_argument("output",type=Path)
args=parser.parse_args()
qs=json.loads(args.input.read_text())
D=args.output;D.mkdir(parents=True,exist_ok=True)
rev,num,facts,skips=accepted(gitctl.MIRROR,'refs/remotes/upstream/main',cache=D/'corpus.json')
floor=QueryFloors(facts);s=Solver(width=2,interpolation=False,max_splits=5)
out=[];(D/'candidates').mkdir(exist_ok=True)
for i,q in enumerate(qs):
    t=q['table'];start=time.monotonic()
    b=lr.binary_bound(t);l,ch=low(floor,t);lower=max(l,b or 0)
    w=lr.portfolio(t,.7,lower)
    if w is None or len(w[0])>lower:
        u=s.witness(7,t,seconds=1.5)
        if u:
            u=lr.rewrite.rewrite(7,*u,seconds=.2)
            if w is None or len(u[0])<len(w[0]):w=u
    if w is None or len(w[0])>lower:
        u=lr.decomposition(t,lower,1.5)
        if u:w=u
    if w is None:
        out.append(dict(gid=q['gid'],lower=lower,initial=None));continue
    assert audit(t,*w)
    initial=len(w[0]);best=w;stats=[]
    if initial>lower:
        for seed in (42,122,916):
            u,report=odc.solve(7,t,best,2,lower,seednum=seed)
            stats.append(report)
            if len(u[0])<len(best[0]):best=u
            if len(best[0])==lower:break
    assert len(best[0])>=lower and audit(t,*best)
    rec=dict(gid=q['gid'],lower=lower,initial=initial,upper=len(best[0]),stats=stats,witness=best,seconds=round(time.monotonic()-start,3))
    if len(best[0])==lower:
        try:
            q.update(lower=lower,upper=lower,witness=best,chain=ch,polarity=unate(t))
            meta,raw,digest=lr.binary.build(q) if lower==b else lr.emit7.build(gitctl.MIRROR,rev,q)
            assert validate.validate(meta,raw)==digest
            ((D/'candidates')/Path(meta['file']).name).write_bytes(raw)
            rec.update(digest=digest,bytes=len(raw))
        except (ValueError,validate.InvalidCandidate) as e:rec['emit_error']=str(e)[:200]
    out.append(rec)
    if i==0 or initial>len(best[0]) or i%5==0:
        print(q['gid'],i+1,len(qs),'bounds',lower,initial,len(best[0]),'exact',sum('digest' in r for r in out),flush=True)
    (D/'results.json').write_text(json.dumps(dict(revision=rev,results=out),indent=2))
print('final',len(out),'improved',sum(r.get('initial',0)>r.get('upper',0) for r in out if r.get('initial') is not None),'exact',sum('digest' in r for r in out),flush=True)
