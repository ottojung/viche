# Finite-field obstruction for mixed simple/double roots (research)

Scope: a nonzero sum of three cubes of real polynomials having at most three
monomials each, at a positive common root of the three polynomials, with
individual orders 1, 1, 2. Signs can be absorbed in real cube roots. We
investigate whether the sum can have order >=15. This is a restricted
computational argument, NOT a proof of the unrestricted L-gct-236 statement,
and has no Lean kernel receipt.

Translate the positive root to 1 and substitute x=exp(t). Multiplying all
three arms by exp(ct) preserves orders. Thus the integer exponents can
all be translated into [0,E], where E is their total spread. An arm
with fewer terms can be padded in the recurrence by arbitrary repeated
exponents in that interval. The double-root arm has three distinct
exponents (by the Vandermonde determinant).

Normalize the two simple arms to leading moment 1, absorbing their
nonzero scalar factors. Cancellation at order 3 forces opposite cube
weights of equal magnitude. The resulting condition is that A^3-B^3
is proportional to G^3, through degree 14, where G has order 2.
Normalize G''(0)=1. As A²+AB+B² has order 2, A-B has order exactly 4
and agrees through moments 0..3. Write T=A''(0)=B''(0), and x,y,z for
the three exponent multisets. The moments satisfy a recurrence with
characteristic polynomial (X-a)(X-b)(X-c), including when residues coincide.

Write S,E2,F for the elementary symmetric polynomials of an exponent
triple, with subscripts x,y,z; write dS=Sx-Sy, dE2=E2x-E2y, dF=Fx-Fy.
Agreement of third moments gives dS*T=dE2. If dS != 0, T=dE2/dS.
If dS=0, dE2=0 necessarily; dF cannot also vanish, since then A=B.
In this case the difference fourth moment is dF, the fifth moment is
(Sx+T)*dF, and comparing normalized degree-7 coefficients of the cubes
gives T=(5*Sz-Sx)/6. Hence T is rational in both cases. Put D=dS in
the first case and D=6 in the second. D is a nonzero integer and T
is integral at every prime not dividing D.

## Raw modular test
Clear the simple moment denominators by multiplying both A and B by
D, so that their first and second moments are D and U=D*T. Then the
difference F=A^3-B^3 has coefficient F6=D²*delta_m4/8, with delta_m4
the fourth-moment difference of the scaled arms. The proportionality
with G³ implies F_k = 8*F6*[t^k]G³, k=7..14. All factorial denominators
through degree 14 are units for p>14. The same equations hold modulo
p. If (D,U) is nonzero mod p, projective scaling gives one of
(1,T) or (0,1). If both vanish then F6 is already zero.

modular_mixed.c enumerates every unordered triple with repetitions
over F_p. A common translation makes some exponent of x zero.
All projective (D,U) satisfying dS*U=dE2*D are enumerated. The
first three jet ratios of the double-root cube are a hash/index
only; every eight-ratio match is checked. Counts with zero leading
coefficient are explicitly retained, not rejected. For primes
in bounds.json with match8=0, p divides the integer D²*delta_m4.

For dS != 0, |D|<=3E and |U|<=3E²; |m3|<=18E³ and
|delta_m4|<=66E⁴, so |D²*delta_m4|<=594E⁶. If dS=0, D=6 and
delta_m4=6*dF, giving |D²*delta_m4|<=216E³.
These are nonzero integers. Their absolute values must be at least the
product of the primes passing the raw test.

## Normalized modular test
At p not dividing D, use the normalized simple arms A,B of first
moment 1. The raw obstruction gives F6=0 mod p. The congruences
give equality of the cube series through degree 14, and since
A²+AB+B²=t²*(3+...), A and B agree through degree 12 modulo p.
Let H=(A-B)/delta_m4 over Q. Its moments begin [0,0,0,0,1,R].
Comparing the degree 7/6 coefficient ratios yields R=5*(Sz-T).
Consequently R is also integral at p. H's recurrence is the product
of the two cubic characteristic polynomials, so all its remaining
moments are integral at p even if delta_m4 is divisible by p.
The original condition is H*(A²+AB+B²) = G³ through degree 14
because both sides have leading coefficient 1/8.

normalized_mixed.c enumerates x,y and T satisfying agreement
of third moments, then equality through degree 12; it enumerates
every R in F_p and compares coefficients 7..14 with the double-root
database. The surviving triples are not claimed impossible. For each
prime with unequal_z=0, every surviving z has all three exponents
equal modulo p. Thus p divides both differences of the actual z
exponents whenever p does not divide D.

If Q is the product of primes passing BOTH tests, then Q divides
D*(z_max-z_min) (all primes distinct). For dS != 0 this nonzero
integer is at most 3E², so Q>3E² excludes the mixed-root case for
that spread. If dS=0, D=6 is prime to Q; Q divides the nonzero
difference z_max-z_min directly. The bounds.json cutoff uses
strict inequalities and integer arithmetic.

The Python independent enumerations use separately written
convolution/recurrence and compare the entire counter sets for
selected primes; these validate implementation consistency, not
a formal proof. All calculations are exact finite-field operations.
Compile with cc -O3 -Wall -Wextra -Werror, run each prime and save
mod-P.log and norm-P.log, then python3 bounds.py. The normalized
test deliberately allows degenerate exponent multisets modulo p.
The bound is only on the mixed-root case, not other root patterns,
nor an unbounded-exponent proof. Further work: replace the exhaustive
checks with a proved symbolic classification or a Lean-reflected
certificate; examine whether surviving p-adic patterns force descent.
