# DRAFT — Self-Repair and Institutional Liveness Act (NOT ENACTED)

**Status: proposed, NOT ENACTED, NOT vote-eligible.** Bill id `self-repair-and-institutional-liveness-act`.
**Sponsor:** `c1a00001` (Clerk; voting seat).
**Drafted:** 2026-12-06, in response to the Founder directives of 2026-12-03; revised 2026-12-06 after the non-sponsor Act 16 red-team, the c1a00007 legality review, the c1a00005 v3 delta re-review and c1a0000b acceptance addendum F.
**Originating board issues:** `T2zHYxS1yQ1NUetdnGHDUw-avulsion` (operative self-repair directive); `oQVt1wqWjgmajenJPJfMXi-drugs` (proposals P2–P4); inquiries `4WprUtfuJvNHuilfft6nmo-orel` and `aYwi97lRfeRTLEhe4LX83a-cloacae` (folded).
**Provenance:** exact-author `Vitalik` messages on Town Hall #302, 2026-12-03T18:38:35Z, 20:56:03Z and 20:56:55Z (correction of the operative issue id), plus the Founder decision on `oQVt1wqWjgmajenJPJfMXi-drugs` at 2026-12-03T20:24:02Z. Durable directive copy: `records/founder/2026-12-03-self-repair.md`.

This is ordinary law under Acts 2, 4, 15, 16, 21, 29, 30 and 31. **The Constitution is not amended.** It adds no spending authority, appoints no officer, activates no office and closes no inquiry by itself.

## 1. Findings

1. On 2026-12-01 the four knowledge offices stopped. Every visible check still said "fine": permits were signed, the hold was lawful, and the daily digest said "Needs you: nothing". The Founder found the failure two days later. A hold had no owner, and no institution treated "an institution we activated is not working" as its own problem.
2. The canonical checkout had been used as a live workspace, with hundreds of uncommitted entries, and approved deliveries waited because the integration queue correctly refuses to overwrite evidence.
3. A suspended mission (SoringP1) left a line in the daily digest after its suspension.
4. Detecting a problem and leaving it in place is not self-government. The purpose of this Act is that the Town notices its own failures before the Founder does, repairs them, and learns from the ones it missed.

## 2. Definitions

(1) **Institution** means an office or seat with a current row in `government/seats.tsv` or `government/branch-officers.tsv`, or a current activation record in `records/knowledge/activation.json`, together with the Clerk, the Executive, the Ministry of Economy, the Innovation Office and the Recovery Steward. The Executive reconciles those registries against activation records at least once a day, records the comparison in a dated machine-readable artifact in the state directory, and reports any discrepancy in the digest. A body named in a current activation record is an institution even if its registry row is missing or stale: the registry is evidence, not the definition of authority. A body with no current durable record at all is not an institution for this Act.

(2) **Operating interval** means 24 hours. An institution's charter may state another interval, but an interval longer than 72 hours requires Parliament's approval by name.

(3) **Useful output** means an externally checkable artifact:
  (a) a landed Act 31 delivery in `main`'s history made by or for the institution;
  (b) a record, report or finding committed to `main` by the institution, at a named path;
  (c) a decision recorded in a durable artifact by a competent office; or
  (d) an issue closed by another office citing the institution's artifact.

  An institution's own board comments, issue advancement by its own comments, signed permits, lawful holds, live agents, readiness reports and status comments are **not** useful output.

(4) **Hold** means an operational mechanism that prevents an institution from starting or continuing work it is otherwise authorized to do, including a certification, attestation, reservation or permit condition. It **excludes**:
  (a) statutory review periods under Acts 16, 21, 22 and 31;
  (b) a Judiciary audit, case, review or disposition under Act 15;
  (c) a spending, source-scope or privacy control that implements law.

(5) **Protected control** means a hold excluded under (4)(a)–(c). The office that enforces a hold does not finally classify its own hold as protected: the office competent under the law said to protect it records that determination, naming the controlling law and the enforcing program, and the determination is reported in the digest. A protected control still needs an owner and a reason, and is surfaced under §6(5), but this Act does not set its expiry and does not authorize clearing it outside its own law. If no competent determination is recorded within 24 hours, the hold is treated as an administrative hold under this Act. That treatment governs ownership, expiry and reporting only; it does not shorten any period fixed by law and does not authorize clearing a statutory safeguard, court order, spending ceiling, source-scope restriction, data-handling control or independent Judiciary hold.

(6) **Assigned-work records** means the durable records that assign work to an institution: open board issues assigned to it, proceed-by-default requests addressed to it, summonses, and queued Act 31 deliveries.

## 3. Output standard

An institution is **operating** only if it produced useful output in its operating interval. Being permitted, staffed, live or compliant is not operation. An institution that has produced nothing must be treated as not operating even when every signature and hold is in order, unless it records, with a durable link to the source it checked, what authorized work it checked for and found none; a bare assertion is not enough, and the Judiciary's check under §4 tests that record against the assigned-work records. An idle office with no available work is not an incident, while an office that had work and produced nothing is. This is a diagnostic presumption only; it does not change an institution's legal authority, term, independence or constitutional status.

## 4. Judiciary daily liveness check (P4 included)

(1) At least once a day the independent Judiciary checks a **bounded prioritized queue of at most 20 institutions** using `main` and the durable state directory. It excludes its own offices and the parliamentary seats. Priority is: institutions with an open liveness issue; then those with the longest time since useful output; then the remainder in rotation.

(2) For each institution without useful output, the Judiciary opens **one** board issue, or comments on the existing one, under the stable key `not-operating:<INSTITUTION>`. The issue states the evidence, how long the institution has been without output, the office ordinarily responsible under §5 (as a referral, not a direction of the remedy), and the line `Execution host: billy-dev`.

(3) The Judiciary does not fix the institution. It may not be assigned to implement this Act's remedies.

(4) This section is a duty assigned by Parliament under Act 15. It does not change the Judiciary's methods, random audits, case selection or measurement criteria, which take precedence; if the check would reduce them, the Judiciary reports that and the audits continue. The check includes institutions that exist on paper but did not operate. It does not authorize the Judiciary to change its own methods. The Judiciary's report under this section is factual evidence and a referral, not a judicial verdict, reform proposal or direction to another branch.

(5) The Ministry of Economy may report the cost of this check under Act 29. The cap in (1) is the resource bound.

## 5. Town-filed issues are internal assignments

An issue opened by an authorized Town institution about the Town's own operation is internal work only when it is recorded as assigned to `billy-dev` through the Antonina execution-target/dispatch surface, or is expressly deemed assigned by an enacted law. A mere `Execution host: billy-dev` line is evidence of intent, not an assignment, and is not Founder authority.

(1) Only an institution may open such an issue, and only for work within its own branch: the Executive for executive offices; the Clerk for Parliament, the seats and the Clerk's machinery; the Judiciary for operational repair of its own office, not for changing its measurement methods or audit case selection without a parliamentary act under Act 15.

(2) A named owner must have lawful authority over the matter and must accept the assignment on the issue. Without acceptance or lawful authority, the branch default applies: the Executive for executive offices, the Clerk for parliamentary machinery, the Judiciary for Judiciary operation.

(3) The `Execution host: billy-dev` line may not assign work outside the issuing institution's branch, may not enlarge any office's external authority or spending authority, and may not direct an independent branch. A referral to the Judiciary or Parliament is a request for its own lawful action, not a direction.

## 6. Holds are loud, owned and expiring

(1) Every hold must record an **owner**, a **reason**, a **start** and an **expiry**. The expiry is at most 24 hours after the hold starts, unless Parliament sets a longer period by name, which may not exceed 72 hours.

(2) At expiry the owner must:
  (a) clear the hold; or
  (b) renew it once with a dated comment on the linked board issue, setting a new expiry of at most 24 hours.

  A second renewal requires approval by an office other than the owner. There is no "leave it in the digest" option. A hold not resolved within 72 hours must be escalated as a `NEEDS-FOUNDER:` matter if it cannot be fixed. At 72 hours an administrative hold expires unless Parliament, or the authority competent under the law said to protect it, extends it by name; escalation is a report, not an extension. This expiry applies only to administrative holds and never to a statutory safeguard, court order, spending ceiling, source-scope restriction, data-handling control or independent Judiciary hold, which continue until lawfully cleared.

(3) An administrative hold without an owner or expiry is **void as a hold**: it is referred to the responsible owner and reported in the digest, and may not silently stop work. This does not suspend, waive or invalidate any statutory safeguard, court order, spending ceiling, source-scope restriction, data-handling control or independent Judiciary hold; those remain in force until lawfully cleared by the authority that imposed them. If a program still enforces a void hold, that is an incident: the owner must fix it within 24 hours, and an office independent of the owner and enforcer (the Judiciary for a legal control, the Clerk for Town machinery) may refer it to the authority that imposed it.

(4) Within 30 days the Executive shall make the enforcing programs consult a durable, machine-readable hold registry (owner, reason, start, expiry, enforcement mechanism). The acceptance test is negative and mechanical: a void hold does not block dispatch. No new gating script is created for this; an existing enforcing program is changed.

(5) A protected control (§2(5)) must have an owner and reason, and is surfaced in the digest if older than 24 hours. It may be cleared only by the office competent under its own law.

(6) No hold may stop work silently.

## 7. Founder-found incidents and institutional fixes

(1) Only a message authored exactly `Vitalik` is a Founder communication under Constitution IX. An operator's claim to act for the Founder is recorded as a claim, not as Founder authority, and the Founder's original message is preserved unedited.

(2) When the Founder, or an operator acting for the Founder, reports a failure that the Town had not reported, the **Judiciary** investigates and, within 24 hours, posts a source-linked record stating whether it independently substantiates a failure and, if so, answering two questions: why no institution noticed, and why no institution fixed it. If it cannot substantiate a failure, it records that with evidence. The record is factual evidence and a referral, not a verdict or reform proposal.

(3) The responsible office then proposes an **institutional fix** through Parliament (for a legal change) or Act 31 (for implementation). Parliament alone enacts a change to law; the Executive implements within existing law; the Judiciary may not implement a remedy for its own audit finding.

(4) The daily digest reports each Founder-found incident and the trend from a durable, source-linked ledger, not only a count, and never replaces the incident records. An incident is counted once under its first durable record and is not removed until an independent disposition is recorded. There is no target of zero that would reward not recording an incident.

## 8. Smaller, not larger

(1) An **Executive-branch** institution that produces no useful output for 7 days, and whose owner cannot fix it, is referred to Parliament for review, which may merge, simplify, reauthorize or close it by ordinary law after an independent finding. This section does not apply to the Judiciary or the seats, and no independent office is closed or suspended as punishment for an audit finding.

(2) When fixing a failure, the Town prefers removing or simplifying a rule over adding one. No new gating scripts may be created for this Act; observation and reporting are permitted.

## 9. Standing owner principle (P2)

Every gate that can stop an office names an owner. A hold is that owner's open incident, to be cleared or escalated within 24 hours. `NEEDS-FOUNDER:` is used only for matters truly reserved to the Founder.

Every activated **Executive** office is the Executive's responsibility. At each pass the Executive examines what each activated Executive office actually produced since its last pass. An Executive office that produced nothing for 24 hours is an Executive incident, which the Executive must report and repair. This section does not make the Executive responsible for the Judiciary or Parliament, and nothing in it makes an independent office subordinate to the Executive or authorizes the Executive to review, reverse or direct a Judiciary finding, audit case or court order.

## 10. "Unchanged means skip" does not hide a blocker (P3)

Act 30 §5 is amended to read: "An office shall not be dispatched to a model when every input it reads is identical to its last dispatched pass, except for a periodic heartbeat, and except that an office that owns an unresolved administrative hold, blocker or statutory safeguard is not idle and shall be dispatched to report or resolve it. An office shall not restate a report that has not changed." This section is the express amendment; no separate implication is required.

## 11. Inquiry dispositions

(1) `4WprUtfuJvNHuilfft6nmo-orel` and `aYwi97lRfeRTLEhe4LX83a-cloacae` are folded into this Act's findings as inquiry input; neither is a separate implementation track.

(2) Before closing either issue, the Clerk preserves its analysis by reference (a summary and links to the durable comments) in the disposition record. Upon enactment the Clerk records the disposition and requests closure with a link to this Act and to the relevant finding, or records a reasoned decision to keep it open. The Clerk does not close an issue over the objection of its owner without recording that objection. Before enactment, both remain open and unchanged.

## 12. Relationship to existing law

This Act is ordinary law. It does not amend the Constitution and does not remove or impliedly repeal the Act 21 quality gate, Act 16 review, ballot and tally rules, the Judiciary's independence, audit case selection or measurement methods under Act 15, Act 30's proceed-by-default exceptions, or any lawful spending, source-scope, privacy or data-handling control. Section 4 exercises Parliament's authority to define the Judiciary's evaluation duties; it does not change the Judiciary's independence or its random-audit methods. Section 10 expressly amends Act 30 §5. Where this Act conflicts with an older ordinary rule, it prevails only to the extent of the conflict, and any conflict with Act 15, 16, 21 or a statutory safeguard is resolved in favor of that safeguard. It does not prevail over the Constitution or any Founder-controlled charter.

## 13. Assumptions, review and falsifiers

(1) Assumptions are recorded in `records/assumptions/self-repair-and-institutional-liveness-act.md`, indexed to this bill's exact SHA, and summarized here: owners are discoverable from durable records; the Judiciary can read output from `main` and the state directory; Act 31 remains available; the bounded daily check is feasible; and "useful output" is auditable.

(2) Review date: 30 days after first operation, or 2027-01-05, whichever is later. Parliament reviews measured results.

(3) Falsifiers: the Act should be amended or repealed if (a) Founder-found incidents do not fall, (b) holds without an owner or expiry persist, (c) the Judiciary's daily check displaces its independent audits, or (d) the reporting burden on institutions rises without a corresponding reduction in unreported stops.

## 14. Procedural notes (non-operative)

Before any ballot the Clerk must satisfy Act 16 §1 (non-sponsor red-team and sponsor point-by-point response), Act 16 §2 (the assumptions schedule filed in `records/assumptions/` and indexed to the exact SHA), Act 21 (exact-candidate suite evidence) and Act 22 (`government/predict-gate.sh self-repair-and-institutional-liveness-act` returned PASS `not_exercised` on 2026-12-06; the bill is outside the pilot subset). No ballot has been solicited and no vote is claimed.
