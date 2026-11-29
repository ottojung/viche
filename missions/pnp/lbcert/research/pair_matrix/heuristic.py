"""Shared OR-subexpression synthesis for complementary promised matrices.

Both outputs are generated together. DNF uses ANDs of arbitrary mixed
row/column OR selectors; CNF covers the zero cells with excluded rectangles.
All selected expressions are replayed independently on the complete promise.
"""
import argparse
from collections import Counter
from itertools import combinations
import json
import random
import time
from pathlib import Path
from sat import inputs,replay

FULL=65535
RAW=inputs(4)
OR=[0]*256
for m in range(1,256):
    b=m&-m
    OR[m]=OR[m^b]|RAW[b.bit_length()-1]
# Keep distinct wire subsets: equivalent promised signals can share differently.
SELECT=[m for m in range(1,256) if OR[m]!=FULL or m.bit_count()==4]
TERMS=[(a,b,OR[a]&OR[b]) for a in SELECT for b in SELECT if a<=b and OR[a]&OR[b]]

def candidates(target,cnf):
    if cnf:
        return [(m,0,FULL^OR[m]) for m in SELECT if FULL^OR[m] and not (FULL^OR[m])&target]
    # Exclude terms outside the target. A term may be a single OR signal.
    return [(a,b,v) for a,b,v in TERMS if not v&~target]

def build(spec,rng):
    clauses={a for _,cover in spec for a,b,v in cover}
    clauses.update(b for _,cover in spec for a,b,v in cover if b)
    sets={m:set(i for i in range(8) if m>>i&1) for m in sorted(clauses)}
    gates=[];cache={}
    def gate(op,a,b):
        if a==b:return a
        key=(op,min(a,b),max(a,b))
        if key not in cache:
            cache[key]=8+len(gates);gates.append(key)
        return cache[key]
    while True:
        counts=Counter(p for s in sets.values() for p in combinations(sorted(s),2))
        if not counts:break
        a,b=max(counts,key=lambda p:counts[p]+rng.random()*.9)
        w=gate(1,a,b)
        for s in sets.values():
            if a in s and b in s:s.remove(a);s.remove(b);s.add(w)
    w={m:next(iter(s)) for m,s in sets.items()}
    outs=[]
    for cnf,cover in spec:
        ts=[gate(0,w[a],w[b]) if b else w[a] for a,b,v in cover]
        ts=list(dict.fromkeys(ts));rng.shuffle(ts)
        while len(ts)>1:
            ts.append(gate(0 if cnf else 1,ts.pop(),ts.pop()))
        outs.append(ts[0])
    return gates,outs

def greedy(target,cnf,items,used,rng):
    need=FULL^target if cnf else target
    have=0;chosen=[]
    while have!=need:
        opts=[]
        for a,b,v in items:
            gain=(v&~have).bit_count()
            if not gain:continue
            cost=(a.bit_count()-1 if a not in used else 0)
            if b and b!=a:cost+=1+(b.bit_count()-1 if b not in used else 0)
            score=gain/(cost+1)*rng.uniform(.6,1.4)
            opts.append((score,a,b,v))
        if not opts:return None
        _,a,b,v=max(opts);have|=v;chosen.append((a,b,v))
        used.add(a)
        if b:used.add(b)
    rng.shuffle(chosen)
    for j in range(len(chosen)-1,-1,-1):
        c=0
        for k,t in enumerate(chosen):
            if k!=j:c|=t[2]
        if c==need:chosen.pop(j)
    return chosen

def search(mask,seconds=5,seed=0):
    if mask in (0,FULL):raise ValueError("nonconstant mask required")
    rng=random.Random(seed);best=None;trials=0
    goals=[mask,FULL^mask]
    opts={(j,b):candidates(v,b) for j,v in enumerate(goals) for b in (0,1)}
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        order=[0,1];rng.shuffle(order);used=set();spec=[None,None]
        for j in order:
            cnf=rng.randrange(2);c=greedy(goals[j],cnf,opts[j,cnf],used,rng)
            if not c:break
            spec[j]=(cnf,c)
        else:
            gates,outputs=build(spec,rng);trials+=1
            if replay(4,gates,outputs)!=tuple(goals):raise ValueError("replay mismatch")
            if best is None or len(gates)<len(best["gates"]):
                best=dict(gates=gates,outputs=outputs,trial=trials)
    return dict(mask=mask,trials=trials,**(best or {}))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mask",type=int,default=862);p.add_argument("--seconds",type=float,default=10)
    p.add_argument("--seed",type=int,default=4074);p.add_argument("--output",type=Path)
    a=p.parse_args();r=search(a.mask,a.seconds,a.seed)
    print("result",len(r.get("gates",[])),r,flush=True)
    if a.output:a.output.write_text(json.dumps(r,indent=2)+"\n")

if __name__=="__main__":main()
