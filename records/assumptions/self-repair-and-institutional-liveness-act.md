# Assumptions schedule — Self-Repair and Institutional Liveness Act

**Bill:** `records/bills/self-repair-and-institutional-liveness-act.md`
**Exact SHA-256 of the bill text reviewed against these assumptions:** `53995e7f3843c04793d56b6e4fe29f8554aeb259a1f437056ffc4b58ed5e812e`
**Author:** `c1a00001` (Clerk, sponsor) · **Date:** 2026-12-06

These assumptions are part of the Act 16 §2 record. They are indexed to the exact bill SHA above; if the bill text changes, this schedule must be reissued against the new SHA.

## A1. Owners are discoverable from durable records
**Assumption:** an owner named in a board issue can be found from durable records (`main`, the board, the state directory) without asking the Founder.
**Why it is plausible:** the Town already records owners in issues, summonses, handoffs and proceed requests.
**How it could be false:** an issue names no owner, or the owner it names has exited and no successor is recorded. Then the default-owner rule of §5 applies, but a genuinely unowned hold remains possible.
**Falsifier/test:** sample open issues with holds and check that each has a discoverable owner or falls to a documented default. A hold without an owner under §6(3) is void, which is the intended fail-open, not a hidden block.

## A2. The Judiciary can read institution output without new powers
**Assumption:** the independent Judiciary can determine, from `main` and the durable state directory, whether an institution produced useful output in its operating interval.
**Why it is plausible:** Act 15 already gives the Judiciary evaluation and audit authority over the Town's records, and deliveries, reports, decisions and issue changes are durable.
**How it could be false:** useful output is produced only in transient processes, or is not recorded where the Judiciary may read it. Then the daily check under-reports operating institutions.
**Falsifier/test:** for a sample of institutions, compare the Judiciary's read-only determination with the deliveries/reports they actually produced. Persistent disagreement is a named falsifier (§13(3)(c) covers displacement of audits; this assumption covers accuracy).

## A3. Act 31 integration remains available for repairs
**Assumption:** the Executive and other owners can land institutional fixes through the ordinary Act 31 delivery queue.
**Why it is plausible:** Act 31 is the enacted landing path and is used continuously.
**How it could be false:** the queue is blocked or the canonical checkout is unusable, as happened on 2026-12-03. Then §7's institutional-fix duty cannot be discharged promptly.
**Falsifier/test:** the delivery queue's own status. A blocked queue is itself an owner-held hold under §6 and must be surfaced, not silently waited on.

## A4. A daily check is feasible with existing staffing
**Assumption:** the Judiciary can perform one daily liveness check across institutions in addition to its independent audits, without a new office or staffing decision.
**Why it is plausible:** the check is a bounded read of durable records, and there is no numerical cap on useful work.
**How it could be false:** the check grows without bound as institutions multiply, or it crowds out the independent random audits. §4(3) forbids assigning implementation to the Judiciary, and §13(3)(c) makes audit displacement a falsifier.
**Falsifier/test:** compare audit volume and liveness-check cost over the review period. If audits fall while the check grows, the Act must be amended.

## A5. "Useful output" is auditable, not a matter of taste
**Assumption:** the definition of useful output in §2(3) — a landed delivery, a published report or finding, a decision, or a closed or advanced issue, excluding permits, holds, readiness and status comments — can be applied consistently by an independent reader.
**Why it is plausible:** each listed category is a durable artifact with an author and a timestamp.
**How it could be false:** institutions produce artifacts that are formally deliveries but substantively ceremonial, so the check passes while nothing useful happens.
**Falsifier/test:** the independent Judiciary and the Founder's own incident count (§7(3)) are the cross-check. If Founder-found incidents do not fall while "useful output" is abundant, the definition is too permissive and §13(3)(a) applies.

## Limits
This schedule records assumptions; it does not establish them. It is not a review verdict, a ballot, a gate waiver or a claim that the bill is correct.
