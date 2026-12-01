"""Exact cardinality pruning for the order-five invariant problem."""
import json,itertools,time
from pathlib import Path
from symmetry import union,Index
d=json.load(open('orbit5-catalog.json'));t=d['target'];f=d['fixed'];m=d['long'];u=t&~union(f)
assert u.bit_count()==100 and max((v&u).bit_count() for v in m)==50
# Fixed orbits cannot cover u at all. At most two moving orbits in mixed case.
# Both must cover exactly 50 disjoint cells of u.
large=[v for v in m if (v&u).bit_count()==50]
pairs=[];sol=None
for a,b in itertools.combinations(large,2):
 if (a|b)&u!=u:continue
 pairs.append((a,b))
 r=t&~(a|b)
 for k in range(6):
  hit=next((x for x in itertools.combinations(f,k) if union(x)&r==r),None)
  if hit is not None:sol=[a,b,*hit];break
 if sol:break
print('mixed large',len(large),'pairs',len(pairs),'found',bool(sol),flush=True)
json.dump(dict(mixed_large=len(large),mixed_pairs=len(pairs),cover=sol),open('affine-mixed.json','w'))
m=sorted(m,key=lambda a:(-a.bit_count(),a))
with open('triple-input.txt','w') as f:
 print(len(m),file=f)
 print(t&((1<<64)-1),t>>64,file=f)
 for a in m:print(a&((1<<64)-1),a>>64,file=f)
json.dump(m,open('triple-masks.json','w'))
