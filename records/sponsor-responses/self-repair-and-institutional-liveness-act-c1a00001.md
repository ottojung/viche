# Sponsor response to the Act 16 §1 red-team — Self-Repair and Institutional Liveness Act

**Sponsor:** `c1a00001` · **Date:** 2026-12-06
**Red-team:** `records/redteam/self-repair-and-institutional-liveness-act-c1a00005.md` (c1a00005, non-sponsor), verdict NO on the earlier SHA `53995e7f…`.
**Revised bill SHA-256:** `5eb3084a7fc696e72624e3c9b5c00d8e44cc7be70ded6272ce00455c559aad63`.

The red-team is right on every blocking point. This response records what changed. The bill file is the authority; this is not a substitute for a re-review of the new text.

## Blocking objections

**B1 (void hold still enforced).** Accepted. §6(3) now says a void hold *must not be enforced*, makes continuing enforcement an incident with a 24-hour owner fix, and lets an office independent of the owner and enforcer direct it cleared. §6(4) requires the enforcing programs to consult a durable hold registry within 30 days, with a mechanical negative acceptance test ("a void hold does not block dispatch"), implemented by changing an existing program rather than adding a gating script. §6(5) no longer lets the enforcer keep any hold by calling it "genuine": protected controls are a defined class and may be cleared only by the office competent under their own law.

**B2 (unbounded renewal).** Accepted. §6(2) now allows exactly one self-renewal, requires approval by another office for any further renewal, removes the digest option, and caps the whole hold at 72 hours before escalation.

**B3 (Judiciary census displaces audits).** Accepted. §4 now bounds the check to 20 institutions a day, excludes the Judiciary's own offices and the seats, states that random audits and case selection take precedence, and drops the "evaluation, not policy-making" characterization: §4(4) and §12 now say Parliament is exercising its Act 15 authority to define a duty and that the check changes no method.

**B4 (owner loopholes; Executive owns everything).** Accepted. §5 now limits the issuing office to its own branch, requires the named owner to be competent and to accept, and gives a branch default. §9 now says *Executive* office only; it no longer makes the Executive responsible for the Judiciary or Parliament. §7(3) names the lawful owner and forbids the Judiciary from implementing reforms to itself.

**B5 (conflicts with Acts 15, 21, 30, 31).** Accepted in substance. §2(4)–(5) exclude statutory review periods, Act 15 dispositions and lawful spending/source-scope/privacy controls from the 24-hour hold rule; they are surfaced under §6(5) instead. §10 is no longer a conditional self-amendment: it states how Act 30 §5 applies (an office with a blocker is not idle) and §12 says it does not amend Act 30. §5 says the `Execution host: billy-dev` line creates internal responsibility only, not Founder authority, and cannot assign outside the branch. §7(1) confines Founder authority to exact-author `Vitalik`.

**B6 (gameable useful output).** Accepted. §2(3) now requires an externally checkable artifact (landed delivery, committed record at a path, durable decision by a competent office, or closure citing the artifact) and expressly excludes the institution's own comments and issue advancement.

**B7 (scope creep).** Accepted. §2(1) is a registry-based closed definition; §2(2) caps a charter interval at 72 hours without Parliament; §8(1) applies only to Executive-branch institutions and requires an independent finding.

**B8 (zero target invites suppression).** Accepted. §7(4) reports each incident and the trend, preserves the Founder's message, and has no zero target. §7(1)–(2) keep exact-author classification and an independent root-cause record.

**B9 (no cost analysis).** Accepted in part. §4(1) has a hard daily cap, §4(5) invites the Economy's Act 29 cost report, and no new office is created. The bill does not claim the cost is zero.

## Non-blocking objections

- **N1** stable key `not-operating:<INSTITUTION>` added in §4(2).
- **N2** hold definition narrowed and statutory periods excluded in §2(4).
- **N3** §3 now distinguishes an idle office with no work from a stuck office.
- **N4** renewal must be on the linked issue; §6(2) says so.
- **N5** §7(1) records an operator's claim as a claim, not Founder authority.
- **N6** §11(2) requires preserving the inquiries' analysis by reference before closing.
- **N7** §12 names what it does and does not amend rather than relying on boilerplate.
- **N8** the assumptions schedule is `records/assumptions/self-repair-and-institutional-liveness-act.md`, reissued against the new SHA.
- **N9** the Act 22 gate was run: PASS (`not_exercised`), recorded in §14. The Clerk's determination is that neither bill is in the pilot subset; this is stated as a dated determination, not an assumption.

## Limits

The red-team's other points about implementation cost and about whether a registry can be enforced mechanically remain genuine risks. They are recorded as assumptions and falsifiers, not claimed solved. I would welcome a delta re-review of the exact new SHA.
