# Paid-NOT zero-slack read-once synthesis — 2026-12-04

Research-only. No production allocator, publication path, lease, checker or
standing is changed by this delivery. Numerical search is not a Lean receipt.

## Exact scope and method

For a genuinely live set of n distinct proper signals, a binary-gate budget
of n-1 permits only a tree if every signal must be used: each binary gate
must reduce the live count by exactly one, and every unary gate replaces
its operand. Unary NOTs have a separate counted budget. This is the
zero-slack premise already used in matrix_paid36/paid36-mask.c. It does NOT
assert that an arbitrary collection of n available wires must all be used.
A shortest live-cone search must justify that premise; do not apply the
guard to arbitrary available-wire states or positive-slack states.

The independent tree problem is exact on a finite care domain P,Q:
* A leaf evaluates to its signal.
* A root NOT swaps P,Q and consumes one NOT.
* A root AND or OR partitions the leaves into disjoint nonempty subsets.
  Enumerate all possible values of the smaller subtree, retaining the
  minimum NOT count for each value. For OR, the left subtree must reject
  all Q, and the right must accept P not covered by the left. AND is dual.
  Recursion uses the remaining NOT budget.
* In the optimized variant, projected-signature equality (general case)
  and directional separation (monotone case) give necessary per-child
  coverage. These checks cannot authorize a positive answer.
* The C version retains fully compared values and a bounded work counter.
  The compressed version additionally collapses identical care-row
  signatures, and caches completed answers by the exact positive and
  negative signature sets. Oppositely labelled identical signatures are
  impossible. Row order and duplicate same-label rows cannot change a
  formula's feasibility. Cache collisions are compared exactly.
* Limits, allocation failure and timeout are UNKNOWN, not exclusions.

The Python implementation emits independently replayed tree witnesses.
The C implementation decides only existence and is an experimental prune
when it returns a completed negative answer. No production change is
proposed.

## Captured evidence

The sample-state instrumentation captured 522 unique zero-slack states
that passed the existing partition obstruction while screening 6x6 mask
5739452190 at budget 13 and at most one NOT. The parent search hit its
1,000,001-node limit; no whole-target exclusion is claimed. Samples are
intentionally selected from this search, not an unbiased population.

| Implementation | Completed negatives | Unknown |
|---|---:|---:|
| Baseline Python exact | 342 | 180 |
| Python care coverage | 449 | 73 |
| Native exact | 487 | 35 |
| Native compressed profile | 487 | 35 |

The Python versions each passed 1,800 independent exhaustive ordered-tree
controls with random correlated signals and 0, 1, or 2 NOTs. Native and
compressed versions passed the same controls. The native integration
passed 2,493 forward-enumeration controls and 1,470 support-mask controls
with the experimental guard enabled from three signals. The completed
sample answers agree. Different work caps and implementation costs mean
these completion counts are not an equal-time speed comparison.

The experimental copies of the previous engine use mode 4 to enable the
guard; mode 3 is baseline. All completed full-search results agree.
For the 5x5 core 23283614 at total budget 10, baseline visited 52,151
nodes and the larger guard visited 9,519 (compressed: 9,492). The larger
guard was slower in wall time on this run. Other runs are mixed. The full
6x6 budget-13 screen still hit its cap. The 5x5 budget-11 screen remains
unresolved. The guard is more promising for state-count/certificate-size
reduction than for universal runtime speed. No claim of a new global
lower bound or certificate compression ratio without a formal checker.

## Reproduce

Run in a disposable working copy on billy-dev; do not overwrite the
archived inputs and results.

    python3 read_once_exact.py --test
    python3 read_once_fast.py --test
    cc -O3 -Wall -Wextra -Werror ro_cli.c -o ro_cli
    cc -O3 -Wall -Wextra -Werror ro_profile_cli.c -o ro_profile_cli
    python3 native_controls.py
    python3 profile_controls.py
    cc -O3 -Wall -Wextra -Werror paid36-ro.c -o paid36-ro
    cc -O3 -Wall -Wextra -Werror paid36-profile.c -o paid36-profile
    RO_MIN_N=3 python3 mask_controls.py
    RO_MIN_N=3 python3 profile_mask_controls.py
    RO_MIN_N=3 PAID36_BINARY=./paid36-ro PAID36_PRUNE=4 python3 controls.py
    RO_MIN_N=3 PAID36_BINARY=./paid36-profile PAID36_PRUNE=4 python3 controls.py
    python3 bench_ro.py
    python3 bench_profile.py

To recapture states:

    cc -O3 sample_states.c -o sample_states
    printf '6 6 13 1000000 5739452190 1 3 4095\n' | ./sample_states > sample-result.log 2> sample-states.log
    python3 read_once_exact.py --samples sample-states.log --cap 400000 --seconds .5
    python3 read_once_fast.py --samples sample-states.log --cap 800000 --seconds .5

The C search copies inherit the existing matrix_paid36/paid36-mask.c
implementation and its licensing. The controls and support-mask controls
are copied from the same directory with the executable/mode changed.

## Graph target correction

graph-transfer-audit.json records direct scalar replay of the actual
24-gate L-meta-9815 near-witness on all 16,384 rows. It computes 18 edges
of a 19-edge target, with 47 false negatives for that problem. Against the
21-edge L-meta-9753 target it misses (0,7), (2,12), (3,11) and produces
149 false negatives. The four cross-target knowledge findings were linked
to the corrective obstruction 1cb413fd9381ecdb2375f924f5ef3a86.
Do not reuse the 47-row error mask on the 21-edge problem.

The next step is a formal zero-slack tree theorem and a kernel-checkable
closure encoding, then evidence that reduced state counts produce smaller
verified certificates. The current research is not an automatic route.

## Additional constructive screen

L-lib-16546, target 18446743181958556208, bound 11: the existing disjoint
decomposition solver (75-second budget, beam 8) produced no qualifying
circuit. Literal factoring enumerated irredundant prime covers for both
polarities (1 positive cover, 2 negative covers), then tried randomized
algebraic divisions and optimized phase assignments. 12,501 distinct
expressions, 108 phase tests; no qualifying circuit. These are failed
bounded constructive searches, not an impossibility result.

To reproduce the latter, set PYTHONPATH to the Viche root and adjacent
npn_care_dec4 directory and run python3 literal_factor.py.
