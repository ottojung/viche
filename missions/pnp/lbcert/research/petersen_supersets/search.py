"""Joint two-output supergraph synthesis on the ten-vertex Petersen graph.

Research only; a failed search is not a lower bound. Independently replay
all 1024 assignments of every found witness.
"""
import argparse
import itertools
import json
import random
import time
from pathlib import Path

N=10
EDGES=((0,1),(1,2),(2,3),(3,4),(4,0),(0,5),(1,6),(2,7),(3,8),(4,9),
       (5,7),(7,9),(9,6),(6,8),(8,5))
EM=[(1<<a)|(1<<b) for a,b in EDGES]
FULL=(1<<len(EM))-1
INDEP=[x for x in range(1<<N) if all(x&e!=e for e in EM)]
MAXIMAL=[x for x in INDEP if not any(x!=y and x&y==x for y in INDEP)]
IFULL=(1<<len(MAXIMAL))-1

def terms():
    """A term is OR(A) AND OR(B); its exact edge and false-set footprints."""
    opts={}
    for a in range(1,1<<N):
        if a.bit_count()>5:continue
        for b in range(1,a+1):
            if a&b or b.bit_count()>5:continue
            ep=sum(1<<j for j,e in enumerate(EM) if e&a and e&b)
            if not ep:continue
            ip=sum(1<<j for j,x in enumerate(MAXIMAL) if x&a and x&b)
            if ip==IFULL:continue
            cost=a.bit_count()+b.bit_count()-1
            key=(a,b)
            opts[key]=(ep,ip,cost)
    return opts

def circuit(left,right):
    gates=[];memo={}
    def gate(op,a,b):
        if a==b:return a
        key=(op,min(a,b),max(a,b))
        if key not in memo:
            memo[key]=11+len(gates);gates.append((op,[a,b]))
        return memo[key]
    # Share all OR pair subexpressions across both output cones.
    masks=sorted(set(x for a,b in left+right for x in (a,b)))
    sets={m:set(i for i in range(N) if m>>i&1) for m in masks}
    while True:
        counts={}
        for s in sets.values():
            for a,b in itertools.combinations(sorted(s),2):
                counts[a,b]=counts.get((a,b),0)+1
        if not counts:break
        (a,b),_=max(counts.items(),key=lambda q:(q[1],-q[0][0],-q[0][1]))
        w=gate("or",a,b)
        for s in sets.values():
            if a in s and b in s:s.remove(a);s.remove(b);s.add(w)
    w={m:next(iter(s)) for m,s in sets.items()}
    ls=[gate("and",w[a],w[b]) for a,b in left]
    rs=[gate("and",w[a],w[b]) for a,b in right]
    common=sorted(set(ls)&set(rs))
    def union(xs):
        q=xs[0]
        for x in xs[1:]:q=gate("or",q,x)
        return q
    if common:
        c=union(common)
        ls=[c]+sorted(set(ls)-set(common));rs=[c]+sorted(set(rs)-set(common))
    return gates,[union(ls),union(rs)]

def audit(gates,outputs):
    false_pair=[False,False]
    for x in range(1<<N):
        w=[bool(x>>i&1) for i in range(N)]+[not bool(x&1)]
        for op,args in gates:
            assert all(0<=a<len(w) for a in args)
            bits=[w[a] for a in args];w.append(all(bits) if op=="and" else any(bits) if op=="or" else not bits[0])
        a,b=(w[i] for i in outputs)
        f=any(x&e==e for e in EM)
        if a and not b:false_pair[0]=True
        if b and not a:false_pair[1]=True
        if (a and b)!=f:return False
    return all(false_pair)

def greedy(opts,allowed,rng,other=()):
    cover=0;used=set();chosen=[]
    for a,b in other:used.update((a,b))
    while cover!=FULL:
        best=None;score=-1
        for a,b,e,i,c in allowed:
            gain=(e&~cover).bit_count()
            if not gain:continue
            cost=2+(a.bit_count()-1 if a not in used else 0)+(b.bit_count()-1 if b not in used else 0)
            if (a,b) in other:cost=.3
            z=gain/cost*rng.uniform(.65,1.35)
            if z>score:best=(a,b,e);score=z
        if best is None:return None
        a,b,e=best;cover|=e;chosen.append((a,b));used.update((a,b))
    for j in range(len(chosen)-1,-1,-1):
        cov=0
        for k,t in enumerate(chosen):
            if k!=j:cov|=opts[t][0]
        if cov==FULL:chosen.pop(j)
    return chosen

def run(seconds=180,seed=4074,output=Path('/tmp/viche-petersen-supersets-best.json')):
    opts=terms();items=[(a,b,*v) for (a,b),v in opts.items()]
    print("terms",len(items),"maximal independent sets",MAXIMAL,flush=True)
    # A partition assigns which output must reject each maximal independent
    # set. Every monotone false assignment extends to one maximal set.
    rng=random.Random(seed);best=999;trials=0;start=time.monotonic()
    while time.monotonic()-start<seconds:
        p=rng.randrange(1,IFULL)
        left=[v for v in items if v[3]&p==0]
        right=[v for v in items if v[3]&(IFULL^p)==0]
        a=greedy(opts,left,rng)
        if not a:continue
        b=greedy(opts,right,rng,a)
        if not b:continue
        gates,outputs=circuit(a,b);trials+=1
        if len(gates)<best and audit(gates,outputs):
            best=len(gates)
            print("best",best,"trials",trials,"partition",p,"terms",a,b,flush=True)
            output.write_text(json.dumps(dict(gates=gates,outputs=outputs,left=a,right=b,partition=p)))
            if best<=17:break
    print("done",trials,best,"elapsed",time.monotonic()-start,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seconds",type=float,default=180)
    p.add_argument("--seed",type=int,default=4074)
    p.add_argument("--output",type=Path,default=Path("/tmp/viche-petersen-supersets-best.json"))
    a=p.parse_args()
    run(a.seconds,a.seed,a.output)
