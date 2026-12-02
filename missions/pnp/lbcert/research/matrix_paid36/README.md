# Paid-NOT rectangular-core numerical research (2026-12-02)

Research-only. No managed Lean receipt, value binding, desk action, or automatic
publication. All results are native numerical evidence; timeouts and node caps
are UNKNOWN. No production search is changed by this delivery.

## Why this matters

The live frontier contains 240 one-NOT and 187 unrestricted 6x6 literal value
packets in the snapshot. A complete numerical 4x4 matrix orbit library permits
cheap reuse of lower bounds across this large family. Row/column relabeling and
transposition preserve the gate basis and count.

## Model and necessary conditions

A circuit is an acyclic AND/OR/NOT circuit computing the table on the row and
column one-hot inputs, all gates counted. Ignore the disconnected gates. For a
nonconstant function, constants and semantically duplicate live signals can be
eliminated by substitution, without increasing the gate count. A connected
output cone with s distinct input signals has at least s-1 binary gates:
the underlying graph has at least vertices-1 edges, while each unary vertex
has at most one incoming edge and each binary vertex at most two. If at least
one NOT is used, the total count is at least s.

A support S is possible only if omitted rows all have identical entire row
signatures, and omitted columns all have identical entire column signatures.
Conversely this is sufficient for consistency on the selected signals:
two cells have the same projected one-hot signature exactly when both their
row and column signatures on the selected inputs coincide. This is a necessary
support condition for any actual circuit, not a claim of cheap synthesis.

Restrict to a nonconstant submatrix, set deleted selectors to zero, and
constant-propagate AND, OR and NOT. In the topological live-wire
accounting (all vertices initially in the output cone), each deleted input
contributes a constant; no constant remains in the final output. A discarded
gate decreases the number of live constant signals by at most one: binary
constant-to-constant replaces at most two constants by one, mixed constant
and variable may simplify by eliminating one constant, unary NOT on a
constant replaces one by one, and unused constants can be charged at their
last consuming discarded gate. For shared DAGs use last-use counts.
Thus restriction saves at least the number of deleted input selectors
actually used in the original output cone, and does not add NOT gates.
This is an argument to formalize, not a Lean theorem. Random DAG restriction
controls independently test the inequality, including shared wires and NOT.

For each possible support S and submatrix R, if LB(R) is a sound numerical
lower bound, total size is at least LB(R)+|S outside R|. Take the maximum
over R, then the minimum over S. For monotone circuits, the necessary
directional selectors from the existing matrix_core_elimination research
give a separate stronger bound. Combine monotone and NOT-using branches by
minimum, never maximum. Support-conditioned searches additionally restrict
the available row/column inputs in each submatrix, making exclusions more
specific; they still permit all subsets of those allowed inputs.

## Native engine

Extends matrix_paid/matrix_paid.c to 36-bit tables, explicit NOT cap and
zero-slack read-once partition obstruction from matrix_held_partition.
In a zero-slack live state with n signals and n-1 binary gates remaining,
every binary gate must consume both last-use operands; every unary gate
must replace its operand. Remaining computation is a read-once tree.

v1 uses arbitrary signed leaves as a relaxation when any NOT remains.
v2 distinguishes a sole remaining NOT: for a binary root at least one
child is monotone in its current input signals; or the root is NOT and
the complement is monotone. Necessary separation conditions exclude
impossible bipartitions. v3 aggregates directional critical pairs and
moves full-key memo lookup earlier. v4 adds the single-NOT comparability
obstruction: if positive p <= negative q coordinatewise on current
signals, the sole NOT input g must satisfy g(p)=0 and g(q)=1; if any
forced one signature is <= a forced zero signature, no such monotone g
exists. A NOT transition may only negate a signal satisfying these forced
values. The mask variant limits the initial input set to an allowed mask.

Memoization checks complete state keys, never treats collisions as exclusions.
The implementation is a numerical search, not a trusted checker. No claim
that later pruning is faster on every case; wall timings depend on load.

## Reproduction

From this directory in a scratch worktree:
```
cp ../matrix_core_elimination/core-complete.json mono-core.json
for f in paid36 paid36-v2 paid36-v3 paid36-v4 paid36-mask; do
  cc -O3 -Wall -Wextra "$f.c" -o "$f"
done
python3 controls.py
PAID36_BINARY=./paid36-v4 PAID36_PRUNE=3 python3 controls.py
python3 mask_controls.py
python3 test_evidence.py
# Optional expensive experiments (copy data before regenerating):
python3 transfer.py
python3 carecover.py
python3 restriction_controls.py
python3 focus5.py 6852223361 1
python3 conditional.py 6852223361 1 13
```
No network required. Censuses resume from existing result files; remove the
copy of core-N.json in a scratch directory to recompute from scratch.
Census uses 15 as the unrestricted NOT cap because all known monotone uppers
are <=15. Source files use the same underlying model as prior matrix research.
The exact source snapshots, results and independent witness checks are
included. Search budgets are intentionally bounded; machine load may change
which cases finish.

## Initial measurements

- All 2493 small independent forward-enumeration controls agreed for each
  of v1, v2, v3 and v4. Additional allowed-input tests: 1470 agreements.
- 190 nonconstant 4x4 orbits; initial one-NOT/unrestricted census each has
  189 equal numerical bounds; 108/109 respectively improve the monotone upper.
- Orbit 13740 initially had [8,11]; v4 subsequently excluded budgets 8 and 9
  in both models, leaving [10,11]. Budget 10 one-NOT timed out.
- All 427 snapshot targets improve their structural-only floor (240 one-NOT,
  187 unrestricted). Initial focus table 6852223361 floor 12, monotone branch
  floor 13, and 15985091105 floor 13, monotone branch floor 14.
- The care-constrained constructive method improved 37 of 240 one-NOT
  circuit uppers against its own baseline. All 240 witnesses replay.
  None of these met the initial transferred floor.
- A bounded 5x5 follow-up on the one-NOT focus did not raise the overall
  floor. Support-conditioned 4x4 trials exclude some candidate supports
  at budget 13: 45 out of 56 support masks eliminated, leaving 11. This is not a complete proof.
- 510 exhaustive 3x3 support characterizations agreed with direct projected
  signature checks. Random restriction test: 4055 nonconstant restrictions
  (3138 with NOT in original DAG), plus 40,275 restrictions of constructed witnesses, no violation.

The primary next step is formalize restriction with counted unary gates and
support quantification in a lease-bound workspace. Native exclusions must
then be verified with the proper formal proof/certificate machinery.
