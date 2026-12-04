# Four-term (2,2,3) mixed roots: exclude both nonzero outlier residues

Research-only extension of the previous normalized mixed223 modular
screen. No Lean proof. The result excludes a residue branch, NOT
the entire (2,2,3) pattern. In particular one-zero-outlier residues
are not excluded by the following argument.

The prior MIXED-223-ARGUMENT.md establishes rational normalized moments
and p-integrality for p>21. The root-normalized arms A,B begin with
second moment1 and common third moment T, G begins with third moment1,
H=(A-B)/delta M5 begins with M5=1,M6=R,M7=S. The normalized equation
160 H(A²+AB+B²)=216 G³ holds through degree21. Each A/B/G has a monic
quartic characteristic recurrence; H uses product of A and B. The
raw p23 screen and normalized screen, including repeated exponent
residues, give 529 survivors of the form
 A=[c,c,c,a], B=[c,c,c,b], G=[c,c,c,c],
 T=3c, R=6c, S=21c².
See previous independent mixed223 replay and the shape census
mixed223_shape.c. Primitive common translation and gcd normalization
rules out all nodes congruent. Center G exactly by translating
all exponents by minus its mean (denominator4 unit mod23).
At least one outlier nonzero. Suppose BOTH A and B outliers nonzero.
Scale exponents by inverse of A support sum, a unit; A sum becomes1,
B sum b is a rational 23-adic unit, G sum0.

## Polynomial certificate

The recurrence coefficient lists (signs included in variable names) are
 A=[1,-1,A2,A3,A4], B=[1,-b,B2,B3,B4], Z=[1,0,Z2,Z3,Z4].
All twelve parameters other than b vanish mod23; b is a unit.
Use the three moment-agreement equations (M4a-M4b, delta M6-R delta M5,
delta M7-S delta M5) and the twelve normalized product jet equations
in degrees10..21. These are integral polynomials for any unit b.
Their exact origin (all twelve zero) solves the equations for every b.
split223.py computes rank9 over Q(b). Nine pivot columns
[A2,A3,A4,B2,B3,T,R,S,Z4] form an identity after exact row operations,
with free variables (h,e,f)=(B4,Z2,Z3). A separate pivot sequence for
b=1 mod23 avoids a generic denominator b-1. Every coefficient in
both chosen row-operation matrices and subsequent certificate has
unit denominators at every covered residue, checked individually.

Use free weights (3,2,3). The finite implicit elimination procedure
from MIXED-112-UNBOUNDED.md builds pivot polynomial approximations
of weighted degree <=6. The six original nonpivot combinations have
zero Jacobian. Two further combinations have exact leading forms:
  degree5: e*f
  degree6: f²+(121/7730)e³ + (16632/(3865*b))h*f
                 +(13068/(3865*b²))h².
The exact identities and all coefficients are reproduced by the
standard-library rational-function implementation ratpoly.py,
using polynomial Euclidean gcd, and independently explored in a
separate SymPy Q(b) calculation. Only the standard-library
implementation is required on billy-dev.

Important pivot leading terms (no terms of lower weight):
 A2: weight2 (7/10)e
 A3: weight2 -(7/10)e
 A4: weight3 -(14/11)f-h/b
 B2: weight2 (7/10)e
 B3: weight2 -(7b/10)e
 Z4: weight4 (4/25)e².
The full exact truncated expressions and row operations are in
split223.json.

## Valuations and splitting

Assume an actual solution in the branch. If h,e,f all zero, the
unit pivot Jacobian implies all remaining parameters zero by
minimum valuation, so Z=X⁴ and the third arm cannot have four
distinct exponents. Otherwise let s=min(v(h)/3,v(e)/2,v(f)/3)>0.
The same finite polynomial-difference argument in the preceding
112 proof gives error in each pivot coordinate of valuation >=7s:
the pivot equations at the truncated polynomial approximation
have only terms of weight >=7, and the y-Jacobian is identity
mod p. Hence the leading two residual forms vanish at weighted
unit residues h0,e0,f0, at least one nonzero. Their weight is
strictly below7. The leading pivot values above hold to errors
of strictly higher valuation than their displayed weights.

All roots of Z, and all three clustered roots (reducing to zero)
of each A and B, have valuation >=s. Indeed, if a Z root x has
valuation <s, its x^4 term has uniquely smallest valuation
because Z2,Z3,Z4 have valuations >=2s,3s,4s respectively.
For a clustered A root (positive valuation) with v(x)<s, the
-x^3 term has uniquely smallest valuation: x^4 has greater
valuation, A2 has valuation >=2s, A3 >=2s and A4 >=3s.
For B use -b*x^3 with b a unit. This contradicts its characteristic
equation. At least one clustered root must have valuation exactly
s: a weight-minimizing h,e,f is respectively a product of the
three B cluster roots and the unit outlier, a sum of products
of two Z roots, or a sum of products of three Z roots. If all
cluster roots have valuation >s, every such coefficient has
strictly greater valuation than its weight times s. Since all
exponent roots are rational, s is an integer. Reduce the
clustered roots divided by 23^s modulo23. They give split
polynomials with repetitions allowed:
  Z: X^4 + e0 X² + f0 X + (4/25)e0²
  A cluster: X³ + (7/10)e0 X + (14/11)f0 + h0/b
  B cluster: X³ + (7/10)e0 X - h0/b.
The latter equations follow from rescaling A(23^s X)/23^(3s),
B(23^s X)/23^(3s), then reducing and dividing by -1 or -b.
To justify splitting directly, factor out the actual rational
unit outlier; the rescaled cubic factor has integral roots,
and the outlier factor reduces to -1 or -b. Z has four integral
rescaled roots. These conditions are necessary, not merely
tests of existence of a single root.

The finite check enumerates all split centered cubic/quartic
coefficient tuples, then all 23³ free-direction triples for
each of the 22 unit ratios b. For each ratio the two weighted
forms admit 67 triples; requiring ALL THREE polynomials to split
leaves exactly (0,0,0), a contradiction to the choice of s.
All rational-function coefficients are checked for denominator
units at the respective ratio. Thus the entire two-unit-outlier
branch cannot lift to a rational solution with actual exponent
roots. No finite exponent cutoff is used.

## Remaining case

After primitive support normalization modulo23, a hypothetical
(2,2,3) solution must have exactly ONE nonzero outlier, the other
simple arm having all four residues equal to the third arm's
common residue. The above certificate deliberately does not
cover b=0 mod23: the Jacobian drops rank from9 to8, and a
different weighted analysis is required. No conclusion on
other root-order patterns or any accepted theorem.
