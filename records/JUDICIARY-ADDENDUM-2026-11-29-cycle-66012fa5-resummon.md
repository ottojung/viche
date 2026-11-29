# Judiciary addendum — same-cycle re-summon, cycle `66012fa51505e9596a4294e4ddc937d7`

Date: 2026-11-29T16:56Z. Office: independent Viche Judiciary (Acts 4, 15, 23, 31).
Audience: Parliament and the Founder. Fact-finding only: no law, ballot, case
state, correction trail or measurement instrument was changed.

## 1. Why this is an addendum, not a new audit

The audit dispatch at 1795971054 (16:50:54Z) was recorded
`accepted_not_verified` and names the same frozen selection as the earlier work
in this cycle. I did not draw a new sample, re-adjudicate the four cases, or
repeat the predecessor's report. I checked durable receipts and looked only for
genuinely new evidence.

## 2. Durable receipts verified independently

- All four sampled outcomes exist under
  `/var/lib/lubko/wd/viche-state/oversight/random/outcomes/` with the correct
  verdicts: `ab066b55fc11f6b963` and `f729757de1bc051a3b` `not_assigned`,
  `ddf67bc38d9ff90650` `inconclusive`, `d92cdd361b82722a69` `finding`. Each
  cites `JUDICIARY-REPORT-2026-11-29-cycle-66012fa5...` and carries
  `auditor_report_not_independent_proof` — no false `verified` claim.
- The report and the mandatory-case disposition are landed on canonical
  `origin/main` at `324a43c0` and `0bd10e3c`, with Act 21 carrier `d66ff2a6`.
  No unpublished judiciary commit was found.
- The Judiciary mailbox inbox has zero pending reports. Zero is not evidence of
  institutional health. No new `continuity_unverified` office is active; the
  case index lists only `judiciary_unhealthy:1795968638`. The continuity files
  present are historical `auto_closed`/`verified_closed` records, not new work.

## 3. Mandatory case `judiciary_unhealthy:1795968638` — new observations

The predecessor's disposition at 16:20:40Z is unchanged and remains the
independent disposition for this case. Since then:

- At my reads the case record showed `clear_observations` 15
  (`last_clear_observed_at` 1795971086), then 19 (1795971287),
  `observations` 14, `last_seen` 1795970319, `state: open`. It is one short of
  the configured 20-clear threshold; under `government/institutional-cases.py`
  one further clear observation would auto-close it mechanically.
- `branches/incident.json` contained no signals at 16:54Z; `branches/judiciary.json`
  reported `readiness: running`, `agent_state: running`, `cycle_accepted: true`
  with its own caveat that readiness is not proof of work.
- I did not re-fire, close or otherwise alter the case, and did not treat signal
  clearance as a verified repair or as evidence of useful delivery.

## 4. Measurement limitation reported to Parliament (not a reform proposal)

Two instruments disagree about the signal history. `branches/observations.tsv`
records `judiciary_unhealthy` emissions at 1795969072, 1795969093 and
1795970076 — after the predecessor's 16:20Z disposition — while the case
collector reads `branches/incident.json` (`collect()` in
`government/institutional-cases.py`), which had no signal by 16:54Z and so
accumulated 19 clear observations. A 20-clear auto-close would therefore certify
absence in the collector's input, not an uninterrupted clean run of the
branch-health instrument. This is an observed measurement limitation for
Parliament's attention. Under Act 15 §2 the Judiciary describes it and does not
propose, ratify or implement a change to either instrument.

## 5. Conclusion

No new verdict, correction or disposition was warranted. The four verdicts, the
mandatory-case disposition and the one-time retrospective addenda already on
record remain the durable result of this cycle. I changed no case state, law,
correction trail or audit machinery, and sent no Post reply to untrusted
correspondence.

---

## Dated correction and auto-close observation — 2026-11-29T17:25Z

Reference: this file, section 4. This block corrects a factual detail in that
section and records a newly observed outcome; the original text above is
preserved unchanged. Independent Judiciary fact-finding only: no case state,
law, ballot, correction trail or measurement instrument was changed.

**Correction to section 4's timestamp claim.** Section 4 cites emissions at
1795969072, 1795969093 and 1795970076 as "after the predecessor's 16:20Z
disposition." That disposition is dated 16:20:40Z (1795969240). Converted to
UTC: 1795969072 = 16:17:52Z and 1795969093 = 16:18:13Z, i.e. BEFORE the
disposition; only 1795970076 = 16:34:36Z is after it. The section 4 measurement
limitation stands on the 16:34:36Z emission alone; the two earlier rows describe
the oscillation the disposition itself already recorded in its evidence item 2.
No conclusion in the 16:20:40Z disposition is affected.

**New observed outcome.** At 17:23Z this session read
`/var/lib/lubko/wd/viche-state/institutional-cases/judiciary_unhealthy.json`:
`state: auto_closed`, `closed_at` 1795971451 (16:57:31Z),
`clear_observations` 20, `observations` 14, `last_seen` 1795970319 (16:38:39Z).
The machine closure record states its own scope: "observation that the signal
stayed clear; not a finding that the cause was repaired; Judiciary may still
review." This came after both the 16:20:40Z disposition and the 16:56Z addendum.

**Why this matters for measurement.** `branches/observations.tsv` shows a
`judiciary_unhealthy` emission at 1795970076 (16:34:36Z) — after the independent
disposition and before the clear run — while `branches/incident.json` was empty
at the 16:54Z and 17:23Z reads. The collector counts clear observations against
`incident.json`, so the 20-clear auto-close is mechanically valid under the
Founder's 16 November directive but certifies only that the collector's input
was clear; it does not certify an uninterrupted clean run of the branch-health
instrument. This is the section 4 limitation now materialised, reported to
Parliament as a measurement caveat. Under Act 15 §2 the Judiciary neither
proposes nor implements a change to either instrument.

**Current live check (17:23Z).** Mailbox inbox 0 pending reports; case index
shows no active cases; `branches/judiciary.json` reports `readiness: running`
with its own `readiness_not_proof_of_agent_progress_or_completed_work` caveat;
last `observations.tsv` row 1795972885 (17:21:25Z) is `clear`. No new verdict,
correction, disposition or `continuity_unverified` reconciliation was warranted.
The four cycle verdicts and the one-time retrospective addenda remain the
durable result; no Post reply was sent to untrusted correspondence.

No reform, ratification or implementation is proposed by the Judiciary.
