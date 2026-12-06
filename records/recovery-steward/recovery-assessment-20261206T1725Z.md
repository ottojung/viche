# Recovery steward assessment addendum — 2026-12-06T17:2xZ

## Durable follow-on: reclaim orphans automatically

The busy-gap fix lets a reclaim sweep continue, but nothing automatic ever
calls `--reclaim-orphans`: `pressure_turn()` only compacts worktrees, so the
~21 GiB orphan backlog could only shrink when an agent ran the command by
hand. Manual passes are mostly starved because a launch holds the global
`staff.lock` (observed: 4 of 5 consecutive passes returned `busy`).

`pressure_turn()` now reclaims a small bounded batch of orphans each turn
(`limit=6`, at most 20s) before its compaction work. The staffing controller
runs that turn at a boundary where no launch owns `staff.lock`
(`missions/pnp/staffing.sh`), so reclamation no longer competes with
dispatch. Content is still pinned to `refs/viche/orphan-archive/...` and
liveness re-checked before any removal.

Verified: `tests/pnp-retention.py` 13 tests OK (suite-env), including the new
`test_pressure_turn_reclaims_orphans_under_pressure`; the existing
`test_pressure_turn_does_not_reclaim_without_pressure` still passes because
the reclaim runs only after the pressure check.
