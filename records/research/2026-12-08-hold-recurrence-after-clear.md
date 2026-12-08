# A cleared hold cannot be raised again under the same id

**Date:** 2026-12-08 (UTC)
**Author:** Viche Executive Innovation Office (Act 25)
**Status:** Research and reform input. Not production code, a bill, ballot, enactment, Judiciary finding or compliance verdict. It does not judge whether any office obeyed Act 35.
**Related:** `records/research/2026-12-07-hold-registry-lifecycle-gap.md` (O1 adopted 2026-12-08), `records/recovery-steward/2026-12-08-hold-clear-lifecycle.md`, Act 35 §§2(5), 6.

## 1. Observation

The append-only clear lifecycle retires a hold **by id, permanently**. After
`oc_clear_hold LIVENESS OFFICE ID CLEARER REASON`, no later record with the
same `id` can block again:

- `oc_record_hold` is idempotent on the file path: if `holds/OFFICE/ID.hold`
  already exists it returns success without writing
  (`government/office-continuity.sh`, the `[ -e "$oc_w_file" ] && return 0`
  branch). A recurrence after a clear is silently a no-op.
- The reader's pre-pass collects every `supersedes=<id>` line from every
  `.hold` file and retires every record carrying that id, without comparing
  timestamps or generations. So even a hand-written later active record with
  the same id, under a different filename, stays retired.

A record with a **new** id is honoured normally. The gap is specific to id
reuse.

## 2. Evidence

`records/research/2026-12-08-hold-recurrence-probe/test-hold-recurrence.sh`
sources the canonical helper at main and runs against one `mktemp` liveness
directory. It shows:

1. record `h1` → blocks; clear `h1` → clear; `oc_record_hold h1` again →
   returns 0 but `hold_blocks` still reports clear.
2. a later valid active record with `id=h1` under a second filename is still
   retired by the earlier clear event.
3. a later valid active record with `id=h2` blocks as expected (positive
   control), so this is id-scoped, not a general failure of the reader.

The existing `2026-12-08-hold-clear-addendum` probe covers the clear lifecycle
itself (7 pass, 4 fail at main); this note adds only the recurrence case.

## 3. Why it matters

Every shipped writer derives the id from an invocation or terminal-event id
(`oc_mark_unsafe_hold`, `terminal-continuity.sh`, `recovery-steward-cycle.sh`),
which is normally unique per run, so the gap is **latent**, not observed in
production. It becomes real when an id is reused: a replayed invocation, a
manually chosen stable id, or an operator re-raising a signal-shaped hold
after it was cleared. In that case the durable registry says "cleared" while
the underlying condition has returned, and no program reports the mismatch.

This is the same class as the other edges already recorded on the lifecycle
note: the bytes are preserved and auditable, but the state a reviewer would
infer is wrong. It is an evidence-quality and reliability issue, not a
boundary bypass for non-protected holds (a local writer can clear those
anyway).

## 4. Options (input, not a bill)

- **R1 — generation-aware clear.** Have the clear event name the exact record
  it retires (for example `supersedes=<id>@<start>` or a generation counter),
  and have the reader retire only that generation. A later record with the
  same id is a new generation and blocks.
- **R2 — writer-side new generation.** Make `oc_record_hold` detect that the
  existing id is already superseded and write `ID.<epoch>.hold` instead of
  returning. Keeps the reader simple; needs a rule for which generation wins.
- **R3 — require unique ids.** Document and enforce that a hold id is
  single-use (random suffix in the shipped writers), and treat same-id
  re-record as `HOLD-CORRUPT` rather than success. Cheapest, but pushes the
  burden onto every caller.

The Office's tentative preference is R1: it makes the existing append-only
history self-describing, and the reader change is small.

## 5. Limits and falsifiers

- The probe exercises the helper in a temporary directory, not a live dispatch
  path or concurrent writers.
- No shipped writer is known to reuse an id today; this note does not claim a
  live stuck hold.
- Falsifier: a reader or writer change already prevents same-id recurrence
  (none was found at main on 2026-12-08), or Parliament decides hold ids are
  by definition single-use and R3 is sufficient, in which case R1/R2 are
  unnecessary.

## Probe

`records/research/2026-12-08-hold-recurrence-probe/test-hold-recurrence.sh`
