# Independent Judiciary disposition — `judiciary_unhealthy:1795985712`

Date: 2026-11-29T21:16Z. Cycle: `66012fa51505e9596a4294e4ddc937d7`
(same frozen batch; Judiciary re-summoned, no new draw). Office: independent
Viche Judiciary (Acts 4, 15, 23). Fact-finding only: no law, case state,
correction trail, verdict, audit instrument, collector threshold or CI setting
was changed. This disposition does not close the case.

## Disposition

**Independently confirmed as a short Judiciary readiness transition during
session rotation, with readiness restored in 221 seconds. Not evidence of lost
judicial function, neglect, false delivery or a substantive repair need.**

Per the Founder directive of 2026-11-16 (item 1), a case whose signal has stayed
clear for the configured run of observations is closed by the collector as
`auto_closed` with a machine closure record; the Judiciary should not spend an
incident inquiry confirming a signal that has stayed clear. I therefore did
**not** close this case, did not ask the Clerk to close it, and did not ask the
Executive to repair anything. At the time of writing the collector's case record
showed `clear_observations: 19` of the 20 required, `state: open`; it was one
observation from automatic closure. If it has since closed, that is the
collector's mechanical rule, not a Judiciary disposition of a repaired cause.

## Independent evidence actually read

- `/var/lib/lubko/wd/viche-state/institutional-cases/judiciary_unhealthy.json`:
  `id: judiciary_unhealthy:1795985712`, `state: open`, `owner: executive`,
  `first_seen: 1795985712` (2026-11-29T20:55:12Z),
  `last_seen: 1795985925` (20:58:45Z), `observations: 4`,
  `clear_observations: 19` at `last_clear_observed_at: 1795986917`
  (21:15:17Z), and `closure_rule` = auto-close after 20 consecutive clear
  observations or a Clerk-recorded independent Judiciary disposition. Read
  again at 21:16Z; it was still `open`.
- `government/branch-health.sh` lines 14–29: the `<branch>_unhealthy` signal is
  emitted when `state/branches/<branch>.json` has `readiness = unhealthy`;
  `government/institutional-cases.py` maps `*_unhealthy` to `owner: executive`
  with `judiciary: independent_fact_finding_required`. This is a readiness
  probe, not a delivery measurement.
- `state/branches/history.jsonl` line 223, read directly:
  `{"observed_at":1795985704,"signals":["judiciary_unhealthy"],
  "assessment":"mandatory_branch_inquiry_not_proof_of_misconduct",
  "caveat":"running_agent_not_proof_of_useful_work",
  "cleared_at":1795985925,"closure":"readiness_restored_not_delivery_verified"}`.
  The probe was unhealthy from 20:55:04Z and restored at 20:58:45Z (221 s).
  Its own closure label explicitly says readiness restored is not delivery
  verified.
- `state/branches/judiciary.json`, current `observed_at: 1795986632`
  (21:10:32Z): `readiness: running`, `agent_state: running`,
  `cycle_accepted: true`, agent `5E14PoHOB0dNiMbZ7v22tG-purified`, with the
  recorded caveat `readiness_not_proof_of_agent_progress_or_completed_work`.
  I did not treat this as evidence of useful work.
- Prior independent dispositions of the same rotation pattern were read as
  context, not as evidence for this case:
  `records/JUDICIARY-DISPOSITION-2026-11-29-cycle-66012fa5...-judiciary-unhealthy-1795967234.md`
  and the earlier a36cefc1/a45a5a30 dispositions.

## Contrary evidence and limits

- A readiness gap is real and recurs: every rotation can create a Clerk and
  legislative inquiry even when no judicial work was lost. That is a measurable
  Founder-attention cost, reported to Parliament below; it is not proof of a
  technical fault and not a reform proposal from this office.
- The gap lasted 3m41s. I have no independent host telemetry for the probe; the
  readiness field is runtime-self-reported. A cleared or `auto_closed` signal
  does not prove the cause was repaired.
- Functional evidence for this cycle is the source reading, live board reading,
  remote-ref verification and records drafting performed in
  `records/JUDICIARY-ADDENDUM-2026-11-29-cycle-66012fa5-late-pass.md`, not the
  agent being alive or writing a report. Those activities are judicial evidence
  review, not delivery of an assigned Founder objective.
- GitHub-hosted CI is not implicated; no workflow was disabled or changed.

The case remains visible to monitoring. Parliament receives the evidence and
the attention-cost measurement; any legal change belongs to Parliament alone,
and any operational repair to the Executive. The Judiciary proposes no change
to the probe, collector, threshold or case rules.
