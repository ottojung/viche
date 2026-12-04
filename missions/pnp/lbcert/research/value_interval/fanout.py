"""Numerical bounds from checked upstream gate-elimination theorems.

No certificate emitter or production acquisition authority.
"""
from collections import Counter
from itertools import combinations

def bounds(t,n,floor,restrict,active):
    a=active(t,n)
    children={i:[restrict(t,i,b,n) for b in (False,True)] for i in a}
    costs={i:[floor.lower(c,n-1)[0] for c in ch] for i,ch in children.items()}
    def nc(c):return c not in (0,(1<<(1<<(n-1)))-1)
    nonconstant=all(nc(c) for ch in children.values() for c in ch)
    two=max((min(costs[i])+2 for i,ch in children.items() if all(map(nc,ch))),default=0)
    nofunnel=True
    for i,j in combinations(sorted(a),2):
        cs=[restrict(c,j-1,b,n-1) for c in children[i] for b in (False,True)]
        if max(Counter(cs).values())>=3:nofunnel=False;break
    fan=min(min(max(l+x,r+y) for x,y in [(3,3),(4,2),(2,4)]) for l,r in costs.values()) if nonconstant and nofunnel and costs else 0
    return dict(two=two,fan=fan,nc=nonconstant,nofunnel=nofunnel,costs=costs)
