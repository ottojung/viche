"""Expand verified RUP seeds into explicit ordinary-resolution DAGs."""
import json,random,time,sys,collections
from pathlib import Path
R=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(R/'one_not_dec3'))
from resolution import Proof,php,audit
seedpaths=[R/'mixed113_rup_dec3/rup/first-best.json',R/'mixed113_rup_dec3/rup/seed-9250.json']
seeds=[json.loads(p.read_text())['clauses'] for p in seedpaths]
rng=random.Random(20261204);start=time.monotonic();end=start+210;best=10000;i=0;hist=collections.Counter()
while time.monotonic()<end:
    seed=[list(x) for x in seeds[i%len(seeds)]]
    p=Proof(php(5,4))
    # Random order of independent lines, keep the empty clause last.
    if i%3==0:
        j=rng.randrange(len(seed)-2);seed[j],seed[j+1]=seed[j+1],seed[j]
    ok=True
    for c in seed:
        r=p.trace(c,rng,i%4)
        if r is None:ok=False;break
        if not p.clauses[r]:break
    if ok and not p.clauses[r]:
        q=p.prune(r);n=audit(q,5,4);hist[n]+=1
        if n<best:
            best=n
            Path('rup-resolution-best.json').write_text(json.dumps(dict(length=n,proof=q,trial=i,seed=i%len(seeds)),indent=2)+'\n')
            print('improvement',i,n,flush=True)
    i+=1
    if i%200==0:print('progress',i,best,flush=True)
print('FINAL',i,best,sorted(hist.items()),flush=True)
