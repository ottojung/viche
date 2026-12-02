"""Normalized double-root cubic Taylor jets, exact symbolic reduction."""
import sympy as s
from math import factorial
m,v,w=s.symbols('m v w')
# Centered exponent roots have elementary symmetric sums (0,-v,w).
# h_k are complete homogeneous polynomials of three centered exponents.
h=[s.S.One]
for j in range(1,9):h.append(s.expand((v*h[j-2] if j>=2 else 0)+(w*h[j-3] if j>=3 else 0)))
a=[2*h[j]/s.factorial(j+2) for j in range(9)]
b=[s.expand(sum(a[i]*a[j]*a[k] for i in range(n+1) for j in range(n-i+1) for k in [n-i-j])*s.factorial(n)) for n in range(9)]
J=[s.expand(sum(s.binomial(n,j)*m**(n-j)*b[j] for j in range(n+1))) for n in range(9)]
print('centered jets',b,flush=True)
print('raw jets',J,flush=True)
B,C,U,V,Y,Z=s.symbols('B C U V Y Z')
# J2=m²+v/2; J3=m³+3m*v/2+3w/10.
vsub=s.solve(J[2]-U-V*m,v)[0]
wsub=s.solve(J[3].subs(v,vsub)-Y-Z*m,w)[0]
print('v,w:',vsub,wsub,flush=True)
def rem(f):return s.rem(s.expand(f),m**3-B*m-C,m)
eq=[]
for n in range(4,9):
    q=s.factor(rem(J[n].subs({v:vsub,w:wsub})).coeff(m,2))
    q=s.factor(s.together(q).as_numer_denom()[0]);eq.append(q)
    print(n,q,flush=True)
# Use n=4 equation to solve for Y or Z or U etc.
for x in (U,V,Y,Z):
 if s.degree(eq[0],x)==1:
  print('linear',x,s.solve(eq[0],x),flush=True)
print('done',flush=True)
