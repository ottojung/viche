"""Numerical lower-bound research; contraction rule needs a Lean proof."""
from functools import lru_cache
from itertools import combinations,product
from missions.pnp.lbcert.generators.gateelim import bounds as base

@lru_cache(maxsize=250000)
def identify(f,i,j):
    """Substitute x_j := x_i; normalize monotone DNF."""
    a,b=1<<i,1<<j
    return base.normalize((t&~b)|(a if t&b else 0) for t in f)

@lru_cache(maxsize=250000)
def lower(f):
    vs=base.indices(base.active(f))
    if len(vs)<=1:return 0
    R={(i,c):base.rest(f,i,c) for i in vs for c in (False,True)}
    B={ic:lower(g) for ic,g in R.items()}
    best=0
    for i in vs:
        for c in (False,True):
            if base.nonconstant(R[i,c]):best=max(best,B[i,c]+1)
        if all(base.nonconstant(R[i,c]) for c in (False,True)):
            best=max(best,min(B[i,False],B[i,True])+2)
    def opt(i,j,s,u):
        if not base.active(R[j,not u])>>i&1:return 0
        return max((B[i,c]+delta for c,delta in ((not s,3),(s,2)) if base.nonconstant(R[i,c])),default=0)
    opts=[]
    for i,j in combinations(vs,2):
        # In the free-NOT model, x_i=x_j collapses the first effective
        # binary gate on this pair, regardless of its input polarities.
        # No assumption that a restriction preserves all essential inputs.
        c=1+lower(identify(f,i,j))
        for s,u in product((False,True),repeat=2):
            opts.append(max(c,opt(i,j,s,u),opt(j,i,u,s)))
    return max(best,min(opts))
