"""Construct and audit a large monotone graph circuit via minimal terms.
No 2^40 enumeration and no Lean invocation."""
import json,re
from pathlib import Path
from missions.pnp import state
g='L-meta-9838';r=state.load(g);stmt=r['statement'];n=40
E={tuple(map(int,q)) for q in re.findall(r'\(x (\d+) && x (\d+)\)',stmt)}
assert len(E)==len(re.findall(r'\(x (\d+) && x (\d+)\)',stmt))
assert all(a<20<=b<n for a,b in E)
bound=int(stmt.rsplit(' ',1)[1])
G=[];terms=[]
def add(op,a,b):
 G.append((op,a,b));return n+len(G)-1
for a in range(20):
 b=sorted(y for x,y in E if x==a)
 if not b:continue
 v=b[0]
 for x in b[1:]:v=add('or',v,x)
 terms.append(add('and',a,v))
out=terms[0]
for t in terms[1:]:out=add('or',out,t)
# An independent antichain interpreter computes all minimal true sets.
def minimal(xs):
 out=[]
 for x in sorted(set(xs),key=lambda x:(x.bit_count(),x)):
  if not any((x&y)==y for y in out):out.append(x)
 return set(out)
w=[{1<<i} for i in range(n)]
for op,a,b in G:
 assert a<len(w) and b<len(w)
 w.append(minimal(w[a]|w[b] if op=='or' else {x|y for x in w[a] for y in w[b]}))
assert w[out]=={(1<<a)|(1<<b) for a,b in E}
print('edges',len(E),'gates',len(G),'bound',bound,'antichain',len(w[out]))

Path('graph40-witness.json').write_text(json.dumps(dict(id=g,n=n,bound=bound,edges=sorted(E),gates=G,out=out,verified_minimal_terms=len(w[out])),indent=2)+'\n')
# A perfect matching certifies a 20-vertex cover lower bound;
# no pair of neighborhoods shares two vertices, so there is no biclique
# with both sides of size two or more.
import itertools
nb=[{b for x,b in E if x==a} for a in range(20)]
assert not any(len(nb[a]&nb[b])>=2 for a,b in itertools.combinations(range(20),2))
match={}
def augment(a,seen):
 for b in sorted(nb[a]):
  if b in seen:continue
  seen.add(b)
  if b not in match or augment(match[b],seen):match[b]=a;return True
 return False
for a in range(20):assert augment(a,set())
assert len(match)==20 and all((a,b) in E for b,a in match.items())
r=json.loads(Path('graph40-witness.json').read_text());r.update(matching=sorted((a,b) for b,a in match.items()),c4_free=True,minimum_star_cover=20,within_bound=len(G)<=bound)
Path('graph40-witness.json').write_text(json.dumps(r,indent=2)+'\n')
print('20-edge matching verified; no shared two-column OR')
