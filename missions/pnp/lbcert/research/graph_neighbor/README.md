# Eight-input graph witness experiments (2026-11-29)

Research only: not discovered by production plugins, never acquires a lease,
and never treats SAT/UNSAT, a timeout, or a witness as a lower-bound proof.
Public witness provenance: open-goat/pequalnp-proofs (Apache-2.0), upstream
revision 5feb6a4dbedc063bb6ff212e5b8cb94c492a7164. Only literal audited
circuits are read, never execute upstream proof source. Every output is
independently evaluated on all 256 rows.

* run.py / search.c: extract accepted literal circuits and search their
  one- and two-gate neighborhoods, using all 28 two-hot rows as a hash
  prefilter and the full truth table for acceptance. Transport by inverse
  variable permutation. One representative per matched orbit is returned.
* muxsat.py: SAT with separate ordered operand selectors and exact AND/OR
  evaluation on minimal true and maximal false assignments. This boundary
  is sufficient for monotone circuits; final full-row audit remains mandatory.
* boundary.py: reuse promise/anneal.c on the same boundary rows and compact
  semantically redundant and unreachable wires; check full rows.

Run the regression: python3 missions/pnp/lbcert/research/graph_neighbor/test.py
(requires python-sat and cc).

Captured catalog 2026-11-29T05:53:18.545Z, 72 explicitly offerable
positive graph-equivalence rows, no open PR. 219 audited accepted seeds from
4,000 recent commits (8 with 13 gates, 121 with 14, 88 with 15, one each
with 16 and 17). Two-edit search tested 14,752,553 variants, 7,404 prefilter
hits, three exact witnesses. Against the 20-trial greedy cover baseline:

| Target | New witness | Baseline | Existing elimination lower bound |
|---|---:|---:|---:|
| L-meta-35558 | 15 | 15 | 12 |
| L-meta-51958 | 17 | 16 | 12 |
| L-meta-34922 | 17 | 16 | 12 |

No improvement. Twelve boundary SAT searches at elimination bound + 1,
25 seconds each: all timed out. Twenty-four boundary annealer searches
(3 seconds each at lower bound + 1, then greedy - 1): no improvements.
These are negative search results, not impossibility certificates.
Do not deploy these paths automatically on this family based on the evidence.

Reproduce:
  python3 missions/pnp/lbcert/research/graph_neighbor/run.py MIRROR CATALOG OUT --count 4000 --seconds 300
  python3 missions/pnp/lbcert/research/graph_neighbor/muxsat.py TARGETS OUT --seconds 25 --limit 12
  python3 missions/pnp/lbcert/research/graph_neighbor/boundary.py TARGETS OUT --seconds 3 --limit 24

TARGETS is the list from run.live(catalog), extended with integer "floor"
from gateelim.bounds.lower(normalized edge masks)[0] and "greedy" from
len(gateelim.cover.greedy(8,edges,gateelim.cover.build_best,trials=20)).

## Residual lower-bound reuse

The existing gateelim_residual.Refinement with the checked-in bases.json
was applied to the same 72 targets: 43 bounds increased by one, 29 were
unchanged. The gap between greedy witness length and (screened residual
bound + 1) was two gates for 15 targets, three for 42, four for 15.
No greedy witness met its refined bound + 1. These are computational
proof-plan estimates: not new kernel receipts. Future effort should
concentrate on these smaller residual gaps and certificate composition,
rather than repeating broad two-edit or greedy rectangle experiments.
