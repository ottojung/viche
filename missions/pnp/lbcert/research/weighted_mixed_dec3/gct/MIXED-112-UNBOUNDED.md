# Three-term mixed (1,1,2) roots: unbounded exponent exclusion

Restricted research derivation for L-gct-236. This is NOT the full
sparse-cube theorem and has no Lean kernel receipt. It excludes a
positive common root of orders 1,1,2 of the three arms where the
nonzero signed cube sum would have order >=15. Exponents are arbitrary
integers; coefficients may be real. The derivation uses the previously
independently audited finite-field screens and a new exact weighted
local polynomial certificate. The other root patterns remain open.

## 1. Rational normalized equations

Rescale root to 1, substitute x=exp(t), absorb signs/real coefficients
into nonzero cube weights. Normalize simple arms A,B by first moments
1. Cancellation at degree3 forces opposite weights of equal magnitude.
Normalize G''(0)=1 for the double-root arm. Then A³-B³ is proportional
to G³ through degree14. Q=A²+AB+B² begins at degree2 with coefficient3,
so A-B begins at degree4. Its moments through index3 agree. Write
T=A''(0)=B''(0). Each arm has a monic cubic characteristic recurrence
with integer exponent roots; pad fewer-than-three-term simple arms
by repeated existing nodes. G must have three distinct nodes.

Write S,E,F for elementary symmetric exponent sums, pairs and products,
and differences dS,dE,dF for A minus B. Equality of moment3 gives
dS*T=dE. If dS != 0, T is rational. Otherwise dE=0, dF != 0
(otherwise recurrences/initial conditions identical). Comparing
degree7/6 coefficients gives T=(5*Sg-Sa)/6 in this case, again rational.
All normalized moments are therefore rational. Define
H=(A-B)/(A-B)''''(0). Its moments start [0,0,0,0,1,R]. Its monic
recurrence is the product of the simple arms' characteristic
polynomials. Comparing degree7/6 gives R=5*(Sg-T).
The equality of normalized jets is H Q = G³ through degree14:
both leading coefficients equal 1/8.

## 2. Integrality and finite field

At any p>14, G moments are integral by monic recurrence. Suppose
T nonintegral; scale both A,B by p^k, k=-v(T)>0, so their leading
moments (p^k,p^k*T) are integral with second a unit. Their reduced
series both have order2 with the same leading coefficient. Scale H
by p^l (l>=0) to make its first six moments integral with a unit.
It reduces with order <=5. The left side of
(p^l H)*(p^(2k) Q)=p^(l+2k)*G³ then has order <=9, while the right
side vanishes modulo p through degree14. Contradiction. Thus T is
integral. R=5*(Sg-T) is integral as well. Factorials through14 are
units. All modular calculations below therefore apply even if a
simple-arm support determinant vanishes modulo p.

For p=17 the earlier raw and normalized screens are reproduced
by modular_mixed.c and normalized_mixed.c under dec3_recovery/gct.
The raw test forces the degree6 coefficient of A³-B³ to vanish
mod p: no nonzero leading coefficient can satisfy the cube-jet
identity. Q has unit leading coefficient of degree2, so A,B agree
mod p through degree12. Their product recurrence of order6 then
forces equality of all moments. The normalized screen enumerates
all support triples (repeated residues allowed), common integral T
with equality of moment3 and agreement through12, and all R.
All eight normalized coefficients of H Q and G³ are compared.
The 49 survivors modulo17 are classified as follows (after a common
translation to center G's three nodes at zero):
* G=[0,0,0], one simple support [0,0,0], the other [0,0,a];
* T=R=0, a arbitrary in F17.
This follows by direct inspection of all 49 matches (not only a
sample); the first-arm normalization in the old enumerator is
that at least one of its nodes is zero. It gives 3p-2 matches:
p with first support zero, p-1 with second support zero and first
support nonzero, and p-1 translated first supports of type [0,a,a].
The independent Python normalized check reproduces the counts;
the shape check in this research explicitly checks all survivors.

Common integer translation and division of the gcd of all total
support differences preserve the equations and root orders. Choose
such a primitive integer tuple; its exponent nodes cannot all
coincide mod17. Consequently the residue outlier a is nonzero.
Interchange A,B if needed (H normalization changes consistently).
Center G's exponent sum exactly to zero by translating all supports
by -Sg/3. Then scale all exponents by the inverse of Sa, which is
a 17-adic unit. The transformed supports and moments are rational
17-integral; all equations still hold, Sa=1 and Sg=0.
Now the nine parameters
  x=(Ea,Fa,Sb,Eb,Fb,T,R,Eg,Fg)
are all zero modulo17. The residue branch is thus the origin
of a local rational polynomial system.

## 3. Polynomial system and implicit certificate

Use monic recurrence coefficient vectors
 a=(1,-1,Ea,-Fa), b=(1,-Sb,Eb,-Fb), z=(1,0,Eg,-Fg).
Build moments of A,B from (0,1,T), G from (0,0,1),
and H from (0,0,0,0,1,R) with recurrence product a*b.
The ten equations are:
* moment3(A)-moment3(B)=0;
* delta moment5 - R*delta moment4=0;
* k!*[t^k](H Q-G³)=0 for k=7,...,14.
They are polynomials in x with coefficients integral at17.
The origin is an exact zero. lift112.py calculates the Jacobian
(rank6) over Q, and exact row operations give a 6x6 identity in
the first six parameter columns. All operations have denominators
prime to17. Thus six fixed linear combinations of the equations,
called P, have Jacobian w.r.t. y=(Ea,Fa,Sb,Eb,Fb,T) equal to identity
at zero; the four remaining combinations, V, have zero derivative.

Let free variables (r,e,f)=(R,Eg,Fg), weighted degrees (1,2,3).
weighted112.py constructs explicit polynomials Y(r,e,f), truncated
at weighted degree7, for which every coefficient of P(Y,r,e,f)
of weight<=7 is zero. The recurrence for constructing Y is exact:
start with zero y; at each weight j subtract the degree-j part of
P evaluated at the current approximation. The identity Jacobian
makes this cancel exactly at weight j without changing lower
weights. All rational coefficients are p-integral. No implicit
function theorem or infinite series existence is assumed.

initial112.py computes four more exact linear combinations of
V(Y,r,e,f), with first nonzero weighted homogeneous forms:
 weight4: e² -10752/1885*r*f +1314/1885*r²*e +14477/47125*r⁴
 weight5: e*f -35/256*r*e² +84/25*r²*f -1207/3200*r³*e
            -168807/800000*r⁵
 weight6: f² +23359/17226*r*e*f -789709/1378080*r²*e²
            +3195059/430650*r³*f -8421263/10335600*r⁴*e
            -78030449/172260000*r⁶
 weight6: e³ -10752/1885*r*e*f +7701/9425*r²*e²
            -32256/47125*r³*f +18419/47125*r⁴*e
            +43431/1178125*r⁶.
The full exact row-operation matrices and coefficients are saved
in weighted112.json and initial112.json. All denominators used are
units at17. All 4913 triples in F17³ were exhaustively evaluated:
the common zero set of the four forms is only (0,0,0).
independent112.py separately replays the polynomial identities
using vectorized univariate truncated series at every residue
direction, verifies the unit denominators and the same common zero
set. Exact Q polynomial cancellation (not just residue interpolation)
in the primary script ensures higher-degree terms cannot affect
the following valuation argument.

## 4. Finite weighted valuation isolation

Let x=(y,r,e,f) be an actual rational 17-integral solution reducing
to zero. If the free variables all vanish, compare y to zero in
the pivot equations P. Because the y-Jacobian at zero is identity,
a nonzero y of minimum valuation k>=1 gives a nonzero pivot
equation modulo 17^(k+1); all nonlinear terms have greater valuation.
Hence y=0.

Otherwise let s=min(v(r),v(e)/2,v(f)/3), taking v(0)=infinity.
Then s>0. The evaluation of every monomial of weight d in
r,e,f has valuation >=d*s. Consequently P(Y,r,e,f) has
valuation >=8*s in every component. The y-difference
dy=y-Y has all coordinates integral and zero mod17.
If dy != 0, let k=min v(dy). The polynomial difference
P(y,r,e,f)-P(Y,r,e,f) has linear term dy and every other
term has valuation >k: all higher-degree difference terms
include at least one factor of y,Y or free variables, each
of positive valuation. Thus minimum valuation of this
difference is k, and P(y,r,e,f)=0 gives k>=8*s.
If dy=0 the same bound holds with infinity.
The four transformed residual equations evaluated at Y
therefore vanish to valuation >=8*s, since changing y
by dy in an integral polynomial changes its value by
valuation >=8*s. Their higher weighted terms also have
valuation strictly greater than their leading weight times s.

Define residue variables r0,e0,f0 as follows: for each variable
u of weight w with v(u)=w*s, take the unit residue of
u/17^v(u); otherwise take zero. At least one is nonzero.
For any leading homogeneous polynomial of weight d, if d*s
is an integer, the coefficient of 17^(d*s) in its evaluation
equals the form evaluated at (r0,e0,f0), because exactly the
terms involving only weight-minimizing variables can contribute.
As its valuation must be >d*s, that residue is zero.
If d*s is not an integer, no monomial involving only
weight-minimizing variables can occur (its valuation would
be a nonintegral sum of integer valuations). The form at
(r0,e0,f0) is then automatically zero. This avoids any
ramified extension or p-adic completeness assumptions.
All four leading forms therefore vanish at a nonzero triple,
contradicting the finite certificate.

Thus all free variables vanish, then all y vanish, so Eg=Fg=0.
With Sg=0 the third characteristic polynomial is X³; all three
G exponents equal zero, impossible for the distinct nodes
of a double-root three-term arm. This contradiction excludes
the (1,1,2) root-order stratum for arbitrary integer exponents.

## 5. Limits and reproduction

This is an independently tested arithmetic certificate and detailed
restricted mathematical argument, not a kernel proof. The original
L-gct-236 universal theorem still has other root orders (including
nonvanishing arms) to handle. In particular no new leaderboard credit
is claimed. To reproduce, run lift112.py, weighted112.py 7,
initial112.py and independent112.py in this directory, plus the old
p17 raw/normalized screens and the complete residue shape audit.
