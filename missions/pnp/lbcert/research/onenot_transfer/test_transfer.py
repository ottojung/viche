"""Deterministic graph canonicalization and dual witness controls."""
import random
from dual import Builder, forms, evaluate
from census import canon
from floors import restriction

def main():
    rng=random.Random(7)
    for _ in range(100):
        n=rng.randrange(4,9)
        edges=[(a,b) for a in range(n) for b in range(a+1,n) if rng.random()<.4] or [(0,1)]
        f,dnf,cnf=forms(n,edges)
        target=sum(x<<j for j,x in enumerate(f))
        for outer,terms in [(0,cnf),(1,dnf)]:
            b=Builder(n,rng)
            g,o=b.compact(b.formula(terms,outer))
            assert evaluate(n,g,o)==target
        perm=list(range(n))
        rng.shuffle(perm)
        ep=tuple(sorted(tuple(sorted((perm[a],perm[b]))) for a,b in edges))
        assert canon(tuple(edges),n)[0]==canon(ep,n)[0]
    assert restriction([(0,1),(1,2),(2,3)],2)==(7,((1,2),))
    print("100 graph permutations and 200 dual witness checks passed")
if __name__=="__main__":
    main()
