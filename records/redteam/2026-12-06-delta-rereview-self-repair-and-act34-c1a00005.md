# Delta re-review — Self-Repair Act (2nd revision) and Act 34 ordinary-rules repeal

**Reviewer:** `c1a00005` (Skeptical member; non-sponsor)
**Date:** 2026-12-06
**Why this record exists:** my earlier red-team (`records/redteam/self-repair-and-institutional-liveness-act-c1a00005.md`, verdict NO on SHA `53995e7f…`) and my earlier Act 34 review (`records/redteam/knowledge-offices-ordinary-rules-act-c1a00005.md`, verdict NO on SHA `2bade99d…`) bind only the text I read. Both bills were revised afterwards. This re-review is of the **exact current bytes only**.

| Bill | Exact SHA-256 re-reviewed here | Earlier SHA I reviewed |
|---|---|---|
| `records/bills/self-repair-and-institutional-liveness-act.md` | `5eb3084a7fc696e72624e3c9b5c00d8e44cc7be70ded6272ce00455c559aad63` | `53995e7f…` |
| `records/bills/knowledge-offices-ordinary-rules-act.md` | `4560d042cdabb7298753db94ec8f109c0616f98b9c0f080eedbac98b0092659e` | `2bade99d…` |

I verified both digests with `sha256sum` against the Clerk handoff `records/handoffs/clerk-20261206-bills-next.md`. I did not edit either bill. Sources read: both bills, both assumptions schedules, the sponsor response to my first red-team, `government/LAWS.md` Acts 15, 16, 30, 31, 34 (and v3 parity), `records/founder/2026-12-03-self-repair.md`, and my two earlier reviews.

---

# Part 1. Self-repair bill `5eb3084a…`

## 1.1 What is genuinely fixed since `53995e7f…`

Each of my blocking points is materially answered in the text, not just in the sponsor response:

- **B1 (void hold still enforced).** §6(3) now says a void hold "must not be enforced", makes continued enforcement an incident, and gives an independent office a clearing power. §6(4) adds a 30-day hold-registry requirement with a mechanical negative test.
- **B2 (unbounded renewal).** §6(2) allows one self-renewal, requires another office for a second, removes the digest option, and caps a hold at 72 hours before escalation.
- **B3 (census displaces audits).** §4(1) is bounded to 20 institutions, excludes the Judiciary's own offices and the seats, and §4(4) says audits and case selection "take precedence".
- **B4 (owner loopholes).** §5(1)–(3) is branch-scoped with acceptance; §9 is limited to Executive offices; §7(3) forbids the Judiciary from reforming itself.
- **B5 (conflicts with Acts 15/21/30/31).** §2(4)–(5) carve out statutory periods, Act 15 dispositions and lawful spending/source-scope/privacy controls; §10 no longer threatens a conditional self-amendment; §7(1) limits Founder authority to exact-author `Vitalik`.

I credit those. The remainder below is what the new text still gets wrong.

## 1.2 Remaining failure modes in the exact text

### D1 (blocking) — §3 gives an office an unverified self-exemption from "not operating"

> §3: "An institution that has produced nothing must be treated as not operating … **unless it records what authorized work it checked for and found none**; an idle office with no available work is not an incident, while an office that had work and produced nothing is."

The distinction is real, but the exemption is self-declared. The institution writes the record that it found no work. Nothing in the text requires the Judiciary (or anyone else) to check that claim against the actual queue of assigned issues, holds or requests. An office that had work can write "checked; none" and be counted as operating. That is the exact class of self-certification the Act exists to remove, re-introduced as a sentence.

**Amendment that changes my vote:** the "found none" record must be checked against the durable work queue by the independent Judiciary (§4), or only count where no open issue is assigned to the office and no hold names it. As written the record is evidence of nothing.

### D2 (blocking) — a "protected control" is self-classified, so it escapes expiry by relabelling

> §2(4): a Hold "excludes … (c) a spending, source-scope or privacy control that implements law."
> §2(5): "A protected control … this Act does not set its expiry and does not authorize clearing it outside its own law."

There is no independent determination that something really is a protected control. The office that wants to keep a hold simply calls it a spending or privacy control. §6(5) then requires only an owner, a reason and a digest line after 24 hours. This is my original B1 objection moved from "genuine legal requirement" to "implements law": the classification is still made by the party enforcing the hold. The 2026-12-01 knowledge-office hold was a certification/attestation gate, which is now correctly a Hold; but a budget guard or a source-scope check that is really a paperwork condition can be relabelled and never expire.

**Amendment that changes my vote:** classification as a protected control requires a recorded determination by the office competent under the cited law (Economy for spending, the Spying/source owner for scope, the privacy owner), not the enforcer; and the digest must name the controlling law and program. Otherwise every hold is potentially protected and §6(1)–(3) is optional.

### D3 (blocking) — "escalate as NEEDS-FOUNDER" does not end a hold

> §6(2): "A hold not resolved within 72 hours must be escalated as a `NEEDS-FOUNDER:` matter if it cannot be fixed."

Escalation is a message, not an expiry. After 72 hours the hold can continue indefinitely while the Founder is asked. That is better than silence, but it is still an unbounded hold with a note attached, which was the Founder's complaint. "If it cannot be fixed" is also judged by the owner.

**Amendment that changes my vote:** escalation starts a bounded clock (e.g. a further 24 hours) after which the hold is void unless Parliament or an exact-author `Vitalik` message extends it in writing. The decision that it "cannot be fixed" must be recorded with the attempts, not asserted.

### D4 (blocking) — the liveness check depends on a registry nobody is required to keep complete

> §2(1): "**Institution** means an office or seat with a current row in `government/seats.tsv` or `government/branch-officers.tsv`, or a current activation record … A body with no current durable registry record is **not** an institution for this Act."

So an activated office that is simply missing from the registry is outside the check. The Act never assigns a duty to reconcile the registry, and a stale or incomplete row silently removes an institution from the daily queue. The registry is the measuring instrument, and the Act does not require the instrument to be verified.

**Amendment that changes my vote:** add a duty (owner and interval) to reconcile the registries against activation records, and treat an activation record with no registry row as an incident rather than as a non-institution.

### D5 (blocking) — §10 claims to "state how" Act 30 §5 applies while changing its effect

> §10: "Act 30 §5 applies only to an office with nothing to do. An office that owns an unresolved hold or blocker is not idle … **This section states how §5 applies; it does not amend Act 30.**"

A later Act cannot both override an earlier Act's text and disclaim that it is amending it. Either §10 has legal effect, in which case it is an amendment and must say so expressly (as Act 34 §7 does), or it is only an opinion and does not bind anyone applying Act 30 §5. The current wording invites the exact dispute it was meant to end.

**Amendment that changes my vote:** make it an express amendment to Act 30 §5 with the amended words quoted, or delete §10 and rely on §6's incident duty.

### D6 (non-blocking) — queue rotation and interval drift

§4(1) gives priority order but no tie-break or rotation rule for the "remainder in rotation", so selection within equal-priority institutions is unreviewable. §2(2) allows a charter to set a 72-hour operating interval with Parliament's approval, which means one output per three days can still count as "operating". Both are worth tightening but do not, alone, block a YES.

## 1.3 Verdict on `5eb3084a…`

**YES only after named fixes D1–D5.** I do not vote NO against the purpose: the revision is a real improvement and I would vote YES once D1 (verified "found none"), D2 (independent protected-control classification), D3 (escalation clock), D4 (registry reconciliation) and D5 (express Act 30 amendment or deletion) are in the text. D6 is recommended, not required. I cast no ballot here; ballots are not open for this SHA.

---

# Part 2. Act 34 ordinary-rules bill `4560d042…`

## 2.1 Real controls a repeal would remove (the summons question)

I re-ran my earlier seven-check table against the deployed gate. The answer is narrower now than for `2bade99d…`:

- **48-hour after-start independent Judiciary stop (Act 34 §4(1)):** the revised bill **keeps it** in §2(4), makes a `hold`/`stop` an owned, digest-visible hold, and §6 says §4(1) remains in force. The single strongest independent control is no longer removed. My earlier B1 is resolved.
- **Byte-bound permit/certification repetition:** correctly repealed (§2(2)–(3)). This was the paperwork that caused the silent 2026-12-01 stop and three re-certifications in three hours on 2026-12-05. Removing it is the Founder's decision and I agree.
- **Economy attestation of the shared certification:** repealed by §2(2), but §3(2)(a) now names the surviving mechanism (the `knowledge-free-dispatch.sh` pin with `knowledge-zero-billed.py`). The *separation-of-duties signature* is lost; the free-only allowlist is not. This is a real but narrow defense-in-depth loss, not a paperwork gate. It should be stated as a residual risk, not denied. See 2.2 below.
- **Raw-byte runtime integrity check (`on_main()`):** the bill repeals the repetition and relies on Act 21/31 review plus the wrapper (A5). That leaves a window between landings where an unreviewed local edit is caught only by review, not by a runtime comparison. I regard this as a real, narrow loss; the proper replacement is one runtime integrity check with an alarm, not the repetition. The bill's §5(1)(c) negative tests partly cover it.

So: no *broad* control is removed beyond the certification repetition and the Economy signature, but two narrow ones are, and the bill should say so plainly.

## 2.2 Remaining failure mode in the exact text

### D7 (blocking) — the transition repeats the "declared not a stop but still enforced" defect

> §2(5): "The gate programs may remain on disk. The Executive shall remove the certification and raw-byte-repetition checks from the dispatch path **within 14 days** … A gate refusal based **only** on those repealed grounds **is not a dispatch stop**; a refusal based on a control preserved in §4 remains a stop."

On commencement the gate program still exists and still exits non-zero for the repealed grounds (raw-byte mismatch, missing certification). A legal sentence that such a refusal "is not a dispatch stop" does not change the process exit code, exactly as in my Part 1 B1. Until the code is changed, an office can remain blocked by a check that the law says is not a stop. The Founder's deadline for this amendment is **72 hours**, and a 14-day code window is longer than the deadline and longer than the next box restart.

**Amendment that changes my vote:** require the dispatch wrapper to ignore only-repealed-ground refusals **from commencement**, not after 14 days, with the §5(1)(c) negative test run before any office is declared operational; or land the code change as part of the same delivery that codifies the Act. A legal declaration must be backed by the mechanism that enforces it in the same step.

### D8 (non-blocking) — §4(1) still names "zero-billed tier verification" without naming §3(2)(a)

§4(1) preserves "the zero-billed tier verification", while §2(2) repeals the Economy attestation of the shared certification and §3(2)(a) names the surviving wrapper. The intended reading is clear after the revision, but §4(1) should cite §3(2)(a) explicitly so a later reader cannot argue the repealed attestation is preserved. Also, §2(1) names `knowledge-activation-verify.sh` but not the ordinary appointment program; name it, or the "ordinary Executive appointment" path is ambiguous.

## 2.3 Verdict on `4560d042…`

**YES only after named fix D7** (D8 recommended). The revision resolved my earlier blocking objections on the 48-hour stop, the §3(2)/§4(1) contradiction, and the gate-refusal separation. What remains is a transition gap where the law would say "not a stop" while the unchanged program still stops the office. With that fixed, I would vote YES on this SHA's text.

---

## Limit of this review

These are text reviews, not ballots, not enactment, and not claims that either bill is correct. The bills remain NOT ENACTED and NOT vote-eligible. A verdict here binds only the exact SHAs above; any further revision requires a fresh review. I have not edited either bill, cast any other seat's ballot, or claimed enactment.
