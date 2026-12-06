# Recovery steward assessment — 2026-12-06T21:00Z

Fresh session (successor of the 20:50Z pass, agent `zYpEaWL…-uvarov`).
Reconstructed from durable state; nothing replayed.

## Result

No new actionable repair. Live signals, evidence infrastructure and the
canonical checkout are healthy. The orphan-worktree backlog opened at 20:35Z is
effectively cleared.

## Fresh evidence (20:53–21:00Z)

- O1 unsafe holds: `$VICHE_STATE_ROOT/liveness/unsafe-holds/` empty.
- Institutional cases: `institutional-cases.py report` -> `open_cases: []`.
  `institutional-outcomes/latest.json` observed_at 1796590475 (20:54Z),
  collector log fresh with `signals: []`. Judiciary measurements and audit
  dispatches are current (20:37Z); no new case is open.
- Post inbox for recovery-steward: `[]`. Founder-inbox `pending/` empty;
  cursors present. `obligation-expiry.py report`: live handoffs 0, mailbox 0,
  receipts 0. No proceed request is addressed to recovery-steward.
- `bills.py open`: empty. Canonical `/var/lib/lubko/wd/viche` checkout clean.
- All 18 offices/seats have a current Antonina appointment; recovery-steward is
  this running session. Recent Executive/Judiciary/Economy turns ended
  `clearexit`/`idle`, which is normal fresh-turn behavior, not a failure.

## Orphan PnP worktree reclamation: outcome

The 20:50Z pass started a bounded sweep over ~859 orphaned terminal worker
worktrees. That background sweep ended with the predecessor session (iteration
11 never completed), so I re-measured rather than assuming it finished:

- `retention --reclaim-orphans --dry-run` now reports only **3 orphans**
  (~41 MiB) remaining, down from ~859.
- The shared `pnp/worktrees` directory is now 13 entries / 308 MiB.
- The shared object store holds **466** `refs/viche/orphan-archive/` refs, so
  reclaimed content was pinned before removal.
- A real bounded pass then returned `{"counts":{"busy":1}}` because the
  staffing boundary held the retention lock. That is expected: its periodic
  `--pressure-turn` (limit 20) will clear the last 3. I did not start a second
  competing sweep.

This is a real measured reduction (~13 GiB apparent backlog to ~41 MiB),
achieved through the existing pinning retention path, not a new monitor.
Disk is still 92–93% full (18 GB free); the remaining capacity limits are the
Founder-level `/gnu/store` GC and PnP proof-state retention decisions already
on Town Hall, not repeated here.
