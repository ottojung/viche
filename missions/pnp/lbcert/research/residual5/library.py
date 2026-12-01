"""Monotone residual lower-bound leads from a complete five-variable census.

Each base is a finite-search obligation, not a trusted theorem or receipt.
The emitter independently proves its remapped sample and exclusion in Lean.
"""
from functools import lru_cache
from itertools import combinations, permutations, product
import json
from pathlib import Path
from missions.pnp.lbcert.generators.gateelim import gen as ge
from missions.pnp.lbcert.generators.gateelim_residual.refined import Refinement

HERE=Path(__file__).resolve().parent
b=ge.bounds

def remap(mask,p):
    return sum(1<<v for i,v in enumerate(p) if mask>>i&1)

def terms(t,n):
    return b.normalize(x for x in range(1<<n) if t>>x&1)

def increasing(t,n):
    return 0<t<(1<<(1<<n))-1 and all(
        not(t>>x&1) or t>>(x|1<<i)&1
        for x in range(1<<n) for i in range(n))

def polarity(t,n):
    if increasing(t,n):return 0
    if increasing(((1<<(1<<n))-1)^t,n):return 1
    return None

def check_base(row):
    f=tuple(row['terms']);t=row['table'];B=row['bound']
    if not increasing(t,5) or f!=terms(t,5) or b.active(f)!=31:
        raise ValueError('invalid base truth table')
    if type(B)!=int or not b.lower(f)[0]==row['old']<B<=12:
        raise ValueError('invalid base bound')
    p=row['pairs']
    if not 1<=len(p)<=120 or any(
        type(a)!=int or type(z)!=int or not 0<=a<32 or not 0<=z<32
        or not(t>>a&1) or t>>z&1 for a,z in p):
        raise ValueError('invalid base pairs')
    if type(row['nodes'])!=int or not 0<=row['nodes']<=40000:
        raise ValueError('invalid screen count')
    return f

class Library(Refinement):
    def __init__(self,rows=None):
        self.b=b;self.index={}
        self.lower=lru_cache(maxsize=250000)(self._lower)
        self.find=lru_cache(maxsize=100000)(self._find)
        rows=json.loads((HERE/'bases.json').read_text()) if rows is None else rows
        for row in rows:
            f=check_base(row)
            for p in permutations(range(5)):
                key=tuple(sorted(remap(t,p) for t in f))
                old=self.index.get(key)
                if old is None or old[0]['bound']<row['bound']:
                    self.index[key]=(row,p)

    def _find(self,f):
        vs=b.indices(b.active(f))
        if len(vs)!=5:return None
        p=tuple(vs.index(i) if i in vs else 0 for i in range(max(vs)+1))
        key=tuple(sorted(remap(t,p) for t in f))
        hit=self.index.get(key)
        if hit is None:return None
        row,q=hit
        return row,tuple(vs[i] for i in q)

    def pairs(self,f,negated=False):
        row,p=self.find(f)
        if tuple(sorted(remap(t,p) for t in row['terms']))!=f:
            raise ValueError('orbit mapping mismatch')
        pairs=[(remap(a,p),remap(z,p)) for a,z in row['pairs']]
        if not all(ge.truth(f,a) and not ge.truth(f,z) for a,z in pairs):
            raise ValueError('invalid remapped samples')
        return [(z,a) for a,z in pairs] if negated else pairs

    def chosen(self,f,B):
        """Cover all first effective-gate cases using refined child bounds."""
        vs=b.indices(b.active(f))
        R={(i,c):b.rest(f,i,c) for i in vs for c in (False,True)}
        kids={ic:self.lower(g)[0] for ic,g in R.items() if b.nonconstant(g)}
        universe=set((i,j,s,u) for i,j in combinations(vs,2)
                     for s,u in product((False,True),repeat=2))
        def works(ic,x):
            i,c=ic;a,z,s,u=x
            if i==z:a,z,s,u=z,a,u,s
            return i==a and bool(b.active(R[z,not u])>>a&1) and kids[ic]+(3 if c!=s else 2)>=B
        supports={ic:{x for x in universe if works(ic,x)} for ic in kids}
        out=[]
        while universe:
            ic=max(supports,key=lambda x:len(supports[x]&universe))
            hit=supports[ic]&universe
            if not hit:raise ValueError('incomplete first-gate proof plan')
            out.append(ic);universe-=hit
        return out

    def bound(self,t,n):
        paid=polarity(t,n)
        if n not in (6,7) or paid is None:raise ValueError('unsupported polarity')
        f=terms(t^(((1<<(1<<n))-1) if paid else 0),n)
        return self.lower(f)[0],f,paid

@lru_cache(maxsize=1)
def default():
    return Library()
