"""General truth-table first-gate contraction, including opposite signs.
Numerical research only, not a certificate emitter."""
from functools import lru_cache
from itertools import combinations,product
N=7
FULL=(1<<(1<<N))-1
X=[sum(1<<r for r in range(1<<N) if r>>i&1) for i in range(N)]
def restrict(t,i,c):
    m=X[i];s=1<<i
    if c:
        q=t&m;return q|(q>>s)
    q=t&(FULL^m);return q|(q<<s)
def identify(t,i,j,neg):
    a=restrict(t,j,neg);b=restrict(t,j,not neg)
    return (a&(FULL^X[i]))|(b&X[i])
@lru_cache(maxsize=500000)
def active(t):
    return tuple(i for i in range(N) if restrict(t,i,False)!=restrict(t,i,True))
def nc(t):return t not in (0,FULL)
@lru_cache(maxsize=500000)
def lower(t):
    # Output negation is free.
    if t&1:return lower(t^FULL)
    vs=active(t)
    if len(vs)<=1:return 0
    R={(i,c):restrict(t,i,c) for i in vs for c in (False,True)}
    B={ic:lower(g) for ic,g in R.items()}
    best=0
    for i in vs:
        for c in (False,True):
            if nc(R[i,c]):best=max(best,B[i,c]+1)
        if all(nc(R[i,c]) for c in (False,True)):
            best=max(best,min(B[i,False],B[i,True])+2)
    def opt(i,j,s,u):
        if i not in active(R[j,not u]):return 0
        return max((B[i,c]+delta for c,delta in ((not s,3),(s,2)) if nc(R[i,c])),default=0)
    opts=[]
    for i,j in combinations(vs,2):
        c=1+max(lower(identify(t,i,j,False)),lower(identify(t,i,j,True)))
        for s,u in product((False,True),repeat=2):
            opts.append(max(c,opt(i,j,s,u),opt(j,i,u,s)))
    return max(best,min(opts))
