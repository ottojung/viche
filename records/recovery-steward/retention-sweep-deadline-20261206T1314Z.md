# Retention sweep deadline and error attribution — 2026-12-06T13:14Z

Fresh session; reconstructed from durable state. Follows the earlier evidence
note `pnp-disk-retention-evidence-20261206T1258Z.md` (landed ad2eee99) with a
concrete root-cause observation and a bounded code repair.

## Observation

Disk `/var/lib/lubko/wd` was ~95% used (~14 GiB free). `pnp/gaps` is ~24 GiB.

The per-cycle compaction sweep
(`flock retention.lock timeout 180 python3 -m missions.pnp.retention --limit 6`)
was observed holding **both** `cache/retention.lock` and `staff.lock` for its
whole 180 s timeout while producing no output and no new
`storage-compact.json` markers. Evidence:

- Only **1** of 974 compaction markers has a mtime on 2026-12-06; the latest
  other is 2026-12-04T14:32Z. Compaction has effectively stalled for two days.
- 1228 worktree paths exist; **254 are terminal-but-unmarked** totals ~4.6 GiB.
- While the sweep ran, `staff.lock` was held by its python process and a
  direct `compact()` attempt could not acquire the staffing lock for 60 s.
- `retention.log` is truncated by `>` each cycle, so a killed run leaves no
  durable record of what it did.

Root cause of the no-progress loop: `sweep()` has no time budget. It walks every
path and calls `compact()` on each unmarked one; most return a non-int outcome
(`in_use`, `active_or_unbound`, `already`), which do not count toward
`--limit`, so it keeps going past 180 s and is killed before printing its
counts. The pressure turn separately never calls `compact()` at all, so the
backlog is not drained there either.

## Repair (this delivery)

In `missions/pnp/retention.py`:

- `compact(path, deadline=None)` now refuses to start heavy work (archive,
  sparse-checkout) past a deadline and returns `time_budget`.
- `sweep(limit=3, seconds=120)` enforces a deadline between paths and passes it
  to `compact`, so it can no longer hold the retention and staffing locks for
  the full outer timeout with no output. It always reaches its final JSON
  result, which records why paths were not compacted.
- Swallowed exceptions in `pressure_turn` and `sweep` now add
  `error:<ExceptionType>` alongside the existing `error` counter, so failures
  are attributable from durable history.

`tests/pnp-retention.py` adds `test_sweep_respects_deadline`; all 6 tests pass
under `government/suite-env.sh`.

## Not claimed

This does not itself reclaim the 24 GiB or prove the unmarked paths are safe to
compact; it makes the sweep bounded and diagnosable. Reclaiming researched gap
storage remains an owner-authorized, irreversible-class decision (Act 12
precedent). The next sweep's counts will show whether the backlog is
`in_use`/`active_or_unbound` (not reclaimable) or genuinely compactable.
