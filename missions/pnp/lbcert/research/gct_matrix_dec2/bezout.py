from jet_rational import *
from pathlib import Path
import json
p10=next(a for a,n in s.factor_list(res)[1] if s.degree(a,X)==10)
A,B0,G=s.gcdex(fs[0],fs[1],U,domain=s.QQ.frac_field(X))
assert G==1
den=s.lcm(s.denom(s.cancel(A)),s.denom(s.cancel(B0)))
a=s.cancel(A*den);b=s.cancel(B0*den)
assert s.expand(a*fs[0]+b*fs[1]-den)==0
print('Bezout denominator',s.factor(den),flush=True)
# Check exact divisibility by the expected nonconstant obstruction; normalize
# content so the output is a self-contained integer identity.
for f in (a,b,den):
 assert s.Poly(f,U,X).domain in (s.ZZ,s.QQ)
lcm=s.ilcm(*[int(q.q) for f in (a,b,den) for q in s.Poly(f,U,X).coeffs()])
a,b,den=[s.expand(t*lcm) for t in (a,b,den)]
g=s.gcd_list([q for f in (a,b,den) for q in s.Poly(f,U,X).coeffs()])
a,b,den=[s.expand(t/g) for t in (a,b,den)]
assert s.Poly(a*fs[0]+b*fs[1]-den,U,X).is_zero
print('integer denom',s.factor(den),flush=True)
def terms(f):return [[list(m),int(c)] for m,c in s.Poly(f,U,X).terms()]
out=dict(a=terms(a),b=terms(b),f=terms(fs[0]),g=terms(fs[1]),rhs=terms(den),rhs_factor=str(s.factor(den)))
Path('bezout.json').write_text(json.dumps(out,indent=2)+'\n')
def leanpoly(f):
 p=s.Poly(f,U,X);out=[]
 for (u,x),c in p.terms():
  term=str(int(c))
  if u:term+=' * u'+('^'+str(u) if u!=1 else '')
  if x:term+=' * x'+('^'+str(x) if x!=1 else '')
  out.append('('+term+')')
 return ' + '.join(out) if out else '0'
src='''import Mathlib.Tactic.Ring
import Mathlib.Data.Rat.Defs

namespace Viche.GCTDoubleRoot

-- Uncompiled algebraic certificate. Only the normalized elimination step.
'''
for name,f in [('f',fs[0]),('g',fs[1]),('a',a),('b',b),('rhs',den)]:
 src+='def '+name+' (u x : ℚ) : ℚ := '+leanpoly(f)+'\n\n'
src+='''lemma identity (u x : ℚ) : a u x * f u x + b u x * g u x = rhs u x := by
  unfold a b f g rhs
  ring

lemma obstruction (u x : ℚ) (hf : f u x = 0) (hg : g u x = 0) : rhs u x = 0 := by
  rw [← identity, hf, hg, mul_zero, mul_zero, add_zero]

end Viche.GCTDoubleRoot
'''
Path('GCTDoubleRootBezout.lean').write_text(src)
print('terms',len(terms(a)),len(terms(b)),len(terms(den)),'bytes',len(src.encode()),flush=True)
