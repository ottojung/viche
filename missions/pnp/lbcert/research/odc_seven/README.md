# Care-aware resynthesis for small seven-input circuits

2026-11-30, research only. The successful replacement need only equal the
original wire on assignments where toggling that wire changes the final
output. Search all independent wires, including later non-descendants,
zero/one/two-gate expressions, structural sharing and neutral moves.
Full scalar replay is independent of the bit-parallel care calculation.
No lower bound follows from search failure.

Inspired by SAT 2024 eSLIM (https://doi.org/10.4230/LIPICS.SAT.2024.23),
which exploits local circuit don't-cares; our experiment uses explicit
truth tables and a small expression enumeration rather than SAT.

Run:
  python3 missions/pnp/lbcert/research/odc_seven/odc.py
  PYTHONPATH=. python3 missions/pnp/lbcert/research/odc_seven/batch.py INPUT OUTPUT

60 seeded random controls passed. 54 previously unmatched cases
(including the held L-meta-114157) searched, 3 smaller witnesses,
2 additional static exact-value sources: L-meta-95910 (12->11) and
L-meta-101260 (10->9). The former passed the deployed source-stock
auditor and was staged at 21:03 UTC. The latter already had a rival PR.
Total wall 522 s with 3 x 2 s local budgets per unsolved case plus
the initial constructive portfolio and pinned corpus index.
L-meta-114157 remains 12<=k<=13.
No kernel receipt or credit claimed. No acquisition, publication or
production routing in this experiment. Because of the low extra yield
and longer search budget, use as offline research, not a fast posting
default.
