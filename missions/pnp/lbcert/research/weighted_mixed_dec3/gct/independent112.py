"""Independent all-direction check over F17[t]/t^8.
Evaluates exact rational certificate coefficients, checks the six
pivot identities and four residual leading forms using vectorized
univariate series, rather than multivariate polynomial arithmetic."""
from fractions import Fraction as F
from math import factorial
from itertools import product
import json,numpy as np
from pathlib import Path
p=17;W=7
D=json.load(open('weighted112.json'));L=json.load(open('lift112.json'));I=json.load(open('initial112.json'))
def mod(v):
 v=F(v);return v.numerator*pow(v.denominator,-1,p)%p
row=np.array([[mod(v) for v in r] for r in D['row_ops']],dtype=np.int64)
jac=np.array([[mod(v) for v in r] for r in L['jacobian']],dtype=np.int64)
assert np.array_equal((row@jac)[:6,:6]%p,np.eye(6,dtype=np.int64))
assert not np.any((row@jac)[6:]%p)
trans=np.array([[mod(v) for v in r] for r in I['transform']],dtype=np.int64)
# All exact coefficient denominators used in the argument are p-units.
for q in D['solutions']+D['residuals']+I['forms']:
 for _,v in q:mod(v)
dirs=np.array(list(product(range(p),repeat=3)),dtype=np.int64);N=len(dirs)
def c(v=0):
 a=np.zeros((W+1,N),dtype=np.int64);a[0]=v;return a
def mul(a,b):return np.stack([sum(a[j]*b[k-j] for j in range(k+1))%p for k in range(W+1)])
def conv(a,b,k):return sum((mul(a[j],b[k-j]) for j in range(max(0,k-len(b)+1),min(k,len(a)-1)+1)),c())%p
def poly(q):
 a=c()
 for k,v in q:
  w=k[0]+2*k[1]+3*k[2];a[w]+=mod(v)*np.prod(np.stack([dirs[:,j]**k[j]%p for j in range(3)]),axis=0)
 return a%p
x=[poly(q) for q in D['solutions']]
ea,fa,sb,eb,fb,T,R,ez,fz=x
a=[c(1),c(-1),ea,-fa];b=[c(1),-sb,eb,-fb];z=[c(1),c(),ez,-fz]
def recur(q,ms):
 for k in range(len(ms),13):ms.append(-sum((mul(q[j],ms[k-j]) for j in range(1,len(q))),c())%p)
 return ms
A=recur(a,[c(),c(1),T]);B=recur(b,[c(),c(1),T]);G=recur(z,[c(),c(),c(1)])
H=recur([conv(a,b,k) for k in range(7)],[c(),c(),c(),c(),c(1),R])
E=[(A[3]-B[3])%p,(A[5]-B[5]-mul(A[4]-B[4],R))%p]
def ordinary(m):return [x*pow(factorial(k),-1,p)%p for k,x in enumerate(m)]
A,B,G,H=map(ordinary,(A,B,G,H))
Q=[(conv(A,A,k)+conv(A,B,k)+conv(B,B,k))%p for k in range(15)]
GG=[conv(G,G,k) for k in range(15)]
E.extend((conv(H,Q,k)-conv(GG,G,k))*factorial(k)%p for k in range(7,15))
Z=np.einsum('ij,jkl->ikl',row,np.stack(E))%p
assert not np.any(Z[:6])
assert np.array_equal(Z[6:],np.stack([poly(q) for q in D['residuals']]))
Z=np.einsum('ij,jkl->ikl',trans,Z[6:])%p
keep=np.ones(N,dtype=bool);weights=[]
for i,q in enumerate(I['forms']):
 a=poly(q);w=next(j for j in range(W+1) if np.any(a[j]));weights.append(w)
 assert not np.any(Z[i,:w]);assert np.array_equal(Z[i,w],a[w])
 keep&=a[w]==0
assert dirs[keep].tolist()==[[0,0,0]]
out=dict(prime=p,all_directions=N,weights=weights,pivots_verified=True,residuals_verified=True,unit_denominators=True,survivors=dirs[keep].tolist())
Path('independent112.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
