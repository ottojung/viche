import random
import npn
from missions.pnp.lbcert.generators.hcsreuse import gen
rng=random.Random(20261204)
count=0
for n in range(2,7):
    for _ in range(40):
        gs=[]
        for i in range(rng.randrange(1,9)):
            op=rng.choice(("and","or","not"))
            arity=rng.randrange(3) if op!="not" else rng.randrange(2)
            gs.append((op,[rng.randrange(n+i) for _ in range(arity)]))
        sol=(gs,rng.randrange(n+len(gs)+1))
        src=gen.evaluate(n,sol)
        p=list(range(n));rng.shuffle(p)
        f=[rng.randrange(2) for i in range(n)]
        o=rng.randrange(2)
        dst=0
        for r in range(1<<n):
            if ((src>>r)&1)^o:
                dst|=1<<sum((((r>>i)&1)^f[i])<<p[i] for i in range(n))
        assert npn.signature(n,src)==npn.signature(n,dst)
        assert (tuple(p),tuple(f),o) in npn.maps(n,src,dst)
        got=npn.transport(n,sol,p,f,o,20)
        assert got is not None and gen.valid((n,dst,20),got),(sol,got,p,f,o)
        count+=1
print(f"{count} signed-permutation and phase controls passed")
