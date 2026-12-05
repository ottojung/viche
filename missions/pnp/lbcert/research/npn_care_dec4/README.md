# Six-input constructive research, 2026-12-04

Read-only experiments on billy-dev. This directory is not a generator and does
not change the allocator, lease state, checker, or proof publication policy.
No result in this directory is a kernel proof or receipt.

## Methods and observed outcomes

- npn.py: identify signed-input-permutation/output-complement equivalence using
  cofactor weights and influence invariants, then exhaustively optimize phase
  assignment of the live binary DAG. Independent all-row replay is mandatory.
  The pinned mirror was 7d01f949d83af40b0631a8169ffb1402d5fe7430.
  6,341 selected meta proof files scanned, 5,122 unique replayable circuit
  structures including static library entries, 33 targets, no matches.
- npn-lib.py: scan 4,542 selected library files at the same revision. On the
  enlarged advisory cohort of 255, no matches; the 1,448 audited structures
  came from the existing library (no additional extractable literal
  six-input circuits in this scanned subset). Do not confuse catalog offers
  with verified lease availability or points.
- decomp.py: residual-class compression of disjoint supports with one- and
  two-bit summaries, shared subexpression DAG and Shannon fallback.
  29 live targets, no gate-bound witnesses. Randomized semantic tests passed.
- care.c / care2.c: exact observable care-mask gate resynthesis with stochastic
  exploration; second version adds exact two-gate repair. Both found 15/15
  generated controls, but 0/33 on the harder current cohort, with 10/33 within
  one truth-table row and another 14/33 within two rows in each run.
  Controls may have dead gates or small essential support; not a realistic
  competitive hit-rate estimate.
- free.py: bounded free-complement binary search using the existing
  general_exact/binary_live.c followed by phase assignment. 12 targets, no
  witnesses. A capped search is not an exact lower bound.
- sat-repair.py: exact local circuit edit-radius SAT encoding, incremental
  counterexample rows, and independent full truth-table replay. 20/20
  known one-edit controls repaired. UNSAT is limited to the chosen radius
  and restricted circuit topology/encoding, never a general circuit bound.
  Timeout is inconclusive. All 33 targets were attempted; no exact witness.
  See the recorded results for radius-specific outcomes.

The current constructive bottleneck is genuine synthesis, not just library
lookup or namespace routing. Further work should use realistic held-out
known-optimum 11/12-gate functions with full essential support, compare exact
decomposition or SAT search against the existing engines under equal budgets,
and only promote a generator after meaningful verified yield. Do not start
300-second retries on every new offer without such evidence.

## Reproduce

From this directory on billy-dev, set PYTHONPATH to the Viche checkout.
The NPN and decomposition scans use the live read-only cache paths and
therefore select a different cohort if rerun later; archived JSON captures
the actual inputs and outcomes. The NPN scans filter source containing Cyrillic text
before extraction. No network or Lean invocation is necessary.

    python3 npn-control.py
    python3 decomp.py --test
    cc -O3 care.c -o care -lm
    cc -O3 care2.c -o care2 -lm
    python3 care.py --control
    python3 care2.py --control
    python3 sat-repair.py --control
    cc -O3 ../general_exact/binary_live.c -o binary_live
    python3 npn.py
    python3 npn-lib.py
    python3 decomp.py
    python3 care.py
    python3 care2.py
    python3 free.py
    python3 sat-repair.py

PySAT with Glucose 4.2 is required for SAT repair. Do not run all live scans
concurrently on a resource-constrained production host. Run in a disposable
copy if preserving the archived outputs. The new methods are intentionally
not in automatic scheduling.
