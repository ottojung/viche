"""Generic literal-set check of all second-step representatives, plus
independent stabilizer canonicalization. Completeness cross-check uses
second_generic.c, which replaces specialized propagation by clause scan."""
import itertools as it,json,collections
from pathlib import Path
from replay import php,rup
base=php(5,4);first=json.load(open('first-nontrivial.json'))
def ass(r):return frozenset([i+1 for i in range(20) if r['p']>>i&1]+[-i-1 for i in range(20) if r['q']>>i&1])
def clause(r):return frozenset(-x for x in ass(r))
def matrix(r):
 a=ass(r)
 return tuple(tuple(1 if i*4+j+1 in a else 2 if -(i*4+j+1) in a else 0 for j in range(4)) for i in range(5))
def val(r):return sum(x*3**j for j,x in enumerate(r))
def can(a,b):
 opts=[]
 for pp in it.permutations(range(4)):
  q=tuple(sorted((val([r[j] for j in pp]),val([s[j] for j in pp])) for r,s in zip(a,b)))
  opts.append(q)
 return min(opts)
summary=[]
for i,r in enumerate(first):
 f=clause(r);A=matrix(r);rows=[json.loads(l) for l in Path(f'second-{i}.jsonl').read_text().splitlines()]
 keys=set();count=collections.Counter()
 for q in rows:
  b=clause(q);assert b and b!=f and b not in base and rup(base,[f],b)
  assert all(not rup(base,[f],b-{x}) for x in b)
  assert bool(q['base_rup'])==rup(base,[],b)
  k=can(A,matrix(q));assert k not in keys;keys.add(k);count[len(b)]+=1
 summary.append(dict(first=i,second_orbits=len(rows),by_width=dict(count),base_rup=sum(q['base_rup'] for q in rows)))
 print(i,len(rows),dict(count),flush=True)
Path('second-audit.json').write_text(json.dumps(dict(total=sum(r['second_orbits'] for r in summary),rows=summary),indent=2)+'\n')
