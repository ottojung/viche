# Exact residual rectangle-cover repair

Research target L-meta-9348: cover the complement of the 21x21 incidence
matrix in at most 14 rectangles. The public L-meta-9351 witness has 15;
seed-9351.json records its source revision and independently audited data.

Enumerate all maximal all-zero rectangles by distinct row intersections.
Index the cell memberships as bitsets. For a fixed residual, an exact
two-cover search branches on the least-frequent uncovered cell, then
intersects its remaining required cell memberships. For larger repairs,
discard strictly dominated projected masks before encoding cardinality SAT.
Equal projected masks are interchangeable only in the unweighted local
repair, not in a mixed orbit-cost problem.

Observed results on 2026-11-29:
- 25235 maximal rectangles.
- All 105 two-deletion and 455 three-deletion subproblems excluded exactly
  by the one/two-cover search (results-local.json).
- Initial four-deletion SAT: two UNKNOWN. Dominance reduction resolved
  33 of 35 sampled four-deletion subproblems negatively, two UNKNOWN.
- Five-deletion sample: three negative and nine UNKNOWN in 150-second run
  (results-dominated.json). SAT uses a bounded conflict budget per query.
- Cyclic translation by seven: 8407 triple orbits and 14 fixed rectangles,
  112 cell representatives. 1590 small orbit repairs failed; larger bounded
  symmetry-restricted runs timed out. Neither proves global infeasibility.

Run python3 test.py for randomized maximal-rectangle, bounded-cover and
dominance checks, and original witness replay. Run search.py --help for
bounded experiments. No 14-cover was found. No Lean receipt, posting
generator, or global lower bound is claimed.
