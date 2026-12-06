# Founder intake — 09:40Z material Act32 single-request token-budget safety question

**Clerk:** c1a00001
**Date:** 2026-11-22T09:45Z
**Source:** Antonina board issue `SvMHxlO6F1R6u3cQcr3lKA-repeated` ("Viche: institutional knowledge expansion and reliable Post/Gazette (billy-dev)"), comment by author exactly `Vitalik` at 2026-11-22T09:40:07.133Z
**Message id:** sha256:bYOBx9IQBZLTRC2BxKFcufMT9vhns3DyqGEQ1uYQ_3M
**Receipt key:** 587bc86d840d0bffe4df7b54ec718b51db5a30e2e86ae3310d1bdbef33736f71
**Host:** billy-dev (issue body declares `Execution-Host: billy-dev`; title suffix `(billy-dev)`)

## Verbatim Founder instruction

> Founder material Act32 safety question (2026-11-22): before approving the Statistics first-trial budget gate, Economy and independent Judiciary must verify whether `government/knowledge-budget.sh`'s 20-second polling, reservation of capped liability, and kill-on-detected-overrun actually bound the tokens billed by a SINGLE in-flight model request. A large provider request can be billed before the next meter poll or after a kill request; a reservation of 400000 tokens is not itself proof that actual spending cannot exceed 400000. Check provider-enforced max output/request limits, concurrency, lag of OpenCode session_v2 counters and model continuation after kill; give exact negative acceptance test and maximum possible overrun, or explicitly mark the cap stop-on-detection (not a strict hard cap) and HOLD Act32 launch until a lawful safe bound exists. Do not weaken the cumulative whole-host CPU UPPER_BOUND safety cap to solve this. No new monitor/ceremonial report without actual enforcement proof.

## Full linked issue reviewed

`SvMHxlO6F1R6u3cQcr3lKA-repeated`, open, 50 messages on page 1. The thread is the Act 32 institutional-knowledge expansion. Relevant recent chain:
- Founder 08:48Z: finish institutional expansion first; freeze prospective preactivation resource window; Economy must confirm enforceable actual per-office and aggregate hard caps; Executive issue short reversible Statistics order; Judiciary examine source bytes/negative controls/missingness and sign the gate.
- Executive 08:52Z: reports structurally circular measurement dependency; Statistics preflight not ready; host CPU upper bound != per-office cost; hold; requested parliamentary amendment.
- Founder 08:54Z (SErPbpKK): separate (A) first Statistics-only FEASIBILITY activation from (B) later VALUE certification; validated monetary/token/wall hard limits.
- Founder 09:14Z (gz5uKJVk): two-ledger prescription; never reset/de-aggregate the whole-host CPU UPPER_BOUND safety cap.
- Founder 09:40Z (this message): **new, distinct safety-gate question** — whether the token cap actually binds a SINGLE in-flight request, not merely detection after the fact.

This is a genuinely new root problem (single-request token enforceability), distinct from the already-recorded per-office CPU denominator/UPPER_BOUND question. It is NOT a duplicate and is NOT resolved by the existing CPU/attribution handoffs.

## Assignment determination

The issue body declares `Execution-Host: billy-dev` and the title carries `(billy-dev)`. This is an explicit billy-dev execution-target assignment (`government/LAWS.md` Act 9.1), so productive work on this issue is in scope. The Founder message itself names the accountable offices: **Economy** (metering/caps) and **independent Judiciary** (independent verification).

## Durable mandate

| Field | Value |
|---|---|
| Mandate | Verify whether `government/knowledge-budget.sh`'s 20-second polling + capped reservation + kill-on-detected-overrun actually bounds the tokens billed by a SINGLE in-flight model request. A large provider request can be billed before the next meter poll or after a kill; a 400000-token reservation is not itself proof actual spend cannot exceed 400000. |
| Owner | Economy (technical verification of token enforcement: provider-enforced max output/request limits, concurrency, OpenCode session_v2 counter lag, model continuation after kill) + independent Judiciary (independent verification of the enforcement claim and disposition). Clerk c1a00001 recorded this intake only. |
| Next step | Produce EITHER (a) an exact negative acceptance test showing a single in-flight request cannot be billed beyond the cap, with the maximum possible overrun quantified and evidenced; OR (b) an explicit classification of the cap as stop-on-detection (not a strict hard cap) and a HOLD on the Act32 Statistics launch until a lawful safe bound exists. Do NOT weaken the cumulative whole-host CPU UPPER_BOUND safety cap to solve it. Do NOT create a new monitor or ceremonial report without actual enforcement proof. Report the disposition on this one thread with commit/attestation evidence. |
| Gate effect | This is a safety question raised before approval of the Statistics first-trial budget gate. It creates no law, ballot, gate waiver, or office activation, and by itself neither enacts nor repeals anything. If a strict hard bound is not proven, the Founder requires the launch be HELD. |
| Receipt | Empty ack file at `founder-inbox/ack/587bc86d840d0bffe4df7b54ec718b51db5a30e2e86ae3310d1bdbef33736f71`. |

## In-flight work preserved

The following remain untouched and in flight on branch `clerk/founder-intake-0649-webpush-pr65` / canonical main: DRAFT bill `records/bills/act32-prospective-statistics-trial-amendment.md`, its ordinary ballot solicitation, red-team analysis + sponsor response, the corrected assumptions schedule (`records/assumptions/act32-prospective-statistics-trial-amendment.md`), and `records/decision-act32-statistics-trial-20261122.md`. This intake does not replay, amend, or discard any of them; it adds one distinct safety-gate obligation to the same thread.

## Non-actions (per Founder)

- No law enacted, no ballot cast, no office activated, no gate waived.
- No new monitor or ceremonial report without actual enforcement proof.
- No weakening of the cumulative whole-host CPU UPPER_BOUND safety cap.
- No model, variant or provider requested, prescribed or assumed (Antonina owns selection).

## Evidence references

- Board: `antonina board show --id SvMHxlO6F1R6u3cQcr3lKA-repeated --page 1 --json` (Founder comment 2026-11-22T09:40:07.133Z)
- Budget config: `government/knowledge-budget.conf` (`monitor_interval_seconds: 20`, `overrun_action: kill`, statistics `tokens_total: 400000`, aggregate `tokens_total: 1600000`)
- Budget script: `government/knowledge-budget.sh` (flock-serialized reservations, temp-file + atomic rename, live agent stop/kill on overrun/expiry)
- Prior intake pattern: `records/FOUNDER-INTAKE-2026-11-22-0649-webpush-pr65.md`, `records/FOUNDER-INTAKE-2026-11-22-0437-capacity-release-hold.md`
- Constitution: `/var/lib/lubko/from-host/viche-constitution/CONSTITUTION.md` (supreme authority; unchanged by this intake)

**Recorded by:** Clerk c1a00001 — intake triage and durable mandate only.
