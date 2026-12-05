"""All-edge proof palette optimization with immutable finite derivations.

No unrestricted lower-bound claim. Every extracted DAG is replayed.
"""
import collections,heapq,itertools,json,random,time,sys
from pathlib import Path
R=Path(__file__).resolve().parent.parent/'weighted_mixed_dec3/bphp'
sys.path.insert(0,str(R))
from orbit_palette import build,A,base
from bphp_drup import audit

def cone_proof(C,root,d):
    # d=(cone, node, leftDerivation, rightDerivation, pivot)
    stack=[d];edges=collections.defaultdict(set);seen=set()
    while stack:
        q=stack.pop();i=q[1]
        if id(q) in seen:continue
        seen.add(id(q))
        if q[2] is not None:
            a,b=q[2],q[3];edges[i].add((a[1],b[1],q[4]));stack.extend((a,b))
    # Union of finite trees always has a valid closure, even when a shared
    # clause has distinct derivations. Pick only already reachable parents.
    avail={i for i in range(len(C)) if d[0]>>i&1 and C[i] in A}
    order=sorted(avail);hints={i:None for i in avail}
    while root not in avail:
        fresh=[]
        for i,e in edges.items():
            if i in avail:continue
            q=next((x for x in sorted(e) if x[0] in avail and x[1] in avail),None)
            if q:fresh.append((i,q))
        assert fresh
        for i,q in fresh:avail.add(i);order.append(i);hints[i]=q
    need=set();todo=[root]
    while todo:
        i=todo.pop()
        if i in need:continue
        need.add(i)
        if hints[i]:todo.extend(hints[i][:2])
    order=[i for i in order if i in need];mp={i:j for j,i in enumerate(order)}
    out=[]
    for i in order:
        q=hints[i];h=None if q is None else (mp[q[0]],mp[q[1]],q[2])
        out.append([sorted(C[i]),h])
    assert audit(out,5,2)==len(out)
    return out

def run(C,E,ix,root,seed,rng,passes):
    n=len(C);der=[None]*n;score=[1e9]*n
    # Randomized low-cost subset encourages reuse of selected nodes;
    # all costs positive, no inferred proof without finite derivation.
    fav=seed if rng.random()<.75 else 0
    noise=0
    for i in range(n):
        if rng.random()<.18:noise|=1<<i
    alpha=rng.choice((0.,.1,.3,.6,1.0,2.0))
    beta=rng.choice((0.,.3,.8,1.5))
    def cost(q):
        return q.bit_count()+alpha*(q&~fav).bit_count()+beta*(q&noise).bit_count()
    for a in A:
        i=ix[a];der[i]=(1<<i,i,None,None,None);score[i]=cost(1<<i)
    order=list(range(n));rng.shuffle(order)
    # Initial unit-depth-ish pass is faster than iterating random order.
    order.sort(key=lambda i:-len(C[i]))
    for k in range(passes):
        changes=0
        if k:rng.shuffle(order)
        for i in order:
            if C[i] in A:continue
            bi=1<<i;best=score[i];choice=None
            for a,b,v in E[i]:
                x,y=der[a],der[b]
                if x is None or y is None:continue
                q=x[0]|y[0]
                if q&bi:continue
                q|=bi;s=cost(q)
                if s<best or (s==best and rng.random()<.004):
                    best=s;choice=(q,i,x,y,v)
            if choice is not None:der[i]=choice;score[i]=best;changes+=1
        if not changes:break
    if der[root] is None:return None
    return cone_proof(C,root,der[root])

def main():
    secs=float(sys.argv[1]);rng=random.Random(20261204);st=time.monotonic()
    C,E,ix=build();root=ix[frozenset()]
    print('palette',len(C),'edges',sum(map(len,E)),flush=True)
    best=base;seed=sum(1<<i for i in {ix[frozenset(c)] for c,h in best});i=0;sizes=collections.Counter()
    while time.monotonic()-st<secs:
        q=run(C,E,ix,root,seed,rng,rng.randrange(3,9));i+=1
        if q:
            sizes[len(q)]+=1
            if len(q)<len(best):
                best=q;seed=sum(1<<i for i in {ix[frozenset(c)] for c,h in best})
                Path('dag-best.json').write_text(json.dumps(dict(proof=best,length=len(best),trial=i),indent=2)+'\n')
                print('improved',i,len(best),round(time.monotonic()-st,1),flush=True)
        if i%10==0:print('progress',i,len(best),round(time.monotonic()-st,1),flush=True)
        if len(best)<=127:break
    print('FINAL',i,len(best),sorted(sizes.items()),flush=True)
if __name__=='__main__':main()
