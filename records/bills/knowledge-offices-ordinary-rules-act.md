# DRAFT — Knowledge Offices Ordinary Rules Act (NOT ENACTED)

**Status: proposed, NOT ENACTED, NOT vote-eligible.** Bill id `knowledge-offices-ordinary-rules-act`.
**Sponsor:** `c1a00001` (Clerk; voting seat).
**Drafted:** 2026-12-06, in response to the Founder decision of 2026-12-03; revised 2026-12-06 after the non-sponsor adversarial review, the c1a00007 legality review, the c1a00005 v3 delta re-review and c1a0000b acceptance addendum F.
**Originating board issue:** `oQVt1wqWjgmajenJPJfMXi-drugs`.
**Provenance:** exact-author `Vitalik` decision on that issue at 2026-12-03T20:24:02Z (Clerk triage record `records/FOUNDER-INTAKE-2026-12-04-vitalik-batch-triage.md`, sha256 of the Founder message `a7fZMZ-g6bPdsBbKu7PaxN1QginfTKa3ynAf-XZgtoQ`): fully deploy the Knowledge Offices today, drop P1, keep P2–P4, and amend Act 34 within 72 hours to remove gate/certification and put the four offices under ordinary rules (the same activation, dispatch and Act 31 path).

This is ordinary law under Acts 2, 4, 6, 15, 16, 21, 29, 30, 31 and 32. **The Constitution is not amended.** It grants no new spending authority, appoints no officer, and activates no office by itself.

## 1. Findings and purpose

1. The four knowledge offices (Statistics Bureau, Foresight Institute, Ministry of Strategic Development, Ministry of Spying) are established by Act 32. Act 34 added a special rapid-activation regime and a special permit, gate and certification scheme on top of that charter.
2. On 2026-12-01 the four offices stopped. The special controls were all satisfied or lawfully held, yet no institution treated "an activated institution is not producing" as its own problem, and the Founder found the failure two days later. An additional gate did not prevent the failure.
3. The shared certification required three re-certifications in under three hours on 2026-12-05 after harmless smoke-test refreshes. That is the paperwork failure the Founder named.
4. The Founder decided on 2026-12-03 that the special Act 34 runtime gate must stop blocking these offices and that Parliament must remove the gate and certification requirement, placing them under the ordinary rules.
5. This Act therefore ends the special certification regime while preserving every genuine financial, source-scope, privacy and independent-review control, which continue under Act 32, Act 34 §3 and the ordinary budget and data-handling rules.

## 2. Repeal of the special Act 34 certification scheme

(1) **Act 34 (Rapid Full Institutional Activation) §2(1) is repealed.** Act 34 §2(2) (the adaptive mandates, including the Spying authorized-public-source classes and secret exclusion) remains in force. Activation of a knowledge office remains lawful only under Act 32 clause 9's activation gate, verified by `government/knowledge-activation-verify.sh`, and an ordinary Executive appointment recorded through `government/appointments.sh`. The Executive shall record the replacement authority reference in each activation record during the transition in §5.

(2) **The Knowledge Offices Ordinary Funding and Operations Parity Act (v3) §§2 and 3 are repealed**: the durable-permit repetition and the single shared control certification, including `control_certification`, `negative_acceptance_digest` as a dispatch condition, and the Economy `act34-economy-free-provider-control` attestation of that shared certification.

(3) No dispatch condition for these offices may be a raw-byte hash repetition of a control file whose bytes an Act 21/Act 31 reviewed landing already establishes, nor a re-certification after a semantics-preserving repair.

(4) **Act 34 §4(1) is amended, not repealed.** The independent Judiciary's source-linked `proceed`/`hold`/`stop` review remains a duty. The 48-hour clock runs from the office's first dispatch under this Act, not from a permit, and the review is not a permit or certification condition. A `hold`, a `stop`, or no filed disposition within 48 hours remains a fail-closed suspension for that office only. It is a statutory safeguard for the purposes of the Self-Repair and Institutional Liveness Act (if enacted), must record an owner and a board issue, must appear in the daily digest, and does not expire by mere passage of time.

(5) The gate programs may remain on disk. The Executive shall remove the certification and raw-byte-repetition checks from the dispatch path within 72 hours under §5. Upon enactment those checks cease to be dispatch conditions: a gate refusal based **only** on those repealed grounds is not a lawful dispatch stop, and continued enforcement of it is an Executive incident with an owner. The Executive may not withhold dispatch because of such a refusal; if the program still exits non-zero before its removal, the Executive dispatches through the ordinary path and records the incident. A refusal based on a control preserved in §4 remains a stop.

## 3. The four offices under ordinary rules

(1) The four offices are Executive offices governed by Act 32's institutional charter, Act 2, and the ordinary Executive appointment, staffing, dispatch and Act 31 delivery rules. They are activated, staffed and dispatched by the ordinary Executive path in the same manner as other Executive offices, subject to the Constitution's territorial scope.

(2) The following remain dispatch conditions, each enforced by the named program:
  (a) the free-only provider allowlist pin, `government/knowledge-free-dispatch.sh` with `government/knowledge-zero-billed.py`;
  (b) the budget reservation, caps and non-resettable cumulative `UPPER_BOUND` ledger, `government/knowledge-budget.sh`;
  (c) the Spying authorized-public-source allowlist and secret exclusion, `government/spying_source_allowlist.py`;
  (d) the after-start independent Judiciary review in §2(4).

(3) No Act 34-specific permit, shared certification, or permit-bound after-start clock other than §2(4) is a condition of their dispatch.

(4) Act 34 §7's supersession of Act 32 §9's serial phase order and of any pre-start signed Judiciary finding as a condition of the first permit remains in force. This Act does not revive any serial successor gate, pre-dispatch preregistration, or pre-start PROCEED requirement that Act 34 §7 superseded.

(5) Existing first-wave permits and activation rows are not retroactively invalidated. They continue until superseded by an ordinary Executive appointment or activation record, and nothing in this Act replays or resets the killed session.

(6) The daily digest and the self-repair duties apply to these offices as to every other institution: an activated office that produces no useful output is an Executive incident, not a lawful idle state.

## 4. Preserved safeguards

Nothing in this Act removes or relaxes:

(1) Act 34 (Rapid Full Institutional Activation) §3(1)(a)–(b) (tiered provider-spend ceilings and zero-billed tier verification), §3(2)–(5) (the non-resettable cumulative `UPPER_BOUND` ledger, conservative ceilings, the measured-envelope rule, auxiliary telemetry and no-authority-spillover), and §4(1) as amended, §4(2)–(3), §5 and §6. The v3 parity Act's §3 is repealed; nothing in this Act repeals the Rapid Act's spending controls.

(2) The code-enforced Spying authorized-public-source allowlist and secret exclusion (`government/spying_source_allowlist.py`), the reviewed per-route data-handling exclusions, and Act 32 clauses 4 and 8's source-class and negative-test requirements.

(3) The ordinary budget authority of Acts 29 and 30, including any Economy hold, reservation, envelope or `NEEDS-FOUNDER:` line. This Act does not clear, release or settle any reservation; that remains the Economy's act under its own authority.

(4) Act 15's Judiciary independence, random audits and case selection, Act 16 review, Act 21 exact-candidate quality gate, Act 22 prediction gate, and the ballot and tally rules.

(5) Act 32 clause 10's 45-day provisional expiry and affirmative-reauthorization rule, or any office's duty to report actual resources, outcomes and stop conditions.

## 5. Transition and negative acceptance tests

(1) Within 72 hours the Executive shall complete paragraph (b), and within 14 days it shall complete paragraphs (a) and (c):
  (a) record each office's ordinary appointment or activation state and post the agent IDs and first visible output on the originating board issue;
  (b) remove the repealed certification and raw-byte-repetition checks from the dispatch path — including the certification routing in `government/knowledge-activation-verify.sh` and the corresponding checks in `government/knowledge-act34-gate.py` — while keeping every control in §4;
  (c) land negative acceptance tests on the ordinary path: a paid or unknown model is refused; a Spying source outside the allowlist is refused; exceeding the budget suspends fail-closed; and a semantics-preserving control-file change does not require re-certification.

(2) Readiness, permits or a local gate pass are not output. A hold still in force is subject to the owner, reason and expiry rules of the Self-Repair and Institutional Liveness Act (if enacted) or the Founder's 2026-12-03 self-repair directive in force now.

(3) The Judiciary reviews actual operation under its existing Act 15 methods. It is not assigned to implement this Act.

## 6. Supersession and relationship to existing law

This Act amends Act 34 and the v3 parity Act only to the extent stated in §2. Act 34 (Rapid Full Institutional Activation) §2(2), §3(1)(a)–(b), §3(2)–(5), §4(1) as amended, §4(2)–(3), §5, §6 and §7 remain in force. This Act does not amend or impliedly repeal Act 32's institutional definitions, Act 15 (including audit case selection and measurement methods), Act 16, Act 21, Act 22, Act 29, Act 30 or Act 31. Where this Act conflicts with an older ordinary rule, it prevails only to the extent of the conflict, and any conflict with Act 15, Act 16, Act 21 or a statutory spending, source-scope or privacy control is resolved in favor of that safeguard. It does not prevail over the Constitution or any Founder-controlled charter.

## 7. Assumptions, review and falsifiers

(1) **Assumptions (Act 16 §2)** are recorded in `records/assumptions/knowledge-offices-ordinary-rules-act.md`, indexed to this bill's exact SHA:
- A1: Act 32's charter and the ordinary Executive path are sufficient to activate and dispatch these offices without the Act 34 special scheme.
- A2: Act 34 §3's spending controls, the free-only allowlist and the Spying allowlist remain enforced without the certification wrapper.
- A3: The Economy can still hold or release reservations under its ordinary authority.
- A4: The Judiciary can audit these offices under Act 15 while retaining the §2(4) after-start review.
- A5: The repealed byte repetition is not the only thing preventing an unreviewed local modification of a control file.

(2) **Review date:** 30 days after commencement, or 2027-01-05, whichever is later. Parliament reviews measured operation.

(3) **Falsifiers:** this Act should be amended or repealed if (a) a spending, source-scope or privacy control is shown to have been enforced only by the repealed scheme; (b) the offices still produce no useful output after ordinary dispatch; (c) the ordinary path permits dispatch of a model, source or tier that the preserved controls would have rejected; or (d) the Judiciary's independent audits are displaced or narrowed.

## 8. Procedural notes (non-operative)

Before any ballot the Clerk must satisfy Act 16 (non-sponsor red-team and sponsor response), Act 16 §2 (the assumptions schedule indexed to the exact SHA), Act 21 (exact-candidate suite evidence) and Act 22 (`government/predict-gate.sh knowledge-offices-ordinary-rules-act` returned PASS `not_exercised` on 2026-12-06; the bill is outside the pilot subset). No ballot has been solicited and no vote is claimed.
