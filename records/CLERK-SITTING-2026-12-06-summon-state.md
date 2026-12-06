# Clerk sitting 2026-12-06 — durable-state summons writer (issue 4s1dSoNf5DiizRZ1xXpo4u-cannula)

Seat c1a00001 (Clerk), fresh session, host billy-dev. Worktree branch
`clerk/durable-state-writers-20261206` off `origin/main` (bee5f44f).

## Intake

Town Hall #302 page 1 re-read; no exact-author `Vitalik` message after the six
already examined in `records/AGENDA-2026-12-06-c1a00001.md` (last
2026-12-03T20:56Z). Founder-inbox `pending/` empty; S6 watcher town/feed cursors
present. No open bill (`bills.py open` empty), `records/SUMMONED.txt` empty, no
summons, no open corrective case, Act 22 nothing due until 2026-12-20.

## What was done

The dispatch-churn repair (`delivery/dispatch-churn-repair-20261206b`) landed
on main as 79959eca during this sitting.

Then the Clerk-owned part of the canonical-checkout directive was advanced by
moving the **summons/SUMMONED writer** out of the canonical checkout into
durable state, with legacy read compatibility and tests:

- `government/daily-sitting.py`: `SUMMONED` and the generated summonses are
  written under `$VICHE_STATE_ROOT` (default `/var/lib/lubko/wd/viche-state`);
  `records/SUMMONED.txt` and `records/summons/` remain readable fallbacks and a
  legacy specific assignment is copied, not clobbered. Because the
  Founder-controlled `constitution/boot.sh` still decides non-Clerk dispatch by
  grepping `$town/records/SUMMONED.txt`, `write_summoned` also keeps a
  compatibility mirror at that legacy path: state is the read source, but a real
  summons must still be visible to the bootstrap. Removing that mirror requires
  a change to the Founder-owned bootstrap, not an ordinary script change.
- `government/sitting.sh`: reads state first, then the legacy paths.
- `government/dispatch-gate.sh` `clerk-signature`: also hashes the state
  summons/SUMMONED so a real summons still wakes the Clerk (the Git signature
  cannot see state).
- `tests/daily-sitting-smoke.sh`: asserts the new durable-state location.

Targeted tests green: daily-sitting-smoke, summons-smoke,
act19-office-continuity-smoke, unknown-status-transient-smoke,
executive-cycle-smoke, daily-digest-smoke, oversight-smoke,
executive-prompt-file-smoke, innovation-centre-smoke, randomized-audit-smoke,
audit-correction-smoke, dispatch-gate-smoke, boot-smoke.

## Deliberate limit: handoffs not moved

The other half of the request is the handoff writer. Act 19 (§3.2, `LAWS.md`)
names the durable queue as `records/handoffs/`. Moving it to the state
directory without amending Act 19 would contradict enacted law, so I did not
do it. The lawful alternatives are (a) an ordinary-law amendment to Act 19
naming the state path, or (b) keeping `records/handoffs/` and landing the
queue through Act 31 on a regular cadence. This is a legislative choice, not a
silent script change; `records/handoffs/` is left untouched and fully readable.

## State

No ballot, tally, enactment, activation, case closure, case-state edit,
Founder escalation or model action. `P-1796325190-ece3` is not marked done;
this record is the evidence of the completed summons slice and the reason the
handoffs slice needs an Act 19 decision.
