# One-NOT restricted matrix exclusions, December 3, 2026

Research only: these are native numerical results, not Lean proof receipts or
authorization to submit. No production generator, router, scheduler or lease
changes. The native engine and core census are derived from matrix_paid36 and
gct_matrix_dec2. Prior checked upper witnesses are recorded with source hashes.

## New results
- 11708219482 (L-meta-124898): all 49 admissible support masks excluded
  at budget 13; lower 14. Monotone upper 16 from V_meta_124384__k16.
  At budget 14, 14 masks remain after square and rectangular attempts;
  at 15, 47 remain.
- 18609705132 (L-meta-124957): all 56 masks excluded at budget 13;
  the last support 3007 is excluded by restricting to a 4x5 matrix
  (301494, allowed 367, budget 10). 274765 states, 698386 hits,
  405733 prunes. Lower 14, checked monotone upper 15 from
  V_meta_124565__k15. At budget 14, 21 masks remain after square screens.
  Direct fixed-root attempt at budget 13 for support 3007 timed out;
  the rectangular result, not that timeout, completes the exclusion.

Support partition arithmetic and restriction budget/allowed-mask identities
were independently recomputed over all 4095 nonempty support masks for
the completed thresholds. Timeouts and node limits never exclude a mask.

## Partition optimization
The bit-parallel partition routine preserves the original guard, including
the global choice of which side has the NOT. 89958 randomized comparisons
agreed (79180 blocked). 18 actual search comparisons agree in decision and
search counters when both complete. Runtime is mixed, so there is no general
speedup claim or recommendation to replace the production engine.

## Resolution and other negative experiments
Prior ordinary PHP5/4 solver reconstruction: 2259 trials, best 212 lines,
worse than the checked 157-line proof; local Hall-DAG search 158162 trials,
best 157. PHP4/3 best 58. Current acyclic ordered palette: 749 clauses,
1298 edges for PHP5/4, no shorter proof in that finite palette; 192 clauses,
295 edges for PHP4/3, no shorter proof. This is NOT an unrestricted
resolution lower bound, nor a Res(XOR) lower bound. Two previously released
matrix targets (1894317730, 8400896020) have 15-gate monotone witnesses
replayed on all 36 promised inputs; paid resynthesis did not improve them.

## Reproduction
Use Python 3 and a C11 compiler, from this directory. Resolution experiments
also require python-sat. Commands write result JSON in the current directory;
use a scratch copy if retaining the recorded data. Example:
```sh
cc -O3 -std=c11 -Wall -Wextra -Werror paid36-mask.c -o paid36-mask
cc -O3 -std=c11 -Wall -Wextra -Werror paid36-root.c -o paid36-root
cc -O3 -std=c11 -Wall -Wextra -Werror paid36-fast.c -o paid36-fast
cc -O3 -std=c11 -Wall -Wextra -Werror partition_control.c -o partition_control
./partition_control
python3 conditional.py 11708219482 1 13
python3 conditional.py 18609705132 1 13
python3 rectangular.py 18609705132 13
python3 benchmark_partition.py
python3 fixed_root.py 18609705132 13 3007 180
```
The 4x4 core tables are copies of existing native research outputs.
The resolution scripts use the repository's phpcert witnesses.
Do not mistake a bounded native exclusion for kernel verification.

## Separate maintenance prototype
loose_pack.py is a manual research prototype, not scheduled maintenance.
Its default operation is dry-run. The isolated test creates and verifies a
temporary bare repo, including unreachable objects. All 40 blobs were still
readable after packing and removal of redundant loose copies (allocated
163840 -> 8192 bytes for selected objects). Live attempts deferred or were
busy; no live savings claimed. Retains mirror lock, freshness, writer and
free-space guards, verifies exact membership, checks refs/worktrees, and
uses Git prune-packed only after verified installation. Full mirror repack
reached its 900-second deadline; no successful full repack claimed.
Run the isolated test with PYTHONPATH pointing at the repository root.
Do not automate live application without independent review.
