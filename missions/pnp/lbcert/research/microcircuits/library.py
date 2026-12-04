"""Replayed small monotone circuits for constructive synthesis, never a lower bound."""
from functools import lru_cache
import json
from pathlib import Path
from missions.pnp.lbcert.research.value_interval import interval
from missions.pnp.lbcert.research.value_factor import factoring

HERE=Path(__file__).resolve().parent

def perm_table(t,n,p):
    return sum(((t>>x)&1)<<sum(((x>>i)&1)<<p[i] for i in range(n))
               for x in range(1<<n))

def expression(n,w):
    gs,o=w;v=[('x',i) for i in range(n)]
    for op,(a,b) in gs:v.append(interval.join(op,v[a],v[b]))
    return v[o]

@lru_cache(maxsize=1)
def load():
    rows=json.loads((HERE/'witnesses.json').read_text())
    index=json.loads((HERE/'orbits.json').read_text())
    if len(rows)!=208 or len(index)!=7020:raise ValueError('incomplete microcircuit index')
    es=[]
    for r in rows:
        n,t,w=r['n'],r['table'],r['witness']
        if (not 1<=n<=5 or len(interval.support(n,t))!=n
            or not interval.monotone(n,t) or not 0<t<interval.full(n)
            or len(w[0])!=r['upper']
            or any(op not in ('and','or') for op,_ in w[0])
            or not factoring.replay(t,n,*w)):
            raise ValueError('invalid stored microcircuit')
        es.append(expression(n,w))
    return rows,index,es

@lru_cache(maxsize=10000)
def lookup(n,t):
    rows,index,es=load()
    hit=index.get(f'{n}:{t}')
    if hit is None:return ()
    i,ps=hit;r=rows[i]
    if r['n']!=n:raise ValueError('microcircuit width mismatch')
    out=set()
    for p in ps:
        if sorted(p)!=list(range(n)) or perm_table(r['table'],n,p)!=t:
            raise ValueError('invalid microcircuit permutation')
        out.add(interval.remap(es[i],tuple(p)))
    return tuple(sorted(out,key=interval.rank)[:4])

@lru_cache(maxsize=20000)
def dual(e):
    if e[0]=='x':return e
    return interval.join('or' if e[0]=='and' else 'and',dual(e[1]),dual(e[2]))

class Solver(interval.Solver):
    def _solve(self,n,t):
        self.check()
        if 1<=n<=5 and 0<t<interval.full(n):
            direct=lookup(n,t)
            if direct:
                dt=sum((1-(t>>(((1<<n)-1)^x)&1))<<x for x in range(1<<n))
                opts=set(direct)|{dual(e) for e in lookup(n,dt)}
                self.check()
                return tuple(sorted(opts,key=interval.rank)[:self.width])
        return super()._solve(n,t)
