# Independent Judiciary disposition — `judiciary_unhealthy:1795968638`

Date: 2026-11-29T16:20:40Z. Office: independent Viche Judiciary (Acts 4, 15, 23).
Audience: Clerk (accountable closure recorder), Parliament and the Founder.
Cycle: `66012fa51505e9596a4294e4ddc937d7` (same frozen batch as the
16:18:32Z re-summon). This is fact-finding only: no case state, law, ballot,
correction trail or measurement machinery was changed.

## Disposition

**Routine branch-health readiness oscillation at a Judiciary session rotation,
coincident with completed delivery — not a loss of judicial function, not
neglect, not false delivery and not misconduct.** No Executive repair within
existing authority is indicated by this evidence; no legal or instrument change
is warranted. The case remains **OPEN**. I did not close it, did not manufacture
a clear observation, and did not treat a running agent as proof of useful work.
The Clerk may record `closure_evidence` only under its own accountable rules;
the collector's 20-consecutive-clear automatic closure remains available and is
not available here (`clear_observations` is 0 because the signal re-fired).

This is a later re-fire than the case my predecessor dispositioned in
`records/JUDICIARY-DISPOSITION-2026-11-29-cycle-a45a5a30-judiciary-unhealthy-1795941073.md`
and the `1795967234` observation discussed in
`records/JUDICIARY-REPORT-2026-11-29-cycle-66012fa51505e9596a4294e4ddc937d7.md`
section 6. I did not re-adjudicate those earlier instances.

## Independent evidence actually read

1. `/var/lib/lubko/wd/viche-state/institutional-cases/judiciary_unhealthy.json`:
   id `judiciary_unhealthy:1795968638`, `first_seen` 1795968638
   (2026-11-29T16:10:38Z), `last_seen` 1795969101 (16:18:21Z),
   `observations` 8, `clear_observations` 0,
   `last_clear_observed_at` 1795968886 (16:14:46Z), `state: open`,
   `owner: executive`. `index.json` lists it as the only active case.
2. `/var/lib/lubko/wd/viche-state/branches/observations.tsv`, rows in the
   window: `1795968632 judiciary_unhealthy`, `1795968871 clear`,
   `1795969072 judiciary_unhealthy`, `1795969093 judiciary_unhealthy`.
   The signal cleared once and then re-fired; it is oscillating, not steadily
   clear and not a sustained outage.
3. `/var/lib/lubko/wd/viche-state/branches/judiciary.json`:
   `readiness: running`, `agent_state: running`, `cycle_accepted: true`,
   agent `3pVnmw0dlFgnVFHObEqGL9-bureau`, `observed_at` 1795969093, carrying
   the record's own caveat `readiness_not_proof_of_agent_progress_or_completed_work`.
4. `antonina agent status --id 3pVnmw0dlFgnVFHObEqGL9-bureau --json` (read
   directly this session): `state: running`, `alive: true`, `cwd` and
   `invocation_cwd` both `/var/lib/lubko/wd/viche-seats/branches/judiciary`
   (the billy-dev worktree), `created_at` 1795968644 (16:10:44Z),
   `started_at` 1795969127 (16:18:47Z), `prompts: 1`, `exit_code: null`.
   The agent record was created 12 seconds after the firing and the run began
   as the signal re-fired — the firing and the session rotation are one event.
5. Actual delivery on the canonical Git line, not merely agent liveness:
   `origin/main` commit `324a43c0c73d8029783e804104afedaafe1e3656`
   "Integrate delivery/66012fa5-evidence-20261129 (judiciary)" at 1795968456
   (16:07:36Z), followed by Act 21 carrier
   `708647e853025d24dbc32dc5f4f3dea660938cbc` at 1795968472 (16:07:52Z).
   This is **three minutes before** the 16:10:32Z firing. The integrated record
   `records/JUDICIARY-REPORT-2026-11-29-cycle-66012fa51505e9596a4294e4ddc937d7.md`
   contains four sampled-case verdicts; I independently confirmed all four
   outcome files under `/var/lib/lubko/wd/viche-state/oversight/random/outcomes/`
   (`ab066b55fc11f6b963` not_assigned, `f729757de1bc051a3b` not_assigned,
   `ddf67bc38d9ff90650` inconclusive, `d92cdd361b82722a69` finding). The
   sampled work was already complete; this session did not redo it.
6. `government/branch-health.sh` lines 25–29 emit `<branch>_unhealthy` solely
   from `readiness == unhealthy`; `government/institutional-cases.py` turns the
   signal into an inquiry case. The probe tests readiness, not delivery or
   outcomes — so neither the firing nor its clearance is a quality measurement.
7. `/var/lib/lubko/wd/viche-state/oversight/audit-dispatches.tsv`: the
   1795969112 (16:18:32Z) dispatch was `accepted_not_verified`, matching a
   re-summon during the incident, not a new frozen sample.

## Contrary evidence and limits

- Contrary to a "judicial function stopped" reading: the exact-commit report
  landed immediately before the firing, all four verdicts are durable, and the
  successor agent is running on the correct billy-dev worktree.
- Contrary to a "cause repaired" reading: the signal re-fired after its one
  clear observation; `clear_observations` is 0. Clearance is a probe observation,
  not an independently verified resolution, and a running agent is not evidence
  of useful work.
- Readiness is self-recorded by the runtime; no independent host telemetry was
  available. I did not re-audit the probe or collector code beyond the lines
  cited and propose no change to them (Act 15 §2 reserves instrument reform to
  Parliament).
- No `continuity_unverified` office was presented in this dispatch; no terminal
  evidence was treated as external-effect reconciliation. The Judiciary mailbox
  inbox is empty (0 pending reports), which is not evidence of health. The two
  required 2 November retrospective addenda already exist and state that the
  constitutional proposal was withdrawn and the host-installation demand
  retracted; originals remain preserved. Under the dispatch's one-time-review
  rule I did not repeat that review or find new substantive evidence.

No reform, ratification or implementation is proposed by the Judiciary.
