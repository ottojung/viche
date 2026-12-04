# Paid-gate matrix care and binary lower-bound research, 2026-12-04

Held table 5739452190 (6x6; L-meta-125322): checked 15-gate monotone
construction extracted from V_meta_124224__k15.lean at 7d01f949. Independent
promise replay verifies all 36 cells. Paid two-cut search (60 controls,
12081 trials) preserves size 15. Local SAT deletion/rewiring: 18 attempts,
2 UNSAT only for the restricted neighborhood, 16 budget stops. No smaller
witness. PHP(5,4) randomized RUP expansion: 2033 trials, best replayed
247-line ordinary-resolution DAG, worse than existing checked bound.

## New numerical lower bound

A paid AND/OR/NOT circuit becomes a signed free-complement binary circuit
with its number of binary gates. The native live-cone search considers
all supports and canonical signed signals, and validates found witnesses.
Independent brute force agrees on 228 small-matrix cases. Direct budgets
9 and 10 exhaust; direct 11 times out. Support-aware restrictions instead
exhaust all 49 admissible supports at binary budget 11. Each excluded
support has one nonconstant restricted core and a complete native search
at the adjusted budget. Independent enumeration of all 4095 supports by
truth-row signatures and replay of all 49 exclusions passed.

Restriction justification (mathematical, not formalized): choose the live
output cone, fix the d deleted used selector inputs to zero, propagate
constants through the signed binary gates. Every constant input or constant
binary node has an outgoing edge toward a constant node or a boundary
simplified gate, since output is nonconstant. If there are c constant
binary nodes and b boundary gates, these edges number at least d+c and
at most 2c+b; hence at least d binary gates disappear. Remove unary
identities and use free signs. Remaining input support is within the
projected allowed mask. Therefore the excluded restricted budget is K-d.
All 49 exclusions are native evidence, not kernel receipts. Together with
prior at-most-one-NOT budget-12 exclusion, this yields numerical paid
lower bound 13; circuits with >=2 NOTs and <=13 total gates are excluded.
To get paid lower bound 14, also close the remaining at-most-one-NOT
budget-13 case. No exact value or leaderboard credit claimed.

Run from this directory with the checkout on PYTHONPATH. Compile
`cc -O3 -o matrix_binary matrix_binary.c`; `python3 matrix_binary.py`
replays controls and direct attempts; `python3 matrix_binary_cores.py`
repeats bounded restriction search. The JSON files preserve observed results.
`python3 paid_two_cut.py --test` and `python3 matrix_repair.py --test` check
constructive controls; research scripts are not part of automatic posting.
