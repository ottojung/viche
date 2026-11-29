"""Bounded alternative biclique cover optimization on one-hot matrix promises."""
import argparse
from collections import Counter
import itertools
import json
import math
from pathlib import Path
import random
import time

from search import evaluate, matrix_inputs, load

def bits(x):
    while x:
        b=x&-x
        yield b.bit_length()-1
        x-=b

def cells(n,r,c):
    return sum(c<<(i*n) for i in bits(r))

def rectangles(n,gates):
    """Extract mixed clauses of the accepted 180-gate control."""
    v=[1<<i for i in range(2*n)]
    result=[];m=(1<<n)-1
    for o,a,b in gates:
        if not o and v[a] and v[b]:
            x,y=v[a],v[b]
            if x&y:raise ValueError("overlapping mixed clauses")
            result.extend((r,c) for r,c in ((x&m,y>>n),(y&m,x>>n)) if r and c)
        v.append(v[a]|v[b] if o and v[a] and v[b] else 0)
    return result

def candidates(rows):
    n=len(rows);inter={(1<<n)-1}
    for r in rows:
        inter|={r&v for v in inter}
        inter.discard(0)
        if len(inter)>50000:raise ValueError("candidate cap")
    out=set()
    for c in inter:
        r=sum(1<<i for i,v in enumerate(rows) if v&c==c)
        if r:out.add((r,c))
    return sorted(out)

def build(n,rect,pairs,rng):
    """Greedy shared OR synthesis of paired or singleton rectangles."""
    clauses=[]
    for a,b in pairs:
        r,c=rect[a]
        if b is None:clauses.extend([r,c<<n])
        else:
            s,t=rect[b]
            if r&s or c&t:raise ValueError("overlapping pair")
            clauses.extend([r|(t<<n),s|(c<<n)])
    sets=[set(bits(x)) for x in clauses];g=[]
    def merge(a,b):
        w=2*n+len(g);g.append((1,a,b))
        for s in sets:
            if a in s and b in s:s.difference_update((a,b));s.add(w)
    while True:
        cnt=Counter(p for s in sets for p in itertools.combinations(sorted(s),2))
        options=[(p,v) for p,v in cnt.items() if v>1]
        if not options:break
        a,b=max(options,key=lambda x:x[1]+rng.random()*.9)[0];merge(a,b)
    for s in sets:
        while len(s)>1:merge(*sorted(s)[:2])
    terms=[]
    for a,b in zip(sets[::2],sets[1::2]):
        terms.append(2*n+len(g));g.append((0,next(iter(a)),next(iter(b))))
    while len(terms)>1:
        a=terms.pop();b=terms.pop()
        terms.insert(0,2*n+len(g));g.append((1,a,b))
    return g,terms[0]

def pair(rect,rng):
    indices=list(range(len(rect)));rng.shuffle(indices)
    groups=[]
    while indices:
        a=min(indices,key=lambda i:sum(not (rect[i][0]&rect[j][0] or rect[i][1]&rect[j][1]) for j in indices if i!=j))
        indices.remove(a);r,c=rect[a]
        opts=[j for j in indices if not(r&rect[j][0] or c&rect[j][1])]
        b=rng.choice(opts) if opts else None
        if b is not None:indices.remove(b)
        groups.append((a,b))
    return groups

def optimize(rows,base,gates,out,seconds,seed,on_hit):
    n=len(rows)
    if not (1<=n<=64 and 0<seconds<=600 and base and all(0<=r<1<<n for r in rows) and all(0<a<1<<n and 0<b<1<<n for a,b in base)):
        raise ValueError("cover bounds")
    target=sum(r<<(i*n) for i,r in enumerate(rows));inputs=matrix_inputs(n)
    if evaluate(inputs,gates)[out]!=target:raise ValueError("bad starting circuit")
    union=0
    for a,b in base:union|=cells(n,a,b)
    if union!=target:raise ValueError("bad starting cover")
    boxes=sorted(set(candidates(rows)+base));masks=[cells(n,*r) for r in boxes]
    if any(m&~target for m in masks):raise ValueError("nonedge in candidate")
    ids={r:i for i,r in enumerate(boxes)}
    by=[[] for _ in range(n*n)]
    for j,m in enumerate(masks):
        for i in bits(m):by[i].append(j)
    rng=random.Random(seed);original=[ids[r] for r in base]
    best=len(gates);current=original;currentcost=best;bestcover=original
    end=time.monotonic()+seconds;steps=0;bestmembers=sum(a.bit_count()+b.bit_count() for a,b in base)
    while time.monotonic()<end:
        steps+=1
        if steps%40==1:current=bestcover;currentcost=best
        drop=rng.randint(min(2,len(current)),min(10,len(current)))
        chosen=list(current)
        remove=set(rng.sample(range(len(chosen)),drop))
        chosen=[j for i,j in enumerate(chosen) if i not in remove]
        missing=target
        for j in chosen:missing&=~masks[j]
        # Favor candidate cells that are most constrained.
        while missing:
            z=min(bits(missing),key=lambda i:len(by[i]))
            pool=by[z];scores=[]
            for j in pool:
                a,b=boxes[j];gain=(missing&masks[j]).bit_count()
                shared=max((a&boxes[q][0]).bit_count() for q in chosen) if chosen else 0
                other=max((b&boxes[q][1]).bit_count() for q in chosen) if chosen else 0
                raw=a.bit_count()+b.bit_count()
                cost=max(2,raw-.5*(shared+other))
                scores.append((gain/cost*(.8+.4*rng.random()),j))
            j=max(scores)[1];chosen.append(j);missing&=~masks[j]
        # Remove redundant complete boxes.
        rng.shuffle(chosen)
        for j in chosen[:]:
            missing=target
            for q in chosen:
                if q!=j:missing&=~masks[q]
            if not missing:chosen.remove(j)
        if len(chosen)>45:continue
        rect=[boxes[j] for j in chosen]
        pairs=pair(rect,rng);g,o=build(n,rect,pairs,rng)
        cost=len(g)
        if cost<best:
            if evaluate(inputs,g)[o]!=target:raise ValueError("cover replay failed")
            best=cost;bestcover=chosen[:];on_hit(g,o,rect,steps)
        if cost<=currentcost or rng.random()<math.exp((currentcost-cost)/max(1,3-(steps%40)/20)):
            current=chosen;currentcost=cost
        bestmembers=min(bestmembers,sum(a.bit_count()+b.bit_count() for a,b in rect))
    return best,steps,bestmembers,len(boxes)

def main():
    p=argparse.ArgumentParser();p.add_argument('mirror');p.add_argument('revision');p.add_argument('output',type=Path)
    p.add_argument('--seconds',type=float,default=120);p.add_argument('--seed',type=int,default=1)
    a=p.parse_args();blob,rows,g,o=load(a.mirror,a.revision,20578)
    base=rectangles(len(rows),g)
    def hit(g,o,rect,step):
        print('improvement',len(g),'trial',step,flush=True)
        a.output.write_text(json.dumps(dict(revision=a.revision,blob=blob,rows=rows,gates=g,output=o,rectangles=rect)))
    print('result',optimize(rows,base,g,o,a.seconds,a.seed,hit),flush=True)

if __name__=='__main__':main()
