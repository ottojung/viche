"""Cost-aware proof planning. The cost is only a kernel-work proxy.

A plan proves a requested bound, not necessarily the largest numerical
bound. Expensive finite bases are used only when cheaper rule plans fail.
Every chosen rule is still independently discharged by the Lean emitter.
"""
from functools import lru_cache
from itertools import combinations,product
from missions.pnp.lbcert.research.residual5.library import b,default

class Planner:
    def __init__(self,lib=None):
        self.lib=lib or default()
        self.plan=lru_cache(maxsize=250000)(self._plan)

    def _plan(self,f,K):
        if K<=0:return 1,('zero',)
        if K>self.lib.lower(f)[0]:raise ValueError('bound not available')
        candidates=[]
        base=self.lib.find(f)
        if base and base[0]['bound']>=K:
            candidates.append((128+base[0]['nodes'],('base',base[0]['bound'])))
        vs=b.indices(b.active(f))
        R={(i,c):b.rest(f,i,c) for i in vs for c in (False,True)}
        B={ic:self.lib.lower(g)[0] for ic,g in R.items()}
        def cost(ic,cap):
            return self.plan(R[ic],cap)[0]
        for i in vs:
            for c in (False,True):
                ic=(i,c)
                if b.nonconstant(R[ic]) and B[ic]>=K-1:
                    candidates.append((64+cost(ic,K-1),('one',i,c,K-1)))
            cap=max(0,K-2)
            if K>=2 and all(b.nonconstant(R[i,c]) and B[i,c]>=cap for c in (False,True)):
                candidates.append((96+sum(cost((i,c),cap) for c in (False,True)),('two',i,cap)))
        universe=set((i,j,s,u) for i,j in combinations(vs,2)
                     for s,u in product((False,True),repeat=2))
        def works(ic,cap,x):
            i,c=ic;a,z,s,u=x
            if i==z:a,z,s,u=z,a,u,s
            return i==a and bool(b.active(R[z,not u])>>a&1) and cap+(3 if c!=s else 2)>=K
        options={}
        for ic,g in R.items():
            if not b.nonconstant(g):continue
            for cap in sorted({max(0,K-3),max(0,K-2)}):
                if cap>B[ic]:continue
                covers={x for x in universe if works(ic,cap,x)}
                if covers:options[(*ic,cap)]=(64+cost(ic,cap),covers)
        if universe and options:
            pending=set(universe);selected=[]
            while pending:
                key=min(options,key=lambda x:(options[x][0]/max(1,len(options[x][1]&pending))
                                              if options[x][1]&pending else float('inf'),x))
                hit=options[key][1]&pending
                if not hit:break
                selected.append(key);pending-=hit
            if not pending:
                # One higher-capacity child covers every case of its lower cap.
                merged={}
                for i,c,cap in selected:merged[i,c]=max(merged.get((i,c),0),cap)
                selected=[(i,c,cap) for (i,c),cap in merged.items()]
                # Remove any option made redundant by another chosen child.
                for key in list(reversed(selected)):
                    others=[q for q in selected if q!=key]
                    covered=set().union(*(options[q][1] for q in others)) if others else set()
                    if covered==universe:selected=others
                assert set().union(*(options[q][1] for q in selected))==universe
                candidates.append((128+sum(options[q][0] for q in selected),
                                   ('three',tuple(selected))))
        if not candidates:raise ValueError('no proof plan')
        return min(candidates,key=lambda x:x[0])
