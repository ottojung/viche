"""Exact two-nonzero-outlier branch for four-term (2,2,3).
Independent standard-library rational-function implementation;
truncated weighted polynomial elimination and split-root census.
No formal receipt. Does NOT handle a zero-outlier residue."""
from ratpoly import R,b,F
from math import factorial
from itertools import combinations_with_replacement as cwr,product
from pathlib import Path
import json,time
N=12;W=6;weights=(3,2,3);zero=(0,0,0)
def wt(a):return sum(x*y for x,y in zip(a,weights))
def conv(a,b,k):return sum(a[i]*b[k-i] for i in range(max(0,k-len(b)+1),min(k,len(a)-1)+1))
def rec(q,m):
 m=list(m)
 for i in range(len(m),18):m.append(-sum(q[j]*m[i-j] for j in range(1,len(q))))
 return m
def equations(x,bb):
 A=[1,-1,*x[:3]];B=[1,-bb,*x[3:6]];T,U,V=x[6:9];Z=[1,0,*x[9:]]
 a=rec(A,[0,0,1,T]);b=rec(B,[0,0,1,T]);g=rec(Z,[0,0,0,1]);H=rec([conv(A,B,k) for k in range(9)],[0]*5+[1,U,V]);d=a[5]-b[5]
 E=[a[4]-b[4],a[6]-b[6]-d*U,a[7]-b[7]-d*V]
 a,b,g,H=([v*F(1,factorial(i)) for i,v in enumerate(m)] for m in [a,b,g,H]);Q=[conv(a,a,k)+conv(a,b,k)+conv(b,b,k) for k in range(17)];gg=[conv(g,g,k) for k in range(22)]
 E.extend((160*conv(H,Q,k)-216*conv(gg,g,k))*factorial(k) for k in range(10,22))
 return E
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
class P:
 def __init__(self,x=0):self.a={k:R(v) for k,v in x.items() if v and wt(k)<=W} if isinstance(x,dict) else ({zero:R(x)} if x else {})
 def __add__(self,x):
  if not isinstance(x,P):x=P(x)
  d=self.a.copy()
  for k,v in x.a.items():d[k]=d.get(k,R(0))+v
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
    if wt(k)<=W:d[k]=d.get(k,R(0))+v*u
  return P(d)
 __rmul__=__mul__
 def part(self,k):return P({a:v for a,v in self.a.items() if wt(a)==k})
 def dump(self):return [[list(k),v.dump()] for k,v in self.a.items()]
def modunit(v,a):
 try:return bool(v.mod(a,23))
 except ValueError:return False
E=[equations([D(0,int(i==j)) for i in range(N)],D(b)) for j in range(N)]
assert all(not z.a for e in E for z in e)
M=[[e[i].d for e in E] for i in range(15)]
def certificate(special):
 A=[r+[R(int(i==j)) for j in range(15)] for i,r in enumerate(M)];piv=[];r=0
 for i in range(N):
  j=next((j for j in range(r,15) if A[j][i] and (not special or modunit(A[j][i],1))),None)
  if j is None:continue
  A[r],A[j]=A[j],A[r];v=A[r][i];A[r]=[x/v for x in A[r]]
  for j in range(15):
   if j!=r and A[j][i]:
    v=A[j][i];A[j]=[x-v*y for x,y in zip(A[j],A[r])]
  piv.append(i);r+=1
 assert piv==[0,1,2,3,4,6,7,8,11]
 assert all(not q for row in A[r:] for q in row[:N])
 L=[row[N:] for row in A];free=[5,9,10]
 x=[P() for _ in range(N)]
 for j,i in enumerate(free):x[i]=P({tuple(int(j==k) for k in range(3)):1})
 for k in range(1,W+1):
  t=time.monotonic();e=equations(x,P(b))
  for j,i in enumerate(piv):x[i]=x[i]-sum(q.part(k)*v for q,v in zip(e,L[j]))
  print('special',special,'weight',k,'seconds',round(time.monotonic()-t,2),flush=True)
 res=[sum(q*v for q,v in zip(equations(x,P(b)),l)) for l in L]
 assert all(not q.a for q in res[:r])
 res=res[r:]
 # Choose two rows with unit pivots in the two leading coefficients.
 keys=[(0,1,1),(0,0,2)]
 rows=res[:];T=[[R(int(i==j)) for j in range(len(rows))] for i in range(len(rows))]
 for i,k in enumerate(keys):
  j=next(j for j in range(i,len(rows)) if rows[j].a.get(k,R(0)) and (not special or modunit(rows[j].a[k],1)))
  rows[i],rows[j]=rows[j],rows[i];T[i],T[j]=T[j],T[i];v=rows[i].a[k];rows[i]=rows[i]*(1/v);T[i]=[q/v for q in T[i]]
  for j in range(i+1,len(rows)):
   z=rows[j].a.get(k,R(0));rows[j]=rows[j]-rows[i]*z;T[j]=[a-z*b for a,b in zip(T[j],T[i])]
 forms=[rows[0].part(5),rows[1].part(6)]
 assert not any(wt(k)<5 for k in rows[0].a) and not any(wt(k)<6 for k in rows[1].a)
 assert forms[0].a=={(0,1,1):R(1)}
 assert forms[1].a=={(0,0,2):R(1),(0,3,0):R(F(121,7730)),(1,0,1):R(F(16632,3865))/b,(2,0,0):R(F(13068,3865))/b**2}
 # Leading terms needed to identify the three split characteristic
 # polynomials after rescaling their clustered roots.
 check={0:(2,{(0,1,0):R(F(7,10))}),1:(2,{(0,1,0):R(F(-7,10))}),2:(3,{(0,0,1):R(F(-14,11)),(1,0,0):-1/b}),3:(2,{(0,1,0):R(F(7,10))}),4:(2,{(0,1,0):-b*F(7,10)}),11:(4,{(0,2,0):R(F(4,25))})}
 for i,(k,expect) in check.items():
  assert not any(wt(a)<k for a in x[i].a)
  assert x[i].part(k).a==expect,(i,x[i].part(k).a)
 return dict(x=x,L=L,T=T,forms=forms,rows=rows)
p=23
C=set()
for a,b0,c in cwr(range(p),3):
 if (a+b0+c)%p==0:C.add(((a*b0+a*c+b0*c)%p,-a*b0*c%p))
Q=set()
for xs in cwr(range(p),4):
 if sum(xs)%p:continue
 from itertools import combinations
 from math import prod
 Q.add(tuple((-1)**j*sum(prod(t) for t in combinations(xs,j))%p for j in (2,3,4)))
print('split cubic/quartic counts',len(C),len(Q),flush=True)
out=[]
for special in (False,True):
 cert=certificate(special);good=[];bad=[]
 for B in ([1] if special else range(2,p)):
  coeff=[v for row in cert['L']+cert['T'] for v in row]+[v for q in cert['x']+cert['rows'] for v in q.a.values()]
  try:
   for v in coeff:v.mod(B,p)
  except ValueError:bad.append(B);continue
  forms=[[(k,v.mod(B,p)) for k,v in q.a.items()] for q in cert['forms']]
  roots=[];survivors=0
  for h,e,f in product(range(p),repeat=3):
   if any(sum(v*pow(h,k[0],p)*pow(e,k[1],p)*pow(f,k[2],p) for k,v in q)%p for q in forms):continue
   survivors+=1
   if (e,f,4*pow(25,-1,p)*e*e%p) not in Q:continue
   if (7*pow(10,-1,p)*e%p,(14*pow(11,-1,p)*f+h*pow(B,-1,p))%p) not in C:continue
   if (7*pow(10,-1,p)*e%p,-h*pow(B,-1,p)%p) not in C:continue
   roots.append((h,e,f))
  assert roots==[(0,0,0)],(B,roots)
  good.append(dict(ratio=B,weighted_survivors=survivors,split_survivors=roots))
  print('ratio',B,'weighted',survivors,'split',roots,flush=True)
 assert not bad,bad
 out.append(dict(special=special,ratios=good,solutions=[q.dump() for q in cert['x']],pivot_rows=[[v.dump() for v in r] for r in cert['L']],residual_rows=[[v.dump() for v in r] for r in cert['T']],forms=[q.dump() for q in cert['forms']]))
Path('split223.json').write_text(json.dumps(dict(prime=p,weights=weights,cubics=len(C),quartics=len(Q),branches=out),indent=2)+'\n')
print('ALL22 NONZERO RATIOS EXCLUDED BY SPLITTING',flush=True)
