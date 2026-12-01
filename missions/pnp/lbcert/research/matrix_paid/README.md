# Exact paid-gate screen for one-hot matrix values (2026-12-01)

Research only. No automated routing, acquisition, proof-of qualification,
stock mutation or publication. Numerical exclusions and static-valid
sources are NOT kernel-checked receipts.

The snapshot has 251 exact 5-by-5 matrix value packets, captured around
16:54 UTC. Only immutable statement/value/import metadata is retained.
Inputs are ten free one-hot selectors, and correctness is required on
the 25 promised rows. AND/OR/NOT are paid, constants are paid (or
invalid output is false), and ReadsBack restricts gate inputs to earlier
wires. For nonconstant targets, eliminating constant and identical
semantic wires is safe in the relaxed unrestricted-fanin-two lower
model; the public proof below formalizes this elimination.

## Computational methods

* The structural floor is 10 minus the largest repeated row class,
  minus the largest repeated column class, minus one. Any two distinct
  row patterns require at least one of their two selectors to be read;
  all unread rows must therefore be identical, and similarly columns.
  A connected binary circuit with L distinct essential input wires
  requires at least L-1 binary gates.
* matrix_live.c searches live semantic signal sets with an exact-key
  memo table, forgetting operands at last use. Mode 1 permits free
  complements (a lower-bound relaxation); mode 0 counts unary NOTs.
  A state must separate every positive and negative promised row.
  Mixed equivalence classes of the remaining signals are computed once
  per operand-retention choice; the replacement must separate each.
* matrix_paid.c separates the remaining binary and unary budgets.
  When no NOT remains, each positive-negative pair must be separated
  in the positive direction. The binary budget alone limits live
  cardinality. The search tries all budget splits at total K, allowing
  unused budget, and all distinguishing initial support subsets.
  Exact memo keys include both budgets and the entire sorted live set.
  A found path is independently replayed on all 25 rows.
* matrix_tree.c follows the nonmemoized public Lean search, including
  separate binary/unary budgets, directional separation and explicit
  selected positive/negative pairs. It visits all budget splits <=K.
  Only none denotes exhaustive exclusion; cap/timeout is unknown.
* matrix_formula.c enumerates distinct truth tables by minimal
  *formula* cost, retaining one expression per table. The formula
  table is independent of circuit sharing; it is an upper-bound
  construction method only, not a circuit lower bound.
* project_paid.c/project_tree.c/project.py explore a sampled subset
  of the promised rows. In the eight-gate control, 11 rows suffice
  numerically but increase the nonmemoized calls to 3,176,008
  from 42,851 on 25 rows. A smaller projection need not be cheaper.
  The 10-gate target projection timed out on its full-row control.
* pair_tree.c/optimize_pairs.py sample invalid live states and greedily
  order pairs by their coverage of sampled failures. Every reordered
  or reduced pair list must pass a separate complete exclusion.
  On six candidates, aggregate wire checks decreased from 14,445,268
  to 9,408,392 (34.87%). No actual Lean runtime was measured.

## Results

251 baseline cases, 205 formula constructions found through complete
levels 0..11 and part of level 12; the 480-second run stopped in level 12.
Independent scalar evaluation checked all formulas, and 112 improved
or supplied a witness absent from the bounded baseline.

First live search: 75 stratified cases (25 per structural-floor class);
all raised the structural floor, 3 exact numerical values.
The 72 first-stage nonmatches were then screened by the stronger paid
search: 31 matching numeric upper/lower bounds (4 at 8, 21 at 9, 6 at 10),
41 unresolved. Total 34 distinct exact numerical values. This is a
selected cohort, not a success-rate estimate for all 251 packets.
L-meta-123634: 10-gate circuit; numerical exclusion of nine gates at
53,291 memo states, but both nonmemoized screens exceed 20M calls.
No static source for that target yet.

28 of the 34 exact numerical values were independently reproduced by
the nonmemoized tree and emitted as exact, static-valid Lean source:
2 at k=7, 4 at k=8, 22 at k=9. Eight have <=200,000 untrusted tree-call
proxy; the other 20 may be too expensive in the kernel. All 28 still
require managed verification. No new credit is asserted.

Independent forward enumeration checked 2,392 screen decisions across
2x2, 2x3 and 70 selected 3x3 targets and budgets, including free
complement and counted-gate models. The four additional test groups
replay 250 saved circuit witnesses, 205 formulas, all 28 static
candidates and malformed-packet refusal paths.

## Proof template and source provenance

matrix-template.lean adapts public, Apache-2.0 L-meta-29738 (which itself
credits L-meta-20800, Maxime Wolf), exact upstream revision
a51f8ad175e24c3fc413ee0c991f55fc0ccc1f23, source SHA256
b1edf7c204d4634354bd3bf65b71909696971ceb574553ad4939621374ab5425.
Changes: 4x4 -> 5x5, 16-bit -> 25-bit tables, 8 -> 10 inputs,
arbitrary certified separating pair list instead of full mkPairs mask,
namespace scoped to target, helper theorems renamed lemmas.
The emitter hash-pins the adapted bytes. The existing Reach proof
extracts proper live signals from arbitrary counted circuits and its
search completeness proof discharges every lower-bound exclusion by
decide +kernel; the concrete witness is independently checked and
ReadsBack is discharged on the literal circuit. No new imports beyond
the packet's permitted Defs. No trusted Python exclusion is imported.

## Reproduce

Work in a writable copy of this directory, with PYTHONPATH set to the
repository root. Python, a C compiler and existing town modules required.
For every C file, compile using cc -O3 -Wall -Wextra -Werror FILE.c -o FILE.
The recover.py script expects matrix_witness (compile matrix_live.c to
that filename too). Formula input is count then target masks, one line
or whitespace-separated. For matrix_formula.c run:
    ./matrix_formula 12 480 <formula-input.txt >formula-results.txt
    python3 live_bench.py
    python3 recover.py
    python3 paid_bench.py
    python3 controls.py
    python3 test_evidence.py
    python3 emit_matrix.py tree-paid.json matrix-input.json /tmp/paid-sources

Recorded tree-extra.json covers later and first-stage successes;
optimized-pairs.json holds selected order experiments. The full tree
can be reproduced with tree_bench.item on each exact witness record.
For formula levels and bounded searches, wall-clock time can affect
results. Use output paths in a scratch directory, not tracked data.

Only use any generated source in a valid assigned workspace with the
exact acquired packet. Neither the numerical screens nor the source
validator authorizes binding or publication.
