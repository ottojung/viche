from search import *
import random,json
from pathlib import Path
rng=random.Random(729)
for _ in range(100):
    n=4;full=(1<<n)-1;rows=[rng.randrange(1<<n) for _ in range(n)]
    z=[full^r for r in rows]
    brute=set()
    for r in range(1,1<<n):
        c=full
        for i in bits(r):c&=z[i]
        if c and r==sum(1<<i for i,a in enumerate(z) if a&c==c):
            brute.add((r,c))
    boxes=maximal(rows)
    assert set(boxes)==brute
    masks=[rm(a,b,n) for a,b in boxes]
    if not masks:continue
    ix=Index(masks)
    for _ in range(10):
        u=rng.randrange(1<<(n*n))&union(masks)
        result=ix.two(u)
        expected=not u or any((a|b)&u==u for a in masks for b in masks)
        assert (result is not None)==expected
        if result is not None:assert len(result)<=2 and union(masks[j] for j in result)&u==u
        proj=list(set(m&u for m in masks)-{0})
        assert set(nondominated(proj))=={m for m in proj if not any(m!=q and m&q==m for q in proj)}
d=json.loads(Path('seed-9351.json').read_text())
assert audit(d['rows'],d['cover'],15)
assert not audit(d['rows'],d['cover'],14)
print('100 random maximal-rectangle controls, 1000 bounded-cover/dominance controls and source witness replay passed')
