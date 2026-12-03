import sympy as s
from math import factorial
from pathlib import Path
v,w,u=s.symbols('v w u')
h=[s.Integer(1),s.Integer(0)]
for k in range(2,13):
 h.append(s.expand(v*h[k-2]+(w*h[k-3] if k>=3 else 0)-(u*h[k-4] if k>=4 else 0)))
a=[6*h[k]/factorial(k+3) for k in range(13)]
J=[s.expand(sum(a[i]*a[j]*a[k-i-j] for i in range(k+1) for j in range(k-i+1))*factorial(k)) for k in range(13)]
for k,x in enumerate(J):print(k,x,flush=True)
# Three distinct v's. Affine J3 and J4 in v imply w linear, u quadratic.
b,c,d,e,f=s.symbols('b c d e f')
sub={w:b*v+c,u:d*v*v+e*v+f}
x=s.expand(J[5].subs(sub,simultaneous=True));print('J5',x,flush=True)
solb=s.solve(x.coeff(v,2),b)[0];print('b',solb)
# J4 quadratic coeff zero.
sold=s.solve(s.expand(J[4].subs(sub,simultaneous=True)).coeff(v,2),d)[0];print('d',sold)
sub={w:c,u:sold*v*v+e*v+f}
x=s.expand(J[7].subs(sub,simultaneous=True));print('J7',x,'coef2',x.coeff(v,2))
# J7 degree2 coefficient forces c=0 unless coefficient vanishes.
# v1,v2,v3 satisfy v³=P*v²+Q*v+R.
P,Q,R=s.symbols('P Q R')
sub={w:0,u:sold*v*v+e*v+f}
rel=v**3-P*v*v-Q*v-R
eqs=[]
for k in [6,8,10,12]:
 j=s.expand(J[k].subs(sub,simultaneous=True));r=s.rem(j,rel,v).expand();eq=r.coeff(v,2)
 eqs.append(eq)
 print('J',k,'quad',s.factor(eq),flush=True)
se=s.solve(eqs[0],e)
print('solve e',se)
if se:
 eqs=[s.factor(x.subs(e,se[0])) for x in eqs[1:]]
 print('rem e',eqs,flush=True)
 sf=s.solve(eqs[0],f)
 print('solve f',sf)
 if sf:
  eqs=[s.factor(x.subs(f,sf[0])) for x in eqs[1:]]
  print('rem f',eqs,flush=True)
  sr=s.solve(eqs[0],R)
  print('solve R',sr)
  if sr:print('final',s.factor(eqs[1].subs(R,sr[0])))
