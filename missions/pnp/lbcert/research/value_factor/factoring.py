"""Bounded algebraic factoring of monotone truth tables (constructive only)."""
from functools import lru_cache
from itertools import combinations
import random
import time

def minterms(t,n):
    return tuple(x for x in range(1<<n) if t>>x&1 and
                 all(not (t>>(x^(1<<i))&1) for i in range(n) if x>>i&1))

def normalize(terms):
    a=[]
    for x in sorted(set(terms),key=lambda x:(x.bit_count(),x)):
        if not any(y&x==y for y in a):a.append(x)
    return tuple(sorted(a))

def synthesize(table,n,seconds=.12,trials=24,all_variants=False):
    if not 1<=n<=8:return None
    full=(1<<(1<<n))-1
    if not 0<table<full:return None
    if any(table>>r&1 and not(table>>(r|1<<i)&1) for r in range(1<<n) for i in range(n)):return None
    stop=time.monotonic()+seconds
    var=tuple(('x',i) for i in range(n))
    zero,one=('c',0),('c',1)
    def combine(op,a,b):
        if a==b:return a
        neutral,absorb=(one,zero) if op=='and' else (zero,one)
        if a==neutral:return b
        if b==neutral:return a
        if a==absorb or b==absorb:return absorb
        return (op,*sorted((a,b)))
    def flatten(op,es):
        es=list(es)
        if not es:return one if op=='and' else zero
        while len(es)>1:
            es=[combine(op,es[i],es[i+1]) if i+1<len(es) else es[i] for i in range(0,len(es),2)]
        return es[0]
    def literal(m):return flatten('and',[var[i] for i in range(n) if m>>i&1])
    def emit(e,dual):
        wires={x:i for i,x in enumerate(var)};gs=[]
        def walk(x):
            if x in wires:return wires[x]
            if x[0]=='c':raise ValueError('constant intermediate')
            a,b=walk(x[1]),walk(x[2]);op=x[0]
            if dual:op='or' if op=='and' else 'and'
            w=n+len(gs);gs.append((op,[a,b]));wires[x]=w
            return w
        return gs,walk(e)
    # NB evaluate after emit recursion (the list is mutated in place).
    dualtable=sum((1^(table>>(((1<<n)-1)^x)&1))<<x for x in range(1<<n))
    best=None
    variants=[]
    for trial in range(trials):
        if trial and time.monotonic()>stop:break
        dual=bool(trial%2);base=dualtable if dual else table
        rng=random.Random(trial//2)
        @lru_cache(None)
        def factor(terms):
            if not terms:return zero
            if terms==(0,):return one
            if len(terms)==1:return literal(terms[0])
            common=terms[0]
            for m in terms:common&=m
            if common:return combine('and',literal(common),factor(normalize(m&~common for m in terms)))
            # Algebraic divisors: a group with a nonempty common factor.
            # Choosing pair and larger intersections lets a shared product
            # be moved as one factor, avoiding pointless gate duplication.
            factors=set(1<<i for i in range(n))
            factors.update(a&b for a,b in combinations(terms,2) if a&b)
            choices=[]
            for f in factors:
                group=tuple(m for m in terms if m&f==f)
                if len(group)<2:continue
                gain=(len(group)-1)*f.bit_count()
                choices.append((gain,f,group))
            if not choices:return flatten('or',[literal(m) for m in terms])
            choices.sort(reverse=True)
            if trial//2:
                # Explore near-best choices, deterministically seeded.
                cap=min(len(choices),1+trial//4)
                _,f,group=choices[rng.randrange(cap)]
            else:_,f,group=choices[0]
            inside=factor(normalize(m&~f for m in group))
            other=factor(normalize(set(terms)-set(group)))
            return combine('or',combine('and',literal(f),inside),other)
        g,o=emit(factor(normalize(minterms(base,n))),dual)
        if not replay(table,n,g,o):raise AssertionError('invalid witness')
        if all_variants and (g,o) not in variants:variants.append((g,o))
        if best is None or len(g)<len(best[0]):best=(g,o)
    return variants if all_variants else best

def replay(t,n,gates,out):
    full=(1<<(1<<n))-1
    w=[sum(1<<x for x in range(1<<n) if x>>i&1) for i in range(n)]
    for op,args in gates:
        if any(type(a)!=int or not 0<=a<len(w) for a in args):return False
        if op=='not' and len(args)==1:w.append(full^w[args[0]])
        elif op=='and' and len(args)==2:w.append(w[args[0]]&w[args[1]])
        elif op=='or' and len(args)==2:w.append(w[args[0]]|w[args[1]])
        else:return False
    return type(out)==int and 0<=out<len(w) and w[out]==t

def decreasing(table,n,seconds=.12,trials=24):
    full=(1<<(1<<n))-1
    r=synthesize(full^table,n,seconds,trials)
    if r is None:return None
    g,o=r;g=g+[('not',[o])];out=n+len(g)-1
    if not replay(table,n,g,out):raise AssertionError('invalid paid NOT')
    return g,out

