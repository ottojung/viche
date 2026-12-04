"""Compare synthesis and joint rewrite on a fixed historical catalogue."""
import argparse,json,sys,time
from pathlib import Path
from collections import Counter
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/'value_factor'),str(here.parent/'value_interval')]
import factoring,rewrite as single,interval
from search import rewrite,values
p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output')
p.add_argument('--seconds',type=float,default=.5);p.add_argument('--limit',type=int,default=0)
a=p.parse_args()
d=json.load(open(a.input));rows=[r for r in d['rows'] if r['upper'] is not None and r['upper']>r['binary_floor']+1]
if a.limit:rows=rows[:a.limit]
solver=interval.Solver(width=2,interpolation=False,max_splits=5)
out=[];stats=Counter();start=time.monotonic()
for r in rows:
    t=r['table'];b=r['binary_floor']
    w=factoring.synthesize(t,7,seconds=.15,trials=32)
    alt=solver.witness(7,t,seconds=.8)
    ws=[single.rewrite(7,*v,seconds=.12) for v in [w,alt] if v]
    if not ws:continue
    g,o=min(ws,key=lambda v:len(v[0]))
    assert values(7,g)[o]==t
    g2,o2,s=rewrite(7,g,o,seconds=a.seconds)
    assert factoring.replay(t,7,g2,o2)
    n=len(g);m=len(g2)
    stats['cases']+=1;stats['improved']+=m<n;stats['saved']+=n-m
    stats['additional']+=n>b+1 and m<=b+1
    stats['pairs']+=s['pairs'];stats['probes']+=s['probes']
    row=dict(id=r['id'],table=t,binary_floor=b,base=n,upper=m,stats=s)
    if m<n:row['witness']=[g2,o2]
    out.append(row)
    if len(out)%10==0:print(dict(stats),round(time.monotonic()-start,2),flush=True)
    Path(a.output).write_text(json.dumps(dict(counts=dict(stats),seconds=time.monotonic()-start,rows=out),indent=2)+'\n')
print(dict(stats),round(time.monotonic()-start,2),flush=True)
