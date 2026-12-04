"""Research: Jacobian of the (2,2,3) normalized jet constraints at
triple-cluster residue with one outlier per simple arm.
Center third arm mean exactly 0; retain first support sums as parameters."""
import numpy as np
import itertools as it,math,json,collections
from pathlib import Path
p=23;N=12
pairs=np.array(list(it.product(range(p),repeat=2)),dtype=np.int64);L=len(pairs)
def c(v=0):
 a=np.zeros((L,N+1),dtype=np.int64);a[:,0]=v;return a
def var(i):
 a=c();a[:,1+i]=1;return a
def mul(a,b):
 z=c();z[:,0]=a[:,0]*b[:,0];z[:,1:]=a[:,0,None]*b[:,1:]+b[:,0,None]*a[:,1:]
 return z%p
def sumv(xs):
 return sum(xs,c())%p
def conv(a,b,k):
 return sumv(mul(a[i],b[k-i]) for i in range(max(0,k-len(b)+1),min(k,len(a)-1)+1))
def recur(q,m,n=18):
 m=list(m)
 for k in range(len(m),n):m.append(-sumv(mul(q[j],m[k-j]) for j in range(1,len(q)))%p)
 return m
u=[var(i) for i in range(N)]
A=[c(1),c(-pairs[:,0]),*u[:3]];B=[c(1),c(-pairs[:,1]),*u[3:6]]
T,R,S=u[6:9];Z=[c(1),c(0),*u[9:]]
a=recur(A,[c(0),c(0),c(1),T]);b=recur(B,[c(0),c(0),c(1),T]);g=recur(Z,[c(0),c(0),c(0),c(1)])
Q=[conv(A,B,k) for k in range(9)]
H=recur(Q,[c(0)]*5+[c(1),R,S])
delta=(a[5]-b[5])%p
E=[(a[4]-b[4])%p,(a[6]-b[6]-mul(delta,R))%p,(a[7]-b[7]-mul(delta,S))%p]
fi=[pow(math.factorial(k),-1,p) for k in range(18)]
a=[m*fi[k]%p for k,m in enumerate(a)];b=[m*fi[k]%p for k,m in enumerate(b)];g=[m*fi[k]%p for k,m in enumerate(g)];H=[m*fi[k]%p for k,m in enumerate(H)]
Q=[(conv(a,a,k)+conv(a,b,k)+conv(b,b,k))%p for k in range(17)]
gg=[conv(g,g,k) for k in range(22)]
E.extend((160*conv(H,Q,k)-216*conv(gg,g,k))%p for k in range(10,22))
assert not np.any(np.stack(E)[:,:,0])
mat=np.stack(E,axis=1)[:,:,1:]
def rref(M):
 M=M.copy();r=0;piv=[]
 for j in range(M.shape[1]):
  ix=np.where(M[r:,j])[0]
  if not len(ix):continue
  k=r+ix[0];M[[r,k]]=M[[k,r]]
  M[r]=M[r]*pow(int(M[r,j]),-1,p)%p
  for k in range(len(M)):
   if k!=r:M[k]=(M[k]-M[k,j]*M[r])%p
  r+=1;piv.append(j)
 return r,piv,M
summary=collections.Counter();records=[]
for (a,b),M in zip(pairs,mat):
 r,piv,R=rref(M);summary[str(r)]+=1
 free=[j for j in range(N) if j not in piv];ker=[]
 for j in free:
  v=np.zeros(N,dtype=np.int64);v[j]=1
  for k,i in enumerate(piv):v[i]=-R[k,j]%p
  assert not np.any(M@v%p);ker.append(v.tolist())
 records.append(dict(a=int(a),b=int(b),rank=r,kernel=ker))
print('rank census',summary,flush=True)
for a,b in [(0,0),(0,1),(1,0),(1,1),(1,2),(1,22),(1,3)]:
 print(next(r for r in records if r['a']==a and r['b']==b),flush=True)
Path('lift223-jacobian.json').write_text(json.dumps(dict(prime=p,vars=['A2','A3','A4','B2','B3','B4','T','R','S','Z2','Z3','Z4'],rank_counts=summary,records=records),indent=2)+'\n')
