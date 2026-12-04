"""Small exact Q(b) field for reproducible weighted certificate checks.
No CAS dependency. Coefficients in ascending degree, gcd normalized."""
from fractions import Fraction as F
def trim(x):
 x=list(map(F,x))
 while x and not x[-1]:x.pop()
 return tuple(x)
def add(x,y):return trim([(x[i] if i<len(x) else 0)+(y[i] if i<len(y) else 0) for i in range(max(len(x),len(y)))])
def neg(x):return tuple(-v for v in x)
def mul(x,y):
 if not x or not y:return ()
 r=[F(0)]*(len(x)+len(y)-1)
 for i,a in enumerate(x):
  for j,b in enumerate(y):r[i+j]+=a*b
 return trim(r)
def divmodp(x,y):
 if not y:raise ZeroDivisionError
 q=[F(0)]*max(0,len(x)-len(y)+1);r=list(x)
 while len(r)>=len(y):
  k=len(r)-len(y);z=r[-1]/y[-1];q[k]=z
  for j,v in enumerate(y):r[k+j]-=z*v
  while r and not r[-1]:r.pop()
 return trim(q),tuple(r)
def gcd(x,y):
 while y:x,y=y,divmodp(x,y)[1]
 return tuple(v/x[-1] for v in x) if x else ()
def div(x,y):
 q,r=divmodp(x,y);assert not r;return q
class R:
 def __init__(self,x=0,y=(1,)):
  if isinstance(x,R):self.n,self.d=x.n,x.d;return
  n=trim(x if isinstance(x,(tuple,list)) else [x]);d=trim(y)
  if not d:raise ZeroDivisionError
  if not n:self.n=();self.d=(F(1),);return
  if len(d)>1 and len(n)>1:
   g=gcd(n,d);n=div(n,g);d=div(d,g)
  z=d[-1];self.n=tuple(v/z for v in n);self.d=tuple(v/z for v in d)
 def __bool__(self):return bool(self.n)
 def __eq__(self,b):
  try:b=R(b);return self.n==b.n and self.d==b.d
  except (TypeError,ValueError):return False
 def __neg__(self):return R(neg(self.n),self.d)
 def __add__(self,b):
  if not isinstance(b,(R,int,F)):return NotImplemented
  b=R(b)
  if not self:return b
  if not b:return self
  if self.d==b.d:return R(add(self.n,b.n),self.d)
  return R(add(mul(self.n,b.d),mul(b.n,self.d)),mul(self.d,b.d))
 __radd__=__add__
 def __sub__(self,b):return self+-R(b)
 def __rsub__(self,b):return R(b)+-self
 def __mul__(self,b):
  if not isinstance(b,(R,int,F)):return NotImplemented
  b=R(b)
  if not self or not b:return R(0)
  return R(mul(self.n,b.n),mul(self.d,b.d))
 __rmul__=__mul__
 def __truediv__(self,b):
  b=R(b);return R(mul(self.n,b.d),mul(self.d,b.n))
 def __rtruediv__(self,b):return R(b)/self
 def __pow__(self,k):
  if k<0:return (R(1)/self)**(-k)
  z=R(1);a=self
  while k:
   if k&1:z=z*a
   a=a*a;k>>=1
  return z
 def mod(self,b,p):
  def ev(x):return sum(v.numerator*pow(v.denominator,-1,p)*pow(b,i,p) for i,v in enumerate(x))%p
  return ev(self.n)*pow(ev(self.d),-1,p)%p
 def dump(self):return [[str(v) for v in self.n],[str(v) for v in self.d]]
 def __repr__(self):return str(self.dump())
b=R([0,1])
