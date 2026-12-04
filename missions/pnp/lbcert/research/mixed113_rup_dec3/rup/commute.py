"""Additional exact prefix quotient by swapping two independently RUP clauses.
Only remove a pair if its swapped orbit actually occurs in the audited
minimal-prefix catalogue. No assumption about minimality after swapping."""
import json,itertools as it,collections
from pathlib import Path
from replay import php,rup
first=json.load(open('first-nontrivial.json'));base=php(5,4)
perms=list(it.permutations(range(4)))
def matrix(r):
 return [[1 if r['p']>>(4*i+j)&1 else 2 if r['q']>>(4*i+j)&1 else 0 for j in range(4)] for i in range(5)]
def val(r):return sum(x*3**j for j,x in enumerate(r))
def canonical(a,b):
 return min(tuple(sorted((val([r[j] for j in p]),val([s[j] for j in p])) for r,s in zip(a,b))) for p in perms)
def clause(r):return frozenset([-i-1 for i in range(20) if r['p']>>i&1]+[i+1 for i in range(20) if r['q']>>i&1])
rows=[];by={}
for i,f in enumerate(first):
 for j,q in enumerate(map(json.loads,Path(f'second-{i}.jsonl').read_text().splitlines())):
  A,B=matrix(f),matrix(q);k=canonical(A,B);s=canonical(B,A)
  assert k not in by
  by[k]=(i,j);rows.append((i,j,k,s,q['base_rup']))
drop=[]
for i,j,k,s,ind in rows:
 if ind and s in by and s<k:
  ii,jj=by[s];assert (ii,jj)!=(i,j)
  # Both clauses were already independently RUP, and the reversed pair
  # is itself a verified minimal prefix. It gives the same database.
  drop.append(dict(first=i,second=j,retained_first=ii,retained_second=jj))
dropped={(r['first'],r['second']) for r in drop}
assert all((r['retained_first'],r['retained_second']) not in dropped for r in drop)
print('prefixes',len(rows),'independent',sum(x[-1] for x in rows),'commuting removed',len(drop),'remaining',len(rows)-len(drop),flush=True)
Path('commute.json').write_text(json.dumps(dict(total=len(rows),removed=len(drop),remaining=len(rows)-len(drop),by_first=dict(collections.Counter(x['first'] for x in drop)),mapping=drop),indent=2)+'\n')
