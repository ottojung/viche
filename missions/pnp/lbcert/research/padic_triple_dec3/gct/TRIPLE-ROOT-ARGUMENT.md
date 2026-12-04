# Unbounded-exponent all-triple-root exclusion for four-term arms

Research derivation with finite computational certificates. No Lean kernel
receipt. This treats ONLY the individual root orders (3,3,3) of L-gct-238;
it is not a proof of that unrestricted statement or a counterexample for
L-gct-239. It works for nonzero real coefficients and arbitrary integer
exponents. Two-term/three-term, lower-root-order and nonvanishing patterns
remain outside this argument.

## 1. Reduction to an affine line of rational jets

Suppose a nonzero sum of three cubes of at-most-four-term polynomials has
a positive root of order at least 22, and each arm has order exactly 3 there.
Rescale the positive root to 1 and substitute x=exp(t). All three arms
have exactly four distinct exponents by the Vandermonde determinant.
Normalize their third Euler derivative to 1, absorbing the original real
scales/signs into nonzero cube weights. The normalized moments satisfy a
fourth-order recurrence with characteristic polynomial prod(X-e_i), with
initial moments 0,0,0,1. Thus the normalized arm divided by t^3/6 is
A(t)=sum_{k>=0} 6*h_k(e_1,...,e_4)/(k+3)! * t^k, where h_k is the complete
homogeneous symmetric polynomial and h_0=1. The normalized cube series
J(t)=A(t)^3 has constant coefficient 1. Its first 13 coefficients (indices
0..12) are rational. Cancellation through degree 21 of the original cubes
requires affine dependence of the three J vectors over R. The first four
nonconstant coefficients uniquely determine the exponent multiset: take
the truncated cubic root with constant 1, recover h_1..h_4 by multiplying
by (k+3)!/6, then invert the h-series to get the four coefficients of the
characteristic polynomial. Thus two identical vectors have identical arms.
If two arms coincide, dependence with all weights nonzero forces all
three identical and the sum identically zero. Otherwise the three
vectors are distinct and collinear. The affine parameter is rational
because the coordinates are rational.

Common translation of exponents multiplies J(t) by exp(3c*t);
common nonzero scaling of exponents replaces t by a*t in J(t). These
are invertible linear transformations of the truncated J vectors,
so preserve collinearity. Translate by a common integer and divide
all differences by their gcd; all exponents remain integers and at
least one pair of exponents is incongruent mod 23. This is an exact
normalization, independent of any polynomial degree bound.

## 2. The finite-field certificates

Use p=23. All denominators in the normalized coefficient formulas are
units at p (factorials up to 15, 3, and 6). The graph map from the first
four ordinary coefficients x=(j1,j2,j3,j4) to the remaining eight is
a polynomial map F in Z_(p)[x1,x2,x3,x4]. The triangular recovery above
works even for repeated exponent residues. Its weighted degrees are at
most 5..12 respectively, with weights 1,2,3,4. The finite-field
certificates concern all multisets of four elements of F_p, including
repeated residues, and evaluate exact recurrence arithmetic:

* No three distinct normalized vectors are collinear over F_p.
  There are 14950 multisets. After translation set first coefficient
  of the first arm to 0. If any pair has different first coefficients,
  scale to make that of the second arm 1; otherwise both are 0.
  Enumerate all such ordered pairs (unordered in the equal-mean case)
  and all affine parameters 2..22. There are 13,301,925 tests, no
  matches. First-four-coordinate keys are injective.
* No distinct secant vector y-x is tangent to the polynomial graph
  at x: F(y)-F(x) != DF(x)(y-x). Translation and scale again permit
  the first coefficient of x to be 0, that of y 0 or 1. Test all
  844350 such ordered pairs; no matches.
* For each of 650 multisets with j1=0, enumerate all projective
  directions d in F_p^4 (first nonzero entry 1). The coefficient of
  epsilon² in F(x+epsilon*d) vanishes in all eight outputs at only
  35 of 8268000 tests. Their exact classification:
  - multiset [0,0,0,0]: directions [1,t,0,0] (all t) or [0,1,0,0];
  - multiset [a,a,-a,-a], a != 0: only [1,0,3*a²/10,0].
  There are 11 such nonconstant multisets, hence 11 directions.

triple_mod.c and triple_tangent.c perform the finite enumeration.
triple_tangent.c obtains derivatives using the ring F_p[e]/e³.
independent_triple.py uses a dense key array, geometric-series products
and polynomial interpolation rather than dual-number differentiation;
see its output for independent cross-check status.

## 3. Consequences for rational collinearity

Work in Q_p, the 23-adic field, or equivalently use the valuation on
rational numbers. The first four coordinates of all original vectors
are p-integral. Choose the pair x,y whose difference has minimum
valuation k among all pairwise coordinate differences. Put y-x=p^k*d,
where d is integral and has at least one unit coordinate. By collinearity
the third point is z=x+lambda*p^k*d for rational lambda distinct from
0 and 1. Choice of the pair gives lambda and lambda-1 p-integral.
The graph equality is
F(x+lambda*p^k*d)-F(x)=lambda*(F(x+p^k*d)-F(x)).

If k=0 and lambda mod p is neither 0 nor 1, reduction gives three
distinct collinear vectors, impossible by the first certificate. If
lambda reduces to 0, divide by lambda and reduce to get a tangent
secant at x, impossible by the second certificate. If lambda reduces
to 1, swap x and y. Hence k>=1: all three exponent multisets coincide
mod p, by injectivity of the first four coefficients.

For k>=1, expand the graph equation in the displacement p^k*d.
The constant and linear terms cancel. For every j>=2,
(lambda^j-lambda)/(lambda*(lambda-1)) is the integral polynomial
1+lambda+...+lambda^(j-2). Divide by p^(2k)*lambda*(lambda-1) and reduce
mod p. All terms j>2 vanish. The quadratic coefficient of F(x+e*d)
must vanish mod p.

Translate by a common rational exponent (denominator prime to 23) so
the mean of the three first coefficients is 0. All three then have
j1=0 mod p. This preserves the p-adic minimum pair valuation, since
the linear triangular transformation and its inverse are integral.
It also preserves the original normalization that not all exponents
are congruent. The isotropic classification forces the common residue
multiset to be [a,a,-a,-a], a != 0. All-constant residues would
contradict primitive normalization. Moreover d1 is a unit, so the
affine line has nonconstant first coordinate; all three exact first
coordinates m are distinct. The slopes of j2,j3,j4 versus m are
p-integral. This argument also excludes equal first coefficients,
without the separate equal_mean.py symbolic calculation.

## 4. Singular-point equations

Use derivative jets (ordinary coefficients multiplied by k!), with
first derivative m. Write J2=U+V*m, J3=Y+Z*m, J4=H+K*m. Since the
three m values sum to zero, they satisfy m³=B*m+C with B,C rational.
They are all divisible by p, so B,C vanish mod p; B is strictly
positive over R for distinct m. At the common residue multiset
[a,a,-a,-a], the normalized centered h-series has symmetric
invariants v=2*a², w=0, u=a^4, with
h_j=v*h_(j-2)+w*h_(j-3)-u*h_(j-4). The first few centered derivative
jets are J2=3v/10, J3=3w/20, J4=-3u/35+93v²/350.
The classified direction gives V=0, Z=9*a²/5, K=0 mod p.
Thus U=3*a²/5, Y=0, H=171*a^4/175 mod p.

Scale exponents by a p-adic unit r with r²*U=3/5 and r mod p=a^(-1).
Such r exists by the elementary Hensel square-root criterion, since
U is a unit and the specified square root is simple mod 23. This
normalizes U exactly; the equations are homogeneous under the common
scale and remain valid in Q_p. The 7 remaining parameters
(V,Y,Z,H,K,B,C) reduce to the point q0=(0,0,9/5,171/175,0,0,0).
This point is an exact zero of the eight collinearity equations.

In the polynomial quotient by m³-B*m-C, reconstruct the centered
invariants from the first four jets:
v=(U+V*m-m²)*10/3,
w=(Y+Z*m-m³-9*v*m/10)*20/3,
u=(m⁴+9*v*m²/5+3*w*m/5+93*v²/350-H-K*m)*35/3.
Use the h recurrence, cube the normalized arm, multiply by exp(m*t)
and take derivative jets. Since J5..J12 agree with affine polynomials
at the three distinct m values, the coefficient of m² in their
degree-2 remainders is zero. This yields eight polynomial equations
E(q)=0, with p-integral coefficients and U fixed.

## 5. Second-order isolation

singular_jacobian.py evaluates E and its exact Jacobian A at q0;
the constant terms all vanish. A has rank 5 over Q and mod 23.
The nullspace modulo 23 is the span of two directions, in parameter
order V,Y,Z,H,K,B,C:
(35/114,0,0,0,1,0,0) and (0,0,-8/5,36/35,0,1,0).
Call their coefficients k,b (different from the valuation k above).
singular_quadratic.py calculates the degree-two coefficient of E
along their linear combinations and projects with three exact
left annihilators of A. The resulting homogeneous quadratics, in
order k²,k*b,b², are
(-8960/14079,0,311552/75075),
(0,-22528/3705,0),
(-51712/3249,0,3937792/34125).
All coefficients and row multipliers are p-integral. Mod 23 these are
(11,0,21), (0,6,0), (14,0,12). Their only common zero is (0,0):
the second forces k*b=0, the first then forces both zero. The
independent_singular.py calculation verifies the exact left
annihilators and checks all Jacobian columns and all projective
quadratic directions using the *uncentered* series recurrence mod 23³.

Suppose q != q0 and E(q)=0 in the same residue neighborhood. Write
q-q0=p^l*d, l>=1 and d primitive. Divide E(q)-E(q0) by p^l and reduce
to get A*d=0 mod p, so d lies in the displayed nullspace. Apply the
exact left annihilators (not merely mod-p annihilators), divide by
p^(2l) and reduce. The linear terms vanish exactly and the higher
terms vanish mod p; the resulting quadratic equations force d=0
mod p, contradicting primitiveness. Thus q=q0 exactly. In particular
B=C=0, which is impossible for three distinct m values (all would
be roots of m³=0). The original collinear rational vectors cannot exist.

## 6. Conclusion and limitations

Conditional on the finite-field arithmetic certificates, the above
argument excludes all integer exponent supports, without a degree
cutoff, in the (3,3,3) root-order subcase. It uses only finite-field
enumeration, exact rational recurrences and an elementary p-adic
valuation/square-root argument. The same conclusion for other
root-order patterns is NOT established. This is research, not a
Lean-verified theorem. Formalization needs the truncated-series
reduction, reflective finite-field certificates and the valuation
argument (a rational finite-precision lifting variant may avoid
introducing a complete p-adic field in Lean).
