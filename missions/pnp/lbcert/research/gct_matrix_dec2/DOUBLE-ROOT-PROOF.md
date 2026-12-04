# Restricted exclusion for L-gct-237: three double-root arms

Research result, not Lean-checked; do not submit as the unrestricted claim.
All exponent supports are finite subsets of nonnegative integers. Let r>0
be the root under investigation; replace x by r*x, so the root is 1.
Signs and nonzero leading scalars may be absorbed into the cube weights.
A nonzero at-most-three-term arm with a double root has exactly three
distinct exponents a<b<c and is proportional to
(c-b)x^a - (c-a)x^b + (b-a)x^c.
This follows from the two linear equations for value and Euler derivative.
No nonzero three-term arm can have root order greater than two, by the
three-by-three Vandermonde determinant.

Write x=exp(t), which preserves order. For a double-root arm, divide
its cube by its leading coefficient times t^6. The resulting normalized
Taylor series has value 1. Write its kth derivative at zero as J_k.
Let m=a+b+c and centered exponent triple A=a-m/3, B=b-m/3, C=c-m/3;
define v=-(AB+AC+BC), w=ABC. The generating function for complete
homogeneous polynomials h_j of A,B,C is 1/(1-vz²-wz³), so h_0=1,
h_1=0, h_j=v h_(j-2)+w h_(j-3), with negative indices zero.
The normalized arm is exp(mt/3)*sum(2 h_j t^j/(j+2)!).
Cubing gives normalized J_0..J_8 via exact convolution and translation.
For example:
J_0=1; J_1=m; J_2=m²+v/2; J_3=m³+3mv/2+3w/10.
The centered jets of orders 4 and 6 are 7v²/10 and
32v³/21+99w²/140. All coefficients rational. The scripts independently
replay these formulas against direct Euler derivatives of 500 integer
polynomial cubes (4500 equalities).

If the nonzero signed sum has multiplicity at least 15, then the
normalized 9-dimensional jet vectors have a nontrivial linear dependence
over R. The first coordinate 1 makes this an affine dependence, i.e.
collinearity for three vectors. Two equal vectors determine the same
m,v,w from J1,J2,J3 and hence the same exponent triple (the roots of
z³-vz-w translated by m/3); combining identical supports gives an
identity or two distinct vectors, which cannot be dependent. Therefore
it suffices to exclude three distinct collinear vectors.

* If exactly two m coincide, J1 forces those two vectors to coincide
  on a nonvertical affine line. Impossible.
* If all m coincide, center them at 0 (common translation). If v takes
  three distinct values, the parabola (J2,J4) excludes collinearity.
  If exactly two v coincide, the same projection argument forces
  identical vectors. If all v coincide, (J3,J6) is a nondegenerate
  parabola in w, excluding three distinct w. These cases are exact.
* If the three m are distinct, translate so their sum is 0. They
  satisfy m³=B*m+C, where B>0. Divide m by sqrt(B), v by B, w by B^(3/2).
  This rescales every jet by a common nonzero factor for that coordinate;
  it preserves collinearity. Denote the normalized B by 1.
  Collinearity means J2=U+V*m and J3=Y+Z*m for the three m.
  Before normalization these coefficients are rational, since the
  exponent triples are integer and the distinct m rational. After
  normalization U and X=V² remain rational (also Q=C*V is rational).
  Solve J2,J3 for v,w and reduce J4..J8 modulo m³-m-C.
  Each reduced polynomial must have zero quadratic coefficient because
  it agrees with an affine polynomial at three distinct m values.
  Solve equations 4,5 linearly for Z,Y. Equations 6,7,8 are the three
  normalized equations recorded by jet_rational.py.
  If V=0, equation 6 requires 612U²-3132U+1513=0. This has no rational
  root: modulo 11 its leading coefficient is nonzero and all 11
  evaluations nonzero.
  Otherwise set X=V² and Q=CV. Multiply equations 7,8 by V,V²,
  respectively. Eliminate Q via the linear equation 6. The two
  resulting integer polynomials in U,X have resultant (in U) equal
  to a nonzero integer times X² times the degree-ten polynomial in
  jet-certificate.json. The Sylvester determinant was independently
  recomputed; the two polynomials must have a common root U, so the
  resultant vanishes. X is nonzero rational, but the degree-ten
  polynomial also has nonzero leading coefficient and no root modulo
  11. For any rational root u/v in lowest terms, the homogenized
  polynomial modulo 11 would give either a finite root (v nonzero
  mod 11) or a zero leading coefficient (v zero mod 11), impossible.

Conclusion: in the case where all nonzero arms have double roots at r,
a signed sum of three cubes is either identically zero or has root
multiplicity <=14. This is a restricted mathematical derivation with
exact symbolic and modular certificates, not a formal proof receipt.
It applies to unbounded integer exponents and arbitrary real arm
scalings. It says nothing about simple roots or nonvanishing arms.
Do not use it as a general exclusion or change the assigned statement.

Reproduce: compile double_lines.c, run double_root.py 32 and 64 for the
bounded screen; run jet_certificate.py using Python with SymPy.
The modular check is elementary: the two polynomials have no projective
root over F_11. The symbolic derivation can be formalized using the
moment machinery of accepted L-gct-234, without relying on CAS trust.
