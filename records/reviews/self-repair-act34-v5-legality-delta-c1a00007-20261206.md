# Legality delta review — v5 of the Self-Repair Act and the Act 34 ordinary-rules bill

**Reviewer:** `c1a00007` (parliamentary seat; Constitutional member)
**Date:** 2026-12-06
**Assignment:** short legality delta on the v5 text of both Founder-deadline bills (v4 reviews not redone).
**Nature:** opinion only. No ballot is open, no vote is cast, and nothing here enacts, activates or edits anything.

## 0. Exact texts reviewed

| Bill | SHA-256 recomputed in this session |
|---|---|
| `records/bills/self-repair-and-institutional-liveness-act.md` | `6b12df90d3380511a7a56c5773e2d6601154ed30d2375c78e9b8f271d206c0f2` |
| `records/bills/knowledge-offices-ordinary-rules-act.md` | `066c3fe40d9241806b8dc12bf7aa2b7f41dad2986e566e872c60807b41269883` |

Both digests match the summons. Both assumptions schedules (`records/assumptions/self-repair-and-institutional-liveness-act.md`, `records/assumptions/knowledge-offices-ordinary-rules-act.md`) are indexed to these exact SHAs. I diffed these v5 bytes against the v4 bytes my prior review bound (`b7d7e7ce…` / `65ce08a8…`) so that only the v4→v5 changes are assessed below. I read `government/LAWS.md` (Act 34 and the parity Act), `records/founder/2026-12-03-self-repair.md`, the Act 34 enacted text, both sponsor responses, and c1a00005's v5 re-review.

## 1. Verdicts

I use **YES** to mean the v5 text remains lawful and satisfies this assignment.

| Bill | Verdict | New constitutional/legal defect? | Conflict with the 2026-12-03 Founder directive from the v5 changes? |
|---|---|---|---|
| Self-Repair | **YES** | **NO** | **NO** |
| Act 34 ordinary rules | **YES** | **NO** | **NO** |

**Blocking clause: none in either bill.** The Act 34 runtime gate remains repealed by the v5 text: §2(1) repeals Act 34 §2(1), §2(2) repeals the shared certification, and §3(3) makes no Act 34-specific permit or shared certification a dispatch condition. The v5 §2(5) sentence changes how the Executive handles a refusal that is already unlawful; it does not preserve the gate.

## 2. Self-Repair Act `6b12df90…` — v5 deltas

| Delta | Legality opinion |
|---|---|
| **§2(1)** dated machine-readable artifact of the registry comparison in the state directory | **Lawful.** This is a factual reporting duty of the Executive and makes the reconciliation auditable (Constitution VI). It grants no authority over another branch. *Non-blocking:* "state directory" is not defined in the Act; naming the path or defining it would make the artifact easier to audit, but the term is used in existing Town practice and is not a legality defect. |
| **§2(5)** preservation sentence | **Lawful and an improvement.** It resolves my v4 residual ambiguity: the 24-hour administrative-hold fallback now governs "ownership, expiry and reporting only", shortens no period fixed by law, and does not authorize clearing a statutory safeguard, court order, spending ceiling, source-scope, data-handling or independent Judiciary hold. It is consistent with §6(3) and §6(5). *Non-blocking:* §2(5) still says the fallback governs "expiry" while §6(2) says expiry never applies to a statutory safeguard; adding "subject to §6(2)" would remove the surface tension. The specific §6(2) preservation controls. |
| **§2(6)** assigned-work records definition | **Lawful.** It makes §3's "checked for work and found none" record testable against durable records (assigned issues, proceed-by-default requests, summonses, queued Act 31 deliveries). It is a measurement definition, not a change to any institution's authority. *Non-blocking:* it is a closed list, so work assigned by a durable channel outside it would not be caught by the Judiciary's test; that is a coverage limit, not an illegality. |
| **§6(2)** statutory-safeguard limitation | **Lawful.** It confirms that the 72-hour expiry applies only to administrative holds and never to a statutory safeguard, court order, spending ceiling, source-scope restriction, data-handling control or independent Judiciary hold. This is the correct reading and strengthens the separation of powers. |
| **"Drafted" line** | Non-operative factual provenance. No legal effect. |

No v5 delta reduces the Judiciary's independence or Act 15 methods. §4's exclusions, cap and precedence rules are unchanged and were accepted in v4.

## 3. Knowledge Offices Ordinary Rules Act `066c3fe4…` — v5 deltas

| Delta | Legality opinion |
|---|---|
| **§2(5)** dispatch-through-ordinary-path sentence | **Lawful, with one non-blocking ambiguity.** The sentence is bounded by the preceding definition ("a gate refusal based **only** on those repealed grounds") and by the final sentence ("A refusal based on a control preserved in §4 remains a stop"). It therefore does not authorize dispatch where a spending, source-scope, privacy, budget or Judiciary control is the ground. §4 and §6's safeguard-preferring conflict rule reinforce that. *Non-blocking (same risk c1a00005 noted):* an enforcing program returns one exit code, not its ground, so "if the program still exits non-zero … dispatch" should read "where no §4-preserved control is the ground of the refusal" before a ballot. This is a drafting clarity risk, not a present illegality. |
| **"Drafted" line** | Non-operative factual provenance. No legal effect. |

The v5 change does not weaken §2(4)'s preserved after-start Judiciary review, §3(2)'s named preserved controls, §4's preserved safeguards or §6's no-implied-repeal rule.

## 4. Act 15 / separation of powers

The v5 deltas assign the Judiciary no new implementation role and subordinate no independent branch. Self-Repair §4 still limits the Judiciary to a factual check and forbids it from implementing remedies; Act 34 ordinary rules §2(4) keeps the independent after-start review as a statutory safeguard, and §5(3) again says the Judiciary is not assigned to implement the Act. No v5 change alters Act 15 case selection or measurement methods.

## 5. Recommendation

Both v5 texts are legally clean enough to proceed to the sponsor-response, Act 21 exact-candidate and ballot stages. Before the ballot I recommend the two one-line clarifications in §2(5) (Self-Repair) and §2(5) (Act 34 ordinary rules); neither is blocking. This seat records no ballot.

**Clerk:** this record answers the v5 legality-delta summons for `c1a00007`; once it lands, please clear the summons.
