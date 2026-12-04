"""Enumerate all semantic gate banks of 7-gate minimal complement cones.
Two cases: read-once 8-selector tree, or 7 selectors and one fanout.
The repeated source subtree is read-once and contracted to two leaves.
All masks distinct, nonconstant, nonprimary; neither output feeds other.
Actual G circuits with these properties are covered, no Lean receipt."""
from functools import lru_cache
from itertools import product,permutations
from pathlib import Path
import json,time
from joint_sat import IN,F
T=1981;G=F^T
P=set(IN)|{0,F,T}
def build(leaves):
 n=len(leaves);D=[set() for i in range(1<<n)]
 for j,v in enumerate(leaves):D[1<<j].add(v)
 for k in range(2,n+1):
  for z in range(1,1<<n):
   if z.bit_count()!=k:continue
   a=(z-1)&z;lo=z&-z
   while a:
    b=z^a
    if a&lo and b:
     for x,y in product(D[a],D[b]):
      for v in (x&y,x|y):
       if v not in P and v not in (x,y):D[z].add(v)
    a=(a-1)&z
 @lru_cache(None)
 def derive(z,v):
  if z.bit_count()==1:return {()} if v in D[z] else set()
  out=set();a=(z-1)&z;lo=z&-z
  while a:
   b=z^a
   if a&lo and b:
    for x,y in product(D[a],D[b]):
     if x&y!=v and x|y!=v:continue
     if v in (x,y) or v in P:continue
     for A in derive(a,x):
      for B in derive(b,y):
       q=tuple(sorted((*A,*B,v)))
       if len(set(q))==len(q):out.add(q)
   a=(a-1)&z
  return out
 return D,derive
def shareable(v):return bool(v&T) and (v&G)!=G
def main():
 start=time.monotonic();S=[i for i in range(8) if i!=4];banks=set()
 d,derive=build(IN);b=derive(255,G)
 assert all(len(z)==7 for z in b);full_support=len(b);banks.update(b);print('full-support',len(b),'seconds',time.monotonic()-start,flush=True)
 d,derive=build([IN[i] for i in S]);checked=0;hits=0;stats=[]
 for z in range(1,128):
  # A repeated source cannot be the output itself. If it were all
  # seven inputs, all remaining gates would be redundant.
  if z==127:continue
  rem=[IN[S[i]] for i in range(7) if not z>>i&1];local=set()
  for v in sorted(d[z]):
   if v==G:continue
   e,ed=build(rem+[v,v]);checked+=1;end=(1<<(len(rem)+2))-1
   if G not in e[end]:continue
   hits+=1;ext=ed(end,G);sub=derive(z,v)
   for x,y in product(ext,sub):
    b=tuple(sorted((*x,*y)))
    if len(b)==7 and len(set(b))==7:local.add(b)
  banks.update(local);stats.append(dict(subset=z,local_banks=len(local)))
  if z%8==0:print('subset',z,'checked',checked,'hits',hits,'banks',len(banks),'seconds',round(time.monotonic()-start,2),flush=True)
 # Include all mixed boundary signals; any F-only gate may consume them.
 mixed={tuple(v for v in z if shareable(v)) for z in banks}
 # Quotient by simultaneous first-three row and corresponding diagonal
 # column permutation, which preserves both target masks.
 perms=[]
 for q in permutations(range(3)):
  rm=list(q)+[3];cm=[0]+[i+1 for i in q]
  p=[4*rm[i//4]+cm[i%4] for i in range(16)]
  def mv(v):return sum(1<<p[i] for i in range(16) if v>>i&1)
  assert mv(T)==T and mv(G)==G;perms.append(p)
 def move(v,p):return sum(1<<p[i] for i in range(16) if v>>i&1)
 def rep(q):return min(tuple(sorted(move(v,p) for v in q)) for p in perms)
 canon={rep(q) for q in mixed}
 # Superset free banks dominate subset banks for a lower-bound search.
 maximal=[]
 for q in sorted(canon,key=lambda q:(-len(q),q)):
  if any(set(q)<=set(z) for z in maximal):continue
  maximal.append(q)
 out=dict(full_support=full_support,total_banks=len(banks),mixed_banks=len(mixed),canonical=len(canon),maximal=maximal,all_banks=sorted(banks),subsets=stats,checked=checked,hit_masks=hits)
 Path('banks7.json').write_text(json.dumps(out,indent=2)+'\n')
 print('FINAL banks',len(banks),'mixed',len(mixed),'canonical',len(canon),'maximal',len(maximal),'checked',checked,'hits',hits,'seconds',time.monotonic()-start,flush=True)
if __name__=='__main__':main()
