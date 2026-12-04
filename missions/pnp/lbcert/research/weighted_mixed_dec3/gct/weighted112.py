"""Weighted implicit elimination around the one-outlier residue.
Compute exact rational truncated power series, solve the six pivot
equations degree by degree; report leading weighted residual forms.
No theorem claim until the residual obstruction is audited."""
from fractions import Fraction as F
import json,itertools as it,sys
from pathlib import Path
# Import the polynomial equations without running its diagnostic main.
src=Path('lift112.py').read_text().split('class D:')[0]
exec(src)
W=int(sys.argv[1]) if len(sys.argv)>1 else 7
def wt(a):return a[0]+2*a[1]+3*a[2]
class P:
 def __init__(self,a=0):
  self.a={k:F(v) for k,v in a.items() if v and wt(k)<=W} if isinstance(a,dict) else ({(0,0,0):F(a)} if a else {})
 def __add__(self,b):
  if not isinstance(b,P):b=P(b)
  d=self.a.copy()
  for k,v in b.a.items():d[k]=d.get(k,0)+v
  return P(d)
 __radd__=__add__
 def __neg__(self):return P({k:-v for k,v in self.a.items()})
 def __sub__(self,b):return self+-b
 def __rsub__(self,b):return -self+b
 def __mul__(self,b):
  if not isinstance(b,P):b=P(b)
  d={}
  for a,v in self.a.items():
   for c,u in b.a.items():
    z=tuple(x+y for x,y in zip(a,c))
    if wt(z)<=W:d[z]=d.get(z,0)+v*u
  return P(d)
 __rmul__=__mul__
 def part(self,k):return P({a:v for a,v in self.a.items() if wt(a)==k})
 def __repr__(self):return str(self.a)
D=json.load(open('lift112.json'));M=[[F(v) for v in r] for r in D['jacobian']]
piv=list(range(6));free=[6,7,8]
# Solve via exact row operations; same linear combinations as certificate.
A=[r+[F(i==j) for j in range(10)] for i,r in enumerate(M)]
for i in piv:
 j=next(j for j in range(i,10) if A[j][i])
 A[i],A[j]=A[j],A[i];v=A[i][i];A[i]=[x/v for x in A[i]]
 for j in range(10):
  if j!=i:
   v=A[j][i];A[j]=[x-v*y for x,y in zip(A[j],A[i])]
assert all(A[i][j]==int(i==j) for i in piv for j in piv)
L=[r[9:] for r in A]
x=[P() for _ in range(9)]
for i in range(3):x[free[i]]=P({tuple(int(i==j) for j in range(3)):1})
for k in range(1,W+1):
 e=equations(x)
 for i in piv:x[i]=x[i]-sum(v*q.part(k) for v,q in zip(L[i],e))
 print('weight',k,flush=True)
e=equations(x)
z=[sum(v*q for v,q in zip(l,e)) for l in L]
assert all(not q.a for q in z[:6])
for i,q in enumerate(z[6:]):
 print('residual',i,[(a,str(v)) for a,v in sorted(q.a.items(),key=lambda r:(wt(r[0]),r[0]))],flush=True)
print('solution leading terms')
for n,q in zip(names,x):
 print(n,[(a,str(v)) for a,v in sorted(q.a.items(),key=lambda r:(wt(r[0]),r[0]))[:8]],flush=True)
def dump(q):return [[list(a),str(v)] for a,v in q.a.items()]
Path('weighted112.json').write_text(json.dumps(dict(weight=W,variables=names,solutions=[dump(q) for q in x],residuals=[dump(q) for q in z[6:]],row_ops=[[str(v) for v in r] for r in L]),indent=2)+'\n')
