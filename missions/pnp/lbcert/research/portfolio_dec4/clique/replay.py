"""Independent exact full-table replay of saved constructions."""
import json
from pathlib import Path
from itertools import combinations
P=Path(__file__).parent
n=15
T=int((P/'table.hex').read_text(),16)
edges=[(u,v) for v in range(6) for u in range(v)]
cores=[sum(1<<edges.index((a,b)) for a,b in combinations(q,2)) for q in combinations(range(6),4)]
assert sorted(cores)==sorted(json.loads((P/'cores.json').read_text()))
for p in ['public150.json','factor-best.json','care-best.json','layer-best.json']:
 if not (P/p).exists():continue
 d=json.loads((P/p).read_text());g=[tuple(x) if len(x)==3 else (x[0],*x[1]) for x in d['gates']]
 for r in range(1<<n):
  expect=r.bit_count()+any(r&c==c for c in cores)>=8
  assert expect==bool(T>>r&1)
  w=[bool(r>>i&1) for i in range(n)]
  for op,a,b in g:
   assert 0<=a<len(w) and 0<=b<len(w) and op in ('and','or')
   w.append(w[a] and w[b] if op=='and' else w[a] or w[b])
  assert w[d['out']]==expect,(p,r)
 print(p,len(g),'gates; 32768 rows pass')
