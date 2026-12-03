"""Independent literal-set UP and all row-multiset enumeration.
Branch on assumption row pattern, use generic clause propagation.
Every native representative is independently replayed and minimized."""
import itertools as it,json,collections,time
from pathlib import Path
from replay import php,rup
def brute(m,h):
 base=php(m,h)
 st=time.monotonic();patterns=list(it.product((0,1,-1),repeat=h));patterns.sort(key=lambda p:sum((1 if x==1 else 2 if x==-1 else 0)*3**j for j,x in enumerate(p)))
 def assumption(row,i):return frozenset(x*(i*h+j+1) for j,x in enumerate(row) if x)
 # Generic literal-set UP, cache by literal set only within recursion.
 opts=[[assumption(r,i) for r in patterns] for i in range(m)]
 def conflict(a):return rup(base,[],frozenset(-x for x in a))
 def minimal(a):return all(not conflict(a-{l}) for l in a)
 counts=collections.Counter();canon=set()
 def key(rows):
  return tuple(sorted(sum((1 if x==1 else 2 if x==-1 else 0)*3**j for j,x in enumerate(r)) for r in rows))
 def rep(a):
  rows=[[1 if i*h+j+1 in a else -1 if -(i*h+j+1) in a else 0 for j in range(h)] for i in range(m)]
  return min(key([[r[j] for j in perm] for r in rows]) for perm in it.permutations(range(h)))
 def go(i,lo,a):
  for j in range(lo,len(patterns)):
   b=a|opts[i][j];c=conflict(b);counts['visited']+=1;counts['conflicts']+=c
   if c:
    if i==m-1 and minimal(b):
     counts['row_minimal']+=1;canon.add(rep(b))
   elif i<m-1:go(i+1,j,b)
 if conflict(frozenset()):counts['row_minimal']=1;canon.add((0,)*m)
 else:go(0,0,frozenset())
 native=[json.loads(l) for l in Path(f'minimal-{h}.jsonl').read_text().splitlines()]
 def bits(r):
  return frozenset([i+1 for i in range(m*h) if r['p']>>i&1]+[-i-1 for i in range(m*h) if r['q']>>i&1])
 assert all(conflict(bits(r)) and minimal(bits(r)) for r in native)
 assert canon=={rep(bits(r)) for r in native}
 assert len(canon)==len(native)
 assert counts['row_minimal']==int(Path(f'minimal-{h}.log').read_text().split('row_minimal=')[1].split()[0])
 print(m,h,dict(counts),'orbits',len(canon),'seconds',round(time.monotonic()-st,2),flush=True)
 return dict(m=m,h=h,counts=counts,orbits=len(canon))
out=[brute(h+1,h) for h in range(1,5)]
Path('minimal-independent.json').write_text(json.dumps(out,indent=2)+'\n')
