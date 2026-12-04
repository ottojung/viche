# Core elimination for monotone one-hot matrix circuits

Research, not automated qualification or a managed Lean receipt.
All lower bounds below are numerical, and the transfer theorem has not
been formalized in Lean. No manual binding or publication.

## Complete 4-by-4 catalogue

The 65,534 nonconstant tables fall into 190 orbits under independent
row and column permutations and transposition. core_library.py builds
the full orbit map, then uses mono.c to screen the representative at
successive gate budgets. mono.c explores distinct proper truth-table
signals, their binary gate combinations and all operand-retention
choices. Exact memo keys contain budget and sorted live set. A
positive/negative pair must be separated in the positive direction.
A connected output cone with n distinct live signals needs at least
n-1 binary gates. Constants, copies and duplicate semantic wires
can be eliminated for a nonconstant target.

All 190 representatives have matching numerical bounds and
constructive witnesses in core-complete.json. A bounded search that
exits with a limit or timeout is never an exclusion. The six 11-gate representatives are 6078, 13726, 13740, 14285, 14302, 31710. The 10/11 budget continuation used
a 1.2M state cap and 35-second process limit.

## Transfer lemma (mathematical proof, not yet mechanized)

Let A be a nonconstant binary matrix on one-hot rows and columns,
and let A' be a nonconstant rectangular submatrix. A circuit is
monotone, with AND/OR gates of fan-in at most two.

A row selector i is mandatory if there exists a column j with
A(i,j)=1 and some row i' with A(i',j)=0. The positive input and
negative input differ only in those row selectors, and without i
the positive input is coordinatewise <= the negative input on the
output dependency cone. Monotonicity would contradict the answers.
The column condition is symmetric. Thus every mandatory selector
appears in the output cone.

Let d be the number of mandatory row and column selectors deleted by
the restriction. First discard all gates outside the output cone.
Set deleted selectors to zero and propagate constants, simplify
identity gates, and compact the restricted circuit. The following
live-wire argument shows that at least d gates can be eliminated.

Consider the original output cone in topological evaluation order.
Start with the distinct inputs used by that cone, retain a wire
until its last use, and keep the output through the end. Classify
a wire as constant if it becomes a syntactic constant under the
restriction and propagation (semantic constant detection is not
required). The count of live constant wires starts at least d and
ends at zero, since the restricted target is nonconstant.
A retained binary gate has two nonconstant operands and a
nonconstant result, so cannot decrease the count. A discarded gate
can decrease the count by at most one: if both distinct operands
are constant, its result is constant, replacing at most two
last-use operands with one constant wire; if just one is constant,
at most one constant live operand can disappear. A unary copy or
nullary constant gate likewise cannot decrease the count by more
than one. Repeated operands count once. All results in the original
cone are live until their last use (including the output). Therefore
the number of discarded gates is at least d. Dropping further dead
gates or redundant copies only improves the saving.

Hence the original minimum is at least the restricted minimum plus
d. This does not assume that all deleted selectors are mandatory,
nor that an arbitrary restriction preserves the same optimum.
It is valid even for circuit sharing, not just formulas.
The proof applies to readback circuits directly. The computational
core lower model is the more permissive unrestricted readback
semantics where a missing wire is false; the finite extraction can
eliminate constants/copies for the nonconstant case.

The transfer code checks every 4x4 submatrix of each 6x6 target:
225 choices per target, using the canonical numerical lower bound
plus the mandatory deleted selector count. Results: all 364 raised
relative to the structural support floor; 150 at least 15, 143 at
least 14, 54 at least 13, 10 at least 12, 6 at least 11, 1 at least
10. Eleven matching numerical constructions observed after the
gate-insertion extension experiment. Do not infer formal validity from
this numerical result. The next task is to mechanize the restriction
lemma or its equivalent on the proper-signal Reach model, and
kernel-check the core lower bounds in the ordinary managed process.

## Critical separating-pair optimization

mono_critical.c precomputes the live-wire mask separating every
positive/negative pair in the current state. Removing at most two
operands can invalidate a pair only if its entire separating mask
consists of those removed operands. Aggregate necessary positive
and negative bits for each singleton and pair of removed wires;
a new signal must contain all required positive bits and none of
the required negative bits. This is exactly the same pruning test
as recomputing directional separation after each retention choice.
956 independent small-matrix forward-enumeration comparisons passed.
Four hard full-size exclusions reproduced the exact state and memo
hit counts; aggregate user CPU time 72.086s -> 34.931s, 51.54% lower.
Wall time on the shared four-core host is not a stable benchmark.
An earlier low-priority run timed out, not a contradiction.

## Evidence and reproduction

All files are research evidence, not a production route. Work in a
writable copy, with PYTHONPATH set to the Viche root. Compile C
sources with cc -O3 -Wall -Wextra -Werror FILE.c -o FILE.
controls.py independently enumerates full forward states on small
matrices and replays found witnesses on scalar rows. restrict.py
constructively simplifies restricted circuits and tests the
gate-saving inequality. core_library.py reconstructs orbit classes
and initial bounded numerical screen; core-complete.json preserves
the deeper continuation. compare.py measures both versions with
the same process conditions. project.py tries arbitrary promise
subsets, but did not improve the selected full 20-cell core.
The full 234-offer bounded scan completed. The independent
restriction implementation passed 2,273 nonconstant random cases
and 34,425 actual nonconstant submatrix restrictions across 153
saved witnesses. lift.py extends 4x4 witnesses by inserting one
new selector gate at an internal wire and redirecting a selected
subset of its consumers. On 35 selected near misses, four strict
upper improvements matched the transferred floor. 214 distinct
full witnesses and 190 core witnesses passed scalar replay. The
five tests in test_evidence.py check the orbit census, transfer
recomputation, all saved witnesses, insertion control, restriction
and rebuilt native controls.

matrix36.lean is an UNELABORATED helper draft derived from the
prior Apache-2.0 L-meta-29738 template (upstream revision
a51f8ad175e24c3fc413ee0c991f55fc0ccc1f23, original source SHA256
b1edf7c204d4634354bd3bf65b71909696971ceb574553ad4939621374ab5425).
It specializes extraction to AND/OR, uses 36-bit tables and twelve
selectors, and intentionally ends before any projected exclusion
theorem. It has no standalone exact-value theorem or Lean receipt.

snapshot.json is the immutable packet cohort, not current desk
availability. Recheck exact packet and availability before any
managed proof attempt.
