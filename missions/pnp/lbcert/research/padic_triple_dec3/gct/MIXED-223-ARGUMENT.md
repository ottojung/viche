# Mixed root orders (2,2,3): modular exponent obstruction

Restricted research for L-gct-238. The all-(3,3,3) result is separate.
Neither this result nor its finite-field arithmetic has a Lean receipt.

Let A,B be the two arms of root order 2 after x=exp(t) and normalization
of their second derivative to 1. Cancellation at degree 6 makes their
cube weights opposite; thus A³-B³ is proportional to G³ through degree
21, where G is the triple-root arm normalized by G'''(0)=1.
Since Q=A²+AB+B² begins at degree 4, A-B must begin at degree 5.
The first two nonzero moments of each A/B are M2=1,M3=T; M4 agrees.
Each arm has at most four exponent nodes; pad the recurrence with
additional exponent nodes if it has fewer. Write S,E,F,U for the four
elementary symmetric exponents. The recurrence gives M4=S*T-E.
Write deltas for differences between the A and B support invariants.
Then deltaS*T=deltaE. If deltaS != 0, T=deltaE/deltaS.
If deltaS=0, deltaE=0. Then deltaM5=deltaF must be nonzero;
deltaM6=S*deltaF+T*deltaF-deltaU. Comparing degree10/9 of cube
difference with that of G³ gives
deltaM6/deltaM5=9*Sz/2-4*T.
Hence 5*T=9*Sz/2-S+deltaU/deltaF. T is rational in both cases.
All moments and the normalized difference H=(A-B)/deltaM5 are rational.
H's recurrence is the product of the two quartic characteristic
polynomials. Initial H moments are 0,0,0,0,0,1,R,S' through index 7.
The relation through degree 21 is H*Q=(27/20)*G³,
since leading coefficients are 1/160 and 1/216.

## Integrality of normalized moments

At any prime p>21, assume T has negative valuation. Multiply A,B
by d=p^(-v_p(T)), so their initial moments at indices 2,3 are
d,d*T, with d nonunit and d*T unit. All moments now integral by
the monic recurrence. The scaled Q=d²*Q reduces to a nonzero series
beginning at degree 6 (leading coefficient 3*(d*T/6)²).
Multiply H by a further power c=p^h (h>=0) to make its initial
eight moments integral with at least one unit. This is possible
because M5=1; the recurrence ensures all remaining moments integral.
Its reduction begins at degree at most 7. The reduced product
(c*H)*(d²*Q) therefore has nonzero leading coefficient at degree
at most 13. But the equality with c*d²*(27/20)*G³ reduces to zero
through degree 21, a contradiction. Hence T is p-integral.

With T integral, Q reduces to a nonzero series of order 4. If the
normalized H were nonintegral, the same rescaling by c with h>0
would make its order at most 7; product has order at most 11 while
right side vanishes mod p. Hence R,S' are also integral. This
argument does not depend on the denominator of deltaM5 or T, and
all factorials used are p-units.

## Two-stage finite-field screen

For each prime p>21, enumerate four-element multisets in F_p,
including repeats. Translate common exponents so the first support
has sum zero (possible because 4 is invertible). Enumerate all
projective initial (M2,M3) satisfying equality of M4. The raw
cube difference begins at degree 9 and has coefficient
D²*deltaM5/160, where D=M2. Compare normalized degree9..21 with all
possible triple-root cubes. If raw_matches=0 then the coefficient
must vanish modulo p. Since the original normalized M2=1, Q has
order 4 and the normalized A,B agree through degree17 modulo p.
The product recurrence of order eight implies equality of all moments.

For every compatible pair with M2=1, enumerate R,S' in F_p and
build H's moments by its eighth-order recurrence. Its product with
Q=3*A² is linear in the initial H moments. Compare 160*H*Q through
degree21 with the normalized G³ jets. The first four jet ratios
are injective in the four exponent residues; compare all thirteen
coordinates for acceptance. If normalized_nonconstant=0, all four
exponents of G must coincide modulo p. The integrality proof means
there are no bad denominator primes to exclude.

Let P be the product of the distinct primes where both counters
vanish. Every difference of the four G exponents is divisible by P.
G has four distinct integer exponents, so its spread is at least
3*P (four distinct numbers in one residue class), and so is the
combined exponent spread. Therefore any counterexample of this
root-order pattern must have total spread >=3*P. This is a bounded
obstruction, not an unbounded exclusion like the all-triple case.

The integrality argument also applies to the earlier three-term
(1,1,2) reduction: H starts at order4, has recurrence order6,
Q mod p starts at most order4 after common scaling, and the
product's nonzero leading degree is at most 9 (<15).
With the earlier normalized modular counters, every exponent
difference in the double-root third arm is divisible by the full
product of successful primes, without losing the denominator
factor. Its three distinct exponents imply spread >=2*P.
