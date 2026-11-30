"""Construct and independently audit factored graph-property circuits.

Research only: no acquisition, compilation or publication. Input edge
ordering is lexicographic pairs of the n vertices. All 2^15 rows are audited.
"""
import itertools
import json
import random
import time

def minimal(xs):
    out=[]
    for x in sorted(set(xs),key=lambda x:(x.bit_count(),x)):
        if not any(x&y==y for y in out):
            out.append(x)
    return tuple(out)

def bits(x):
    while x:
        b=x&-x;yield b.bit_length()-1;x-=b

def masks(n):
    edges=list(itertools.combinations(range(n),2))
    idx={e:i for i,e in enumerate(edges)}
    def mask(es):
        return sum(1<<idx[tuple(sorted(e))] for e in set(map(lambda q:tuple(sorted(q)),es)))
    cycles={mask(zip((0,)+p,p+(0,))) for p in itertools.permutations(range(1,n))}
    # Complement graph: a proper three-colouring is a partition into
    # at most three independent classes, i.e. cliques in the complement.
    color=set()
    for c in itertools.product(range(3),repeat=n):
        if c[0]:continue
        color.add(mask(e for e in edges if c[e[0]]==c[e[1]]))
    return len(edges),minimal(cycles),minimal(color)

def dual(n,terms):
    """Minimal hitting sets; exactly the CNF clauses of the same monotone DNF."""
    out=(0,)
    for t in terms:
        out=minimal(x if x&t else x|(1<<i) for x in out for i in (list(bits(t)) if not x&t else [0]))
    return out

class Builder:
    def __init__(self,n,op,rng,noise):
        self.n=n;self.op=op;self.outer=1-op;self.rng=rng;self.noise=noise
        self.g=[];self.intern={};self.memo={}
    def gate(self,op,a,b):
        if a==b:return a
        a,b=sorted((a,b));key=(op,a,b)
        if key not in self.intern:
            self.intern[key]=self.n+len(self.g);self.g.append(key)
        return self.intern[key]
    def join(self,op,ws):
        ws=sorted(set(ws))
        while len(ws)>1:
            existing=[(a,b) for a,b in itertools.combinations(ws,2) if (op,a,b) in self.intern]
            if existing:a,b=self.rng.choice(existing)
            else:a,b=self.rng.sample(ws,2)
            w=self.gate(op,a,b)
            ws=sorted(set(ws)-{a,b}|{w})
        return ws[0]
    def formula(self,ts):
        ts=minimal(ts)
        if ts in self.memo:return self.memo[ts]
        if len(ts)==1:
            out=self.join(self.op,list(bits(ts[0])))
        else:
            freq={}
            for t in ts:
                for i in bits(t):freq[i]=freq.get(i,0)+1
            # Pick common variable using estimated savings plus randomized
            # tie-breaking, and factor the entire common intersection.
            i=max(freq,key=lambda x:(freq[x]-1)*(1+self.noise*self.rng.random()))
            group=[t for t in ts if t&(1<<i)]
            if len(group)==1:
                out=self.join(self.outer,[self.formula((t,)) for t in ts])
            else:
                common=group[0]
                for t in group[1:]:common&=t
                residual=[t&~common for t in group]
                a=self.join(self.op,list(bits(common)))
                if 0 not in residual:a=self.gate(self.op,a,self.formula(residual))
                rest=[t for t in ts if not t&(1<<i)]
                out=self.gate(self.outer,a,self.formula(rest)) if rest else a
        self.memo[ts]=out
        return out

def audit(n,terms,gates,out,neg_inputs=False):
    total=1<<n;full=(1<<total)-1
    # Independently compute the specification, not the construction trace.
    target=sum(1<<x for x in range(total) if any(x&t==t for t in terms))
    wires=[sum(1<<x for x in range(total) if x>>i&1) for i in range(n)]
    if neg_inputs:wires=[full^x for x in wires]
    for op,a,b in gates:
        if op not in (0,1) or not 0<=a<len(wires) or not 0<=b<len(wires):return False
        wires.append(wires[a]|wires[b] if op else wires[a]&wires[b])
    if neg_inputs:
        target=sum(1<<x for x in range(total) if target>>(total-1-x)&1)
    return 0<=out<len(wires) and wires[out]==target

def hamilton_matching():
    """Each 6-cycle splits into two edge-disjoint perfect matchings.
    Enumerate the six 1-factorizations and detect a pair within any.
    """
    edges=list(itertools.combinations(range(6),2))
    ms=[sum(1<<i for i in q) for q in itertools.combinations(range(15),3)
        if len(set(v for i in q for v in edges[i]))==6]
    cliques=[q for q in itertools.combinations(range(len(ms)),5)
             if all(not ms[a]&ms[b] for a,b in itertools.combinations(q,2))]
    assert len(ms)==15 and len(cliques)==6
    pairs={tuple(sorted((a,b))) for q in cliques for a,b in itertools.combinations(q,2)}
    assert pairs=={(a,b) for a,b in itertools.combinations(range(15),2) if not ms[a]&ms[b]}
    g=[]
    def add(op,a,b):
        g.append((op,a,b));return 15+len(g)-1
    def join(op,ws):
        w=ws[0]
        for x in ws[1:]:w=add(op,w,x)
        return w
    w=[join(0,list(bits(m))) for m in ms]
    def threshold(ws):
        a=add(0,*ws[:2]); b=add(1,*ws[:2])
        for i,x in enumerate(ws[2:]):
            a=add(1,a,add(0,b,x))
            if i<len(ws)-3:b=add(1,b,x)
        return a
    o=join(1,[threshold([w[i] for i in q]) for q in cliques])
    assert audit(15,masks(6)[1],g,o)
    return g,o

def experiment(seconds=60):
    n,cycles,colors=masks(6)
    cases=[("hamilton",cycles,False,70),("three_color",colors,True,80)]
    rng=random.Random(2601130)
    best={};trials=0
    for name,ts,neg,bound in cases:
        clauses=dual(n,ts)
        print(name,"minterms",len(ts),"clauses",len(clauses),"bound",bound,flush=True)
        best[name]={"cost":10**9}
        cases2=[(0,ts),(1,clauses)]
        # Keep the original specification and alternate DNF/CNF factoring.
        budget=seconds/2;deadline=time.monotonic()+budget
        while time.monotonic()<deadline:
            for op,terms in cases2:
                b=Builder(n,op,rng,rng.choice([0,.25,.7,1.5,3.]))
                out=b.formula(terms);cost=len(b.g)+(n if neg else 0);trials+=1
                if cost<best[name]["cost"]:
                    assert audit(n,ts,b.g,out,neg)
                    best[name]=dict(cost=cost,gates=b.g,output=out,neg_inputs=neg,
                                    terms=len(ts),clauses=len(clauses),bound=bound)
                    print(name,"best",cost,"trial",trials,flush=True)
    g,o=hamilton_matching()
    best["hamilton_matching"]=dict(cost=len(g),gates=g,output=o,bound=70)
    best["trials"]=trials
    return best

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--seconds",type=float,default=60);p.add_argument("--out",required=True)
    a=p.parse_args()
    result=experiment(a.seconds)
    with open(a.out,"w") as f:json.dump(result,f,indent=2)
