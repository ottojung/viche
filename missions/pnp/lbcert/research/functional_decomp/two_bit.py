"""Two-bit monotone quotient decomposition over disjoint input groups."""
from itertools import combinations,permutations,product
import time
from decomp import I,embed,Solver as One,substitute

def candidates(n,t):
    for size in range(3,n):
        for S in combinations(range(n),size):
            R=tuple(i for i in range(n) if i not in S)
            es,er=embed(S),embed(R)
            rows=[sum(((t>>(sr|rr))&1)<<j for j,rr in enumerate(er)) for sr in es]
            distinct=sorted(set(rows))
            if len(distinct) not in (3,4):continue
            lo,hi=rows[0],rows[-1]
            if lo==hi:continue
            middle=[x for x in distinct if x not in (lo,hi)]
            for codes in permutations((1,2),len(middle)):
                enc={lo:0,hi:3,**dict(zip(middle,codes))}
                hs=tuple(sum(((enc[r]>>b)&1)<<i for i,r in enumerate(rows)) for b in (0,1))
                if not all(I.monotone(size,h) for h in hs):continue
                by_code={v:k for k,v in enc.items()}
                for c in (1,2):
                    if c in by_code:continue
                    # Complete the unused quotient state with an observed
                    # cofactor; each lies between the minimum and maximum.
                    for val in distinct:
                        g=table(by_code|{c:val},er)
                        if I.monotone(2+len(R),g):yield S,R,hs,g
                    break
                else:
                    g=table(by_code,er)
                    if I.monotone(2+len(R),g):yield S,R,hs,g

def table(by_code,er):
    return sum(((by_code[c]>>j)&1)<<(4*j+c)
               for j in range(len(er)) for c in range(4))

class Solver:
    def __init__(self):
        self.one=One(shared_max=1,width=2);self.tried=0

    def witness(self,n,t,seconds=1):
        neg=not I.monotone(n,t);u=t^I.full(n) if neg else t
        if not 0<u<I.full(n) or not I.monotone(n,u):return None
        end=time.monotonic()+seconds
        best=None
        self.one.deadline=end
        try:
            for S,R,hs,g in candidates(n,u):
                self.one.check();self.tried+=1
                aa=[self.one.solve(len(S),h) for h in hs]
                bb=self.one.solve(2+len(R),g)
                for xs in product(*aa):
                    args=tuple(I.remap(a,S) for a in xs)+tuple(('x',i) for i in R)
                    for b in bb:
                        e=substitute(b,args)
                        if best is None or I.rank(e)<I.rank(best):best=e
                if best is not None and len(I.gates(best))<=n-1:break
        except TimeoutError:pass
        if best is None:return None
        gs,o=I.emit(best,n)
        if neg:gs.append(('not',[o]));o=n+len(gs)-1
        if not I.replay(n,t,gs,o):raise AssertionError('two-bit quotient replay')
        return gs,o
