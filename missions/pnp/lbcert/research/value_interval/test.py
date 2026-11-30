from interval import *
import random

def main():
    for n in range(1,5):
        for t,e in library(n):
            if t in (0,full(n)):continue
            assert replay(n,t,*emit(e,n)),(n,t,e)
    for n in range(1,4):
        for t in range(full(n)+1):
            if not monotone(n,t) or t in (0,full(n)):continue
            for a in (t,t^full(n)):
                r=Solver().witness(n,a,2)
                assert r and replay(n,a,*r),(n,a,r)
    rng=random.Random(42)
    for n in range(1,7):
        for _ in range(200):
            x=rng.getrandbits(1<<n);y=rng.getrandbits(1<<n)
            lo=x&y;hi=x|y
            expected=tuple(e for t,e in library(n) if lo&~t==0 and t&~hi==0)[:2]
            assert compatible(n,3,lo,hi,2)==expected
    s=Solver()
    r=random.Random(28)
    for _ in range(40):
        n=7;v=list(input_masks(n))
        for j in range(9):
            a,b=r.sample(v,2);v.append(a&b if r.randrange(2) else a|b)
        t=v[-1]
        if t in (0,full(n)):continue
        q=s.witness(n,t,2)
        assert q and replay(n,t,*q),(t,q)
        gs,o=q
        for x in range(128):
            v=[bool(x>>i&1) for i in range(n)]
            for op,args in gs:
                v.append(all(v[i] for i in args) if op=='and' else any(v[i] for i in args) if op=='or' else not v[args[0]])
            assert v[o]==bool(t>>x&1)
    print('all library, exhaustive small monotone, and seeded seven-input replays passed')
if __name__=='__main__':main()
