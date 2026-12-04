"""Second-scale branch exploration: exact rational polynomials over Q(b).
No proof of the branch is claimed. Compute regularity of transformed
pivot equations after scaling each original invariant by b^weight."""
from fractions import Fraction as F
from pathlib import Path
import json,time,collections
src=Path('split223.py').read_text().split('class D:')[0]
exec(src)
# q(b) Jacobian for scaled coordinates. Prior zero-ratio certificate
# forces x_i/b^weight_i integral with positive valuation.
names=['A2','A3','A4','B2','B3','B4','T','R','S','Z2','Z3','Z4']
weights=[1,2,3,2,3,4,1,1,2,2,3,4]
class D:
 def __init__(self,a=0,d=0):self.a=R(a);self.d=R(d)
 def __add__(self,x):
  if not isinstance(x,D):x=D(x)
  return D(self.a+x.a,self.d+x.d)
 __radd__=__add__
 def __neg__(self):return D(-self.a,-self.d)
 def __sub__(self,x):return self+-x
 def __rsub__(self,x):return -self+x
 def __mul__(self,x):
  if not isinstance(x,D):x=D(x)
  return D(self.a*x.a,self.a*x.d+self.d*x.a)
 __rmul__=__mul__
def order(r):
 if not r:return 10000
 return next(i for i,v in enumerate(r.n) if v)-next(i for i,v in enumerate(r.d) if v)
E=[equations([D(0,b**weights[i] if i==j else 0) for i in range(N)],D(b)) for j in range(N)]
assert all(not z.a for e in E for z in e)
M=[[e[i].d for e in E] for i in range(15)]
# Gaussian elimination chooses the least b-valuation pivot among all
# remaining columns and rows (Smith-like but only row operations).
A=[r+[R(int(i==j)) for j in range(15)] for i,r in enumerate(M)]
piv=[];r=0
while True:
 cand=[(order(A[j][i]),i,j) for i in range(N) if i not in piv for j in range(r,15) if A[j][i]]
 if not cand:break
 v,i,j=min(cand)
 A[r],A[j]=A[j],A[r];z=A[r][i];A[r]=[x/z for x in A[r]]
 for j in range(15):
  if j!=r and A[j][i]:
   z=A[j][i];A[j]=[a-z*c for a,c in zip(A[j],A[r])]
 piv.append(i);r+=1
 print('pivot',names[i],'order',v,flush=True)
L=[row[N:] for row in A]
print('free',[names[i] for i in range(N) if i not in piv])
print('row poles',[min(map(order,row)) for row in L])
# Compute original equations as exact polynomials truncated in b-degree
# at the largest row pole. Each variable x contributes b^weight, so
# omitted terms cannot affect regularity of the transformed equations.
W=max(-order(x) for row in L for x in row if x)
print('b-truncation',W,flush=True)
zero=(0,)*N
class P:
 def __init__(self,x=0):
  if isinstance(x,dict):self.a={k:F(v) for k,v in x.items() if v and k[0]<=W}
  else:self.a={(0,zero):F(x)} if x else {}
 def __add__(self,x):
  if not isinstance(x,P):x=P(x)
  d=self.a.copy()
  for k,v in x.a.items():d[k]=d.get(k,0)+v
  return P(d)
 __radd__=__add__
 def __neg__(self):return P({k:-v for k,v in self.a.items()})
 def __sub__(self,x):return self+-x
 def __rsub__(self,x):return -self+x
 def __mul__(self,x):
  if not isinstance(x,P):x=P(x)
  d={}
  for (k,a),v in self.a.items():
   for (l,c),u in x.a.items():
    if k+l>W:continue
    z=(k+l,tuple(i+j for i,j in zip(a,c)));d[z]=d.get(z,0)+v*u
  return P(d)
 __rmul__=__mul__
x=[P({(weights[i],tuple(int(i==j) for j in range(N))):1}) for i in range(N)]
E=equations(x,P({(1,zero):1}))
print('original term counts',[len(e.a) for e in E],flush=True)
def laurent(r,upto):
 if not r:return {}
 o=order(r);a=r.n[next(i for i,v in enumerate(r.n) if v):];d=r.d[next(i for i,v in enumerate(r.d) if v):];q={}
 for i in range(max(0,upto-o+1)):
  z=(a[i] if i<len(a) else 0)-sum(d[j]*q.get(o+i-j,0) for j in range(1,min(i+1,len(d))))
  q[o+i]=z/d[0]
 return q
out=[]
for j,row in enumerate(L):
 terms=collections.defaultdict(F)
 for e,v in zip(E,row):
  for k,c in laurent(v,0).items():
   for (l,a),u in e.a.items():
    if k+l<=0:terms[k+l,a]+=c*u
 bad={k:v for k,v in terms.items() if v and k[0]<0}
 print('row',j,'negative b powers',len(bad),'lowest',min((k[0] for k in bad),default=0),'at b0',sum(k[0]==0 and bool(v) for k,v in terms.items()),flush=True)
 out.append(dict(row=j,bad=[[[k,list(a)],str(v)] for (k,a),v in sorted(bad.items())],at0=[[list(a),str(v)] for (k,a),v in sorted(terms.items()) if k==0 and v]))
Path('blowup.json').write_text(json.dumps(dict(weights=weights,pivots=piv,rows=out,transform=[[v.dump() for v in row] for row in L]),indent=2)+'\n')
