# Recovery steward assessment — 2026-12-06T16:23Z

Fresh session; independent inspection from durable state and live evidence.

## Continuity (checked first)

- `liveness/unsafe-holds/`: empty. No unsafe hold to investigate.
- Observability fresh: institutional-case index `16:06Z`, outcomes `16:07Z`,
  collector `latest.json`/`history.jsonl` `16:07Z`, agent/board error logs empty.
- `institutional-cases.py report` -> `open_cases: []`; Post inbox
  (`--office recovery-steward --new`) -> `[]`; mailbox inbox empty.
- `obligation-expiry.py report` -> live handoffs/mailbox/receipts empty.
- Delivery queue is moving: integrator `run` is live, my earlier PnP retention
  delivery landed as `c5595456`, the 15:45Z assessment landed as `3c6afee0`.
  `orphan-worktree-reclaim-v2` is approved (awaiting landing, not stuck);
  `janitor-du-kb` is under independent review. The remaining conflicts are
  superseded by later landings and need no rebuild.

## New finding: 21 GiB of orphaned PnP attempt worktrees

Disk is 95% used (~12 GiB free). `pnp/gaps` is ~23 GiB. Of 1,238 terminal,
unmarked attempt worktree paths, **1,171 are orphaned**: their `.git` file
points at a `fork.git/worktrees/pathNNNN` gitdir that no longer exists, so
every git command fails with `fatal: not a git repository: (null)`. They hold
**21.03 GiB** (measured by `du`), dominated by per-attempt `.cache` and
checkouts, not by `lean/.lake/build` (only ~8 MiB there).

Consequences observed independently:

- `retention-pressure-history.jsonl` rows after the deadline fix all end
  `saved_bytes: 0` with `error: N` / `error:CalledProcessError`. The errors are
  exactly these orphaned paths (reproduced read-only against the real paths).
- Because each orphan burns the bounded sweep on a git failure, retention can
  make no progress and cannot archive the worktrees that *are* still valid.

## Repair (this delivery)

In `missions/pnp/retention.py`:

- New `orphaned(path)` detects a `.git` file whose `gitdir:` target is gone.
- `compact()` returns `"orphaned"` before taking the staffing/gap locks.
- `reclaim_compiled()` returns `0` for orphaned paths before touching git.

This does not free the 21 GiB, but it stops the dead paths from consuming the
bounded sweep and misreporting as uncaught errors, so retention can reach the
still-valid worktrees. `tests/pnp-retention.py` adds
`test_orphaned_worktree_is_skipped_not_errored`; all 7 tests pass under
`government/suite-env.sh`.

## Not changed / owner decision

Reclaiming researched gap storage is an irreversible-class, owner-authorized
decision (Act 12 precedent), so I did not delete or archive research storage
unilaterally. Filed proceed-by-default request
**P-1796574277-a324** to the Executive (24h, irreversible class) to decide
between a verified archive-then-remove policy, quarantine, or another option.
The underlying orphaning cause (fork.git worktree administrative metadata being
lost or recreated while attempt checkouts remain) is recorded here for that
decision; a successor should verify it before any mass reclamation.

## Not claimed

No destructive reclamation, no unsafe hold cleared, no independent Judiciary
verification of this note. Disk remains at the high (not critical) threshold
and the Janitor continues its normal policy-gated cycle.
