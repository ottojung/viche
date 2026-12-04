"""Exhaust all small monotone interpolants and prefer semantically shared DAGs.
Constructive, offline, bounded by width and monotonic time. No lower-bound claim.
"""
from functools import lru_cache
import time
from missions.pnp.lbcert.research.value_interval import interval as I
from missions.pnp.lbcert.research.microcircuits import library as micro
from missions.pnp.lbcert.research.residual5 import census
from missions.pnp.lbcert.research.value_factor import factoring,rewrite

@lru_cache(maxsize=8)
def tables(n):
    rows=tuple(census.monotone(n))
    ones=[0]*(1<<n)
    for i,t in enumerate(rows):
        for j in range(1<<n):
            if t>>j&1:ones[j]|=1<<i
    return rows,tuple(ones),(1<<len(rows))-1

@lru_cache(maxsize=100000)
def value(n,e):
    if e[0]=='x':return I.input_masks(n)[e[1]]
    if e[0]=='c':return I.full(n) if e[1] else 0
    a,b=value(n,e[1]),value(n,e[2])
    return a&b if e[0]=='and' else a|b

@lru_cache(maxsize=100000)
def signatures(n,e):
    if e[0] in ('x','c'):return frozenset()
    return signatures(n,e[1])|signatures(n,e[2])|{value(n,e)}

@lru_cache(maxsize=50000)
def small(n,t):
    if not t:return (I.ZERO,)
    if t==I.full(n):return (I.ONE,)
    ids=I.support(n,t)
    if len(ids)<n:return tuple(I.remap(e,ids) for e in small(len(ids),I.compress(n,t,ids)))
    es=set(micro.lookup(n,t))
    dual=I.full(n)^int(f'{t:0{1<<n}b}'[::-1],2)
    es.update(micro.dual(e) for e in micro.lookup(n,dual))
    if not es:raise ValueError(('missing small table',n,t))
    assert all(value(n,e)==t for e in es)
    return tuple(sorted(es,key=lambda e:(len(signatures(n,e)),e)))

def compatible(n,lo,hi):
    rows,ones,a=tables(n)
    for mask,want in ((lo,True),(I.full(n)^hi,False)):
        while mask and a:
            b=mask&-mask;mask^=b
            a&=ones[b.bit_length()-1] if want else ~ones[b.bit_length()-1]
    while a:
        b=a&-a;a^=b
        yield rows[b.bit_length()-1]

def emit(n,e):
    # Value-based sharing; always reconstruct reachable nodes afterward.
    vals={t:i for i,t in enumerate(I.input_masks(n))};gs=[]
    def walk(x):
        v=value(n,x)
        if v in vals:return vals[v]
        if x[0]=='c':raise ValueError('constant internal')
        op,a,b=x;aa,bb=walk(a),walk(b)
        if v in vals:return vals[v]
        k=n+len(gs);gs.append((op,[aa,bb]));vals[v]=k
        return k
    o=walk(e)
    return rewrite.compact(n,gs,o)

def score(n,a,b,extra):
    return len(signatures(n,a)|signatures(n,b))+extra

def combine(n,t,deadline,width=12):
    """Full enumeration of width-five interpolation options for a width-six table."""
    if n<=5:return small(n,t)
    if n!=6:raise ValueError('width')
    opts=set();best=[]
    for i in range(n):
        if time.monotonic()>=deadline:break
        a,b=I.split(n,t,i)
        if a==b:
            ids=tuple(j for j in range(n) if j!=i)
            return tuple(I.remap(e,ids) for e in small(n-1,a))
        if a&~b:raise ValueError('nonmonotone table')
        diff=b&~a;ids=tuple(j for j in range(n) if j!=i);x=('x',i)
        for op,base,lo,hi in [('or',a,diff,b),('and',b,a,I.full(n-1)^diff)]:
            other='and' if op=='or' else 'or'
            aa=small(n-1,base)
            for tt in compatible(n-1,lo,hi):
                if time.monotonic()>=deadline:break
                for l in aa:
                    for r in small(n-1,tt):
                        e=I.join(op,I.remap(l,ids),I.join(other,x,I.remap(r,ids)))
                        if e in opts:continue
                        opts.add(e)
                        # Exact semantic replay of retained candidates.
                        w=emit(n,e)
                        if not factoring.replay(t,n,*w):raise ValueError('interpolant replay')
                        best.append((len(w[0]),e))
                if len(best)>4*width:
                    best=sorted(best)[:width]
    return tuple(e for _,e in sorted(best)[:width])

def witness(t,n,seconds=2,width=8):
    if n not in (5,6,7):return None
    full=I.full(n);paid=0
    if not I.monotone(n,t):
        paid=1;t^=full
        if not I.monotone(n,t):return None
    end=time.monotonic()+seconds
    if n<=6:es=combine(n,t,end,width)
    else:
        # For width seven, retain exact small interpolation for cofactors
        # and use the two extremal interpolants at the outer split.
        es=set();cache={}
        def get(f):
            if f not in cache:
                if f in (0,I.full(6)):cache[f]=(I.ZERO if f==0 else I.ONE,)
                elif time.monotonic()>=end:cache[f]=()
                else:cache[f]=combine(6,f,min(end,time.monotonic()+.25),min(width,6))
            return cache[f]
        for i in range(n):
            if time.monotonic()>=end:break
            a,b=I.split(n,t,i);ix=tuple(j for j in range(n) if j!=i);x=('x',i);diff=b&~a
            for op,base,alt in [('or',a,(b,I.close(6,diff,True))),('and',b,(a,I.full(6)^I.close(6,diff,False)))]:
                other='and' if op=='or' else 'or'
                aa=get(base)
                for q in set(alt):
                    for l in aa:
                        for r in get(q):es.add(I.join(op,I.remap(l,ix),I.join(other,x,I.remap(r,ix))))
        es=tuple(es)
    best=None
    for e in es:
        w=emit(n,e)
        if not factoring.replay(t,n,*w):raise ValueError('full replay')
        if best is None or len(w[0])<len(best[0]):best=w
    if best and paid:
        g,o=best;best=g+[('not',[o])],n+len(g)
    if best and not factoring.replay(t^(full if paid else 0),n,*best):raise ValueError('paid replay')
    return best
