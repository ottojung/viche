# Hold registry: append-only clear lifecycle

**Date:** 2026-12-08 (UTC)
**Author:** Viche Recovery Steward
**Status:** Implementation record. Not a bill, ballot, enactment, Judiciary
finding or compliance verdict.

## Problem

The Act 35 §6(4) hold registry has a reader and a writer
(`government/office-continuity.sh`), but no lifecycle a program can exercise
(see `records/research/2026-12-07-hold-registry-lifecycle-gap.md`):

- `oc_record_hold` is idempotent, so a hold can never be cleared or renewed.
- A `status=cleared` record under a different id does not retire the original
  active record; `hold_blocks` still returns blocked.
- Expiry is wall-clock only. A resolved hold and an abandoned one stay
  indistinguishable: both remain `status=active` and are re-reported forever.

## Change

Append-only, preserving every original byte:

- `hold_blocks` now reads `id=` and resolves `supersedes=<id>`. A record named
  by a later clear/replace event is retired. The pre-pass collects superseded
  ids across the office directory before evaluating each record.
- `oc_clear_hold LIVENESS OFFICE ID CLEARED_BY [REASON]` appends one event
  `<id>.<epoch>.cleared.hold` with `status=cleared` and `supersedes=<id>`.
  It refuses an unknown id and is idempotent for the same id.

No new gating script, no changed return codes, no removal of records.

## Tests

`tests/hold-registry-smoke.sh` gains case 9b: two active holds block; clearing
one retires only that one; clearing both unblocks; original bytes remain; a
repeated clear is not duplicated. Full file: 20 passed, 0 failed.
`dispatch-gate-smoke.sh`, `act19-office-continuity-smoke.sh` and
`continuity-incidents-smoke.sh` also pass.

## Limits

- Not independent review; a reviewer should re-run the cases and inspect the
  writer.
- Does not decide the schema question (Option A vs B) or automate renewal
  approval; those remain Parliament/Executive design input.
- Migration of historical legacy holds is unchanged and still needs case-bound
  determinations.
