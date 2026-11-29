# Shared-clause matrix circuit optimization (research only)

Target L-meta-20579 asks for a circuit with at most 170 gates on the 32x32
one-row/one-column promise. Exact accepted source L-meta-20578 has 180
gates and the identical matrix. Public upstream open-goat/pequalnp-proofs
(Apache-2.0) revision 3c9e2d9f0ef5ff4c80cf99b3b152872704238712,
source blob b4abbda61f5cd020c8f7f0b1efbb09ae67e5bd67. All 1,024
promised inputs were checked against the literal target matrix.

The circuit uses 31 rectangles (504 cell occurrences, 411 distinct cells)
as 16 terms with 32 mixed OR clauses. Disjoint rectangles can be paired
using (R1 OR C2) AND (R2 OR C1) on the one-hot promise. Optimize pairings
and shared OR gates jointly. Five memberships were individually removable
without changing the represented matrix. The shrink pass maintains coverage.

180-second Python experiment: 939 trials, no improvement.
120-second Python shrink-aware experiment: 535 trials, no improvement.
100-second native experiment, on one shrink-aware cover: 14,284 trials,
no improvement. No 170-gate witness and no new proof candidate.

  python3 missions/pnp/lbcert/research/matrix_cse/search.py MIRROR OUT --seconds 180
  python3 missions/pnp/lbcert/research/matrix_cse/search.py MIRROR OUT --seconds 120 --shrink
  python3 missions/pnp/lbcert/research/matrix_cse/test.py

cse.c is an optional heuristic for the same pairing/OR-subexpression model.
Compile with cc -O3 cse.c -lm. Input is rectangle count, pair count,
then one decimal row and column bitmask per rectangle, then one zero-based
pair per term (-1 for second rectangle if singleton). Arguments are seconds
and nonzero random seed. Output each strict improvement below 180 as gate
count followed by triples (OR=1, AND=0, a, b), output last wire. Independently
audit with search.replay(32,gates,63+len(gates)) against the exact target
before using any result. No production routing, proof check, or submission.
