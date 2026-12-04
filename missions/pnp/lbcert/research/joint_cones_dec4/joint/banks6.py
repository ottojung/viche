"""Enumerate all distinct semantic gate banks of minimum complement formulas.
Every 6-gate minimal complement circuit uses exactly its 7 essential selectors
and is a tree. Thus a read-once formula exhausts this branch."""
from functools import lru_cache
from pathlib import Path
import json,time,itertools
from joint_sat import IN,F
T=1981;G=F^T
S=[i for i in range(8) if i!=4];n=len(S)
D=[set() for _ in range(1<<n)]
for j,i in enumerate(S):D[1<<j].add(IN[i])
for k in range(2,n+1):
 for z in range(1,1<<n):
  if z.bit_count()!=k:continue
  lo=z&-z;a=(z-1)&z
  while a:
   b=z^a
   if a&lo and b:
    for x,y in itertools.product(D[a],D[b]):
     for v in (x&y,x|y):
      if v not in (0,F,x,y) and v not in IN:D[z].add(v)
   a=(a-1)&z
@lru_cache(None)
def derive(z,v):
 if z.bit_count()==1:return {():z.bit_length()-1} if v in D[z] else {}
 out={};a=(z-1)&z;lo=z&-z
 while a:
  b=z^a
  if a&lo and b:
   for x,y in itertools.product(D[a],D[b]):
    for op,w in [('and',x&y),('or',x|y)]:
     if w!=v or v in (0,F,x,y) or v in IN:continue
     for A in derive(a,x):
      for B in derive(b,y):
       q=tuple(sorted((*A,*B,v)))
       if len(set(q))==len(q):
        out[q]=(a,b,x,y,op,A,B)
  a=(a-1)&z
 return out
z=(1<<n)-1;r=derive(z,G)
print('all banks',len(r),'states',sum(map(len,D)),flush=True)
def make(z,v,bank,g,mp):
 if z.bit_count()==1:return S[z.bit_length()-1]
 a,b,x,y,op,A,B=derive(z,v)[bank]
 i=make(a,x,A,g,mp);j=make(b,y,B,g,mp)
 g.append((op,i,j));mp[v]=8+len(g)-1;return mp[v]
out=[]
for bank in sorted(r):
 g=[];mp={v:i for i,v in enumerate(IN)};o=make(z,G,bank,g,mp)
 w=IN[:]
 for op,i,j in g:w.append(w[i]&w[j] if op=='and' else w[i]|w[j])
 assert len(g)==6 and w[o]==G and tuple(sorted(w[8:]))==bank
 out.append(dict(bank=bank,gates=g,output=o))
Path('banks6.json').write_text(json.dumps(out,indent=2)+'\n')
print('distinct free banks',len(out),flush=True)
