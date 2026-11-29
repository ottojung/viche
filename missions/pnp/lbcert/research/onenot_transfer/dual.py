"""Dual CNF/DNF factoring with shared gates, audited on all 256 rows."""
import argparse
import collections
import itertools
import json
from pathlib import Path
import random
import time
from bench_signed import truth
from test_signed import masks

class Builder:
    def __init__(self,n,rng):
        self.n=n;self.rng=rng;self.full=(1<<(1<<n))-1
        self.v=list(masks(n,range(1<<n)));self.g=[];self.by={x:i for i,x in enumerate(self.v)}
        self.memo={}
    def gate(self,op,a,b):
        v=self.v[a]&self.v[b] if op==0 else self.v[a]|self.v[b]
        if v in self.by:return self.by[v]
        i=len(self.v);self.v.append(v);self.g.append((op,a,b));self.by[v]=i;return i
    def combine(self,op,ws):
        ws=list(set(ws));self.rng.shuffle(ws)
        while len(ws)>1:
            best=None
            for a,b in itertools.combinations(ws,2):
                v=self.v[a]&self.v[b] if not op else self.v[a]|self.v[b]
                score=(v in self.by, self.rng.random())
                if best is None or score>best[0]:best=(score,a,b)
            _,a,b=best;ws.remove(a);ws.remove(b);ws.append(self.gate(op,a,b))
        return ws[0]
    def formula(self,terms,outer):
        # Outer OR for DNF, outer AND for CNF.
        terms=tuple(sorted(set(terms)))
        key=(outer,terms)
        if key in self.memo:return self.memo[key]
        if len(terms)==1:
            out=self.combine(1-outer,[i for i in range(self.n) if terms[0]>>i&1])
            self.memo[key]=out;return out
        common=terms[0]
        for t in terms[1:]:common&=t
        if common and all(t!=common for t in terms):
            out=self.gate(1-outer,self.formula((common,),outer),self.formula(tuple(t^common for t in terms),outer))
        else:
            # Factor on an input or a repeated intersection; both
            # are legitimate distributivity transformations.
            groups=collections.Counter()
            for a,b in itertools.combinations(terms,2):
                c=a&b
                if c:groups[c]+=1
            opts=[]
            for c in groups:
                hit=[t for t in terms if t&c==c]
                if len(hit)>1 and all(t!=c for t in hit):
                    saving=(len(hit)-1)*c.bit_count()
                    opts.append((saving*(.7+.6*self.rng.random()),c,hit))
            if opts and self.rng.random()<.9:
                _,c,hit=max(opts);rest=tuple(t for t in terms if t not in hit)
                a=self.gate(1-outer,self.formula((c,),outer),self.formula(tuple(t^c for t in hit),outer))
                out=self.gate(outer,a,self.formula(rest,outer)) if rest else a
            else:
                out=self.combine(outer,[self.formula((t,),outer) for t in terms])
        self.memo[key]=out;return out
    def compact(self,out):
        need=set();stack=[out]
        while stack:
            i=stack.pop()
            if i<self.n or i in need:continue
            need.add(i);_,a,b=self.g[i-self.n];stack.extend((a,b))
        ids={i:i for i in range(self.n)};g=[]
        for i,(op,a,b) in enumerate(self.g,self.n):
            if i in need:ids[i]=self.n+len(g);g.append((op,ids[a],ids[b]))
        return g,ids[out]

def evaluate(n,g,o):
    v=list(masks(n,range(1<<n)))
    for op,a,b in g:
        if op not in (0,1) or not 0<=a<len(v) or not 0<=b<len(v):raise ValueError("bad gate")
        v.append(v[a]&v[b] if op==0 else v[a]|v[b])
    return v[o]

def forms(n,edges):
    f=truth(n,edges);allv=(1<<n)-1
    dnf=tuple(sorted((1<<u)|(1<<v) for u,v in edges))
    cnf=tuple(sorted(allv^r for r,x in enumerate(f) if not x and all(f[r|1<<i] for i in range(n) if not r>>i&1)))
    return f,dnf,cnf

def search(n,edges,seconds,seed,cap,on_hit):
    f,dnf,cnf=forms(n,edges);target=sum(x<<r for r,x in enumerate(f))
    rng=random.Random(seed);best=cap;hit=None;end=time.monotonic()+seconds;trials=0;minima=[999,999]
    while time.monotonic()<end:
        outer=trials%2;trials+=1
        b=Builder(n,rng);o=b.formula(dnf if outer else cnf,outer);g,o=b.compact(o)
        if evaluate(n,g,o)!=target:raise ValueError("dual witness failed")
        minima[outer]=min(minima[outer],len(g))
        if len(g)<best:
            best=len(g);hit=(g,o);on_hit(g,o,outer,trials)
    return best,hit,trials,minima

def main():
    p=argparse.ArgumentParser();p.add_argument('targets',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--seconds',type=float,default=10);p.add_argument('--max-gap',type=int,default=2)
    a=p.parse_args()
    if not 0<a.seconds<=60:raise ValueError("seconds")
    out=[]
    for x in json.loads(a.targets.read_text()):
        if x['gap']>a.max_gap:continue
        gid=x['target'];cap=x['witness_size']
        print('start',gid,cap,flush=True)
        def save(g,o,outer,trials):
            print('hit',gid,len(g),outer,trials,flush=True)
            out.append(dict(id=gid,edges=x['edges'],gates=g,output=o,baseline=cap,floor=x['best']['estimated_full_floor']))
            a.output.write_text(json.dumps(out))
        best,_,trials,minima=search(8,x['edges'],a.seconds,1,cap,save)
        print('result',gid,best,trials,minima,flush=True)
if __name__=='__main__':main()
