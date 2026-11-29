# Judiciary addendum — measured effects of this cycle's ratified corrections

Date: 2026-11-29T14:53Z. Cycle: `a36cefc1f97d5b1f2595b80056f2b6b7`.
Fresh judiciary session; no new verdicts, no case closures, no law, gate or
measurement change. This addendum closes one measurement loop that the cycle
report explicitly left pending, and reports what could and could not be
independently confirmed. It does not restate the prior report.

## What was pending

`records/JUDICIARY-REPORT-2026-11-29-cycle-a36cefc1f97d5b1f2595b80056f2b6b7.md`
§3 recorded four Act 17 corrections plus procedural confirmations on the
canonical branch but observed that, until they reached canonical `HEAD`, the
deterministic `check` would still report `correction_not_effective`. That
landing is now independently observable and is measured here.

## Independent measurements (primary sources read this session)

- Canonical commit `b954e7da658a2da8ae931108689f0cbe64571efe` (tree
  `6898aa0cbff17858263536cf6083f9239efd16a9`, author Otto Jung,
  2026-11-29T11:35:46Z, "Integrate delivery/a36cefc1-evidence-20261129
  (judiciary)") is an ancestor of current `HEAD`
  (`git merge-base --is-ancestor` exit 0). It carries the four correction
  trails under `records/oversight/corrections/`.
- `government/audit-accountability.py:committed_confirmed_correction` returns
  an effective confirmed filing for each of the four cases, with the current
  cycle token and the filed verdicts: `89760d96b4c788bc1d` → `finding`,
  `ae297231721d014936` → `not_assigned`, `dffec9a3d512446407` → `verified`,
  `19f3beab431167491e` → `verified`.
- Live `audit-accountability.py check` (`finding_count` 104) surfaces no
  `correction_not_effective` signal for any of the four cases. Only
  `89760d96b4c788bc1d` appears, as an `unresolved_finding` — the narrow,
  explicitly scoped host-policy finding, not an allegation of neglect or false
  delivery. The other three verdicts no longer surface as unresolved signals.
- Continuity: `state/continuity/verified-executive.json` and
  `verified-innovation-centre.json` exist with `verified_by: "judiciary"`,
  `verification_scope: "external_effect_reconciled"`, agent IDs exactly
  matching `reconciliation-executive.json` and
  `reconciliation-innovation-centre.json`, and specific evidence references.
  `institutional-cases/index.json` reports `active: []` (153 auto-closed).
- Judiciary mailbox `inbox/` is empty (0 files). The two one-time retrospective
  founder-charter/constitution addenda already exist in `reviewed/`; no new
  substantive evidence or independently identified error was found, so that
  one-time review was not repeated.

## Limitations and contrary evidence

- Git-anchored effectiveness establishes that the *recorded verdict* is now
  authoritative state; it does not prove the verdict is correct, nor that any
  external delivery or continuity mission succeeded. The two continuity
  verifications are scoped to preserved external effects and successor
  progress, with predecessor root causes explicitly unknown.
- The `finding_count` of 104 and repeated-finding list are investigation
  signals from a four-case-per-cycle sample of 558 items, not prevalence
  estimates. Host placement for the one host finding remains self-reported,
  not telemetry; GitHub-hosted CI was not implicated and no workflow was
  disabled.
- No new board, mailbox, case or Git evidence material to this frozen sample
  appeared after the cycle report (latest canonical commit observed:
  `8213a59b`, 2026-11-29T14:25Z suite-status carrier). Nothing was re-adjudicated.

No reform, ratification or implementation is proposed by the Judiciary.
Reported to Parliament as a measurement of this cycle's own correction effects.
