# Algebraic weakening and full-palette resolution DAG optimization

Research only. This directory does not bind a lease, alter the production
publisher, or claim leaderboard credit.

## Algebraic certificates

An equation in a linear clause is represented by a signed, nonzero bit mask.
Falsifying the clause means satisfying a system of affine equations over
GF(2). To certify weakening C -> D, show that every falsifying equation of C
is a sum of falsifying equations of D, or that D's falsifying system implies
0 = 1. This is sufficient for weakening; the Gaussian constructor obtains
such combinations by elimination. The Lean checker verifies each supplied
combination rather than trusting the constructor. The separate scalar oracle
enumerates assignments.

- AffineWeak.lean: generic weakening soundness.
- AffineCheck.lean: newest-first proof checker and soundness for the actual
  upstream IsLinDerivation definition, including original BPHP axioms.
- AffineControl.lean / affine-witness.json: 350-line complete refutation,
  including 143 affine weakenings (588 supplied XOR rows).
- DagControl.lean / dag-affine.json / dag-best.json: 153-line complete
  ordinary-resolution refutation, found by the full-palette optimizer.
- affine_dpll.py, gauss_cert.py, emit_lean.py: search, independent replay,
  certificate construction and Lean source emission.
- weak_bench.py, weak-bench-20.json: deterministic sample of 20 actual
  weakenings. User CPU seconds: algebra 4.253, enumeration 8.096; wall
  seconds 5.353 and 8.619. Both checks passed. Small local benchmark, not a
  general asymptotic or speed claim.
- dag_opt.py: stochastic immutable derivation-cone selection over all
  1,681 clauses and 54,950 resolvent edges of the existing symmetry palette.
  Every result is independently replayed. dag_sat.py: experimental SAT
  optimizer, with lazy cycle cuts and an explicitly finite search space.
- public156.json: prior control copied from weighted_mixed_dec3/bphp,
  derived from upstream public proof; its source provenance is unchanged.

## Reproduction

From this directory, with Python 3 and PySAT for the DAG tools:

    python3 gauss_cert.py --test
    python3 affine_dpll.py --test
    python3 emit_lean.py affine-witness.json AffineControl.lean
    python3 dag_opt.py 300
    python3 dag_sat.py 240 153

Use a Lean 4.36 environment containing the upstream PEqualNP definitions
and Mathlib (the existing seed cache is sufficient), and include this
directory in LEAN_PATH. Run:

    lean -o AffineWeak.olean AffineWeak.lean
    lean -o AffineCheck.olean AffineCheck.lean
    lean AffineControl.lean
    lean DagControl.lean

Both refutations were checked locally by Lean on billy-dev, using kernel
decisions and no added axioms (only propext, Classical.choice, Quot.sound).
The source of the upstream proof-checker structure is Apache-2.0 upstream
L_pcx_183, revision 7d01f949d83af40b0631a8169ffb1402d5fe7430; the new
weakening mechanism is independently formalized here.

The initial parity-DPLL search completed 1,661 trials without improving
156 lines. The 153-line result improves the prior public control by three
lines, but does not meet the held 127-line target. This is a locally checked
research control, not a managed exact-assignment receipt. No unrestricted
lower bound follows from any finite-palette solver outcome.
