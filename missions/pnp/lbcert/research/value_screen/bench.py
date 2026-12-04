import json,random,sys,time
from pathlib import Path
from collections import Counter
from engine import ONENOT,cached_screen,screen,emit
here=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(here/'functional_decomp'),str(here/'value_factor')]
from decomp import Solver,I
import factoring,rewrite
src=json.load(open(sys.argv[1]));d=json.load(open(sys.argv[2]))
rows={r['gid']:r for r in src['rows']};eligible=[r for r in d['rows'] if r['best']==r['binary_floor']+1]
random.Random(20261130).shuffle(eligible)
binary=cached_screen(ONENOT/'lsearch.c',budget=10)
if not binary:raise RuntimeError('screen compiler unavailable')
sol=Solver();base=I.Solver(width=2,interpolation=False,max_splits=5);stats=Counter();out=[];start=time.monotonic()
for r in eligible[:30]:
    q=rows[r['id']];t=q['table'];ws=[r.get('witness'),factoring.synthesize(t,7,seconds=.15,trials=32),
                                   base.witness(7,t,.8),sol.witness(7,t,1.2)]
    ws=[rewrite.rewrite(7,*w,seconds=.12) for w in ws if w]
    w=min(ws,key=lambda x:len(x[0]));M=len(w[0]);at=time.monotonic()
    if M!=r['binary_floor']+1:
        stats['changed_witness']+=1;continue
    s=screen(q,w,binary,seconds=4)
    result={True:'rejected',False:'found',None:'unknown'}[s]
    rec=dict(id=r['id'],table=t,upper=M,binary_floor=r['binary_floor'],screen=result,seconds=time.monotonic()-at)
    stats[result]+=1
    if s:
        raw,digest=emit(q,w);rec.update(witness=w,sha256=digest,bytes=len(raw));stats['static']+=1
    out.append(rec)
    print(rec['id'],result,round(rec['seconds'],2),dict(stats),flush=True)
    Path(sys.argv[3]).write_text(json.dumps(dict(counts=dict(stats),population=len(eligible),seconds=time.monotonic()-start,rows=out),indent=2)+'\n')
