# Replayed microcircuits for monotone synthesis

Research, not kernel receipts. Complete full-support permutation census of
positive Boolean functions of one through five inputs: 1, 2, 5, 20, 180
classes (208 total; 7,020 labelled functions). Every circuit uses only AND
and OR, and is independently replayed on all rows. The complete binary
screen in binary-audit.json excludes circuits with one fewer binary gate
even with free complementation in all 207 nontrivial classes. The last
class is one input, zero gates. Numerical results do not authorize a
formal lower bound or submission; emitted residual candidates still use
the existing Lean proof obligations.

Search uses exact live-signal sets, full directional separation for
monotone constructive search, and exact-key memoization (no hash-only
cache decisions). The independent binary screen uses full truth tables
and free complementation. All 1,524 three-input binary comparisons to
independent forward enumeration passed. Search caps return refusal, not
nonexistence. The constructive circuits in witnesses.json were generated
independently using factoring, local rewrites and search.c, not copied
from any external catalogue. orbits.json is derived from these circuits
and the exact input permutations. The smoke test checks every supported
labelled truth table and its alternatives.

## External comparison

Blair Seidler, "Minimal Circuits for Boolean Functions of Few Variables"
(2022), https://sites.math.rutgers.edu/~bas312/Research/slp/slp.html .
The positive five-variable catalog uses AND/OR only. We replayed its
180 full-support witnesses against its literal true points, checked the
reverse bit-order convention and exact permutations, and independently
replayed our witnesses mapped back to the same literal points. The
19 strict improvements are in reference-comparison.json (own circuits,
source SHA256, original function numbers and derived sizes; no external
gate list copied). One example: catalog function 66391, 7 gates reported,
6-gate independently generated witness. No claim of novelty beyond this
specific comparison; no external result is a Lean proof.

## Larger synthesis benchmarks

Recursive cofactor interpolation now uses the small library as an
additional constructive portfolio, preserving ordinary factoring and
the prior interval method. Cold library load about 0.10s on billy-dev.
No automatic posting or lease acquisition change.

* 129 historical prior near-misses, excluding earlier SAT/window successes:
  8 additional static candidates (7 width-six, 1 width-seven), median
  warm microcircuit synthesis 0.016s.
* Same 0.8-second witness budget, before/after ordinary residual helper:
  811 historical rows, 403 with genuinely improved residual floor.
  Six-input values 77→86 of 197; seven-input values 46→47 of 56;
  seven-input monotone equivalence 99→101 of 150. Total 222→234,
  12 gained and zero lost; every newly matching route emitted static
  source. These cohorts overlap; do not add both counts as unique IDs.
* Historical six-input values and equivalence statements use synthetic
  packet metadata where the original immutable desk packet was absent.

## Reproduce

From repository root:
```sh
D=missions/pnp/lbcert/research/microcircuits
cc -O3 -Wall -Wextra -Werror "$D/search.c" -o /tmp/micro-mono
cc -O3 -Wall -Wextra -Werror "$D/binary_screen.c" -o /tmp/micro-binary
python3 -m missions.pnp.lbcert.research.microcircuits.reproduce /tmp/micro-mono /tmp/micro-binary /tmp/micro-audit.json --workers 2 --rebuild
python3 tests/pnp-microcircuits.py
```
The exact witness sizes are search targets for the reproduction run, not
asserted lower bounds. Review numeric audit and constructive replay
separately; kernel verification remains mandatory for proof receipts.
