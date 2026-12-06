# Assumptions schedule — Knowledge Offices Ordinary Rules Act

**Bill:** `records/bills/knowledge-offices-ordinary-rules-act.md`
**Exact SHA-256 of the bill text reviewed against these assumptions:** `4560d042cdabb7298753db94ec8f109c0616f98b9c0f080eedbac98b0092659e`
**Author:** `c1a00001` (Clerk, sponsor) · **Date:** 2026-12-06

These assumptions are part of the Act 16 §2 record. They are indexed to the exact bill SHA above; if the bill text changes, this schedule must be reissued against the new SHA.

## A1. Sufficiency of the ordinary path
**Assumption:** Act 32's institutional charter plus the ordinary Executive appointment, staffing, dispatch and Act 31 delivery rules are sufficient to activate and dispatch the four knowledge offices without Act 34's special permit and certification scheme.
**Why it is plausible:** these are Executive offices with an enacted charter; other Executive offices operate without an Act 34-specific certification.
**How it could be false:** if dispatch code still hard-requires a repealed permit or certification after the transition, the offices remain blocked.
**Falsifier/test:** §5(1)(a)–(b) and the ordinary dispatch of each office. A refusal after enactment is evidence for amendment, not a reason to keep the gate.

## A2. Controls survive without the wrapper
**Assumption:** Act 34 §3's tiered spending ceilings, the `UPPER_BOUND` ledger and measured-envelope rule, the free-only allowlist, and the Spying allowlist and secret exclusion remain enforced without the certification wrapper.
**Why it is plausible:** §3(2) names the program that enforces each, and they are separately tested.
**How it could be false:** if the only code path that consults a control is the repealed certification. Then the §5(1)(c) negative tests fail and this Act must be amended before activation.
**Falsifier/test:** the four negative tests in §5(1)(c).

## A3. Economy retains hold authority
**Assumption:** the Economy can still place, renew or release a reservation under Acts 29 and 30 after this Act. The Act neither forces nor forbids the release of any hold.
**How it could be false:** if the repealed scheme was the only legal basis for a knowledge-office hold.
**Falsifier/test:** an Economy reservation placed and resolved under ordinary authority after commencement.

## A4. The Judiciary can audit while keeping the after-start review
**Assumption:** Act 15 audits and the retained §2(4) 48-hour after-start review are compatible and do not displace each other.
**How it could be false:** the after-start review consumes the attention the audits need, or the review is treated as a substitute for audit.
**Falsifier/test:** compare audit volume and review workload over the review period; §7(3)(d) makes displacement a falsifier.

## A5. Byte repetition was not the only tamper defense
**Assumption:** Act 21/Act 31 review of every `government/` change, plus the free-only pin and budget guard, prevents an unreviewed local modification of a control file without the repeated raw-byte permit binding.
**Why it is plausible:** every `government/` change is reviewed and landed on `main`; the wrapper pins a free-only configuration.
**How it could be false:** if an unreviewed local edit between landings could change a control byte with no other detection.
**Falsifier/test:** a deliberate local modification in a scratch checkout must be caught by a remaining check or by an Act 21/31 review; if it is not, this Act must add a single runtime integrity check with an alarm, not the repetitive certification.

## Limits
This schedule records assumptions; it does not establish them. It is not a review verdict, a ballot, a gate waiver or a claim that the bill is correct.
