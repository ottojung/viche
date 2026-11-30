"""Historical mono7 benchmark, baseline versus functional decomposition."""
import argparse,json,sys,time
from pathlib import Path
from collections import Counter
from decomp import I,Solver
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'value_factor'))
import factoring,rewrite
p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output')
p.add_argument('--seconds',type=float,default=1.2)
p.add_argument('--limit',type=int,default=0)
p.add_argument('--shared',type=int,default=1)
a=p.parse_args()
d=json.load(open(a.input));rows=d['rows']
if a.limit:rows=rows[:a.limit]
sol=Solver(shared_max=a.shared);base=I.Solver(width=2,interpolation=False,max_splits=5)
stats=Counter();out=[];start=time.monotonic()
for r in rows:
    t=r['table'];B=r['binary_floor']
    ws=[factoring.synthesize(t,7,seconds=.15,trials=32),base.witness(7,t,seconds=.8)]
    ws=[rewrite.rewrite(7,*w,seconds=.12) for w in ws if w]
    w=min(ws,key=lambda w:len(w[0])) if ws else None
    w2=sol.witness(7,t,a.seconds)
    if w2:w2=rewrite.rewrite(7,*w2,seconds=.12)
    if w2 and not factoring.replay(t,7,*w2):raise AssertionError('independent replay')
    m=len(w[0]) if w else None;n=len(w2[0]) if w2 else None
    stats['cases']+=1;stats['baseline']+=m is not None and m<=B+1
    stats['timeouts']+=w2 is None
    best=min(x for x in [m,n] if x is not None)
    stats['combined']+=best<=B+1
    stats['improved']+=n is not None and (m is None or n<m)
    stats['exact_added']+=best==B and m!=B
    stats['saved']+=max(0,m-best) if m is not None else 0
    row=dict(id=r['id'],table=t,binary_floor=B,baseline=m,decomp=n,best=best)
    if n is not None and n<m:row['witness']=w2
    out.append(row)
    if len(out)%20==0 or len(out)==len(rows):
        result=dict(counts=dict(stats),seconds=time.monotonic()-start,
                    decompositions=sol.decompositions,rows=out)
        Path(a.output).write_text(json.dumps(result,indent=2)+'\n')
        print(len(out),dict(stats),sol.decompositions,round(result['seconds'],2),flush=True)
