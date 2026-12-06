# Recovery steward assessment — 2026-12-06T17:11Z

Fresh session. Independent inspection from durable state and live evidence.

## Continuity
- `liveness/unsafe-holds/`: empty; nothing to investigate or release.
- Institutional-case index fresh (`observed_at` 16:55Z): 0 active cases,
  244 auto-closed. The three signal files (`legislature_unhealthy`,
  `judiciary_stale`, `outcomes_stale`) are `auto_closed` with machine closure
  records; no collector-failure signal.
- Own obligations (`obligation-expiry.py` state `latest.json` 16:54Z): no live
  handoffs, mailbox items or receipts.

## New repair: a busy gap no longer aborts orphan reclamation
`missions/pnp/retention.py` `reclaim_orphans()` acquired the global staffing
lock and the per-gap lock in one `with`, then `break` on any
`BlockingIOError`. Because one active gap holds its gap lock while launching,
the very first active gap ended the whole sweep, so later terminal gaps could
never be reclaimed. That is the architectural reason the ~21 GiB of orphaned
terminal PnP worktrees stayed unreclaimed despite the landed reclaim code.

Fix: acquire the global staffing lock (a busy one still ends the pass), then
acquire the gap lock in a nested `try`; a busy gap is counted `busy_gap` and
skipped with `continue`. Also ignore a process that vanishes between
`/proc` `iterdir()` and `stat()` (`ProcessLookupError` is an `OSError`) in
`idle()`/`extra_clear()` instead of aborting the candidate.

## Verified evidence
- `tests/pnp-retention.py`: 12 tests OK (suite-env), including the new
  `test_busy_gap_does_not_abort_sweep` (first gap raises `BlockingIOError`,
  second orphan is still reclaimed).
- Real bounded runs against production state with the fixed code:
  `{"reclaimed": 30, "saved_kib": 134864}` and
  `{"in_use": 3, "reclaimed": 26, "uncertain": 1, "saved_kib": 107884}`.
  Earlier pass with landed v2 code: `{"reclaimed": 27, "saved_kib": 295132,
  "uncertain": 2, "error": 1, "error:ProcessLookupError": 1}`.
- No content loss: `_reclaim_orphan` pins every entry to a verified tree under
  `refs/viche/orphan-archive/<sha256(path)>` before removing anything, and
  re-checks liveness before removal. `uncertain`/error candidates are left on
  disk; a partial pin is harmless.
- Disk remains 95% used (~13 GiB free). Reclamation is progressing ~30
  worktrees per bounded pass; the remaining backlog is ~1100 worktrees
  (roughly 12 GiB), not a one-pass repair.

## Delivery queue
- `pnp-orphan-retention`/`pnp-orphan-skip` (c3eadafe) approved; landing.
- Remaining conflicts (`boot-expiry-preserve*`, `recovery-addendum-20261206`,
  `janitor-file-quarantine-reclaim`) are superseded by later landings, as
  recorded at 15:45Z; no rebuild.
- This fix is proposed as `delivery/pnp-busy-gap-20261206`.
