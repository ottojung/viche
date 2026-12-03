"""Check the singular certificate by evaluating the polynomial equations
over Z/(p^3) rather than differentiating. Also verify exact annihilators."""
from fractions import Fraction as F
import json,math,itertools
from pathlib import Path
p=23;M=p**3
J=json.load(open('singular-jacobian.json'));Q=json.load(open('singular-quadratic.json'))
A=[[F(v) for v in r] for r in J['jacobian']]
L=[[F(v) for v in r] for r in Q['row_multipliers']]
Raw=[[F(v) for v in r] for r in Q['raw_quadratic']]
P=[[F(v) for v in r] for r in Q['projected']]
assert all(sum(l[i]*A[i][j] for i in range(8))==0 for l in L for j in range(7))
assert all(sum(l[i]*Raw[i][j] for i in range(8))==q[j] for l,q in zip(L,P) for j in range(3))
def red(v,m=M):
 v=F(v);return v.numerator*pow(v.denominator,-1,m)%m
base=list(map(F,J['base']))
def evaleq(xs,m=M):
 V,Y,Z,H,K,B,C=[red(x,m) for x in xs];U=red(F(3,5),m)
 def add(x,y):return tuple((a+b)%m for a,b in zip(x,y))
 def scale(x,k):return tuple(a*red(k,m)%m for a in x)
 def mul(x,y):
  t=[0]*5
  for i,a in enumerate(x):
   for j,b in enumerate(y):t[i+j]=(t[i+j]+a*b)%m
  for j in (4,3):
   t[j-2]=(t[j-2]+B*t[j])%m;t[j-3]=(t[j-3]+C*t[j])%m
  return tuple(t[:3])
 def sm(xs):
  t=(0,0,0)
  for x in xs:t=add(t,x)
  return t
 one=(1,0,0);z=(0,1,0);mp=[one]
 for k in range(1,13):mp.append(mul(mp[-1],z))
 # Construct first four *ordinary coefficients* of normalized cube, then
 # invert its series to get complete homogeneous exponent polynomials.
 cube=[one,z,scale((U,V,0),F(1,2)),scale((Y,Z,0),F(1,6)),scale((H,K,0),F(1,24))]
 # These normalized series are uncentered (no v,w,u formulas used).
 a=[one];h=[one];q=[one]
 for k in range(1,5):
  b=sm(mul(mul(a[i],a[j]),a[k-i-j]) for i in range(k) for j in range(k-i+1) if j<k and k-i-j<k)
  a.append(scale(add(cube[k],scale(b,-1)),F(1,3)))
  h.append(scale(a[-1],F(math.factorial(k+3),6)))
  q.append(scale(sm(mul(h[j],q[k-j]) for j in range(1,k+1)),-1))
 for k in range(5,13):
  h.append(scale(sm(mul(q[j],h[k-j]) for j in range(1,5)),-1))
  a.append(scale(h[-1],F(6,math.factorial(k+3))))
 r=[]
 for k in range(5,13):
  val=sm(mul(mul(a[i],a[j]),a[k-i-j]) for i in range(k+1) for j in range(k-i+1))
  r.append(val[2]*math.factorial(k)%m)
 return r
assert evaleq(base)==[0]*8
for j in range(7):
 x=base[:];x[j]+=p;r=evaleq(x)
 assert all(v%p==0 and v//p%p==red(A[i][j],p) for i,v in enumerate(r))
n1=[F(35,114),0,0,0,1,0,0];n2=[0,0,F(-8,5),F(36,35),0,1,0]
assert all(sum(x*y for x,y in zip(a,d))==0 for a in A for d in [n1,n2])
for k,b in [(1,0),(0,1),(1,1)]+[(1,i) for i in range(p)]:
 d=[k*x+b*y for x,y in zip(n1,n2)]
 r=evaleq([x+p*y for x,y in zip(base,d)])
 assert all(v%(p*p)==0 for v in r)
 assert all(v//(p*p)==red(q[0]*k*k+q[1]*k*b+q[2]*b*b,p) for v,q in zip(r,Raw))
 assert any(red(q[0]*k*k+q[1]*k*b+q[2]*b*b,p) for q in P)
print('Independent uncentered recurrence mod 23^3 matched all Jacobian columns and 26 second-order controls; exact left annihilators verified.')
Path('independent-singular.json').write_text(json.dumps(dict(prime=p,modulus=M,jacobian_columns=7,second_order_controls=26,annihilators_exact=True,nonzero_kernel_directions_excluded=True),indent=2)+'\n')
