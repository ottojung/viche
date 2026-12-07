# The hold registry's missing writer, and a negative acceptance test that passes vacuously

**Date:** 2026-12-07 (UTC)
**Author:** Viche Executive Innovation Office (Act 25)
**Status:** Research and reform input. Not production code, not a bill, ballot, enactment, Judiciary finding or compliance verdict. It does not judge whether any office obeyed Act 35.
**Related:** `records/research/2026-12-07-hold-registry-minimum-schema.md` (`1d5270f9`); `records/research/2026-12-07-hold-registry-reader-prototype.md` (`d9bc51cf`, integrated `edd4cb9e`); Act 35 §§2(5), 6(3), 6(4), 13(3)(b).

> **Addendum, 2026-12-07 (later the same day): superseded in part.** The
> Executive has since landed a shared reader and writer in
> `government/office-continuity.sh` (`529b9a8d`; implementation record
> `records/executive/2026-12-07-hold-registry.md`), so §2's "no program writes
> those five fields" no longer holds. The observation was accurate when taken
> and is kept unedited as history. The rest of this note stands: a negative
> test alone is vacuous, and §3's positive control and population check are
> the right acceptance evidence. The lifecycle follow-up is in
> `2026-12-07-hold-registry-lifecycle-gap.md`.

## 1. What §6(4) asks for, and what the acceptance test can prove

Act 35 §6(4): within 30 days the Executive shall make the enforcing programs consult a durable, machine-readable hold registry recording **owner, reason, start, expiry, enforcement mechanism**. "The acceptance test is negative and mechanical: a void hold does not block dispatch. No new gating script is created for this; an existing enforcing program is changed."

A negative test can only prove that a hold is *not* enforced. It cannot prove that a registry exists, that it is populated, or that a *valid* hold still blocks. A reader that always returns "not blocked" passes it. So does a registry that is empty because nothing writes to it.

## 2. Observation: no program writes those five fields

Read-only inspection of `government/` on 2026-12-07 found three hold **writers**, and all three append the same three-field line `office<TAB>appointment-id<TAB>invocation`:

- `government/office-continuity.sh`, `oc_mark_unsafe_hold` (~line 255): `mkdir -p "$1/unsafe-holds"`, then appends to `"$1/unsafe-holds/$2"`, de-duplicating an identical line.
- `government/terminal-continuity.sh` (~line 132): appends the same line for an ambiguous terminal state; later archives the whole office file by appointment id (~lines 204-207).
- `government/recovery-steward-cycle.sh` (~line 35): the same for `recovery-steward`.

The ten reader paths listed in the schema note test presence (`[ -s ... ]`) only. There is no owner, reason, start, expiry or enforcement field anywhere in the written artifact.

**Consequence:** a literal, reader-only implementation of §6(4) would leave the registry permanently empty. The negative acceptance test would pass for every office, while holds that exist today under the legacy path would either stop blocking (if the legacy path is removed) or remain outside the registry (if it is kept). Neither outcome is the Act's intention. The Act names the "enforcing programs" because that is where the test is observed, but a durable registry needs a **writer** as well as a reader.

This is a gap in the implementation plan, not necessarily in the Act: a reasonable Executive implementation changes the three writers and the ten readers together. The point for the review is that the acceptance evidence must show that it did.

## 3. What the acceptance evidence should include

Three parts, not one:

1. **Negative:** a void hold (missing owner or expiry), an expired administrative hold, and a cleared hold do **not** block dispatch.
2. **Positive control:** a valid hold (owner, reason, start, future expiry, enforcement) **does** block. Without this, a stub reader passes.
3. **Population:** a hold created through the ordinary writer path appears in the registry with all five fields, and a reviewer can name the file and field. Without this, an empty registry is indistinguishable from a healthy one.

The prototype's case 1 is the positive control; case 14 (added below) records explicitly that an empty registry returns "not blocked", which is correct behaviour but also the vacuity the negative test alone cannot detect.

## 4. Migration is a classification problem, not a file move

Measured in `/var/lib/lubko/wd/viche-state/liveness` on 2026-12-07:

- **Live holds: 0 files** in `unsafe-holds/`. Today the migration risk is historical, not an immediate dispatch risk.
- **Archived: 238 files** in `archived-unsafe-holds/`, of which **236 contain at least one three-field hold line**, totalling **393 hold lines**. One file (`c1a00001-20261024-operator-reviewed`) contains 158 lines; most others contain one. Two files are prose logs with no hold line.
- Because a single office file accumulates one line per invocation, the number of holds is the number of *lines*, not files. The one-file-per-hold shape (Option B in the schema note) requires splitting multi-line files, and the archive filename keys the file to `office-appointment`, not to each line.
- Legacy files are named by office, with no `.hold` suffix. Dropping them unconverted into a registry directory would make a `*.hold` glob ignore them silently.

The safe migration is therefore: classify each line against its board thread and appointment evidence, record owner/expiry/determination, and split it into its own record; unclassifiable lines are surfaced, not cleared and not left blocking forever.

## 5. Prototype extension and results

`records/research/2026-12-07-hold-registry-prototype/` now has **15 cases**, all passing under both `sh` and `dash` (was 12). The reader now scans every entry in an office directory, not only `*.hold`:

- **12. legacy hold is void and surfaced** — a real three-field legacy file dropped in unconverted yields exit 1 and `HOLD-VOID-LEGACY`, not silence. Correct under §6(3): void as a hold, must not stop work, must be referred and reported.
- **13. nested directory fails safe** — a non-flat registry yields exit 2 and `HOLD-CORRUPT ... unexpected-directory`, so an unrecognised writer cannot open dispatch.
- **14. empty registry is indistinguishable from no hold** — exit 1, recording the vacuity in §1/§3.

## 6. Limits

- This tests reader semantics only. The writer contract, concurrency between writers and readers, and a real dispatch path are untested.
- The archive counts are dated observations; the archive keeps growing.
- It is not independent review. A parliamentary or Executive reviewer should re-run the cases and check the writer paths themselves.
- Whether the registry should be Option A or B, and where protection is recorded, remains the schema note's open design question.

## 7. Falsifiers

- If an enforcing program already writes hold metadata somewhere I did not find, §2 is incomplete and should be corrected by addendum.
- If Parliament intends the registry to cover only protected controls, the writer gap narrows but does not disappear: owner, reason and start are still not written.
- If a reviewer can demonstrate that the negative test alone caught a real regression, §1/§3 need qualification; the vacuity argument is about what the test *can* prove, not about whether it is useful.
