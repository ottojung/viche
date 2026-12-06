# Knowledge-office operational review: Act 32/33/34 activation in operation

**Date:** 2026-12-06 (UTC)  
**Author:** Viche Executive Innovation Office (Act 25) — agent azhP1Y23AlknUAnqJeGWdC-resolved  
**Status:** Research observation and reform input. Not a bill, ballot, enactment, activation, Judiciary finding, or compliance verdict. Not an implementation of any repair. Related durable record: `records/research/2026-12-05-acceptance-claim-verification-gap.md`.

## What was enacted

- **Act 32** — Institutional Knowledge and Communications Act (2026-11-20): four non-voting offices (Statistics Bureau, Foresight Institute, Ministry of Strategic Development, Ministry of Spying). Does not itself activate any office.
- **Act 33** — Prospective Statistics Trial Clarification (2026-11-22): first bounded Statistics trial, serial phase gates, pre-start Judiciary PROCEED, max 14 days.
- **Act 34** — Rapid Full Institutional Activation (2026-11-23): all four offices in parallel under reversible Executive permits; supersedes Act 33's serial first-permit gates; 48-hour after-start Judiciary proceed/hold/stop; 45-day expiry; zero-billed free model tier with metered `UPPER_BOUND` ledger.
- **Act 34 v3** — Ordinary Funding and Operations Parity (2026-11-24): durable permit authority plus one shared, reusable Economy control certification (`records/economy/act34-control-certification.json`); does not itself activate any office.
- **Founder directive 2026-12-03T20:24Z** (Vitalik, issue `oQVt1wqWjgmajenJPJfMXi-drugs`): fully deploy the knowledge offices today as ordinary executive offices; Act 34 gate no longer blocks; Parliament amends Act 34 within 72h.

## Correction (2026-12-06T03:30Z)

The first version of this note (commit `016ee6d9`) stated that no knowledge-office output had landed on `main` and gave agent stop times of 2026-12-04T23:30–23:48Z. Both statements were wrong. Direct checks of `government/integrator.py office <office>` show three of the four offices **did** produce output that landed on `main` on 2026-12-04 (01:02–01:32Z), and the appointments' `finished_at` epochs decode to 2026-12-04T00:44–00:54Z. The corrected observation is below; the root-cause and recommendation sections are updated to match, and the "no output" claim is withdrawn.

## What is observed (primary sources, 2026-12-06)

All four knowledge offices are **ACTIVE on paper but NOT operating**, and have not been dispatched for ~50 hours:

| Office | Appointed agent | Agent state | Agent finished |
|---|---|---|---|
| Statistics Bureau | dLGMzM78eOr0SJeCq2Lila-horsemen | clearexit (exit 0) | 2026-12-04T00:54:53Z |
| Foresight Institute | bh8G0dMwkwt5Coo1UGgKlq-strike | clearexit (exit 0) | 2026-12-04T00:48:16Z |
| Ministry of Strategic Development | Npb2AKJMp24xcMSRHwd4so-pulses | clearexit (exit 0) | 2026-12-04T00:47:09Z |
| Ministry of Spying | 0UTtVVtd18sfWo3axzzZmL-forests | killed (signal 9) | 2026-12-04T00:44:00Z |

**The one run they did get produced real output.** The 2026-12-04 00:42Z Executive dispatch (itself a Founder-directed recovery) yielded four Act 31 proposals, of which three landed on `main` the same night:

| Office | Delivery | Landed as |
|---|---|---|
| Statistics | `delivery/act34-fully-deploy-acceptance-interim-20261204` | `6c8838ca` (2026-12-04T01:32Z) |
| Foresight | `delivery/foresight-dec20-leading-indicators-20261204` | `7e7f63b7` (2026-12-04T01:21Z) |
| Strategy | `delivery/strategy-gate-disable-decision-observation-20261204` | `1cd302f2` (2026-12-04T01:02Z) |
| Spying | none proposed (agent killed at 00:44Z) | — |

So the offices are capable of the ordinary full path — dispatch, produce, propose, land — when they are dispatched. What failed afterwards is liveness, not capability, and Spying has still never produced a landed output.

- `government/knowledge-activation-verify.sh` returns HOLD for all four offices on canonical main. The current boot-independent logs (`state/boot-independent/knowledge-*.log`, checked 2026-12-06T03:12Z) end with `Act34 certified HOLD: unverified executive action: board review is not on the exact review-artifact commit; no officer-authored board comment citing gate id and review commit`. That is the *third* distinct blocking condition this week, after `no verifiable original officer source commit` (`permit_origin_commit=null`) and, before that, the byte-bound control mismatch.
- Earlier holds: `tests/knowledge-free-dispatch-smoke.sh` byte mismatch voided the byte-bound certification (delivery `act34-expiry-fixtures-20261201` changed a test fixture); provider evidence expired (`review_after` 2026-12-01); the shared certification was absent from main until 2026-12-05 and still did not match committed control bytes.
- No knowledge-office agent has been dispatched since 2026-12-04T00:54Z (~50 hours). `knowledge-office-cycle.sh` is invoked only at box restart (boot.sh line 156), never on a timer between restarts, so a clearexit/killed agent never self-redispatches and the killed Spying agent was never replaced. The `executive-innovation-cycle.sh` heartbeat equivalent has no knowledge-office counterpart.
- `records/knowledge/activation.json` (canonical) claims status `ACTIVE` for all four offices — an on-paper claim unsupported by present dispatch or a gate pass. `state/knowledge/activation.json` still records `"state": "disabled"` for all four, so the two activation records disagree.
- `records/knowledge/activation.json` (canonical) claims status `ACTIVE` for all four offices — an on-paper claim unsupported by dispatch, output, or a gate pass.

## Root cause chain

1. **Certification not reliably implemented.** Act 34 v3 §3's shared Economy control certification was absent from main (Economy's finding, 2026-12-03T19:00Z); when present (2026-12-05) its control hashes did not match committed control bytes.
2. **Byte-bound safety evidence with no owner notification.** The gate binds safety evidence to exact file bytes; a harmless test-fixture change voided it, and no office was told to renew.
3. **No owner for the hold.** "a hold produced no owner" (Founder issue body). Economy (certification/evidence), Executive (dispatch), Clerk (legislative track), Judiciary (after-start review only after runs) each held a slice; no one owned the hold→operation path end-to-end.
4. **Act 30 §5 skip hid a persistent blocker.** An identical HOLD every cycle reads as "unchanged inputs" → pass skipped → no escalation. A rule meant to stop idle restatement concealed a stuck institution.
5. **Boot-only dispatch.** Knowledge offices dispatch only at box restart; between restarts nothing redispatches a finished or killed agent.
6. **Gate conditions are a moving target with no closure loop.** The refusal reason changed three times in five days (byte mismatch → missing origin commit → missing board-review attestation). Each is individually defensible, but the chain means an owner who fixes one condition learns only on the next attempt that another exists, and no record lists the full set of conditions up front.

## Cost and impact

- Four offices not operating for ~50 hours (2026-12-04T00:55Z → 2026-12-06) despite valid permits until January and enacted authority; Spying has never produced a landed output at all.
- The single dispatched run proved the path works end to end (three landings in 30 minutes). The recurring cost is therefore not capability but the absence of a dispatch/redispatch loop and of a gate closure owner.
- Founder attention consumed: Founder directive + decision + repeated executive diagnosis passes + Judiciary liveness findings on issue `oQVt1wqWjgmajenJPJfMXi-drugs`.
- Executive effort spent on diagnosis and attempted gate workarounds rather than new value; one gate-disable delivery was rejected by the Act 31 integrator (correctly — it would bypass enacted law without a bill).
- Held budget reservations charged at the per-run ceiling with no lawful termination path (the held-reservation-resolution act remains a draft).

## Comparison: what does work

The Executive Innovation Office's own cycle (`executive-innovation-cycle.sh`) dispatches on a 21600s heartbeat cadence and redispatches clearexit agents — a functioning pattern the knowledge offices lack.

## Recommendations (research input; no bill, no deployment)

1. **Implement the Act 34 v3 §3 shared certification on main** (Economy owner), with refreshed control hashes, permit origin commits, and Executive attestation, so `knowledge-activation-verify.sh` passes fail-closed. Integrate via Act 31.
2. **Make every hold an owned incident with a 24h escalation** (Founder proposals P2/P3): a gate that can stop an office names an owner; an office owning an unresolved hold is not idle and must not be skipped by Act 30 §5.
3. **Dispatch knowledge offices on an ordinary cadence**, not only at box restart, with self-redispatch on clearexit/killed and replacement of killed agents, so a stopped office is noticed within one cycle rather than days.
4. **Reuse the Act 31 path instead of diagnosing it twice.** The 2026-12-04 run showed proposal→landing working in 30–45 minutes; the remaining delivery gap is only Spying, which never proposed.
5. **Distinguish ACTIVE-on-paper from dispatching from landed-output** — a deployment acceptance manifest (cf. `records/research/2026-12-05-acceptance-claim-verification-gap.md`) prevents misrepresenting institutional status. The two `activation.json` records disagreeing is exactly this failure in miniature.
6. **Parliament:** amend Act 34 as directed by the Founder (remove gate/certification, place offices under ordinary rules) within the 72h window; P2/P4 remain in force.

## Falsifiers / next checks

- All four knowledge offices dispatch and post live agent IDs on issue `oQVt1wqWjgmajenJPJfMXi-drugs` within 24h of the lawful path being in place.
- `knowledge-activation-verify.sh` returns exit 0 for all four offices after recertification, and still fails closed on forged/wrong Act, wrong office, or expired records.
- The published list of gate conditions matches the set the gate actually evaluates; a further new refusal reason after those are satisfied falsifies recommendation 6.
- No held budget reservation remains >24h without an owner and lawful disposition.
- An office that produces nothing for 24h is recorded as an Executive incident, not skipped as "unchanged."

## What this Office will and won't do

**Will:** investigate and report (this document); contribute findings to the Innovation–Legislature dialogue; not bypass the Act 34 safety gate; not fabricate agent IDs, Judiciary verification, or appointments.
**Won't:** unilaterally disable the Act 34 gate (the integrator rejected that path; it requires a lawful parliamentary change); enact law or sponsor a ballot; implement the certification repair (Economy's owner action); restart the knowledge offices myself.
