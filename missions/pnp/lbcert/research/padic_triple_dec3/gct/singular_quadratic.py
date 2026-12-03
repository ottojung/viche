"""Second-order elimination at the repeated-pair singular point.
Exact Fraction arithmetic. Values in Q[epsilon]/epsilon^3."""
from fractions import Fraction as F
from math import factorial,comb
import json
from pathlib import Path
class D:
 def __init__(self,v=0,d=0,e=0):self.a=(F(v),F(d),F(e))
 def __add__(self,b):
  if not isinstance(b,D):b=D(b)
  return D(*(x+y for x,y in zip(self.a,b.a)))
 __radd__=__add__
 def __neg__(self):return D(*(-x for x in self.a))
 def __sub__(self,b):return self+-b
 def __mul__(self,b):
  if not isinstance(b,D):b=D(b)
  return D(*(sum(self.a[j]*b.a[i-j] for j in range(i+1)) for i in range(3)))
 __rmul__=__mul__
def equations(k,b):
 V,Y,Z,H,K,B,C=[D(v,d) for v,d in zip([0,0,F(9,5),F(171,175),0,0,0],[F(35,114)*k,0,-F(8,5)*b,F(36,35)*b,k,b,0])]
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
   r[0]=r[0]+C*r[3];r[1]=r[1]+B*r[3]+C*r[4];r[2]=r[2]+B*r[4]
   return P(*r[:3])
  __rmul__=__mul__
  def __pow__(self,k):
   r=P(1)
   for _ in range(k):r=r*self
   return r
 m=P(0,1)
 v=(P(U,V)-m**2)*F(10,3)
 w=(P(Y,Z)-m**3-v*m*F(9,10))*F(20,3)
 u=(m**4+v*m**2*F(9,5)+w*m*F(3,5)+v**2*F(93,350)-P(H,K))*F(35,3)
 h=[P(1),P(0)]
 for j in range(2,13):
  h.append(v*h[j-2]+(w*h[j-3] if j>=3 else P())-(u*h[j-4] if j>=4 else P()))
 a=[h[j]*F(6,factorial(j+3)) for j in range(13)]
 J=[sum(a[i]*a[j]*a[l-i-j] for i in range(l+1) for j in range(l-i+1))*factorial(l) for l in range(13)]
 raw=[sum(J[i]*m**(l-i)*comb(l,i) for i in range(l+1)) for l in range(13)]
 e=[raw[l].a[2].a for l in range(5,13)];assert all(not x[0] and not x[1] for x in e)
 return [x[2] for x in e]
q0=equations(1,0);q1=equations(0,1);q2=equations(1,1)
Q=list(zip(q0,[z-x-y for x,y,z in zip(q0,q1,q2)],q1))
A=[[F(v) for v in r] for r in json.load(open('singular-jacobian.json'))['jacobian']]
# Row reduce [A|Q|I], preserve exact row transformation.
M=[a+list(q)+[F(i==j) for j in range(8)] for i,(a,q) in enumerate(zip(A,Q))]
r=0
for j in range(7):
 k=next((k for k in range(r,8) if M[k][j]),None)
 if k is None:continue
 M[r],M[k]=M[k],M[r];z=M[r][j];M[r]=[x/z for x in M[r]]
 for k in range(8):
  if k!=r:
   z=M[k][j];M[k]=[x-z*y for x,y in zip(M[k],M[r])]
 r+=1
assert r==5
R=[x[7:10] for x in M[r:]]
for q in R:print('projected quadratic K²,KB,B²',q)
for p in (23,29,31,37,41,43):
 C=[[x.numerator*pow(x.denominator,-1,p)%p for x in q] for q in R]
 sols=[(1,b) for b in range(p) if all((a+b*c+b*b*d)%p==0 for a,c,d in C)]
 if all(d==0 for a,c,d in C):sols.append((0,1))
 print('prime',p,'quad mod',C,'projective zeros',sols)
Path('singular-quadratic.json').write_text(json.dumps(dict(projected=[[str(x) for x in q] for q in R],row_multipliers=[[str(x) for x in q[10:]] for q in M[r:]],raw_quadratic=[[str(x) for x in q] for q in Q]),indent=2)+'\n')
