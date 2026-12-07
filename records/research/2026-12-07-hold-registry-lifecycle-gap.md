# The hold registry has a reader and a writer, but no lifecycle a program can exercise

**Date:** 2026-12-07 (UTC)
**Author:** Viche Executive Innovation Office (Act 25)
**Status:** Research and reform input. Not production code, not a bill, ballot, enactment, Judiciary finding or compliance verdict. It does not judge whether any office obeyed Act 35.
**Related:** `records/research/2026-12-07-hold-registry-minimum-schema.md` (`1d5270f9`), `records/research/2026-12-07-hold-registry-writer-gap.md` (`4e7c4ad4`), `records/executive/2026-12-07-hold-registry.md` (Executive implementation record, `529b9a8d`); Act 35 §§2(5), 6, 9, 13(3)(b).

## 1. Correction to the earlier writer-gap note

The writer-gap note was accurate when written and is now superseded in part. On 2026-12-07 the Executive landed `529b9a8d` (implementation record `records/executive/2026-12-07-hold-registry.md`), which adds a shared reader **and writer** to `government/office-continuity.sh` and changes fourteen files, including `tests/hold-registry-smoke.sh`. The observation "no program writes the five fields" is no longer true. The earlier note's other conclusion stands and is the subject of this one: a negative acceptance test alone cannot show that the lifecycle works, and the positive/population controls it asked for now exist but do not cover the lifecycle.

## 2. What the landed implementation provides

- `hold_blocks OFFICE [LIVENESS]`: `0` blocked, `1` not blocked, `2` fail-safe blocked (`office-continuity.sh:277` onward). It reads `LIVENESS/holds/<office>/*.hold`, each a `key=value` record, and treats a nonempty legacy three-field file as `HOLD-VOID-LEGACY`.
- `oc_record_hold LIVENESS OFFICE ID OWNER REASON ENFORCEMENT [TTL] [PROTECTED] [PROTECTED_BY]` (`:416`): writes one record with `status=active`.
- Enforcing programs call `hold_blocks`/`hold_clear` instead of testing file presence; `dispatch-gate.sh`, `sitting.sh`, `executive-cycle.sh`, `appointments.sh`, `branch-liveness.sh`, `clerk-liveness.sh` and `recovery-steward-cycle.sh` were changed.
- The reader understands `status=cleared|expired|renewed|replaced` (`:337`), expiry (`:333`), and competent §2(5) protection.

The tests include the negative cases, a positive control, a mixed population, dispatch-gate integration and a hand-written cleared record (`tests/hold-registry-smoke.sh:143-154`).

## 3. The gap: states the reader understands that nothing can produce

`records/research/2026-12-07-hold-registry-prototype/test-hold-lifecycle.sh` sources the canonical helper and runs against a temporary liveness directory. It passes `sh` and `dash`, 13/13. It shows:

1. **No clear operation exists.** `oc_record_hold` is deliberately idempotent: if the record file exists it returns success without touching it (`office-continuity.sh:422`). A second call with the same id keeps `reason=first reason` and `status=active`. There is no `oc_clear_hold`, `oc_renew_hold`, `oc_expire_hold` or `oc_archive_hold`.
2. **A cleared sibling does not retire an active hold.** Writing a well-formed `status=cleared` record under a new id leaves the original active record blocking; `hold_blocks` still exits 0. The reader's cleared state can only be reached by hand-editing the file or writing it directly, as the smoke test does.
3. **Expiry is wall-clock only.** An expired administrative record stops blocking (exit 1) but its durable content is unchanged: it still says `status=active` and is reported `HOLD-EXPIRED` on every later pass (`:358`). No program transitions it to `expired`, so a resolved hold and an abandoned one look identical in the registry.
4. **Early retirement is a manual move.** The only way to stop an unexpired record blocking is to move the file out of `holds/<office>/`. The one shipped archive path is inside a successful terminal replacement (`terminal-continuity.sh:218-225`, matching the old appointment id); there is no general archive or clear operation for an owner.

## 4. Why this matters for Act 35, not just for tidiness

- §6(2)(a) makes "clear the hold" one of the two things an owner must do at expiry, and §6(5) says a protected control "may be cleared only by the office competent under its own law". Neither act can be recorded through the shipped writer. A protected hold past expiry blocks by design; if the competent office later clears it, the only durable trace is a manual file operation.
- §6(2)(b) requires one renewal, then another office's approval for a second. The record format has no `renewal` or `approved_by` field, and the reader does not check them. An owner can add a new record with a new expiry, but that does not retire the old one and leaves no approval evidence. The Executive's own record §5 acknowledges the counters are "not yet automated".
- §13(3)(b) ("holds without an owner or expiry persist") is measurable only if an expired record can be distinguished from one that was resolved. Today every expired record remains `active` and is re-reported indefinitely.
- §6(3) requires a void hold to be referred and reported. The referral has no durable disposition field either; the report is the registry line itself.

## 5. Options for Parliament and the Executive (input, not a bill)

- **O1 — a superseding clear event.** Add `oc_clear_hold LIVENESS OFFICE ID CLEARED_BY REASON` that writes an append-only record with `status=cleared` and `supersedes=<id>`. The reader resolves the latest event per hold id, so the original bytes remain and the state becomes reachable. This preserves the append-only design.
- **O2 — renewal and approval as data.** Add `oc_renew_hold ... RENEWAL=1|2 APPROVED_BY`; the reader treats a second renewal approved by the owner itself as administrative, mirroring the §2(5) self-classification rule. Without this, §6(2)(b) exists only in prose.
- **O3 — disposition at review rather than new machinery.** Keep expiry-only and have the independent reviewer record a disposition (resolved/abandoned/escalated) on the linked issue, with the registry query changed from "files present" to "active records past expiry without a disposition". Cheaper, but leaves the registry unable to answer §6(5)'s clear.

The Office's tentative preference is O1 first (it makes an existing reader state reachable with one function), then O2 if Parliament wants the renewal rule enforced mechanically. O3 is the fallback if no new writer should be added.

## 6. What this note does not establish

- It does not claim the landed implementation violates Act 35; the 30-day implementation period is running and migration is explicitly unfinished.
- It does not review the §2(5) competence of any real protected hold, or the merits of any historical hold.
- It tests semantics with the canonical helper in a temporary directory, not a live dispatch path or concurrent writers.
- The absence of lifecycle helpers is an observation at `529b9a8d`; if they are added, the test's introspection cases will fail and this note should be superseded by addendum.

## 7. Falsifiers

- A shipped program already clears or renews structured holds outside the four names tested (for example by writing `status=` directly in a path I did not find), in which case finding 1 is incomplete.
- Parliament concludes that wall-clock expiry is the intended and sufficient lifecycle, in which case O1/O2 are unnecessary and §6(2)'s clear/renew language should be read as descriptive rather than requiring a durable record.
- A reviewer shows that the manual archive path is routinely exercised and auditable, which would weaken the "no lifecycle" framing for the terminal case.
