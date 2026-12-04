"""Read-only independent replay of the finite split-root certificates.
Exact modular evaluation of the archived rational coefficients; no CAS
and no NumPy. This verifies finite obstructions, not the valuation argument."""
import json,itertools as it
from math import prod
from fractions import Fraction
from pathlib import Path
P=Path(__file__).parent
def load(s):return json.loads((P/s).read_text())
def mod(v,p):
 v=Fraction(v);return v.numerator*pow(v.denominator,-1,p)%p
def rat(v,b,p):
 def poly(a):
  z=0
  for x in reversed(a):z=(z*b+mod(x,p))%p
  return z
 return poly(v[0])*pow(poly(v[1]),-1,p)%p
def compile_poly(q,p,b=None):
 return [(tuple(k),mod(v,p) if b is None else rat(v,b,p)) for k,v in q]
def ev(q,x,p):return sum(v*prod(pow(a,j,p) for a,j in zip(x,k)) for k,v in q)%p
def coeffs(p,n):
 return {tuple((-1)**j*sum(prod(t) for t in it.combinations(xs,j))%p for j in range(1,n+1)) for xs in it.combinations_with_replacement(range(p),n)}
def unit112():
 D=load('weighted112.json');I=load('initial112.json');p=17
 assert D['weight']==7
 for row in D['row_ops']:
  for v in row:mod(v,p)
 for q in D['solutions']+D['residuals']:compile_poly(q,p)
 fs=[compile_poly(q,p) for q in I['forms']]
 s=[x for x in it.product(range(p),repeat=3) if all(ev(q,x,p)==0 for q in fs)]
 assert s==[(0,0,0)]
 print('p17:',p**3,'directions, unique zero',flush=True)
def split223():
 D=load('split223.json');p=23;C=coeffs(p,3);Q=coeffs(p,4);seen=set()
 for r in D['branches']:
  for rr in r['ratios']:
   b=rr['ratio'];assert b not in seen;seen.add(b)
   for row in r['pivot_rows']+r['residual_rows']:
    for v in row:rat(v,b,p)
   for q in r['solutions']:compile_poly(q,p,b)
   fs=[compile_poly(q,p,b) for q in r['forms']]
   z=[];n=0
   for h,e,f in it.product(range(p),repeat=3):
    if any(ev(q,(h,e,f),p) for q in fs):continue
    n+=1
    if (0,e,f,4*pow(25,-1,p)*e*e%p) not in Q:continue
    if (0,7*pow(10,-1,p)*e%p,(14*pow(11,-1,p)*f+h*pow(b,-1,p))%p) not in C:continue
    if (0,7*pow(10,-1,p)*e%p,-h*pow(b,-1,p)%p) not in C:continue
    z.append([h,e,f])
   assert n==rr['weighted_survivors'] and z==rr['split_survivors']==[[0,0,0]]
 assert seen==set(range(1,p));print('p23 nonzero ratios:',len(seen),'all unique zero',flush=True)
def zero223():
 D=load('zero223.json');p=23;C=coeffs(p,3);Q=coeffs(p,4)
 fs=[compile_poly(q,p) for q in D['forms']]
 weights=D['weights'];need={0:1,1:2,2:3,3:2,4:3,5:4,9:2,10:3,11:4}
 x={i:compile_poly([(k,v) for k,v in D['solutions'][i] if sum(a*b for a,b in zip(k,weights))==w],p) for i,w in need.items()}
 for row in D['row_ops']+D['transform']:
  for v in row:mod(v,p)
 n=0;survive=[]
 dirs=it.chain(((*t,1) for t in it.product(range(p),repeat=4)),((h,1,e,f,0) for h,e,f in it.product(range(p),repeat=3)),((h,0,e,f,0) for h,e,f in it.product(range(p),repeat=3)))
 for t in dirs:
  if any(ev(q,t,p) for q in fs):continue
  n+=1;h,r,e,f,b=t;c={i:ev(q,t,p) for i,q in x.items()}
  if tuple(-c[i]%p for i in (0,1,2)) not in C:continue
  if (-b%p,c[3],h,c[5]) not in Q:continue
  if (0,e,f,c[11]) not in Q:continue
  survive.append(list(t))
 assert n==D['weighted_survivors']==161 and survive==D['split_survivors']
 print('p23 zero ratio:',D['directions'],'directions,',n,'weighted survivors,',survive,flush=True)
if __name__=='__main__':unit112();split223();zero223()
