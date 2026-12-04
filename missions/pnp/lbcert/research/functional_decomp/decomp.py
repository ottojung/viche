"""Monotone two-class functional decomposition; constructive witnesses only."""
from functools import lru_cache
from itertools import combinations,product
from pathlib import Path
import sys,time

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'value_interval'))
import interval as I

@lru_cache(256)
def embed(inds):
    return tuple(sum(1<<i for j,i in enumerate(inds) if a>>j&1)
                 for a in range(1<<len(inds)))

@lru_cache(32)
def partitions(n,shared_max):
    """S: compressed inputs; R: free inputs; C: shared inputs."""
    out=[]
    for c in range(shared_max+1):
        for C in combinations(range(n),c):
            rest=tuple(i for i in range(n) if i not in C)
            for s in range(2,len(rest)):
                for S in combinations(rest,s):
                    R=tuple(i for i in rest if i not in S)
                    out.append((S,R,C,embed(S),embed(R),embed(C)))
    return tuple(out)

def split_classes(t,S,R,C,es,er,ec):
    """Yield all monotone one-bit decompositions f=G(h(S,C), R,C).

    Each slice at fixed C has at most two distinct ordered cofactors over R.
    Constant slices need no constraint on h; try both extremal assignments.
    The exact full-table monotonicity and reconstruction are independent checks.
    """
    nh=len(S)+len(C);ng=1+len(R)+len(C)
    h=g=0;free=[]
    for k,cr in enumerate(ec):
        rows=[sum(((t>>(cr|sr|rr))&1)<<j for j,rr in enumerate(er)) for sr in es]
        distinct=set(rows)
        if len(distinct)>2:return
        if len(distinct)==2:
            a,b=sorted(distinct)
            if a&~b:return
            h|=sum((v==b)<<i for i,v in enumerate(rows))<<(k*len(es))
        else:
            a=b=rows[0];free.append(k)
        for j in range(len(er)):
            g|=((a>>j)&1)<<(2*(j+k*len(er)))
            g|=((b>>j)&1)<<(2*(j+k*len(er))+1)
    if not I.monotone(ng,g):return
    for bits in product((0,1),repeat=len(free)):
        hh=h
        for k,v in zip(free,bits):
            if v:hh|=((1<<len(es))-1)<<(k*len(es))
        if not 0<hh<I.full(nh) or not I.monotone(nh,hh):continue
        # Do not count the trivial 'h is one existing variable' decompositions.
        if len(I.support(nh,hh))<2:continue
        yield hh,g

def candidates(n,t,shared_max=1):
    for S,R,C,es,er,ec in partitions(n,shared_max):
        for h,g in split_classes(t,S,R,C,es,er,ec):
            yield S,R,C,h,g

def substitute(e,inputs):
    if e[0]=='x':return inputs[e[1]]
    if e[0]=='c':return e
    return I.join(e[0],substitute(e[1],inputs),substitute(e[2],inputs))

class Solver:
    def __init__(self,shared_max=1,width=2):
        self.shared_max=shared_max;self.width=width
        self.interval=I.Solver(width=width,interpolation=False,max_splits=5)
        self.solve=lru_cache(30000)(self._solve)
        self.deadline=float('inf')
        self.decompositions=0

    def check(self):
        if time.monotonic()>self.deadline:raise TimeoutError

    def _solve(self,n,t):
        self.check()
        self.interval.deadline=self.deadline
        baseline=self.interval.solve(n,t)
        if n<3 or not 0<t<I.full(n) or len(I.support(n,t))<n:
            return baseline
        best=set(baseline)
        if len(I.gates(baseline[0]))<=n-1:return baseline
        for S,R,C,h,g in candidates(n,t,min(self.shared_max,n-3)):
            self.check();self.decompositions+=1
            aa=self.solve(len(S)+len(C),h)
            bb=self.solve(1+len(R)+len(C),g)
            for a in aa:
                a=I.remap(a,S+C)
                inputs=(a,)+tuple(('x',i) for i in R+C)
                for b in bb:
                    best.add(substitute(b,inputs))
            best=set(sorted(best,key=I.rank)[:self.width])
            if len(I.gates(min(best,key=I.rank)))<=n-1:break
        return tuple(sorted(best,key=I.rank)[:self.width])

    def witness(self,n,t,seconds=.8):
        if not 0<t<I.full(n):return None
        neg=not I.monotone(n,t);u=t^I.full(n) if neg else t
        if not I.monotone(n,u):return None
        self.deadline=time.monotonic()+seconds
        try:e=self.solve(n,u)[0]
        except TimeoutError:return None
        g,o=I.emit(e,n)
        if neg:g.append(('not',[o]));o=n+len(g)-1
        if not I.replay(n,t,g,o):raise AssertionError('decomposition replay failed')
        return g,o
