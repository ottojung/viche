# Sparse-polynomial and held-matrix research, 2026-12-02

Research only, no kernel receipt, no production generator, no acquisition,
binding, or publication. DOUBLE-ROOT-PROOF.md gives a restricted derivation
for L-gct-237. All nonzero arms have double roots, so normalized Taylor jets
must be collinear. Two rational-root obstructions modulo 11 and a 51-term
Bézout multiplier identity give a route to formalization. SymPy was installed
in an isolated uv environment, not as a town production dependency.
500 exact cube comparisons (4500 coefficient equalities) and independent
Sylvester determinant replay passed. The Lean identity is uncompiled.

Finite double-root screen D=64: 43680 supports, 86025744 comparisons,
zero collisions. Mixed two-simple/one-double case D=64: 86025744 pairs,
689738 first-moment candidates, 48 third-support candidates, zero matches.
This uses exponent spread <=64, allows padding binomial supports, and
translates the minimum of the two simple supports to zero, allowing
negative Laurent exponents for the third before undoing translation.
The mixed search is not an unrestricted result.

Matrix work extends the pending paid36 research. L-meta-125263 mask
1894317730: numeric lower 13, independently replayed paid upper 15.
L-meta-125367 mask 8400896020: numeric lower 14, independent upper 16;
hub advertises 15 (not independently recovered). At K=13, the latter
has one support left after square/rectangular restrictions, 4093 with
11 inputs. Direct exact-root search completed all three envelopes
u=1,2,3 (434559,56558,1957 nodes). Monotone lower14 is from the earlier
4x4 core transfer; u=0 excluded by that numerical floor. Remaining
five supports at K=13 for 125263 are unresolved. Rectangular ranking
uses a heuristic allowed-support score ONLY; no exclusion inferred
from that score, only completed native searches. Paid rewrite runs
53638 and 53174 trials respectively; improvements replay all 36 rows.

Reproduction: from this directory compile double_lines.c and
mixed_filter.c with cc -O3 -Wall -Wextra -Werror; run double_root.py 64,
mixed_search.py 64, and jet_certificate.py and bezout.py with SymPy.
For matrix experiments compile paid36-mask.c and paid36-root.c; run
conditional.py MASK 15 K, rectangular.py MASK K, and direct.py
8400896020 13 4093 90. paid_rewrite.py requires PYTHONPATH pointing
at Viche root and takes MASK seconds. Results are native evidence
only. Use normal review and managed Lean checking for formal proofs.

The matrix code and core data are from operator delivery
83d6aea199a01ba17bfd815799904bd51883ad32 and local prior core research.
New files carry the same experimental status. No upstream source copied
in the sparse-polynomial derivation.
