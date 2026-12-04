"""One-zero-outlier branch for mixed223. Exact rational elimination.
Uses split223 recurrence implementation but not its certificate.
Independent of the SymPy exploration. No Lean receipt."""
from fractions import Fraction as F
from itertools import product,combinations_with_replacement as cwr,combinations
from math import prod
import numpy as np
from pathlib import Path
import json,time
# Reuse recurrence definition, independent arithmetic engine.
src=Path('split223.py').read_text().split('class D:')[0]
exec(src)
W=7;weights=(3,1,2,3,1);zero=(0,)*5
def wt(k):return sum(a*b for a,b in zip(k,weights))
class D:
 def __init__(self,a=0,d=0):self.a=F(a);self.d=F(d)
 def __add__(self,b):
  if not isinstance(b,D):b=D(b)
  return D(self.a+b.a,self.d+b.d)
 __radd__=__add__
 def __neg__(self):return D(-self.a,-self.d)
 def __sub__(self,b):return self+-b
 def __rsub__(self,b):return -self+b
 def __mul__(self,b):
  if not isinstance(b,D):b=D(b)
  return D(self.a*b.a,self.a*b.d+self.d*b.a)
 __rmul__=__mul__
class P:
 def __init__(self,x=0):self.a={k:F(v) for k,v in x.items() if v and wt(k)<=W} if isinstance(x,dict) else ({zero:F(x)} if x else {})
 def __add__(self,x):
  if not isinstance(x,P):x=P(x)
  d=self.a.copy()
  for k,v in x.a.items():d[k]=d.get(k,F(0))+v
  return P(d)
 __radd__=__add__
 def __neg__(self):return P({k:-v for k,v in self.a.items()})
 def __sub__(self,x):return self+-x
 def __rsub__(self,x):return -self+x
 def __mul__(self,x):
  if not isinstance(x,P):x=P(x)
  d={}
  for a,v in self.a.items():
   for c,u in x.a.items():
    k=tuple(i+j for i,j in zip(a,c))
    if wt(k)<=W:d[k]=d.get(k,F(0))+v*u
  return P(d)
 __rmul__=__mul__
 def part(self,k):return P({a:v for a,v in self.a.items() if wt(a)==k})
 def dump(self):return [[list(k),str(v)] for k,v in self.a.items()]
E=[equations([D(0,int(i==j)) for i in range(N)],D()) for j in range(N)]
assert all(not z.a for e in E for z in e)
M=[[e[i].d for e in E] for i in range(15)]
A=[r+[F(i==j) for j in range(15)] for i,r in enumerate(M)]
piv=[];r=0
for i in range(N):
 j=next((j for j in range(r,15) if A[j][i]),None)
 if j is None:continue
 A[r],A[j]=A[j],A[r];v=A[r][i];A[r]=[x/v for x in A[r]]
 for j in range(15):
  if j!=r and A[j][i]:
   v=A[j][i];A[j]=[x-v*y for x,y in zip(A[j],A[r])]
 piv.append(i);r+=1
assert piv==[0,1,2,3,5,6,8,11]
L=[row[N:] for row in A];free=[4,7,9,10]
x=[P() for _ in range(N)]
for j,i in enumerate(free):x[i]=P({tuple(int(j==k) for k in range(5)):1})
bb=P({(0,0,0,0,1):1})
for k in range(1,W+1):
 e=equations(x,bb)
 for j,i in enumerate(piv):x[i]=x[i]-sum(q.part(k)*v for q,v in zip(e,L[j]))
 print('weight',k,flush=True)
e=equations(x,bb);z=[sum(q*v for q,v in zip(e,l)) for l in L];assert all(not q.a for q in z[:8]);z=z[8:]
p=23
def mod(v):v=F(v);return v.numerator*pow(v.denominator,-1,p)%p
keys=sorted(set().union(*(q.a.keys() for q in z)),key=lambda k:(wt(k),k))
A=[[q.a.get(k,F(0)) for k in keys]+[F(i==j) for j in range(7)] for i,q in enumerate(z)];r=0
for i in range(len(keys)):
 j=next((j for j in range(r,7) if A[j][i] and mod(A[j][i])),None)
 if j is None:continue
 A[r],A[j]=A[j],A[r];v=A[r][i];A[r]=[x/v for x in A[r]]
 for j in range(7):
  if j!=r:
   v=A[j][i];A[j]=[x-v*y for x,y in zip(A[j],A[r])]
 r+=1
 if r==7:break
forms=[]
for row in A[:r]:
 w=min(wt(k) for k,v in zip(keys,row) if v)
 forms.append(P({k:v for k,v in zip(keys,row) if v and wt(k)==w}))
print('leading weights',[min(map(wt,q.a)) for q in forms],flush=True)
# Check all coefficient denominators, not only the final reduced forms.
for q in x+z+forms:
 for v in q.a.values():mod(v)
for row in L+[a[len(keys):] for a in A]:
 for v in row:mod(v)
# Independent exact row-combination verification.
for i,row in enumerate(A[:r]):
 q=sum(v*u for v,u in zip(row[len(keys):],z))
 assert q.a=={k:v for k,v in zip(keys,row) if v}
# Quotient scaling: b!=0 -> b=1; else r!=0 -> r=1; else both zero.
dirs=np.array([(*x,1) for x in product(range(p),repeat=4)]+[(h,1,e,f,0) for h,e,f in product(range(p),repeat=3)]+[(h,0,e,f,0) for h,e,f in product(range(p),repeat=3)],dtype=np.int64)
def ev(q,ds):
 z=np.zeros(len(ds),dtype=np.int64)
 for a,v in q.a.items():
  r=np.full(len(ds),mod(v),dtype=np.int64)
  for j,k in enumerate(a):
   for _ in range(k):r=r*ds[:,j]%p
  z=(z+r)%p
 return z
keep=np.ones(len(dirs),dtype=bool)
for q in forms:keep&=ev(q,dirs)==0
v=dirs[keep];print('directions',len(dirs),'weighted survivors',len(v),flush=True)
need={0:1,1:2,2:3,3:2,4:3,5:4,9:2,10:3,11:4}
cv={}
for i,k in need.items():
 assert not any(wt(a)<k for a in x[i].a)
 cv[i]=ev(x[i].part(k),v)
C={tuple((-1)**j*sum(prod(z) for z in combinations(xs,j))%p for j in (1,2,3)) for xs in cwr(range(p),3)}
Q={tuple((-1)**j*sum(prod(z) for z in combinations(xs,j))%p for j in (1,2,3,4)) for xs in cwr(range(p),4)}
ss=[]
for i,(h,r,e,f,b) in enumerate(v):
 if tuple(-int(cv[j][i])%p for j in (0,1,2)) not in C:continue
 if (-int(b)%p,int(cv[3][i]),int(h),int(cv[5][i])) not in Q:continue
 if (0,int(e),int(f),int(cv[11][i])) not in Q:continue
 ss.append(tuple(map(int,v[i])))
assert ss==[(0,0,0,0,1),(0,0,0,0,0)],ss
assert len(v)==161
# The surviving b-only direction must have zero leading coefficients
# for every clustered-root invariant. All pure-b coefficients vanish.
assert all(not any(k[:4]==(0,0,0,0) for k in q.a) for q in x)
print('split survivors',ss,flush=True)
Path('zero223.json').write_text(json.dumps(dict(prime=p,weights=weights,pivots=piv,free=free,solutions=[q.dump() for q in x],row_ops=[[str(v) for v in row] for row in L],residuals=[q.dump() for q in z],forms=[q.dump() for q in forms],transform=[[str(v) for v in row[len(keys):]] for row in A],directions=len(dirs),weighted_survivors=len(v),split_survivors=ss),indent=2)+'\n')
