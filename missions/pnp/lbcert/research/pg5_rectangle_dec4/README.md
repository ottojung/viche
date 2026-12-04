# PG(2,5) rectangle-cover frontier, 2026-12-04

Research only; no Lean receipt or competition submission. The checked predecessor
L_meta_10006.lean supplies the area and projection inequalities; matrix-rows.json
records its 31 incidence rows from the local upstream mirror.

- rectangle/PROFILE-BOUND.md and profile_verify.py: exact conditional exclusion
  for a maximal 17-rectangle cover with largest area <=50; 5575 profiles,
  combined loss <=27.208781 versus >=28. Run in rectangle/.
- geometry.py / closed_shapes.py: coordinate map and finite anchor enumeration.
  orbit_replay.py independently replays the enumeration in C (requires cc).
  13 disjoint orbits, 738575 masks, 4137 anchored candidates. Remaining largest
  shapes are 4x13, 6x9, 5x11, 7x8, 6x10. All five SAT attempts reached budget;
  none is an exclusion. sat_controls.py compares the exact encoding against
  brute force: 368 agreements (174 UNSAT, 194 SAT). Requires python-sat.
- matrix/: experimental wider bit-parallel partition guard in paid36-wide.c.
  Original paid36-fast.c retained for comparison. 1500 arbitrary-bank exact
  comparisons and 38 completed full-search agreements, two timeouts.
  No established improvement in real-target runtime. Build the three C sources
  using cc -O2 and the respective executable names (paid36-fast, paid36-wide,
  wide_test), then run wide_controls.py in matrix/.
- operations/: bounded worktree cleanup audit and script (dry run by default).
  Five removed worktrees, 106393600 allocated bytes; all branch references
  preserved. Eight uncertain checks skipped and one changed-before-remove.
  No forced removal, no deletion of unlanded branches. Allocated bytes are not
  a direct measurement of net free disk space on the concurrent host.

The new partition guard is research-only, not deployed. The conditional
rectangle result still needs formalization and five remaining cases resolved.
