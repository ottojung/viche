"""Static-only public catalogue experiment; no lease or publishing."""
import argparse
from collections import Counter
import hashlib,json,random,time
from pathlib import Path
from engine import parse,bound,witness,build,audit,interval
p=argparse.ArgumentParser()
p.add_argument('catalog',type=Path);p.add_argument('out',type=Path)
p.add_argument('--limit',type=int,default=0)
p.add_argument('--seconds',type=float,default=1.2)
a=p.parse_args()
raw=a.catalog.read_bytes();doc=json.loads(raw)
rows=[g for g in doc['gaps'] if g.get('offerable_now') is True and g.get('pr_open')==0 and isinstance(g.get('statement'),str) and parse(g['statement']) is not None]
rows.sort(key=lambda g:g['id'])
population=len(rows)
if a.limit:rows=random.Random(20261130).sample(rows,min(a.limit,len(rows)))
counts=Counter();out=[];start=time.monotonic();solver=interval.Solver(width=2,interpolation=False,max_splits=5)
for i,gap in enumerate(rows):
    t=parse(gap['statement']);B,_=bound(t)
    base=witness(t,a.seconds,extra=False)
    w=base if base and len(base[0])<=B+1 else witness(t,a.seconds,solver)
    counts['cases']+=1
    if base and len(base[0])<=B+1:counts['baseline']+=1
    if w and not audit(t,*w):raise ValueError('independent replay failed')
    row=dict(id=gap['id'],table=t,binary_floor=B,base=len(base[0]) if base else None,upper=len(w[0]) if w else None)
    if w and len(w[0])<=B+1:
        data,digest=build(gap,w)
        row.update(witness=w,sha256=digest,bytes=len(data),static=True)
        counts['static']+=1
        if len(w[0])==B+1:counts['one_extra']+=1
        if row['base'] is None or row['base']>B+1:counts['additional']+=1
    out.append(row)
    if (i+1)%20==0 or i+1==len(rows):
        d=dict(catalog_at=doc.get('updated_at'),catalog_sha256=hashlib.sha256(raw).hexdigest(),population=population,counts=dict(counts),seconds=time.monotonic()-start,rows=out)
        a.out.write_text(json.dumps(d,indent=2)+'\n')
        print(i+1,dict(counts),round(d['seconds'],2),flush=True)
