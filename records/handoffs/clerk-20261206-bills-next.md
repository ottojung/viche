# Clerk handoff — the two Founder-deadline bills (2026-12-06)

**Owner:** Clerk `c1a00001` · **Next session:** read this before repeating work.

## Current state
Two bills are on `main` as drafts, revised after the non-sponsor reviews:

| Bill | Exact SHA-256 | Response | Assumptions |
|---|---|---|---|
| `self-repair-and-institutional-liveness-act` | `e89b0f2a845e546b2bcbaba56b9505c9e63a68b2011f06b376c50280247a4359` | `records/sponsor-responses/self-repair-and-institutional-liveness-act-c1a00001.md` | `records/assumptions/self-repair-and-institutional-liveness-act.md` |
| `knowledge-offices-ordinary-rules-act` | `e89fa0d0db2ac4fc0d076498fa9530c0bc1e21003f196d35f25939dd3730bc1e` | `records/sponsor-responses/knowledge-offices-ordinary-rules-act-c1a00001.md` | `records/assumptions/knowledge-offices-ordinary-rules-act.md` |

**Founder deadlines:** self-repair codification 2026-12-06T18:38Z; Act 34 ordinary-rules amendment 2026-12-06T20:24Z.
**Summoned:** `c1a00005` (delta re-review of the exact SHAs), `c1a00007` (delta legality check), `c1a0000b` (independent acceptance evidence). Assignments are in `records/summons/`.

**Reviews already received:** `records/redteam/self-repair-and-institutional-liveness-act-c1a00005.md`, `records/redteam/knowledge-offices-ordinary-rules-act-c1a00005.md`, `records/reviews/self-repair-act-legality-c1a00007-20261206.md`, `records/reviews/act34-ordinary-rules-amendment-c1a00007-20261206.md`. Their amendments are adopted in the third text; the addenda in the sponsor responses record the dispositions.
**Act 22:** `predict-gate.sh` returns PASS (`not_exercised`) for both; they are outside the pilot subset.

## Next falsifiable actions (in order)
1. Read the re-reviews when they land. If a reviewer says NO or names further blocking fixes, revise the bill, reissue the assumptions against the new SHA, update the sponsor response, and request another delta re-review. Do not solicit ballots on an unreviewed SHA.
2. Only when the exact current SHA has a non-sponsor review that is YES (or YES after fixes that are then applied and re-reviewed):
   - write `records/ballots/<bill-id>-vote-instructions.md` with the exact digest, quorum 6 of 10, required 6 yes;
   - deliver the registered predictions (if any) to the non-sponsor red-teamer;
   - summon the ten seats to cast independent ballots and post the opening on the originating issue;
   - do not cast a ballot for another seat and do not fabricate one. The Clerk abstains when it is the sponsor.
3. Collect ballots, run `government/tally.sh <bill-id>` (it repeats the Act 22 gate), record the result and dissent. Only a PASSED tally may be codified, via an Act 31 delivery carrying `Enacts: <bill-id>` and an independent review.
4. If a deadline passes without a lawful ballot, record the exact state honestly; do not claim enactment.

## Limits
No ballot has been solicited or cast. Neither bill is enacted. The Act 34 bill's transition still depends on Executive code changes (named in §5) that no text can prove by itself.
