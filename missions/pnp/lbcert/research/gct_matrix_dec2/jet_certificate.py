from jet_rational import *
import json,random
from fractions import Fraction
from double_root import cube,jets
from math import comb
from pathlib import Path
rng=random.Random(20261202)
# Exact replay of the recurrence-derived formulas vs direct polynomial cubes.
for _ in range(500):
 a,b,c=sorted(rng.sample(range(101),3))
 mu=Fraction(a+b+c,3);roots=[Fraction(x)-mu for x in (a,b,c)]
 vv=-sum(roots[i]*roots[j] for i in range(3) for j in range(i+1,3))
 ww=roots[0]*roots[1]*roots[2]
 d=jets(cube(a,b,c))
 for n in range(9):
  actual=Fraction(d[n+6],d[6]*comb(n+6,6))
  symbolic=J[n].subs({m:a+b+c,v:vv,w:ww})
  assert actual==symbolic,(a,b,c,n,actual,symbolic)
print('500 exact jet replays passed',flush=True)
p10=next(a for a,n in s.factor_list(res)[1] if s.degree(a,X)==10)
def obstruction(f,x):
 c=[int(a) for a in s.Poly(f,x).all_coeffs()]
 for p in list(s.primerange(2,10000)):
  if c[0]%p==0:continue
  vals=[]
  for j in range(p):
   y=0
   for a in c:y=(y*j+a)%p
   vals.append(y)
  if all(vals):return dict(prime=int(p),coefficients=c,residues=vals)
 raise ValueError('no prime found')
a=obstruction(p10,X);b=obstruction(z[0],U)
print('modular obstructions',a,b,flush=True)
# Verify independent resultant identity through exact polynomial division.
R=s.resultant(fs[0],fs[1],U)
quot=s.cancel(R/(X**2*p10));assert quot.is_Integer and quot!=0
# Recompute the same resultant by Sylvester determinant, not resultant().
f,g=[s.Poly(t,U) for t in fs];fc=f.all_coeffs();gc=g.all_coeffs()
n,m0=f.degree(),g.degree()
M=s.zeros(n+m0)
for i in range(m0):
 for j,t in enumerate(fc):M[i,i+j]=t
for i in range(n):
 for j,t in enumerate(gc):M[m0+i,i+j]=t
D=s.Poly(M.det(method='domain-ge'),X)
assert D==s.Poly(R,X)
out=dict(jet_replays=500,quadratic=b,degree10=a,resultant_factor=str(quot),equations=[str(x) for x in eq],invariants=[str(x) for x in r],eliminated=[str(x) for x in fs],sylvester_verified=True)
Path('jet-certificate.json').write_text(json.dumps(out,indent=2)+'\n')
print('independent determinant replay passed',flush=True)
