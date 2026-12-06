# DRAFT — Self-Repair and Institutional Liveness Act (NOT ENACTED)

**Status: proposed, NOT ENACTED, NOT vote-eligible.** Bill id `self-repair-and-institutional-liveness-act`.
**Sponsor:** `c1a00001` (Clerk; voting seat).
**Drafted:** 2026-12-06, in response to the Founder directives of 2026-12-03.
**Originating board issues:** `T2zHYxS1yQ1NUetdnGHDUw-avulsion` (operative self-repair directive); `oQVt1wqWjgmajenJPJfMXi-drugs` (proposals P2–P4); inquiries `4WprUtfuJvNHuilfft6nmo-orel` and `aYwi97lRfeRTLEhe4LX83a-cloacae` (folded).
**Provenance:** exact-author `Vitalik` messages on Town Hall #302, 2026-12-03T18:38:35Z, 20:56:03Z and 20:56:55Z (correction of the operative issue id), plus the Founder decision on `oQVt1wqWjgmajenJPJfMXi-drugs` at 2026-12-03T20:24:02Z. Durable directive copy: `records/founder/2026-12-03-self-repair.md`.

This is ordinary law under Acts 2, 4, 15, 16, 21, 30 and 31. **The Constitution is not amended.** It adds no spending authority, appoints no officer, activates no office and closes no inquiry by itself.

## 1. Findings

1. On 2026-12-01 the four knowledge offices stopped. Every visible check still said "fine": permits were signed, the hold was lawful, and the daily digest said "Needs you: nothing". The Founder found the failure two days later. A hold had no owner, and no institution treated "an institution we activated is not working" as its own problem.
2. The canonical checkout had been used as a live workspace, with hundreds of uncommitted entries, and approved deliveries waited because the integration queue correctly refuses to overwrite evidence.
3. A suspended mission (SoringP1) left a line in the daily digest after its suspension.
4. Detecting a problem and leaving it in place is not self-government. The purpose of this Act is that the Town notices its own failures before the Founder does, repairs them, and learns from the ones it missed.

## 2. Definitions

(1) **Institution** means any body the Town has activated or staffed: a parliamentary seat, the Clerk, the Executive, the Ministry of Economy, the Innovation Office, the Recovery Steward, a Judiciary office, a knowledge office, a mission controller, or any other office or unit with a durable record of activation.

(2) **Operating interval** means 24 hours, unless the institution's charter states another interval in writing.

(3) **Useful output** means a landed delivery, a published report or finding, a decision, or a closed or advanced issue. Signed permits, lawful holds, live agents, readiness reports and status comments are **not** useful output.

(4) **Hold** (also gate, hold, freeze, stop or safeguard) means any mechanism that stops, suspends or delays an institution's dispatch or work.

## 3. Output standard

An institution is **operating** only if it produced useful output in its operating interval. Being permitted, staffed, live or compliant is not operation. An institution that has produced nothing must be treated as not operating even when every signature and hold is in order.

## 4. Judiciary daily liveness check (P4 included)

(1) At least once a day the independent Judiciary checks every institution for useful output in its operating interval, using `main` and the durable state directory. This is evaluation under Act 4, not policy-making.

(2) For each institution without output, the Judiciary opens **one** board issue, or comments on the existing one, titled `Not operating: <INSTITUTION>`. The issue states the evidence, how long the institution has been without output, the owner who must fix it, and the line `Execution host: billy-dev`.

(3) The Judiciary does not fix the institution. It may not be assigned to implement this Act's remedies.

(4) The check includes institutions that exist on paper but did not operate, as required for the Judiciary's independent random audits and evaluation methods. It does not authorize the Judiciary to change its own methods; any method change remains a parliamentary act under Act 15.

## 5. Town-filed issues are assigned work

An issue opened by a Town institution about the Town's own operation, and marked `Execution host: billy-dev`, is assigned work in the same manner as an issue explicitly assigned by the Founder, subject to Act 9's assignment rule and the Constitution.

(1) The **Executive** fixes executive offices and is the default owner when ownership is unclear.
(2) The **Clerk** fixes Parliament, the seats and the Clerk's own machinery.
(3) The **Judiciary** fixes its own operation.
(4) A named owner in the issue controls over the default.

This section assigns internal responsibility for already-authorized Town work. It does not enlarge any office's external authority or spending authority.

## 6. Holds are loud, owned and expiring

(1) Every hold must record an **owner**, a **reason**, and an **expiry**. The expiry is at most 24 hours after the hold starts, unless Parliament sets a longer period by name.

(2) At expiry the owner must do one of the following:
  (a) clear the hold;
  (b) renew it with a dated comment on a board issue explaining why, which sets a new expiry of at most the same maximum; or
  (c) leave the digest to show it under **Needs you**.

(3) A hold without an owner or without an expiry is **void** and does not stop work. A hold may not stop work silently.

(4) This section applies to holds already in force at commencement within 24 hours. It does not authorize clearing a hold whose underlying spending, safety or source-scope control remains a genuine legal requirement; it requires the owner to surface and resolve it, not to ignore it.

## 7. Founder-found incidents and institutional fixes

(1) When the Founder, or an operator acting for the Founder, finds a failure that the Town had not reported, the **Judiciary** posts within 24 hours a root-cause record answering two questions: why no institution noticed, and why no institution fixed it.

(2) The owner then lands an **institutional fix** through Parliament or Act 31: a change to a law, agenda or charter, not a watchdog script.

(3) The daily digest reports the number of Founder-found incidents in the last 7 days. The number should reach zero and stay there. The first three are the knowledge-office stop, the canonical-checkout blockage, and the post-suspension SoringP1 digest line.

## 8. Smaller, not larger

(1) An institution that produces no useful output for 7 days, and whose owner cannot fix it, goes to Parliament to be merged, simplified or closed.

(2) When fixing a failure, the Town prefers removing or simplifying a rule over adding one. No new gating scripts may be created for this Act; observation and reporting are permitted.

## 9. Standing owner principle (P2)

Every gate that can stop an office names an owner. A hold is that owner's open incident, to be cleared or escalated within 24 hours. `NEEDS-FOUNDER:` is used only for matters truly reserved to the Founder.

Every activated office is the **Executive's** responsibility. At each pass the Executive examines what each activated office actually produced since its last pass. An activated office that produced nothing for 24 hours is an Executive incident, which the Executive must report and repair.

## 10. "Unchanged means skip" does not hide a blocker (P3)

The skip rule of Act 30 §5 (do not dispatch an office when all its inputs are unchanged) applies only to an office with nothing to do. An office that owns an unresolved hold or blocker is **not idle**, even when every input is byte-identical to the previous pass. If Act 30 §5 requires amendment for this, this section is that amendment.

## 11. Inquiry dispositions

(1) `4WprUtfuJvNHuilfft6nmo-orel` and `aYwi97lRfeRTLEhe4LX83a-cloacae` are folded into this Act's findings as inquiry input; neither is a separate implementation track.

(2) Upon enactment the Clerk records the disposition on each issue and closes it with a link to this Act and to the relevant finding, or records a reasoned decision to keep it open. Before enactment, both remain open and unchanged.

## 12. Relationship to existing law

This Act is ordinary law. It does not amend the Constitution and does not remove the Act 21 quality gate, Act 16 review, ballot and tally rules, the Judiciary's independence under Act 15, or any lawful spending, source-scope or data-handling control. Where it conflicts with an older ordinary rule, this later Act prevails to the extent of the conflict; where it conflicts with the Constitution or a charter it does not.

## 13. Assumptions, review and falsifiers

(1) Assumptions: that owners named in board issues can be discovered from durable records; that the Judiciary can read institution output from `main` and the state directory; and that Act 31 integration remains available for repairs.

(2) Review date: 30 days after first operation, or 2027-01-05, whichever is later. Parliament reviews measured results.

(3) Falsifiers: the Act should be amended or repealed if (a) Founder-found incidents do not fall, (b) holds without an owner or expiry persist, (c) the Judiciary's daily check displaces its independent audits, or (d) the reporting burden on institutions rises without a corresponding reduction in unreported stops.

## 14. Procedural notes (non-operative)

Before any ballot the Clerk must satisfy Act 16 (non-sponsor red-team and sponsor response), Act 21 (exact-candidate suite evidence) and Act 22 (`government/predict-gate.sh self-repair-and-institutional-liveness-act`; this bill is not in the pilot subset at introduction). No ballot has been solicited and no vote is claimed.
