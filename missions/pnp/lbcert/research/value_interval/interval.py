"""Bounded monotone circuit synthesis using care-interval interpolation.

A constructive upper bound only. Each result must be independently replayed.
Truth tables are LSB-first. No network, lease, compiler or publisher access.
"""
from functools import lru_cache
from itertools import combinations
import time

ZERO=('c',0)
ONE=('c',1)

def full(n):
    return (1<<(1<<n))-1

@lru_cache(64)
def input_masks(n):
    return tuple(sum(1<<r for r in range(1<<n) if r>>i&1) for i in range(n))

@lru_cache(100000)
def gates(e):
    if e[0] in ('x','c'):
        return frozenset()
    return gates(e[1])|gates(e[2])|{e}

def rank(e):
    return len(gates(e)),e

def join(op,a,b):
    if a==b:return a
    neutral,absorb=(ONE,ZERO) if op=='and' else (ZERO,ONE)
    if a==absorb or b==absorb:return absorb
    if a==neutral:return b
    if b==neutral:return a
    other='or' if op=='and' else 'and'
    if a[0]==other and b in a[1:]:return b
    if b[0]==other and a in b[1:]:return a
    return (op,*sorted((a,b)))

@lru_cache(100000)
def remap(e,indices):
    if e[0]=='x':return ('x',indices[e[1]])
    if e[0]=='c':return e
    return join(e[0],remap(e[1],indices),remap(e[2],indices))

@lru_cache(100000)
def split(n,t,i):
    stride=1<<i; mask=(1<<stride)-1
    a=b=0
    for j in range(0,1<<n,2*stride):
        a|=((t>>j)&mask)<<(j//2)
        b|=((t>>(j+stride))&mask)<<(j//2)
    return a,b

@lru_cache(100000)
def support(n,t):
    return tuple(i for i in range(n) if len(set(split(n,t,i)))==2)

def compress(n,t,inds):
    for i in reversed(range(n)):
        if i not in inds:
            t=split(n,t,i)[0];n-=1
    return t

def expand(n,t,indices):
    return sum((t>>sum(((r>>i)&1)<<j for j,i in enumerate(indices))&1)<<r
               for r in range(1<<n))

def close(n,t,up):
    f=full(n)
    for i,h in enumerate(input_masks(n)):
        t |= ((t&(f^h))<<(1<<i)) if up else ((t&h)>>(1<<i))
    return t

def monotone(n,t):
    return all(a&~b==0 for a,b in (split(n,t,i) for i in range(n)))

@lru_cache(16)
def library(n,depth=3):
    """Small formula library; each stored expression is replayed by bit ops."""
    f=full(n)
    known={0:ZERO,f:ONE}
    layers=[{m:('x',i) for i,m in enumerate(input_masks(n))}]
    known.update(layers[0])
    for k in range(1,depth+1):
        new={}
        for a in range((k-1)//2+1):
            b=k-1-a
            for x,e in layers[a].items():
                for y,g in layers[b].items():
                    for op,v in (('and',x&y),('or',x|y)):
                        if v in known:continue
                        q=join(op,e,g)
                        if v not in new or rank(q)<rank(new[v]):new[v]=q
        known.update(new);layers.append(new)
    return tuple(sorted(known.items(),key=lambda p:rank(p[1])))


@lru_cache(16)
def library_index(n,depth):
    rows=library(n,depth)
    ones=[0]*(1<<n)
    for j,(table,_) in enumerate(rows):
        while table:
            bit=table&-table
            ones[bit.bit_length()-1]|=1<<j
            table^=bit
    return rows,tuple(ones),(1<<len(rows))-1

def compatible(n,depth,lo,hi,width):
    rows,ones,allowed=library_index(n,depth)
    for mask,want in ((lo,True),(full(n)^hi,False)):
        while mask and allowed:
            bit=mask&-mask;mask^=bit
            selected=ones[bit.bit_length()-1]
            allowed&=selected if want else ~selected
    out=[]
    while allowed and len(out)<width:
        bit=allowed&-allowed;allowed^=bit
        out.append(rows[bit.bit_length()-1][1])
    return tuple(out)

def emit(e,n):
    gs=[];w={('x',i):i for i in range(n)}
    def visit(q):
        if q in w:return w[q]
        if q[0]=='c':raise ValueError('unexpected constant gate')
        op,a,b=q
        aa,bb=visit(a),visit(b)
        v=n+len(gs);w[q]=v;gs.append((op,[aa,bb]))
        return v
    return gs,visit(e)

def replay(n,t,gs,o):
    w=list(input_masks(n));f=full(n)
    for op,args in gs:
        if any(type(i)!=int or not 0<=i<len(w) for i in args):return False
        if op=='and' and len(args)==2:w.append(w[args[0]]&w[args[1]])
        elif op=='or' and len(args)==2:w.append(w[args[0]]|w[args[1]])
        elif op=='not' and len(args)==1:w.append(f^w[args[0]])
        else:return False
    return type(o)==int and 0<=o<len(w) and w[o]==t

class Solver:
    def __init__(self,width=2,depth=3,interpolation=True,max_splits=4):
        self.width=width;self.depth=depth
        self.interpolation=interpolation;self.max_splits=max_splits
        self.deadline=float('inf')
        self.solve=lru_cache(40000)(self._solve)
        self.between=lru_cache(40000)(self._between)

    def check(self):
        if time.monotonic()>=self.deadline:raise TimeoutError

    def _between(self,n,lo,hi):
        if lo&~hi:raise ValueError('empty care interval')
        if not self.interpolation:return ()
        return compatible(n,self.depth,lo,hi,self.width)

    def _solve(self,n,t):
        self.check()
        if t==0:return (ZERO,)
        if t==full(n):return (ONE,)
        inds=support(n,t)
        if len(inds)<n:
            return tuple(remap(e,inds) for e in self.solve(len(inds),compress(n,t,inds)))
        if n==1:return (('x',0),)
        # A small direct circuit is useful even when cofactor decompositions
        # would rediscover it. A dependent n-input circuit needs n-1 gates.
        direct=[e for v,e in library(n,min(self.depth,3)) if v==t] if n<=4 else []
        if direct and rank(direct[0])[0]==n-1:return tuple(direct)
        candidates=set(direct)
        choices=[(i,*split(n,t,i)) for i in range(n)]
        choices.sort(key=lambda p:(len(support(n-1,p[1]))+len(support(n-1,p[2])),p[0]))
        if n>=6:choices=choices[:self.max_splits]
        for i,a,b in choices:
            self.check()
            if a&~b:raise ValueError('nonmonotone input')
            ix=tuple(j for j in range(n) if j!=i);x=('x',i)
            diff=b&~a
            lo=close(n-1,diff,True)
            hi=full(n-1)^close(n-1,diff,False)
            # f = a OR (x AND g) for diff <= g <= b.
            # f = b AND (x OR h) for a <= h <= complement(diff).
            aa=self.solve(n-1,a);bb=self.solve(n-1,b)
            gg=set(bb)|set(self.solve(n-1,lo))|set(self.between(n-1,diff,b))
            hh=set(aa)|set(self.solve(n-1,hi))|set(self.between(n-1,a,full(n-1)^diff))
            for l in aa:
                for r in gg:
                    candidates.add(join('or',remap(l,ix),join('and',x,remap(r,ix))))
            for l in bb:
                for r in hh:
                    candidates.add(join('and',remap(l,ix),join('or',x,remap(r,ix))))
        return tuple(sorted(candidates,key=rank)[:self.width])

    def witness(self,n,t,seconds=.5):
        if not 1<=n<=7 or not 0<t<full(n):return None
        neg=not monotone(n,t)
        target=t^full(n) if neg else t
        if not monotone(n,target):return None
        self.deadline=time.monotonic()+seconds
        try:
            e=self.solve(n,target)[0]
            gs,o=emit(e,n)
        except TimeoutError:
            return None
        if neg:
            gs.append(('not',[o]));o=n+len(gs)-1
        if not replay(n,t,gs,o):raise AssertionError('witness replay')
        return gs,o
