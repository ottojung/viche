# Unbounded-exponent (1,1,3) root-order obstruction for four-term cubes

Research derivation for the L-gct-238 challenge. This addresses the
specific individual root-order pattern (1,1,3) only, for a nonzero signed
sum of three cubes of at most four-term real polynomials. The finite-field
certificate is numerical, not a Lean kernel receipt.

## Reduction

Rescale the positive root to 1 and substitute X=exp(t); this preserves
root order. Absorb signs into the real cube weights. Normalize the two
simple-root arms A,B by their nonzero first Euler derivatives, so
A'(0)=B'(0)=1. Cancellation of degree 3 forces their cube weights
opposite and equal in magnitude. Normalize the triple-root arm G by
G'''(0)=1. A^3-B^3 is proportional to G^3 through degree 21, with
nonzero proportionality. Let Q=A²+AB+B². Q starts at degree 2 with
coefficient 3; hence A-B starts at degree exactly 7.

A nonzero exponential sum of r distinct integer exponent nodes has
order at most r-1, by the invertible Vandermonde moment matrix.
The difference A-B has at most 8 nodes, so both arms have exactly
four terms, their exponent multisets are disjoint, and none of their
eight coefficients vanishes. Let delta=(A-B)^(7)(0) != 0 and H=(A-B)/delta.
Its first 8 moments are (0,0,0,0,0,0,0,1), determining its coefficients
uniquely over Q by Vandermonde inversion on the eight integer nodes.
The coefficients of A/delta and B/delta are rational because the two
supports are disjoint. Also (A/delta)'(0)=1/delta is nonzero rational,
so delta, A and B have rational coefficients. G has exactly four
distinct nodes; its normalized first 4 moments (0,0,0,1) likewise
determine its coefficients over Q.

The common simple-arm moments are M1=1, M2=T, M3=U, M4..M6 agree.
Each sequence obeys its monic quartic characteristic recurrence.
H obeys the degree-8 product recurrence with the initial moments above.
Its Taylor coefficient at degree 7 is 1/7!. G^3 has leading coefficient
1/216. Therefore, through degree 21,
       1680 H Q = 216 G^3
because H Q starts with 3/7! = 1/1680.

## Integrality

For a prime p>21, normalized moments of H and G are p-integral
because of their integer-coefficient monic recurrences and integral
initial moments. Suppose T or U is not p-integral. Let d=p^k, k>0,
be the smallest positive power making d, d*T, d*U integral.
At least one of the latter two is a unit. The two scaled arms
have the same initial moments through index 6 and all their
moments are integral. Modulo p their common Taylor leading order r
is 2 or 3, with nonzero leading coefficient c. The scaled quadratic
d² Q has leading degree 2r and coefficient 3*c², nonzero mod p.
H has order 7 mod p. Thus 1680 H d² Q has a nonzero coefficient at
degree 7+2r <=13, whereas 216 d² G³ vanishes mod p through degree21.
Contradiction. T,U and hence all A,B moments are p-integral.
All factorials used in the comparisons are units.

## Primitive support normalization

For the twelve integer exponent nodes, translate them by a common
integer and divide all differences by their gcd g>0. This preserves
integer exponents and the root multiplicities: the corresponding
exponential series are multiplied by a common exponential factor
and reparameterized by t/g, with harmless nonzero normalization
factors. The new total support differences have gcd 1; in particular
not all nodes can have the same residue modulo 23. The construction
can be used for Laurent exponents as well, or translate the minimum
to zero to keep ordinary polynomial exponents.

At p=23, translate all residue nodes by a common constant to make
the sum of the first arm's four nodes zero, possible because 4 is a
unit. Such a common translation preserves the normalized equality:
all three cube series acquire the same exponential factor, and
H's order-seven and A/B's order-one normalization remain fixed.
Thus it suffices to enumerate this centered first-arm family.

## Finite certificate

mixed113.c enumerates every unordered multiset of four residues
including repeats. There are 14950 multisets, 650 of sum zero.
For each of the 9,717,500 ordered support pairs, solve the three
linear equations imposing equality of M4..6, in unknowns T,U.
Every solution is enumerated by exact row reduction, including
rank-zero and rank-one degeneracies. Then form normalized H by its
eighth-order recurrence and Q by ordinary truncated convolution.
Check the 13 coefficients (degree9..21) of 1680 H Q against
the triple-root normalized cube database (216 G³). The first
four nonconstant coefficients are injective in the third support
by truncated cube-root/characteristic-polynomial reconstruction;
the index is only an accelerator, with all 13 coefficients compared.

For p=23:
  inconsistent pairs 8,675,678
  rank0 pairs 650
  rank1 pairs 50,600
  rank2 pairs 990,572
  compatible (pair,T,U) 2,498,222
  first-four-coordinate matches 131,583
  all-coordinate matches 1
The only surviving match is
  A=[0,0,0,0], B=[0,0,0,0], G=[0,0,0,0], T=0, U=0.
Repeated residues were included rather than discarded.
The independent113.py implementation instead enumerates all 529
moment pairs, groups supports by M4..6, and uses geometric-series
products to calculate H,G jets; see independent113.json for its
separate reproduction of the full counts.

Consequently, if the certificate is correct, every one of the twelve
normalized support nodes has the same residue modulo 23, contrary to
their primitive total gcd. This excludes the (1,1,3) subcase with
arbitrary integer exponents, without any upper bound on degree.

## Limits

The certificate and reduction require formal verification before
a Lean result is claimed. The rest of L-gct-238 (lower-order,
nonvanishing, other mixed patterns) remains open. The above does not
assert that an arbitrary four-term cube sum cannot exceed order21.
