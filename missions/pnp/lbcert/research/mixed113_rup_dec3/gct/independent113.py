"""Independent p=23 screen: group all projective moments by equal M4..6,
rather than solving a linear system on each pair. Use geometric series
products for H and G, not the native recurrence. Exact int64 arithmetic."""
import itertools as it,math,json,time
import numpy as np
from pathlib import Path
p=23
f=np.array([math.factorial(k)%p for k in range(22)],dtype=np.int64)
fi=np.array([pow(int(x),-1,p) for x in f],dtype=np.int64)
roots=np.array(list(it.combinations_with_replacement(range(p),4)),dtype=np.int64);n=len(roots)
def homogeneous(roots,k):
 h=np.zeros((k+1,len(roots)),dtype=np.int64);h[0]=1
 for r in roots.T:
  for j in range(1,k+1):h[j]=(h[j]+r*h[j-1])%p
 return h
q=np.zeros((5,n),dtype=np.int64);q[0]=1
for r in roots.T:
 for j in range(4,0,-1):q[j]=(q[j]-r*q[j-1])%p
def conv(a,b,k):
 return sum(a[i]*b[k-i] for i in range(max(0,k-len(b)+1),min(len(a)-1,k)+1))%p
g=6*homogeneous(roots,12)*fi[3:16,None]%p
gg=np.stack([conv(g,g,k) for k in range(13)])
J=np.stack([conv(gg,g,k) for k in range(13)],axis=1)
def key(z):return z@np.array([p**3,p**2,p,1],dtype=np.int64)
lookup=np.full(p**4,-1,dtype=np.int64);keys=key(J[:,1:5]);assert len(set(keys.tolist()))==n
lookup[keys]=np.arange(n)
base=np.where(roots.sum(axis=1)%p==0)[0];assert len(base)==650
counts=dict(compatible=0,prefix=0,matches=0,nonconstant=0)
matches=[]
# For each T,U enumerate all pairs whose first 7 moments coincide.
for T in range(p):
 for U in range(p):
  m=np.zeros((20,n),dtype=np.int64);m[1]=1;m[2]=T;m[3]=U
  for k in range(4,20):m[k]=-sum(q[j]*m[k-j] for j in range(1,5))%p
  keys=m[4]*p*p+m[5]*p+m[6]
  order=np.argsort(keys,kind='stable');sk=keys[order]
  starts=np.searchsorted(sk,keys[base],side='left')
  ends=np.searchsorted(sk,keys[base],side='right')
  aa=np.repeat(base,ends-starts)
  bb=np.concatenate([order[s:e] for s,e in zip(starts,ends)])
  assert len(aa)==len(bb) and np.all(m[:7,aa]==m[:7,bb])
  counts['compatible']+=len(aa)
  for i in range(0,len(aa),2048):
   x,y=aa[i:i+2048],bb[i:i+2048]
   # H(t)= t^7 sum h_j(e union e') t^j/(j+7)!.
   h=homogeneous(np.concatenate((roots[x],roots[y]),axis=1),12)*fi[7:20,None]%p
   a=m[:,x]*fi[:20,None]%p;b=m[:,y]*fi[:20,None]%p
   Q=np.stack([(conv(a,a,k)+conv(a,b,k)+conv(b,b,k))%p for k in range(15)])
   # H starts at order7; compare normalized coefficients from degree9.
   r=np.stack([1680*conv(h,Q,k-7)%p for k in range(9,22)],axis=1)
   assert np.all(r[:,0]==1)
   ind=lookup[key(r[:,1:5])];good=ind>=0
   counts['prefix']+=int(good.sum())
   ok=np.where(good)[0];ok=ok[np.all(r[ok]==J[ind[ok]],axis=1)]
   counts['matches']+=len(ok)
   counts['nonconstant']+=int(np.count_nonzero(roots[ind[ok],0]!=roots[ind[ok],3]))
   for j in ok:matches.append([roots[x[j]].tolist(),roots[y[j]].tolist(),roots[ind[j]].tolist(),T,U])
 print('T',T,counts,flush=True)
r={k:int(v) for k,v in (q.split('=') for q in Path('mixed113-23.log').read_text().splitlines()[-1].split())}
assert all(r[k]==v for k,v in counts.items()),(r,counts)
assert matches==[[[0]*4,[0]*4,[0]*4,0,0]],matches
Path('independent113.json').write_text(json.dumps(dict(prime=p,counts=counts,matches=matches),indent=2)+'\n')
print('INDEPENDENT MATCH',counts,matches,flush=True)
