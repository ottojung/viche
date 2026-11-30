"""Numerical first-gate lower-bound experiment for monotone circuits.

The same-polarity restriction is a proposed proof rule, not a Lean theorem.
An unrestricted circuit with a paid NOT costs at least free_binary_floor+1.
"""
from functools import lru_cache
from itertools import combinations
from missions.pnp.lbcert.generators.gateelim import bounds as base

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
    def opt(i,j,s):
        if not base.active(R[j,not s])>>i&1:return 0
        return max((B[i,c]+delta for c,delta in ((not s,3),(s,2))
                    if base.nonconstant(R[i,c])),default=0)
    opts=[max(opt(i,j,s),opt(j,i,s)) for i,j in combinations(vs,2) for s in (False,True)]
    return max(best,min(opts))

def combined(f):
    binary=base.lower(f)[0]
    monotone=lower(f)
    return binary,monotone,min(monotone,binary+1)
