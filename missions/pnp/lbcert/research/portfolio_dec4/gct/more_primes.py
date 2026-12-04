"""Replay existing weighted forms at new primes. Checks all certificate
denominators; exact arithmetic, no claim without matching shape census."""
from fractions import Fraction as F
from itertools import product,combinations_with_replacement as cwr,combinations
from math import prod
from pathlib import Path
import json,numpy as np
D=json.load(open('split223.json'));Z=json.load(open('zero223.json'))
def run(p):
 def mod(v):v=F(v);return v.numerator*pow(v.denominator,-1,p)%p
 def rf(v,b):
  a,d=v
  def ev(x):return sum(mod(w)*pow(b,i,p) for i,w in enumerate(x))%p
  return ev(a)*pow(ev(d),-1,p)%p
 def polys(q,b):return [(a,rf(v,b)) for a,v in q]
 C=set();Q=set();C0=set();Q0=set()
 for xs in cwr(range(p),3):
  k=tuple((-1)**j*sum(prod(z) for z in combinations(xs,j))%p for j in (1,2,3));C.add(k)
  if k[0]==0:C0.add(k[1:])
 for xs in cwr(range(p),4):
  k=tuple((-1)**j*sum(prod(z) for z in combinations(xs,j))%p for j in (1,2,3,4));Q.add(k)
  if k[0]==0:Q0.add(k[1:])
 unit=[];bad=[]
 for B in range(1,p):
  cert=D['branches'][int(B==1)]
  try:
   for row in cert['pivot_rows']+cert['residual_rows']:
    for v in row:rf(v,B)
   for q in cert['solutions']+cert['forms']:
    for a,v in q:rf(v,B)
   forms=[polys(q,B) for q in cert['forms']]
  except ValueError:bad.append(B);continue
  roots=[];survivors=0
  for h,e,f in product(range(p),repeat=3):
   if any(sum(v*pow(h,k[0],p)*pow(e,k[1],p)*pow(f,k[2],p) for k,v in q)%p for q in forms):continue
   survivors+=1
   if (e,f,4*pow(25,-1,p)*e*e%p) not in Q0:continue
   if (7*pow(10,-1,p)*e%p,(14*pow(11,-1,p)*f+h*pow(B,-1,p))%p) not in C0:continue
   if (7*pow(10,-1,p)*e%p,-h*pow(B,-1,p)%p) not in C0:continue
   roots.append((h,e,f))
  unit.append(dict(ratio=B,weighted=survivors,split=roots))
 print('prime',p,'bad denominator ratios',bad,'nonzero unit survivors',[(r['ratio'],r['split']) for r in unit if len(r['split'])!=1],flush=True)
 result=dict(prime=p,bad_ratios=bad,unit=unit)
 # Zero-ratio coefficient certificate is a fixed exact identity.
 try:
  for q in Z['solutions']+Z['residuals']+Z['forms']:
   for a,v in q:mod(v)
  for row in Z['row_ops']+Z['transform']:
   for v in row:mod(v)
 except ValueError:
  result['zero_status']='bad_denominator';return result
 def ev(q,ds):
  z=np.zeros(len(ds),dtype=np.int64)
  for a,v in q:
   r=np.full(len(ds),mod(v),dtype=np.int64)
   for j,k in enumerate(a):
    for _ in range(k):r=r*ds[:,j]%p
   z=(z+r)%p
  return z
 weights=Z['weights'];ds=np.array([(*x,1) for x in product(range(p),repeat=4)]+[(h,1,e,f,0) for h,e,f in product(range(p),repeat=3)]+[(h,0,e,f,0) for h,e,f in product(range(p),repeat=3)],dtype=np.int64)
 keep=np.ones(len(ds),dtype=bool)
 for q in Z['forms']:keep&=ev(q,ds)==0
 v=ds[keep];need={0:1,1:2,2:3,3:2,4:3,5:4,9:2,10:3,11:4}
 cv={i:ev([(a,z) for a,z in Z['solutions'][i] if sum(x*y for x,y in zip(a,weights))==k],v) for i,k in need.items()}
 ss=[]
 for i,(h,r,e,f,b) in enumerate(v):
  if tuple(-int(cv[j][i])%p for j in (0,1,2)) not in C:continue
  if (-int(b)%p,int(cv[3][i]),int(h),int(cv[5][i])) not in Q:continue
  if (0,int(e),int(f),int(cv[11][i])) not in Q:continue
  ss.append(tuple(map(int,v[i])))
 result.update(zero_status='checked',zero_directions=len(ds),zero_weighted=len(v),zero_split=ss)
 print('zero branch',len(ds),len(v),ss,flush=True)
 return result
out=[]
for p in (29,31):
 out.append(run(p));Path('more-primes.json').write_text(json.dumps(out,indent=2)+'\n')
