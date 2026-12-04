"""Independent Python live-set enumeration. Uses separation relation
bitsets and exact set-based state keys, not the C hash table.
"""
import itertools,json,time
from pathlib import Path
from functools import lru_cache
from joint_sat import IN,F
T=1981;G=F^T
pairs=[(i,j) for i in range(16) if G>>i&1 for j in range(16) if T>>j&1];ALL=(1<<len(pairs))-1
@lru_cache(None)
def sep(v):return sum(1<<q for q,(i,j) in enumerate(pairs) if v>>i&1 and not v>>j&1)
@lru_cache(None)
def cover(a):
 b=0
 for v in a:b|=sep(v)
 return b==ALL
def enum(support,k):
 start=time.monotonic();seen=set();result=set()
 P=set(IN)|{0,F,T};choices=[(False,False),(True,False),(False,True),(True,True)]
 def dfs(a,h):
  d=len(h);n=len(a)
  if n==1:
   if a==(G,) and d==k:result.add(h)
   return
  slack=k-d-n+1
  if slack<0 or not cover(a) or (a,h) in seen:return
  seen.add((a,h));H=set(h)
  for i,j in itertools.combinations(a,2):
   rem=set(a)-{i,j}
   for v in {i&j,i|j}-P-H:
    for x,y in choices:
     if x+y>slack:continue
     b=tuple(sorted(rem|{v}|({i} if x else set())|({j} if y else set())))
     if v==G and (len(b)!=1 or d+1!=k):continue
     dfs(b,tuple(sorted((*h,v))))
 dfs(tuple(sorted(v for i,v in enumerate(IN) if support>>i&1)),())
 c={tuple(map(int,l.split())) for l in Path(f'live-{support}-{k}.txt').read_text().splitlines()}
 assert c==result,(support,k,len(c),len(result))
 print(support,k,'states',len(seen),'banks',len(result),'seconds',round(time.monotonic()-start,2),flush=True)
 return dict(support=support,k=k,states=len(seen),banks=len(result))
out=[]
for support,k in [(239,6),(239,7),(255,7),(239,8),(255,8)]:
 out.append(enum(support,k));Path('independent-live.json').write_text(json.dumps(out,indent=2)+'\n')
