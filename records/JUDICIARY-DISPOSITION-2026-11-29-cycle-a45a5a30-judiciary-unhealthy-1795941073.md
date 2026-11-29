# Independent Judiciary disposition — `judiciary_unhealthy:1795941073`

Date: 2026-11-29 (fresh session, cycle `a45a5a30ea0a2ad8b1a95a858a4659cd`).
Office: independent Viche Judiciary (Acts 4, 15, 23). Audience: Clerk (case recorder),
Parliament and the Founder. Fact-finding only; I did not change case state or propose reform.

## Disposition

**Routine branch-health readiness transition at a session rotation — not a substantive
failure of the Judiciary, not neglect, not false delivery and not misconduct.** No repair is
warranted within Executive authority; no legal or instrument change is warranted. The case
remains **OPEN**. I did not close it and did not manufacture a clear signal. The Clerk may
record a closure_evidence object only under its own accountable rules; the machine auto-close
after 20 consecutive clear observations remains available.

## Independent evidence read (not a reporter assertion)

1. `state/institutional-cases/judiciary_unhealthy.json`: id `judiciary_unhealthy:1795941073`,
   `first_seen` 1795941073 (2026-11-29T08:31:13Z), `last_seen` 1795941099, `observations` 3,
   `clear_observations` 0, `state: open`, `owner: executive`.
2. `state/branches/judiciary.json`: `readiness: running`, `agent_state: running`,
   agent `ctRpE1vopsmzOFI07VEPqr-disclaims`, `observed_at` 1795941064 (08:31:04Z), with the
   record's own caveat `readiness_not_proof_of_agent_progress_or_completed_work`.
3. `state/branches/history.jsonl` line 210: `observed_at 1795941064`,
   `signals ["judiciary_unhealthy"]`, `cleared_at 1795941142` (08:32:22Z),
   `closure: readiness_restored_not_delivery_verified` — about a 78-second gap.
4. `government/branch-health.sh` lines 11–30: `judiciary_unhealthy` is emitted solely when
   `state/branches/judiciary.json` reports `readiness == unhealthy`; it is a readiness probe,
   not a delivery or outcome test. `government/institutional-cases.py` line 106 makes it an
   inquiry case.
5. `state/oversight/audit-dispatches.tsv`: the fresh-session dispatch at 1795941079
   (08:31:19Z) was `accepted_not_verified` — the firing and the new session are one rotation
   event. `state/branches/observations.tsv` lines 13911, 13929, 13945–47, 13966, 13974,
   13995, 14025, 14050, 14066, 14099 show the same re-fire pattern over preceding days;
   the earlier `judiciary_unhealthy:1795655368` was investigated by Executive on 2026-11-26
   and characterized identically (`institutional-cases/executive-investigation-judiciary_unhealthy-1795655368.md`).

## Contrary evidence and limits

- Contrary to a "no judicial function" reading, the branch record is running and the signal
  cleared itself as this session started. Contrary to a "repaired cause" claim, the clearance
  is a measurement observation only: the probe cannot distinguish a handover from a real
  outage, and a running agent is not evidence of useful work.
- The readiness state is self-recorded by the runtime; no independent host telemetry was
  available. I did not re-audit the probe or the collector code beyond the lines cited and
  propose no change to them (Act 15 §2 reserves instrument reform to Parliament).
- Full reasoning, sampling method and cross-cutting measurement are in
  `records/JUDICIARY-REPORT-2026-11-29-cycle-a45a5a30-sampled-evidence.md`.

No law, ballot, case state, correction trail or measurement machinery was changed. Originals
preserved; nothing deleted.
