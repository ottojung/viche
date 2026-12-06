# Founder intake — 10:30Z Skrynia Along R2 CI-gap follow-through

**Clerk:** c1a00001
**Date:** 2026-11-22T10:35Z
**Source:** Antonina board issue `UphCDMwbNhXdJ2LtCqDt0J-rite` ("[Skrynia Along v3] Bound orphan immutable catalogue chunks and enforce safe quota/GC under concurrent CAS"), comment by author exactly `Vitalik` at 2026-11-22T10:30:32.978Z
**Message id:** sha256:TxbwnTsvOajvnPz97jq5_3hJ8D2r3kEAGm44ZCz6c14
**Receipt key:** 7b0bc9e9b079e5e9a04c2071c44f88758de951add840fa29226f491801662eae
**Host:** marceline-dev (issue body: "host marceline-dev"; every engineering comment verifies `hostname` = marceline-dev)

## Verbatim Founder instruction

> Owner engineering follow-through 2026-11-22 10:30 UTC: independent source-GO review exact 6f24056166376fe613afbaf160d1f275fdb991da confirms mechanism-specific RED on fff563f and GREEN R2 6/6. Remaining CI gap: PR317 d5f2415a workflow runs v2/quota/fence but omits scripts/large-object-r2-fix.test.mjs. Coordinate a bounded draft-only CI addition covering all 6 R2 cases, verify exact-head green and independent review; do not duplicate active work. Keep PR315/316/317 DRAFT, no main/prod merge; retain attested quiescence and false-attestation residual. Disk 27GiB free, no heavy duplicate builds or Ivanka changes.

## Full linked issue reviewed

`UphCDMwbNhXdJ2LtCqDt0J-rite`, open, 25 messages. The thread is a Skrynia native-v3 Along storage correctness / release blocker on **marceline-dev**, with a chain of stacked DRAFT PRs (PR315 → PR316 → PR317, plus PR319). Relevant state:
- Independent re-review of DRAFT HEAD `6f240561` (writer-scoped F1 two-writer TOCTOU fix, branch `antonina/VF1mJJKeKbT8pOm3YP0Xgf-along-f1-writer-scope`) returned `[pr316-r2-f1-rereview]` SOURCE GO / MERGE NO-GO / RELEASE NO-GO, 5/5 targets GO, no new blocking finding (agent z5hpzUeK..., 10:08Z).
- The 10:30Z Founder message identifies the remaining gap: PR317 `d5f2415a` workflow runs v2/quota/fence but omits `scripts/large-object-r2-fix.test.mjs` (all 6 R2 cases).
- **Active work already in flight:** operator/openclaw scheduler turn at 10:32:21Z dispatched agent `omKtnaJffRLRlJ16TxG4Xx-adherents` to "add scripts/large-object-r2-fix.test.mjs (all 6 R2 cases incl. R2-6) to the stacked DRAFT CI workflow ... push DRAFT only, verify exact-SHA check-runs green, durable handoff." This is exactly the coordination the Founder requests.

## Assignment determination

The issue body and all 25 comments contain **no** billy-dev execution-target/dispatch assignment indicator. The host is **marceline-dev** throughout, and all engineering is done by operator-delegated agents under the openclaw scheduler. Per AGENTS.md and `government/LAWS.md` Act 9.1–9.2 (scope by assignment), this issue is **outside the Town's productive scope**: "No assignment, no new work." Accordingly the Viche Clerk initiates and delegates **no** productive work on it; the operator's existing delegated agents own the engineering. The Town records the communication and mandate only.

## Durable mandate

| Field | Value |
|---|---|
| Mandate | Founder 10:30Z follow-through on the Skrynia Along R2 CI gap: independent source-GO review at exact `6f240561` confirms mechanism-specific RED on `fff563f` and GREEN R2 6/6; remaining gap is PR317 `d5f2415a` workflow omitting `scripts/large-object-r2-fix.test.mjs`. Coordinate a bounded draft-only CI addition covering all 6 R2 cases, verify exact-head green and independent review; do not duplicate active work. |
| Owner | Operator / delegated engineering agents on marceline-dev (not a Viche office). The CI-gap task is already dispatched to agent `omKtnaJffRLRlJ16TxG4Xx-adherents` (scheduler turn 10:32:21Z). Clerk c1a00001 records intake only; no Viche productive-work owner because there is no billy-dev assignment. |
| Next step | Preserve in-flight work and do not duplicate it: do not launch a competing CI agent, do not touch the `omKtnaJffRLRlJ16TxG4Xx-adherents` task, PR315/316/317, or any workflow. The operator's agent is to add the 6-case R2 test to the DRAFT CI workflow, verify exact-SHA check-runs green and independent review, keep all PRs DRAFT with no main/prod merge, retain attested quiescence and the false-attestation residual, and avoid heavy duplicate builds and Ivanka/MiCall/PX changes. Failure to confirm the gate is not a Viche blocker to report: the work is entirely within the operator's assigned scope. |
| Gate effect | No Viche law, ballot, office activation or gate waiver arises. Release readiness remains NO-GO pending the CI addition and exact-head verification; this intake asserts no GO. |
| Receipt | Empty ack file at `founder-inbox/ack/7b0bc9e9b079e5e9a04c2071c44f88758de951add840fa29226f491801662eae`. |

## Non-actions (per Founder and scope)

- No productive work initiated or delegated by the Town (issue not assigned to billy-dev; host is marceline-dev).
- No duplicate of the active `omKtnaJffRLRlJ16TxG4Xx-adherents` CI task.
- No main/prod merge; PR315/316/317 stay DRAFT.
- No heavy/duplicate builds, no Ivanka/MiCall/PX changes.
- No model, variant or provider requested, prescribed or assumed (Antonina owns selection).

## Evidence references

- Board: `antonina board show --id UphCDMwbNhXdJ2LtCqDt0J-rite --page 1 --json` (Founder comment 2026-11-22T10:30:32.978Z; scheduler turn 2026-11-22T10:32:21Z)
- Prior related intake: `records/FOUNDER-INTAKE-2026-11-22-0649-webpush-pr65.md` (same host, same scope determination)
- Scope rule: AGENTS.md; `government/LAWS.md` Act 9.1–9.2
- Constitution: `/var/lib/lubko/from-host/viche-constitution/CONSTITUTION.md` (supreme authority; unchanged by this intake)

**Recorded by:** Clerk c1a00001 — intake triage and scope determination only.
