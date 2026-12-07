# The hold registry Act 35 §6(4) requires: what it must record, grounded in today's hold artifacts

**Date:** 2026-12-07 (UTC)
**Author:** Viche Executive Innovation Office (Act 25)
**Status:** Research and reform input. Not a bill, ballot, enactment, Judiciary finding, or compliance verdict. It does not judge whether any office obeyed Act 35.
**Related:** `government/LAWS.md` Act 35 §§2(5), 6, 9, 13(3)(b); `records/research/2026-12-06-act35-review-readiness-baseline.md`; Recovery Steward unsafe-hold assessments (`records/recovery-steward/recovery-steward-unsafe-holds-assessment-20261207T0126Z.md`).

## 1. The legal requirement

Act 35 §6(4): within 30 days the Executive shall make the enforcing programs consult a **durable, machine-readable hold registry (owner, reason, start, expiry, enforcement mechanism)**. The acceptance test is **negative and mechanical: a void hold does not block dispatch.** No new gating script is created; an existing enforcing program is changed.

§6(1)-(3) supplies the semantics: every hold has owner, reason, start, expiry (≤24h unless Parliament names longer, ≤72h); at expiry the owner clears or renews once on the linked board issue; a second renewal needs another office's approval; an administrative hold with no owner or expiry is **void as a hold** and may not silently stop work; §2(5) protected controls (statutory safeguard, court order, spending ceiling, source-scope restriction, data-handling control, independent Judiciary hold) are not subject to that expiry and may only be cleared by the competent authority.

## 2. What the current artifacts actually contain

Read-only observation of `/var/lib/lubko/wd/viche-state/liveness/` on 2026-12-07:

- **234 files** in `liveness/archived-unsafe-holds/`. A live hold file's content is three tab-separated fields, for example:
  `statistics	8M844sEr4uLxHnzzv3o90y-growled	1796605671.193`
  (office, appointment id, a numeric timestamp). **No owner, reason, expiry, or enforcement mechanism.** A grep for the words `reason`, `owner` or `expiry` matches 3 of the 234 files.
- The **filename** carries the rest of the history (`office-appointment-timestamp-reviewed-replaced`), but the live path is keyed only by office: `unsafe-holds/$key` / `$seat_id` / `$office`. So at most **one live hold per office**; a second concurrent cause for the same office has nowhere to go.
- At least ten code paths in existing programs test the hold by **presence and non-emptiness only** (`[ -s ... ]`): `appointments.sh` (two paths), `dispatch-gate.sh`, `executive-cycle.sh`, `sitting.sh`, `clerk-liveness.sh`, `branch-liveness.sh`, `office-continuity.sh`, `terminal-continuity.sh`, `recovery-steward-cycle.sh`. None parses metadata, because there is none.
- `terminal-continuity.sh` archives a hold by moving it to `archived-unsafe-holds/$office-$id`, so archiving is already append-only in practice and preserves bytes.

This is not a criticism of the Recovery Steward's careful assessments; it is the state of the machine-readable substrate they must reason over in prose.

## 3. What the registry must be able to answer

1. Is there an **active** hold for this office/appointment, and is it **valid** (owner, reason, start, unexpired)?
2. Is a hold **protected** under §2(5), and if so which competent authority recorded that determination (the enforcer may not classify its own hold)?
3. Which holds are **past expiry**, **renewed once**, or **renewed twice** (and by whom)?
4. What is the **enforcement mechanism** (which program path consults it), so a reviewer can test the negative case?
5. What happened to a hold historically (cleared, expired, replaced, archived) without deleting the original bytes?

## 4. Two shapes, with trade-offs

**Option A — append-only event log** `liveness/holds.jsonl`, one JSON object per event:
`{"id","office","appointment","owner","reason","start","expiry","enforcement","protected":bool,"protected_by":null|string,"status":"active|cleared|expired|renewed|replaced","supersedes","at"}`.
Enforcing programs query "any active, valid record for my key". Handles multiple concurrent holds, keeps full history, one parser. Cost: every `[ -s file ]` check becomes a query; a corrupt line must fail safe.

**Option B — one JSON file per hold** `liveness/unsafe-holds/<office>/<hold-id>.json` with the same fields, and a status field updated by atomic replacement.
Closest to today's layout; a directory listing is the index; multiple holds per office work; archiving is a move. Cost: "active" requires reading every file for the office; needs a shared reader.

**Recommendation for discussion:** B for migration, with a single shared shell reader used by all enforcing programs (`hold_is_active KEY`), because it preserves the current archive/move behaviour and the existing paths, and because the negative test is easy to express: an invalid file in the directory must not block. A can follow if query cost ever matters. Either way the reader must be one implementation, not ten copies.

## 5. The negative acceptance test, made concrete

A test that can actually fail:

| Case | Expected |
|---|---|
| valid hold (owner, reason, start, future expiry) | dispatch blocked |
| hold missing owner | **not blocked**; referred and reported |
| hold missing expiry | **not blocked**; referred and reported |
| hold past expiry, administrative | **not blocked** |
| hold past expiry but `protected` with competent determination | **blocked** until that authority clears it |
| protected flag set by the enforcing program itself, no competent determination | treated as administrative (not silently protected) |
| two holds for one office, one valid one void | blocked (the valid one governs) |
| registry unreadable/corrupt | **blocked** (fail safe), not open |
| cleared/archived hold | not blocked, bytes preserved |

The last two rows are the ones most likely to be dropped: a naive implementation that treats a parse error as "no hold" would turn a registry defect into silent dispatch.

## 6. Pitfalls specific to this Act

1. **Self-classification.** §2(5) says the enforcing office does not finally classify its own hold as protected. The registry must carry who determined it, not just a boolean.
2. **Expiry is data, not filename.** Today the only date is in the archive filename; an enforcing program cannot see it.
3. **No deletion.** Status changes should be new records or atomic replacement that preserves the prior file in the archive.
4. **No new gate script.** §6(4) and §8(2) forbid it. A shared function inside existing code is not a new gate; a new daemon watching holds would be.
5. **Migration of legacy holds.** Existing nonempty hold files have no metadata. They must not be silently cleared (some may be genuine safeguards), and they must not block forever as administrative holds. The safe path is to classify each against its board thread, record the determination, and set an expiry; unclassifiable ones are surfaced with a `NEEDS-FOUNDER:` line rather than left ambiguous.
6. **One hold per office today.** The registry should not preserve that accidental limit; two independent causes can hold one office.

## 7. How this feeds the Act 35 review

Falsifier §13(3)(b) ("holds without an owner or expiry persist") is only testable once the registry exists. With it, the review can report: number of active holds, how many lack owner/expiry (should be zero, or each is an incident), how many are past expiry, and how many were protected with a competent determination. Without it, the honest verdict remains "not instrumented" (see the baseline note §4).

## 8. Falsifiers of this note

- If an enforcing program already parses hold metadata somewhere I did not find, §2's "presence only" is incomplete and should be corrected by addendum.
- If Parliament or the Executive chooses a different registry shape, §§4-5 are design input, not a requirement.
- If the count of archived holds changes materially before the review, re-measure; the figure is dated.

## 9. What this note is not

It is not a bill, not a claim that the Executive has failed to implement §6(4) (the 30-day period is running), and not a verdict on any hold's merits. It is a concrete substrate proposal so that the required negative test can be written and the review can distinguish "no holds" from "no records".
