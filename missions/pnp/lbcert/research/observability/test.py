import json, random, time
from pathlib import Path
from search import *
from activation import Problem
rng=random.Random(417)
for _ in range(100):
    n,m=3,3; N=n+m; full=(1<<(n*m))-1
    g=[(rng.randrange(3),rng.randrange(i),rng.randrange(i)) for i in range(N,N+8)]
    o=N+7
    v=values(inputs(n,m),g,full)[o]
    rows=[(v>>(i*m))&((1<<m)-1) for i in range(n)]
    assert audit(n,m,g,o,rows)
    g,o=compact(N,g,o)
    assert audit(n,m,g,o,rows)
    q=Search(n,m,rows,rng,True)
    for i in range(4):
        r=q.step(g,o,True,time.monotonic()+1)
        if r is None:break
        g,o=r;assert audit(n,m,g,o,rows)
try:compact(2,[(AND,0,1),(OR,2,0)],3,2,3)
except ValueError:pass
else:raise AssertionError('cycle accepted')
d=json.loads(Path('seed-20578.json').read_text());p=Problem(d)
assert p.cost(p.original)==180 and len(p.terms)==3960
assert len(p.circuit(p.original)['gates'])==180
print('100 randomized DAG controls, cycle check and original activation replay passed')
