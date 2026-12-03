"""Exact first-order expansion of the distinct-mean collinearity equations
at the repeated-pair p-adic residue. No symbolic CAS needed."""
from fractions import Fraction as F
from math import factorial,comb
import json
from pathlib import Path
N=7
class D:
 def __init__(self,v=0,d=None):self.a=[F(v)]+[F(0)]*N if d is None else [F(v)]+list(map(F,d))
 def __add__(self,b):
  if not isinstance(b,D):b=D(b)
  return D(self.a[0]+b.a[0],[x+y for x,y in zip(self.a[1:],b.a[1:])])
 __radd__=__add__
 def __neg__(self):return D(-self.a[0],[-x for x in self.a[1:]])
 def __sub__(self,b):return self+-b
 def __mul__(self,b):
  if not isinstance(b,D):b=D(b)
  return D(self.a[0]*b.a[0],[self.a[0]*y+b.a[0]*x for x,y in zip(self.a[1:],b.a[1:])])
 __rmul__=__mul__
 def __repr__(self):return str(self.a)
def var(v,i):
 d=[0]*N;d[i]=1;return D(v,d)
V,Y,Z,H,K,B,C=[var(v,i) for i,v in enumerate([0,0,F(9,5),F(171,175),0,0,0])]
U=D(F(3,5))
class P:
 def __init__(self,*a):self.a=list(a)+[D(0)]*(3-len(a));self.a=[x if isinstance(x,D) else D(x) for x in self.a]
 def __add__(self,b):
  if not isinstance(b,P):b=P(b)
  return P(*(x+y for x,y in zip(self.a,b.a)))
 __radd__=__add__
 def __neg__(self):return P(*(-x for x in self.a))
 def __sub__(self,b):return self+-b
 def __mul__(self,b):
  if not isinstance(b,P):b=P(b)
  r=[D(0) for _ in range(5)]
  for i,a in enumerate(self.a):
   for j,bj in enumerate(b.a):r[i+j]=r[i+j]+a*bj
  r[0]=r[0]+C*r[3]
  r[1]=r[1]+B*r[3]+C*r[4]
  r[2]=r[2]+B*r[4]
  return P(*r[:3])
 __rmul__=__mul__
 def __pow__(self,k):
  r=P(1)
  for _ in range(k):r=r*self
  return r
m=P(0,1)
# Derivative normalized jets, centering by m/3; same formulas as equal_mean.
v=(P(U,V)-m**2)*F(10,3)
w=(P(Y,Z)-m**3-v*m*F(9,10))*F(20,3)
u=(m**4+v*m**2*F(9,5)+w*m*F(3,5)+v**2*F(93,350)-P(H,K))*F(35,3)
h=[P(1),P(0)]
for k in range(2,13):
 h.append(v*h[k-2]+(w*h[k-3] if k>=3 else P())-(u*h[k-4] if k>=4 else P()))
a=[h[k]*F(6,factorial(k+3)) for k in range(13)]
J=[sum(a[i]*a[j]*a[k-i-j] for i in range(k+1) for j in range(k-i+1))*factorial(k) for k in range(13)]
raw=[sum(J[i]*m**(k-i)*comb(k,i) for i in range(k+1)) for k in range(13)]
eq=[raw[k].a[2] for k in range(5,13)]
print('vars V,Y,Z,H,K,B,C')
for k,e in enumerate(eq,5):print(k,e)
assert all(not e.a[0] for e in eq)
def rank(A):
 A=[row[:] for row in A];m=len(A);n=len(A[0]);i=0;piv=[]
 for j in range(n):
  k=next((k for k in range(i,m) if A[k][j]),None)
  if k is None:continue
  A[i],A[k]=A[k],A[i];v=A[i][j];A[i]=[x/v for x in A[i]]
  for k in range(m):
   if k!=i and A[k][j]:v=A[k][j];A[k]=[x-v*y for x,y in zip(A[k],A[i])]
  piv.append(j);i+=1
 return i,piv,A
A=[x.a[1:] for x in eq];r,piv,R=rank(A)
print('rank',r,'pivots',piv,'RREF',R)
def rank_mod(A,p):
 A=[[int(x.numerator*pow(x.denominator,-1,p)%p) for x in row] for row in A];r=0
 for j in range(len(A[0])):
  k=next((k for k in range(r,len(A)) if A[k][j]),None)
  if k is None:continue
  A[r],A[k]=A[k],A[r];z=pow(A[r][j],-1,p);A[r]=[x*z%p for x in A[r]]
  for k in range(r+1,len(A)):
   z=A[k][j];A[k]=[(x-z*y)%p for x,y in zip(A[k],A[r])]
  r+=1
 return r
mods={p:rank_mod(A,p) for p in (23,29,31,37,41,43)}
print('mod ranks',mods)
Path('singular-jacobian.json').write_text(json.dumps(dict(vars=['V','Y','Z','H','K','B','C'],base=[str(x.a[0]) for x in [V,Y,Z,H,K,B,C]],jacobian=[[str(v) for v in r] for r in A],rank=r,mod_ranks=mods),indent=2)+'\n')
