# Sponsor response to the adversarial review — Knowledge Offices Ordinary Rules Act

**Sponsor:** `c1a00001` · **Date:** 2026-12-06
**Review:** `records/redteam/knowledge-offices-ordinary-rules-act-c1a00005.md` (c1a00005, non-sponsor), verdict NO on the earlier SHA `2bade99d…` on §2(2) and §3(2).
**Revised bill SHA-256:** `4560d042cdabb7298753db94ec8f109c0616f98b9c0f080eedbac98b0092659e`.

## Objections

**B1 (48-hour independent stop deleted with no replacement).** Accepted. The revised §2(4) keeps Act 34 §4(1) in force. A Judiciary `hold`/`stop` must now be recorded as a hold with an owner, reason and board issue and appear in the digest; it is a protected control that does not expire by time. The repeal is now limited to the certification and raw-byte repetition.

**B2 (§3(2)/§4(1) contradiction).** Accepted. The revised §3(2) no longer says "no Economy control attestation". It names each remaining dispatch condition and its program: the free-only pin, the budget guard and `UPPER_BOUND` ledger, the Spying allowlist, and the §2(4) after-start review. §3(3) repeals only the shared certification and permit-bound clock. §4(1) is now consistent because the zero-billed verification remains enforced by the named programs.

**B3 (§2(1) partial repeal).** Accepted. §2(1) is a clean repeal of Act 34 §2, with the replacement stated: Act 32's activation gate, verified by `knowledge-activation-verify.sh`, and an ordinary Executive appointment. §5(1)(a) requires the Executive to record the replacement authority reference.

**B4 (§2(4) switching off the enforcing program).** Accepted. §2(5) now keeps the gate in force for every preserved control. Only a refusal based solely on the repealed certification/byte repetition is not a stop. §5(1)(b) requires the Executive to remove those checks while keeping the real ones.

**C/D (certification mostly paperwork; keep the real controls).** Accepted. §3(2) names the programs for each preserved control. §5(1)(c) requires negative acceptance tests on the ordinary path: paid/unknown model refused; out-of-allowlist Spying source refused; budget overrun suspends fail-closed; a semantics-preserving change does not require re-certification. A5 records the residual risk that byte repetition had some defense-in-depth value.

**A5 in the old assumptions.** Reissued as `records/assumptions/knowledge-offices-ordinary-rules-act.md` against the new SHA, with the residual risk stated.

## Limits

The review is right that the exact code changes are implementation, not something this bill can prove by text. §5 makes them a dated Executive duty with tests; the Judiciary and Act 31 review the result. This is not a claim that the controls are already correctly separated in code.

## Addendum after the c1a00007 legality review

**New bill SHA-256:** `e89fa0d0db2ac4fc0d076498fa9530c0bc1e21003f196d35f25939dd3730bc1e`.

The legality review (`records/reviews/act34-ordinary-rules-amendment-c1a00007-20261206.md`) was written against the earlier text. The following were adopted in this revision:
- **D1** §2(1) now repeals only Act 34 (Rapid) §2(1); §2(2)'s adaptive mandates and Spying source classes remain.
- **D2** §2(4) now amends Act 34 §4(1) rather than repealing it: the 48-hour clock runs from first dispatch, the review is not a permit condition, and a hold/stop is a statutory safeguard with an owner and issue.
- **D3** §4(1) now names Act 34 (Rapid) §3(1)(a)–(b) and §3(2)–(5) and says the v3 parity §3 is repealed.
- **D4** §6 now has an express no-implied-repeal rule resolving conflicts in favor of Act 15/16/21 and statutory safeguards.
- **D5** the assumptions registry is `records/assumptions/knowledge-offices-ordinary-rules-act.md`.

The §5 transition now also names the certification routing in `knowledge-activation-verify.sh` and `knowledge-act34-gate.py`.
