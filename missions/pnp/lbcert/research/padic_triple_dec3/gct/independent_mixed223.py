"""Independent p=23 mixed 2,2,3 census with vectorized convolution.
Builds support characteristic polynomials from individual factors and
precomputes jets per projective moment. No native C implementation used."""
import numpy as np
import itertools as it,math,json
from pathlib import Path
p=23
f=np.array([math.factorial(i)%p for i in range(22)],dtype=np.int64)
fi=np.array([pow(int(x),-1,p) for x in f],dtype=np.int64)
inv=np.array([0]+[pow(i,-1,p) for i in range(1,p)],dtype=np.int64)
roots=np.array(list(it.combinations_with_replacement(range(p),4)),dtype=np.int64)
n=len(roots)
def conv(a,b,k):
 return sum(a[i]*b[k-i] for i in range(max(0,k-len(b)+1),min(len(a)-1,k)+1))%p
q=np.zeros((5,n),dtype=np.int64);q[0]=1
h=np.zeros((13,n),dtype=np.int64);h[0]=1
for r in roots.T:
 for k in range(4,0,-1):q[k]=(q[k]-r*q[k-1])%p
 for k in range(1,13):h[k]=(h[k]+r*h[k-1])%p
z=h*6*fi[3:16,None]%p
zz=np.stack([conv(z,z,k) for k in range(13)])
J=np.stack([conv(zz,z,k) for k in range(13)],axis=1)
def key(x):return x@np.array([p**3,p**2,p,1],dtype=np.int64)
lookup=np.full(p**4,-1,dtype=np.int64);keys=key(J[:,1:5]);assert len(set(keys.tolist()))==n
lookup[keys]=np.arange(n)
base=np.where(q[1]==0)[0]
assert len(base)==650
counts=dict(raw_trials=0,raw_zero=0,raw_prefix=0,raw_matches=0,compatible=0,normalized_trials=0,normalized_prefix=0,normalized_matches=0,normalized_nonconstant=0)
RS=np.array(list(it.product(range(p),repeat=2)),dtype=np.int64)
for t in range(p+1):
 m=np.zeros((18,n),dtype=np.int64);m[2]=int(t<p);m[3]=t if t<p else 1
 for k in range(4,18):m[k]=-sum(q[j]*m[k-j] for j in range(1,5))%p
 a=m*fi[:18,None]%p
 aa=np.stack([conv(a,a,k) for k in range(20)])
 c=np.stack([conv(aa,a,k) for k in range(9,22)],axis=1)
 # All pairs with agreement of fourth moment, including D=0.
 pairs=[]
 by={v:np.where(m[4]==v)[0] for v in range(p)}
 for i in base:
  js=by[m[4,i]];counts['raw_trials']+=len(js)
  v=(c[i]-c[js])%p;keep=v[:,0]!=0;counts['raw_zero']+=int(np.count_nonzero(~keep));v=v[keep]
  v=v*inv[v[:,0],None]%p;z=lookup[key(v[:,1:5])];good=z>=0
  counts['raw_prefix']+=int(np.count_nonzero(good));counts['raw_matches']+=int(np.count_nonzero(np.all(v[good]==J[z[good]],axis=1)))
  if t<p:
   goodj=js[np.all(m[:,js]==m[:,i,None],axis=0)]
   pairs.extend((i,int(j)) for j in goodj)
 counts['compatible']+=len(pairs)
 # For each compatible pair, H is linear in its three leading moments.
 for start in range(0,len(pairs),128):
  pp=np.array(pairs[start:start+128]);nx=len(pp)
  a0=pp[:,0];a1=pp[:,1]
  prod=np.stack([conv(q[:,a0],q[:,a1],k) for k in range(9)])
  H=np.zeros((18,nx,3),dtype=np.int64)
  for k in range(3):H[5+k,:,k]=1
  for k in range(8,18):H[k]=-sum(prod[j,:,None]*H[k-j] for j in range(1,9))%p
  H=H*fi[:18,None,None]%p
  Q=3*aa[:,a0,None]%p
  jet=np.stack([160*conv(H,Q,k)%p for k in range(9,22)],axis=2)
  assert np.all(jet[:,0,0]==1) and not np.any(jet[:,1:,0])
  counts['normalized_trials']+=nx*p*p
  # Evaluate every R,S with dense lookup; then full 13-coordinate check.
  v=(jet[:,0,None,1:5]+RS[None,:,0,None]*jet[:,1,None,1:5]+RS[None,:,1,None]*jet[:,2,None,1:5])%p
  ind=lookup[key(v)];ix,rx=np.where(ind>=0)
  counts['normalized_prefix']+=len(ix)
  yy=ind[ix,rx]
  w=(jet[ix,0]+RS[rx,0,None]*jet[ix,1]+RS[rx,1,None]*jet[ix,2])%p
  keep=np.all(w==J[yy],axis=1)
  counts['normalized_matches']+=int(np.count_nonzero(keep))
  counts['normalized_nonconstant']+=int(np.count_nonzero(roots[yy[keep],0]!=roots[yy[keep],3]))
 print('T',t,'counts',counts,flush=True)
r={k:int(v) for k,v in (x.split('=') for x in Path('mixed223-23.log').read_text().splitlines()[-1].split())}
assert all(r[k]==v for k,v in counts.items()),(r,counts)
Path('independent-mixed223-23.json').write_text(json.dumps(dict(prime=p,counts=counts,independent=True),indent=2)+'\n')
print('INDEPENDENT MATCH',counts,flush=True)
