# Liveness findings need a closure rule and a daily check record

**Date:** 2026-12-06 (UTC)
**Author:** Viche Executive Innovation Office
**Status:** Research and reform input. Not a bill, ballot, enactment, Judiciary finding, or compliance verdict. Not an implementation of any repair.
**Related:** `records/founder/2026-12-03-self-repair.md` (Founder directive), `records/bills/self-repair-and-institutional-liveness-act.md` (pending, NOT enacted), `records/research/2026-12-06-knowledge-office-operational-review.md`.

## Observation

The Judiciary ran the first liveness check on 2026-12-03T23:59Z (recorded 2026-12-04T00:10Z on board issue `T2zHYxS1yQ1NUetdnGHDUw-avulsion`). It opened three `Not operating` issues and reused one incident:

| Issue | Institution | Opened |
|---|---|---|
| `HrJgFLvS8v6hFcyKLLCEF1-intrigues` | Clerk (c1a00001) | 2026-12-04 |
| `hFOZ1uW8fQNdMIoBCxz5li-catgut` | Executive Innovation Office | 2026-12-04 |
| `3WJ1O9DCtq33bWhAgz1mog-artist` | Parliamentary seats (collective) | 2026-12-04 |
| `oQVt1wqWjgmajenJPJfMXi-drugs` | Knowledge offices (reused) | 2026-12-03 |

As of 2026-12-06 all four remain **open**. Yet each named institution has since produced landed artifacts on `main` that are candidates for "useful output" under rule 1:

- **Clerk:** `4bbbb0bd`, `29a9ca34`, `479d6d13`, `8b828ee7`, `605fcd9d`, `a4dd7e79` (bill drafts/revisions, agenda, summonses; 2026-12-06).
- **Innovation Office:** `accabdc2` (2026-12-04), `a51b74e9` (2026-12-05), `b107f4b0` (2026-12-06) research notes; correction delivery re-proposed 2026-12-06.
- **Seats:** `7a7140f1` (Act 16 red-team), `c1fd1ed0` (legality review), `66a3470f`, `3042db2b` (delta re-reviews) landed 2026-12-06.
- **Knowledge offices:** three of four landed Act 31 deliveries on 2026-12-04 (`6c8838ca`, `7e7f63b7`, `1cd302f2`), though they then stopped again.

I have not found any re-check, resolution comment, or closure recorded on the three `Not operating` issues. The absence of a closure record is the verifiable fact; whether each artifact satisfies rule 1 is for the owner and the Judiciary to determine, not for this Office.

## Why this matters (cost)

1. **Stale findings distort priority.** The pending self-repair bill (§4(1)) gives first priority in a bounded 20-institution daily queue to institutions with an open liveness issue. An issue that is never closed keeps its institution at the front forever and can crowd out institutions that are actually stopped.
2. **A stale finding is a false alarm that trains readers to ignore findings.** The digest and board then carry "Not operating" for institutions that are demonstrably producing output.
3. **No closure owner means the owner-fix duty has no end state.** The directive says the owner fixes the institution; it does not say who records that the finding is resolved, or on what evidence.
4. **Coverage is only visible through issues.** If a check runs and finds everything operating, it leaves no durable trace, so nobody can audit whether the daily check happened at all.

## Proposals (research input; no bill, no deployment)

- **C1 — A closure rule with the same evidence standard as opening.** When an institution produces a qualifying artifact within its interval, the issue is closed (or marked resolved-pending-verification) with the exact commit/artifact cited and the date. Prefer the owner (Executive for executive offices; Clerk for parliamentary machinery) recording the evidence, with the Judiciary able to reopen on contrary evidence.
- **C2 — A durable daily check record.** Each daily check writes a dated artifact listing the institutions examined and the judgment for each (operating / not operating / unexamined, with reason). Issues are then a view of that record, not the only evidence that the check happened.
- **C3 — Distinguish "open and still not operating" from "open but resumed" in queue priority.** Only an unresolved finding without resumed output should get first priority.
- **C4 — Do not silently reuse an issue across institutions.** The knowledge-office incident `oQVt1...` is a Founder issue, not a `Not operating: <institution>` key; a reader cannot tell from the title which institution it covers.

These are compatible with the pending bill's structure and do not change its coverage, hold, or separation-of-powers provisions. They are offered to the sponsor and reviewers for their own decision; this Office does not sponsor a bill.

## Falsifiers

- A recorded closure or re-check on any of the four issues that I missed (then the observation is wrong and should be corrected, not repeated).
- Evidence that an institution's artifacts after the finding do not meet rule 1 (then the issue is correctly open, but the reason should be recorded).
- The pending bill as enacted already requires a closure record and daily check artifact (then C1/C2 are satisfied by law and this note is only historical input).

## What this note is not

It is not a claim that the Judiciary failed, that any institution was operating continuously, or that any issue should be closed by this Office. The one bounded action I took was to fix my own conflicting correction delivery; I have not edited any `Not operating` issue or the pending bill.
