# Four-term mixed223: singular zero-ratio branch valuation separation

Research-only continuation of MIXED-223-SPLIT.md. Not a complete
unbounded exclusion; no formal proof receipt. At p23 after primitive
normalization, centering G and scaling A sum to1, suppose the sole
nonzero outlier is in A, so the B sum b is zero modulo23.

Use the same 15 polynomial equations, now regard b as a free
variable as well. Their exact Jacobian at b=0 has rank8 in the 12
other coordinates. Choose pivot columns A2,A3,A4,B2,B4,T,S,Z4,
free variables (h,r,e,f,b)=(B3,R,Z2,Z3,b) of weights (3,1,2,3,1).
zero223.py uses the exact rational finite implicit elimination
procedure from the 112 proof, through weight7. Exact row
combinations of the seven residual equations yield leading weights
5,6,6,7,7; all coefficients and row operations have denominators
prime to23. The full forms, pivot polynomials and transform are in
zero223.json. An independent earlier SymPy calculation gave the
same forms, counts and final classification; the host calculation
uses only Fraction plus NumPy for finite enumeration.

If free variables all vanish, the unit pivot system forces all
parameters zero, contradicting G's four distinct nodes. Otherwise
let s be the minimum valuation divided by weight among all five
free variables. As in the previous finite valuation proof, pivot
approximation error has valuation >=8s. All leading homogeneous
forms vanish at their weighted unit residues, and at least one
residue is nonzero.

Pivot leading coefficient weights: A2=1,A3=2,A4=3; B2=2,B3=3,B4=4;
Z2=2,Z3=3,Z4=4. All lower-weight coefficients vanish exactly.
The three A clustered roots have valuation >=s (use the -X³ term
if a clustered root has v<s), all B and G roots have valuation >=s
(use X⁴ and the respective weighted coefficient bounds). If the
weight-minimizing free variable is b or r then s is already an
integer since weight1. Otherwise a weight-minimizing h,e,f is
a sum of products of B or G roots, forcing at least one root
of valuation exactly s, so s is again integral. Reduction of
the rescaled clustered roots yields split polynomials:
 A cluster: X³ - A2_lead X² - A3_lead X - A4_lead
 B: X⁴ - b0 X³ + B2_lead X² + h0 X + B4_lead
 G: X⁴ + e0 X² + f0 X + Z4_lead.
Every coefficient is obtained by evaluating its leading-weight
pivot polynomial, or a free residue. These are necessary split
conditions, including repeated residue roots, not arbitrary
polynomials with a single root.

Weighted scaling by a unit preserves all homogeneous equations
and split conditions. Enumerate b0=1 if b0 nonzero; else r0=1 if
r0 nonzero; else b0=r0=0, enumerate h0,e0,f0 freely. This covers
all directions, not necessarily uniquely in the third case.
304175 tuples tested; 161 satisfy the five weighted forms.
Exactly two satisfy all three splitting conditions:
  (h,r,e,f,b)=(0,0,0,0,0), (0,0,0,0,1).
The former cannot be primitive in this weighted valuation. Thus
the only possible leading direction is b, and s=v(b)>=1;
v(r)>s, v(h)>3s, v(e)>2s, v(f)>3s. Every pivot polynomial
has no pure-b monomial (the origin in the other variables solves
the equations for every b), and no terms below its required
coefficient weight. Consequently each pivot's leading value
at this direction vanishes. The third rescaled polynomial
is X⁴, so all G exponents after centering have valuation >s.
The three small A roots also have valuation >s. B has one root
of valuation s, three of valuation >s.

This leaves a two-scale branch where the second outlier is
small relative to the first but large relative to every clustered
root. The generic rank9 pivot row operations have poles as b->0,
so cannot directly apply the unit-ratio proof. A regular rank8
parameter-dependent elimination may be useful, but its full
second-scale calculation is not established here.

Consequence: in every hypothetical (2,2,3) solution, after
primitive normalization p23 the all-equal-residue case is
impossible by gcd; the two-unit-outlier branch is excluded
by MIXED-223-SPLIT.md; the remaining branch forces all third-arm
differences divisible by 23² (centering/scaling by p23 units
does not change valuations). Thus original integer exponent
differences are divisible by 23² even if the original support
was nonprimitive. Combined with the prior verified primes29,31,
all four distinct G exponents lie in one residue class modulo
23²*29*31=475571, so combined spread >=1426713.
This improves the previous conservative bound of62031 by factor23.
It is NOT an unbounded theorem for (2,2,3).
