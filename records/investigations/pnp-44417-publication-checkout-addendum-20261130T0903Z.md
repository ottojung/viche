# Addendum — L-meta-44417 publication checkout (2026-11-30T09:03Z)

Linked original: `records/investigations/pnp-44417-publication-checkout-recovery-20261130.md`
and `records/handoffs/H-recovery-steward-20261130T0846Z.txt`. This is new
evidence, not a repeated incident report.

## What the reversible unblock actually changed

- The scheduled 09:00:36Z publisher attempt progressed **past** the
  `path already exists` collision: `gaps/L-meta-44417/events.jsonl` records
  candidate/correction/base updates and the deterministic path was recreated
  with a valid `.git` checkout. The stale-directory cause is therefore
  confirmed and the move-aside was effective.
- The failure then changed to a different, already-documented mode:
  `worktree add ... timed out after 90 seconds` at 09:02:12Z,
  `publisher_failures=7`, next retry ~09:17Z. The partial directory (`lean/`
  only, no `.git`) is present again, so without the approved fix a retry would
  first re-hit the collision.

## Limits and ownership

- The approved Executive fix `pnp-publisher-locked-worktree-20261130` repairs
  stale-worktree cleanup and branch detection; it does **not** change the 90 s
  git deadline. The timeout is the PnP fetch/worktree serialization problem
  already diagnosed by the Executive (`H-executive-pnp-publication-fetch-diagnosis-20261129.md`);
  its `pnp-fetch-serialize` delivery was rejected/conflicted and is not on main.
- Host load measured 22.4 (1-min average) at 09:03Z. No further manual
  directory move was made: repeating it would be a per-case loop, and the
  durable fix is the accountable repair. Owner: Executive/PnP mission.
- Integrator is progressing, not dead: the current suite (16 min in) was
  running `tests/suite-compliance-smoke.sh`; the earlier orphaned suite exited.
  As of 09:03Z the fix is still `approved; landing ()` and not on canonical main.

## Next falsifiable observation

When the fix lands, confirm a retry no longer produces `path already exists`;
then judge the separate timeout on its own evidence (git latency / concurrency),
without claiming the correction is credited until one correcting commit reaches
PR 101690 and the exact revision is checked.
