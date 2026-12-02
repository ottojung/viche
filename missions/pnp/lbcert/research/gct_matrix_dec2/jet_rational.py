from jet_symbolic import *
X,Q=s.symbols('X Q')
zs=s.solve(eq[0],Z)[0];ys=s.solve(eq[1].subs(Z,zs),Y)[0]
es=[s.factor(e.subs(Z,zs).subs(Y,ys).subs(B,1)) for e in eq[2:]]
es=[s.together(e).as_numer_denom()[0] for e in es]
# Scale B to 1. U and X=V², Q=C*V stay rational for integer exponents.
def invariant(f):
    out=0
    for (i,j,k),c in s.Poly(f,U,C,V).terms():
        assert (j+k)%2==0
        out+=c*U**i*Q**j*X**((k-j)//2)
    return s.factor(out)
r=[invariant(es[0]),invariant(es[1]*V),invariant(es[2]*V**2)]
print('invariants',r,flush=True)
q=s.solve(r[0],Q)[0]
fs=[s.factor(s.together(t.subs(Q,q)).as_numer_denom()[0]) for t in r[1:]]
print('eliminated',fs,flush=True)
res=s.factor(s.resultant(*fs,U))
print('resultant X',res,flush=True)
for a,n in s.factor_list(res)[1]:
 print('factor degree',s.degree(a,X),'rational roots',s.polys.polytools.ground_roots(a,X),flush=True)
# V=0: remaining equations for U and C².
z=[s.factor(t.subs(V,0)) for t in es]
print('V0',z,flush=True)
print('U roots from first',s.ground_roots(z[0],U),flush=True)
