# Ordered live search and goal-directed residuals

2026-12-02 UTC, on billy-dev. Experimental native research, **not** a
kernel receipt, proof stock, or production generator. No lease mutation,
publication, or deployment. The two Lean files are static drafts; the
compact bank format has a native checker only.

## Results
- Ordered paid search: dynamic induced-order inversion guard (one NOT
  left), and opposite-label separation on surviving wires. 2,200
  independently enumerated small controls agree. Three completed known
  benchmarks; 9 harder live rows remain unresolved within the budget.
  On 128961 construction, 225946 -> 17470 visited states; other controls
  have less improvement and wall-clock overhead can increase.
- Disjoint cofactor decomposition and exact polarity assignment within a
  fixed constructed DAG: 74 eligible rows, 5 decomposable, 4 replayed
  constructions. 127641 uses 13 gates vs advertised 14; not an exact proof.
- Goal-directed residual plans: 90 native calls, 80 witnesses, 5 numerical
  exclusions, 5 timeouts. 127196 and 127851 have numerical matching
  lower/upper 13 and 14 respectively with independently replayed paid
  circuits. 127206 reaches 13 numerically, but upper relies on hub replay.
  All native exclusions are subject to formal proof.
- The two exact drafts passed the static validator; three base residual
  pair-tree searches exhausted their 12-second budgets. No Lean compile
  was attempted. The drafts do NOT yet use the compact bank.
- Compact positive-slack banks: drop zero-slack states, recompute their
  binary tails in an independent C closure checker. Full state counts
  297645, 222980, 208077; retained counts 18472, 14168, 13469.
  Packed bytes 97556, 79347, 73449 (before hex). Checker verifies all
  three root-reachable closures, rejecting each bank with its root
  removed. It uses an explicit positive-row/negative-row separation test,
  not the search's mixed-class routine. Exact keys, no hash-only trust.
  The checker memoizes verified tails in RAM; the omission saves source
  storage, not necessarily Lean checking time. Formalization required.
- Two 300-second bounded SAT runs on 10025 (25x30 complement rectangle
  cover, 15 rectangles) both inconclusive. Tiny controls passed.
  Lex constraints order interchangeable rectangle labels; they do not
  require a geometric symmetry of the cover. No impossibility claim.
- Corpus scan at e921bcb9d62554aae3ad95f6b435a015780d5f8c:
  29327 value files, 8314 extracted facts, 21165 unrecognized shapes.
  Nineteen rows had restriction/dual matches; none closed a bound.
  This is an extractor-limited census, not a proof no matches exist.

## Reproduction
Run in this directory, with Python 3, C compiler, and the Viche checkout.
The bounded experiments use PySAT for the SAT-specific scripts.
For source generation, set PYTHONPATH to the Viche root.
```sh
cc -O3 -Wall -Wextra -Werror binary_live.c -o binary_live
cc -O3 -Wall -Wextra -Werror paid-order.c -o paid-order
cc -O3 -Wall -Wextra -Werror paid-original.c -o paid-original
cc -O3 -Wall -Wextra -Werror pair_tree.c -o pair_tree
python3 paid-test-order.py
python3 decomp.py
python3 plan_residual.py
python3 paid_bench.py
python3 exact_followup.py
python3 compact.py
python3 verify_compact.py
```
The hex banks are data, not executable objects. Run compact.py to
regenerate them. Timing and budget-sensitive results can vary. The
catalogue snapshot is immutable observed input, not current availability.
transfer.py is a host-only read-only corpus experiment. The captured
SAT and draft metadata are preserved for comparison, not to waive
current lease, review, or kernel checks.

## Provenance
This directory carries the minimal earlier native research support and
Lean source fragments to reproduce the experiment independently of the
pending general-exact-residual branch. The gate-elimination Lean
scaffold and inversion fragment derive from the same upstream material
as that research; upstream license is included. The paid-original.c
baseline is the existing town live_signal paid-search.c. New search
techniques, packing, closure checker, decomposition, and goal-directed
planning are research-only and require independent review before reuse
in production.
