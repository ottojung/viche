"""Independent literal-set RUP replay and proof deletion."""
import itertools
import json
import random
from pathlib import Path
import sys
import time

def php(pigeons,holes):
    def v(p,h):return p*holes+h+1
    rows=[frozenset(v(p,h) for h in range(holes)) for p in range(pigeons)]
    cols=[frozenset((-v(p,h),-v(q,h))) for h in range(holes)
          for p,q in itertools.combinations(range(pigeons),2)]
    return rows+cols

def rup(base,learned,clause):
    known=set(-x for x in clause)
    while True:
        changed=False
        for c in itertools.chain(base,learned):
            if known.intersection(c):continue
            un=[l for l in c if -l not in known]
            if not un:return True
            if len(un)==1:
                known.add(un[0]);changed=True
        if not changed:return False

def verify(base,proof,nvars):
    if not proof or proof[-1] or any(not c for c in proof[:-1]):return False
    return all(all(1<=abs(l)<=nvars and -l not in c for l in c)
               and rup(base,proof[:i],c) for i,c in enumerate(proof))

def prune(base,proof,nvars,rng):
    proof=list(proof)
    changed=True
    while changed:
        changed=False
        indices=list(range(len(proof)-1));rng.shuffle(indices)
        for i in indices:
            q=proof[:i]+proof[i+1:]
            if verify(base,q,nvars):
                proof=q;changed=True;break
    return proof

def strengthen(base,proof,rng):
    out=[]
    for c in proof:
        q=set(c);ls=list(c);rng.shuffle(ls)
        for l in ls:
            if rup(base,out,q-{l}):q.remove(l)
        out.append(frozenset(q))
        if not q:break
    return out

def optimize(base,seed,nvars,seconds,rng):
    best=list(seed);end=time.monotonic()+seconds;trials=0
    while time.monotonic()<end:
        q=strengthen(base,best,rng)
        q=prune(base,q,nvars,rng);trials+=1
        if len(q)<len(best):
            best=q;print("improved",len(best),flush=True)
        # Swap independent neighboring or nonadjacent lines, then
        # repeat strengthening and deletion; always check the whole run.
        if len(q)>2:
            i,j=rng.sample(range(len(q)-1),2)
            q[i],q[j]=q[j],q[i]
            if verify(base,q,nvars):
                q=strengthen(base,q,rng)
                q=prune(base,q,nvars,rng)
                if len(q)<=len(best):best=q
    return best,trials

def main(path,output,seconds):
    d=json.loads(Path(path).read_text())
    m,n=d["pigeons"],d["holes"];base=php(m,n)
    seed=[frozenset(c) for c in d["clauses"]]
    if not verify(base,seed,m*n):raise ValueError("seed invalid")
    q,trials=optimize(base,seed,m*n,seconds,random.Random(20261129))
    assert verify(base,q,m*n)
    print("seed",len(seed),"best",len(q),"trials",trials,flush=True)
    Path(output).write_text(json.dumps(dict(pigeons=m,holes=n,source=d["source"],
        clauses=[sorted(c) for c in q],trials=trials),indent=2)+"\n")
if __name__=="__main__":
    main(sys.argv[1],sys.argv[2],int(sys.argv[3]))
