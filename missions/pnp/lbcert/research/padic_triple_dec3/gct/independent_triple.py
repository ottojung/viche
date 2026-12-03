"""Independent finite-field check using dense indexing, vector arithmetic,
and interpolation instead of dual-number differentiation (p=23).
All operations exact small integers. Research certificate, not Lean proof."""
import itertools as it,math,json,time
import numpy as np
from pathlib import Path
p=23
fact=np.array([math.factorial(k)%p for k in range(22)],dtype=np.int64)
invfact=np.array([pow(int(v),-1,p) for v in fact],dtype=np.int64)
def cube(a,k):
 return sum(a[i]*a[j]*a[k-i-j] for i in range(k+1) for j in range(k-i+1))%p
def cube_all(a):return np.stack([cube(a,k) for k in range(13)],axis=-1)
roots=np.array(list(it.combinations_with_replacement(range(p),4)),dtype=np.int64)
def normalized(roots):
 # Multiply four geometric series (complete homogeneous coefficients).
 h=np.zeros((13,len(roots)),dtype=np.int64);h[0]=1
 for a in roots.T:
  for k in range(1,13):h[k]=(h[k]+a*h[k-1])%p
 a=h* (6*invfact[3:16,None])%p
 return cube_all(a)
J=normalized(roots)
assert len(J)==14950
base=J[J[:,1]==0];broot=roots[J[:,1]==0];one=J[J[:,1]==1]
def key(a):return a@np.array([p**3,p**2,p,1],dtype=np.int64)
lookup=np.full(p**4,-1,dtype=np.int64);keys=key(J[:,1:5]);assert len(set(keys.tolist()))==len(J)
lookup[keys]=np.arange(len(J))
line_counts={}
for kind,other in [('same',base),('diff',one)]:
 pairs=tries=prefix=matches=0
 lam=np.arange(2,p)[:,None,None]
 for i,a in enumerate(base):
  b=other[i+1:] if kind=='same' else other
  pairs+=len(b);tries+=len(b)*(p-2)
  z=(a[None,None,1:]+lam*(b[None,:,1:]-a[None,None,1:]))%p
  ind=lookup[key(z[:,:,:4])]
  mask=ind>=0;prefix+=np.count_nonzero(mask)
  matches+=np.count_nonzero(np.all(z[mask]==J[ind[mask],1:],axis=-1))
 line_counts[kind]=dict(pairs=pairs,tries=tries,prefix=int(prefix),matches=int(matches))
print('line counts',line_counts,flush=True)
def graph(x):
 """Polynomial graph from first 4 normalized cube coefficients."""
 shape=x.shape[:-1]
 a=np.zeros((13,*shape),dtype=np.int64);h=np.zeros_like(a);q=np.zeros((5,*shape),dtype=np.int64)
 a[0]=h[0]=q[0]=1
 for k in range(1,5):
  a[k]=(x[...,k-1]-cube(a,k))*pow(3,-1,p)%p
  h[k]=a[k]*fact[k+3]*pow(6,-1,p)%p
  q[k]=-sum(h[i]*q[k-i] for i in range(1,k+1))%p
 for k in range(5,13):
  h[k]=-sum(q[i]*h[k-i] for i in range(1,5))%p
  a[k]=6*invfact[k+3]*h[k]%p
 return cube_all(a)
assert np.array_equal(graph(J[:,1:5]),J)
def inverse(A):
 A=np.concatenate((A.copy(),np.eye(len(A),dtype=np.int64)),axis=1);n=len(A)
 for i in range(n):
  k=next(k for k in range(i,n) if A[k,i])
  A[[i,k]]=A[[k,i]];A[i]=A[i]*pow(int(A[i,i]),-1,p)%p
  for k in range(n):
   if k!=i:A[k]=(A[k]-A[k,i]*A[i])%p
 assert np.array_equal(A[:,:n],np.eye(n,dtype=np.int64))
 return A[:,n:]
# All graph coordinates are polynomials in x of ordinary degree <=12,
# since their weighted degree is <=12 (weights 1,2,3,4).
xs=np.arange(13,dtype=np.int64)
vand=np.array([[pow(int(x),j,p) for j in range(13)] for x in xs],dtype=np.int64)
weights=inverse(vand)[1:3]
axis=np.eye(4,dtype=np.int64);dirs=np.concatenate([axis,np.array([axis[i]+axis[j] for i,j in it.combinations(range(4),2)])])
# independent interpolation of derivatives
v=graph((base[:,None,None,1:5]+dirs[None,:,None,:]*xs[None,None,:,None])%p)
c=np.einsum('ij,abjk->abik',weights,v)%p
jac=c[:,:4,0,5:]
quad=c[:,:,1,5:].copy()
for k,(i,j) in enumerate(it.combinations(range(4),2),4):quad[:,k]-=quad[:,i]+quad[:,j]
quad%=p
assert np.array_equal(c[:,:4,0,1:5],np.tile(axis,(len(base),1,1)))
proj=np.array([tuple([0]*i+[1]+list(rest)) for i in range(4) for rest in it.product(range(p),repeat=3-i)],dtype=np.int64)
monos=np.concatenate([proj*proj,np.stack([proj[:,i]*proj[:,j] for i,j in it.combinations(range(4),2)],axis=1)],axis=1)%p
pairs=secants=0;isotropic=[]
for i,a in enumerate(base):
 other=np.concatenate((base[:i],base[i+1:],one))
 d=(other[:,1:5]-a[None,1:5])%p
 pairs+=len(other)
 secants+=np.count_nonzero(np.all((d@jac[i]-(other[:,5:]-a[None,5:]))%p==0,axis=1))
 keep=np.arange(len(proj))
 for j in range(8):
  keep=keep[(monos[keep]@quad[i,:,j])%p==0]
  if not len(keep):break
 for k in keep:isotropic.append((broot[i].tolist(),proj[k].tolist()))
expected=[([0]*4,[1,i,0,0]) for i in range(p)]+[([0]*4,[0,1,0,0])]
for a in range(1,(p+1)//2):expected.append(([a,a,p-a,p-a],[1,0,3*a*a*pow(10,-1,p)%p,0]))
assert sorted(isotropic)==sorted(expected),(isotropic,expected)
raw=Path('triple-23.log').read_text().splitlines()[-1]
r={k:int(v) for k,v in (x.split('=') for x in raw.split())}
for kind,c in line_counts.items():
 for k,v in c.items():assert v==r[kind+'_'+k]
assert secants==0
out=dict(prime=p,arms=len(J),bases=len(base),line=line_counts,tangent_pairs=pairs,tangent_matches=int(secants),directions=len(base)*len(proj),isotropic=isotropic)
Path('independent-triple-23.json').write_text(json.dumps(out,indent=2)+'\n')
print('independent interpolation, secants and exact isotropic classification passed',len(isotropic),flush=True)
