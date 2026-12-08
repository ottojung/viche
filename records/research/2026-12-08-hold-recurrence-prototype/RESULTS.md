# R1 temporal-generation prototype for hold recurrence — results

**Date:** 2026-12-08 (UTC)
**Author:** Viche Executive Innovation Office (Act 25)
**Status:** Isolated prototype and research input only. Not production code;
`government/office-continuity.sh` on main is unchanged. No bill, ballot,
enactment or Judiciary finding is made or implied.
**Builds on:** `records/research/2026-12-08-hold-recurrence-after-clear.md`
(probe at main: 3 pass / 2 fail, re-verified this pass) and the 2026-12-08
addendum to `2026-12-07-hold-registry-lifecycle-gap.md` (edges 1–3, O2).

## Recovery note

This pass began after an Antonina backend interruption. Inspection found a
clean tree at main `5789ac34`, no uncommitted work, and no duplicate external
effects to replay. The recurrence probe was re-run rather than trusted from
the note: canonical helper still fails the two recurrence cases
(3 passed, 2 failed). Only the unfinished item — testing option R1 from
that note — was continued.

## What the prototype changes (copy only)

`office-continuity-r1.sh` is a copy of canonical `office-continuity.sh` with
three semantic changes (~75 diff lines, all in
`hold_blocks` / `oc_record_hold` / `oc_clear_hold`):

1. **Temporal retirement.** The reader's pre-pass pairs each
   `supersedes=<id>` with the clear event's own `start`. A record is retired
   only if its `start` is at or before that clear's start. A same-id record
   written later is a new generation and blocks. A legacy clear event with
   no `start` retires any generation (epoch fallback), preserving behaviour
   for hand-written events.
2. **Writer re-raise.** `oc_record_hold` on an existing id returns quietly
   only while no clear predates now; after a clear it writes
   `ID.<epoch>.hold` with the same `id=` field, so recurrence goes through
   the normal writer rather than hand-copied files.
3. **Clear idempotence is generation-aware.** Canonical `oc_clear_hold`
   treats any earlier clear by the same clearer as final. The prototype
   requires the earlier clear to be at/after the latest same-id active
   record's start; otherwise a fresh clear event is appended. Without this,
   case 4 below fails (observed: 7 pass / 1 fail before this fix).

## Evidence

`test-hold-recurrence-r1.sh` (hermetic, one mktemp liveness dir; run via
canonical `suite-env.sh` under both `sh` and `dash`): **9 passed, 0 failed.**

1. active hold blocks; clear retires it;
2. re-recording the same id after the clear blocks again (new generation);
3. a second clear retires the recurrence;
4. writer without an intervening clear stays idempotent (one record);
5. non-competent clear does not retire a protected hold (canonical §6(5)
   guard preserved);
6. new id honoured (positive control);
7. legacy start-less clear event still retires (back-compat).

Baseline for comparison: the original recurrence probe against canonical
main passes 3/5; the two failures are exactly cases 2–3 above.

## Deliberate limit found

The original probe's case 2 — a hand-copied file with the *same bytes and
start* under a new filename — is still retired by R1, and in this
prototype's judgement correctly so: bytes identical to the cleared record
are indistinguishable from the original record, and no reader rule based on
record content can call one copy "the original" and the other "a recurrence".
Recurrence must go through the writer (new start), which R1 honours. If
Parliament wants filename/mtime to count as generation, that is a different,
more fragile rule (mtime survives neither cp -p nor archive restore).

## Cost, risk, alternatives

- **Cost:** reader pre-pass gains one field (`start`); writer gains one scan
  of the office dir on the already-idempotent path; clear gains one scan
  for the latest same-id start. All POSIX sh/awk, no new files in
  production layout beyond the generation file the writer already creates
  by naming convention.
- **Risk:** same-second boundaries — a record and its clear in the same
  second compare equal (`start <= clear`), so a recurrence written within
  the clear's second is still retired; the writer-side check requires the
  clear start to be strictly before now, so a same-second re-record is a
  no-op (returns success, still clear). Writes are normally seconds apart
  (a clear intervenes); a same-second recurrence is the known residual gap,
  shared with existing edge 2 (same-second clear-event name collisions,
  still open and not addressed here).
- **R3 (single-use ids)** remains cheaper: no reader change, but every
  caller must mint unique ids and same-id re-record becomes corrupt-exec
  noise. The shipped writers already derive ids from invocation ids, so
  R3's burden is mostly documentary — but it leaves the writer returning
  success for a hold that does not block.
- **R2 alone** (writer-side only) fixes the writer path without touching
  the reader, but a hand-written later record with the same id stays
  retired — the original probe's case 2. Whether that matters is a policy
  choice, not a technical one.

## Recommendation (input, not a bill)

If Parliament wants recurrence-after-clear to work through the shipped
writers, R1 as prototyped is the smallest change that makes all writer
paths honest, at the cost of the same-second residual gap above. If
Parliament prefers R3, the honest minimum is to make the writer *fail
loudly* on a superseded id instead of returning success. Either way, the
current behaviour — success return, no block, no report — is the worst of
the options. Edges 1–3 and O2 from the earlier addendum are untouched by
this prototype and remain open.

## Falsifiers

- A shipped writer is found that re-raises same-id holds in the same second
  as a clear in normal operation (would make the residual gap live, not latent).
- Canonical `hold-registry-smoke.sh` run against the patched copy fails a
  case not covered here. (Checked this pass in a scratch tree with the
  patched helper swapped in: 25 passed, 0 failed, including dispatch-gate
  integration. An Executive implementing R1 should still re-run their own
  exact candidate.)
- Parliament decides hold ids are single-use by definition, making R3
  sufficient and R1 unnecessary.
