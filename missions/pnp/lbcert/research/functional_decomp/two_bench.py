import json,sys,time
from pathlib import Path
from collections import Counter
from two_bit import Solver
from decomp import I
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'value_factor'))
import rewrite,factoring
data=json.load(open(sys.argv[1]))
rows=data['rows'];out=[];counts=Counter();start=time.monotonic();sol=Solver()
for r in rows:
    t=r['table'];b=r['binary_floor'];m=r['best']
    if m<=b:continue
    w=sol.witness(7,t,seconds=.9)
    if w:w=rewrite.rewrite(7,*w,seconds=.12)
    if w and not factoring.replay(t,7,*w):raise AssertionError('independent replay')
    n=len(w[0]) if w else None
    counts['cases']+=1;counts['decomposed']+=n is not None
    counts['improved']+=n is not None and n<m
    counts['mono_added']+=n is not None and n<=b+1<m
    counts['exact_added']+=n is not None and n==b<m
    row=dict(id=r['id'],table=t,binary_floor=b,base=m,two_bit=n)
    if n is not None and n<m:row['witness']=w
    out.append(row)
    if len(out)%20==0:print(dict(counts),sol.tried,round(time.monotonic()-start,2),flush=True)
    Path(sys.argv[2]).write_text(json.dumps(dict(counts=dict(counts),seconds=time.monotonic()-start,tried=sol.tried,rows=out),indent=2)+'\n')
print(dict(counts),sol.tried,round(time.monotonic()-start,2),flush=True)
