# Filled projection: formal-source prototype and 5x5 refinement

Research only; not a managed Lean receipt. The projection bridge and
exact-value source generator are unelaborated. Do not submit them as
verified or bind values on the basis of a numerical exclusion alone.

The proof model projects a 36-bit signal onto 16 selected matrix cells
and fills the other 20 positions by repeating a chosen selected cell.
This is an injective embedding of the restricted signal and preserves
AND, OR, zero and one. Thus the projected proper-signal Reach model
can use the existing 36-bit finite-search completeness lemma.

The proposed induction invariant is: from Reach target b 0 S,
extract Reach (project target) b' 0 T with T contained in the
projected nonconstant signals and b' + constantCount S <= b.
If a projected gate contributes a fresh proper signal, both
operands project to distinct proper signals, and the live constant
count cannot decrease. Otherwise the projected computation can
skip that gate, with the count decreasing by at most one.
The selected positive/negative pairs force every deleted mandatory
selector into the original initial support, so the constant count
is at least the number of such selectors. projected-exclusion.lean
connects this invariant to the explicit core exclusion.

Cost-aware nonmemoized core search completed for 2 of 11 candidates
with the chosen caps, both at k13: 124297 and 124290. Their 4x4
core lower bound is 9, with 4 deleted mandatory selectors. The
screen visited 2,236,085 calls in each case; actual kernel cost is
unknown. The exact-packet source emitter creates 53,911 and 53,906
byte sources, with separate checks per core gate budget. The other
nine targets remain numerical only. Source files can be reproduced
by running python3 emit_project.py in a writable copy of this folder
with PYTHONPATH set to the Viche root. The exact source hashes
are in projected-manifest.json.

A second refinement, five_core.py, chooses a 5x5 core and excludes
the budget just below the saved full witness, accounting for deleted
mandatory selectors. Six of 20 selected one-gate near misses close
numerically: 124192 (13), 124107, 124096, 124203, 124173 and
124189 (14 each). Together with the earlier 11 this gives 17 distinct
matching numerical values. None is a new earned point or proof receipt.

The source proof prototype needs managed elaboration and kernel
verification. Start with an assigned exact target and a small
projection control, fix any lemma elaboration problems, and measure
real verification cost before widening use. No automated routing.

test_projection.py checks source digest reproducibility and refusal
paths, 4000 random filled-projection homomorphism comparisons
(AND and OR separately, plus constants), a randomized finite-state
constant-count invariant, and all six new numerical transfer records.
