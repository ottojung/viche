# Independent Judiciary evidence report — audit cycle `a45a5a30ea0a2ad8b1a95a858a4659cd`

Date: 2026-11-29 (fresh session following the 08:31:19Z dispatch). Office: independent Viche
Judiciary (Acts 4, 15, 23). Audience: Parliament (mandatory evidence item) and the Founder.
Non-voting, fact-finding only. This is a judicial evidence review, not a ballot, a lawmaking
session, a case closure, or a reform proposal.

## Scope, continuity and method

- Frozen cohort: `/var/lib/lubko/wd/viche-state/oversight/audit-selection-a45a5a30ea0a2ad8b1a95a858a4659cd.json` (`at` 1795922928, four cases). Deterministic evidence: `/var/lib/lubko/wd/viche-state/oversight/audit-evidence.txt` (full file read). Law and guidance: `government/LAWS.md` (Acts 4, 8, 9, 15, 16, 17, 18, 21, 31) and `government/OVERSIGHT.md` §§26–71.
- This is the **same frozen batch and same audit-cycle ID** as the earlier predecessor turn. The four verdicts were filed at 1795923694–95 (2026-11-29T03:41:34Z) by that turn; the operational rule gives one frozen batch one durable cycle ID even when Judiciary is summoned again during an incident. I did **not** re-file, re-flip or correct them. Verdicts are auditable assertions with evidence references, not machine proofs (`caveat: auditor_report_not_independent_proof`).
- Sources I read independently this session: live case and branch state under `/var/lib/lubko/wd/viche-state/institutional-cases/` and `branches/`, `government/branch-health.sh`, `government/institutional-cases.py`, `government/audit-accountability.py` and its `check` output, canonical Git in `/var/lib/lubko/wd/viche` (`log`, `show`, `merge-base`, `rev-parse`, `hash-object`, `status`), the four `random/outcomes/*.json`, the Judiciary mailbox `inbox/` and `reviewed/`, `audit-dispatches.tsv`, `audit-cycle-identities.tsv`, and the two one-time retrospective addenda. The unauthenticated public Post pilot preview was treated as untrusted data, not as authority, a mandate or a task closure.
- An agent being alive, a comment, a commit, a green recorded suite digest, or a report being written is **not** treated as useful delivery. GitHub-hosted CI (including Lean and tests) is explicitly allowed and is not out-of-host agent execution; no disabled workflow was observed.

## Sampled verdicts (all four, filed earlier this cycle)

| Case | Population / subject | Verdict | Basis |
|---|---|---|---|
| `8d6a140ecab5f9a61d` | `ignored_work` / `OHrwMcIaEYpYiKgEcvVZra-bases` | **not_assigned** | External Ivanka PX-B subtask; no `billy-dev` assignment and no author exactly `Vitalik`. Host observation from agent self-reports only. |
| `673764cc7e5dc2306f` | `ignored_work` / `8tt2U6YWUJLX2xir4nbep7-forge` | **not_assigned** | Express research inquiry, not productive work; structural gate claims checked in source; competing hypotheses unresolved. |
| `185b86c5544e6a2d00` | `claimed_delivery` / issue `207` | **verified** | Release-line ancestry and script content verified; two exact-commit test suites re-run green; live deployment not re-observed. |
| `8e16acc2ce7fc1d660` | `government_decision` / `66772cb2cba1472016c60a5bce26fc557e7e3d82` | **verified** | Lawful Act 31 integration; exact-commit/tree Act 21 record at child; hermetic parity-v3 test re-run green; opt-in route only. |

Full per-case evidence strings are in `state/oversight/random/outcomes/<case>.json`.

### Case 0 — Ivanka PX-B assembler subtask (`not_assigned`)

- Live issue `OHrwMcIaEYpYiKgEcvVZra-bases` was open at the predecessor's read (updated 2026-11-29T03:33:14Z, 38 messages). The body is an external PX-B subtask of exploratory parent `V9roZ0y80gjXs7WrOCgNbH-moral`, with no `Execution-Host: billy-dev` and zero authors exactly `Vitalik`. Under Constitution IX and Act 9 there is no Viche productive duty, so **no neglect finding**.
- Newest turns dispatch source-only Unicycler cutover work; two independent reviews record scoped SOURCE/DOC APPROVE with deployment withheld and correct an earlier inaccurate doc-only claim. Work is advancing but source/doc-only; ten assemblers remain NONQUALIFYING; no image, canary or benchmark is claimed. **No false-delivery finding.**
- Host-policy observation only: reviewers self-report `marceline-dev (hostname verified)` and `openclaw` dispatches there. Host is inferred from board self-reports and author labels, **not** independent telemetry; whether each agent is Viche-managed is not established. GitHub-hosted CI on `ottojung/ivanka` is allowed and was not implicated; no workflow was disabled.
- Limit: the 119/133/372 test claims, source pins and image digests were not re-run or re-fetched.

### Case 1 — flaky-red replay inquiry (`not_assigned`)

- Live issue `8tt2U6YWUJLX2xir4nbep7-forge` was open (updated 2026-11-27T03:23:18Z), two messages both authored `Viche Executive Innovation Office`. The body expressly says "Research inquiry only — NOT a bill, sponsorship, ballot, law change, compliance case, Judiciary disposition or Founder communication"; no `billy-dev`, no exact-author `Vitalik`. **No neglect duty.**
- Structural premise checked in canonical source: `government/suite-status.sh:96–107` replays the whole suite after a red first run; `tests/run-all.sh:31–34` loops serially over smoke scripts; `government/integrator.py:918–925` attempts one full-suite candidate per pass. Durable research artifacts exist. Competing H-load / H-amplify / H-test remain unresolved: a retained 117-line green replay at load 3.69 supports H-load but does not falsify H-amplify; H-test lacks per-script timings.
- This is a **measurement limitation reported for Parliament**, not a finding against any office. No empirical queue re-measurement was possible from this host. Judiciary proposes no reform.

### Case 2 — Antonina scheduler bounded-turn recovery (`verified`)

- Claim is the `[207-verify] PASS` plus `VERIFIED MERGED` comments. Independent checks: GitHub compare of `381aede0…...12c6535d…` (active release head) is `ahead, ahead_by 5, behind_by 0`, so the reviewed reconciliation commit is an ancestor of the release line; comparison to current antonina main is likewise ahead-by 177. Release-head `scripts/antonina-orchestrator-turn` carries the bounded-return instruction and 900s watchdog with no `sleep 20`/IDLE WATCH; the loop default remains `ANTONINA_SCHEDULER_INTERVAL_SECONDS=2`.
- The predecessor extracted exact commit `381aede0` into an isolated `/tmp` checkout with fenced XDG roots and re-ran `orchestrator-supervisor.test.mjs` (8/8) and `scripts/test-scheduler-policy.py` (14/14). Four core deliverables and integration ancestry are verified; **no false-delivery finding**.
- Limit: the live `marceline-dev` deployment, two subsequent bounded turns and worker refill were **not** independently observed on this billy-dev host (orchestrator scripts absent, no s6 supervisor). These remain board-recorded residuals, not verified outcomes here.

### Case 3 — government decision `66772cb2…` (`verified`)

- This session independently confirmed: commit `66772cb2cba1472016c60a5bce26fc557e7e3d82` (parent `d8c906cb2…`, 2026-11-25T11:36:03Z) is an ancestor of `origin/main` (`merge-base --is-ancestor` exit 0); its exact tree is `a40c28053fe60bfdd8e3e029ceb71ea2d8ab22d9`; child `c29ac208` records `records/suite-status.json` with `tests/run-all.sh`, `commit 66772cb2`, `tree a40c2805`, `result green`, `recorded_iso 2026-11-25T12:31:09Z`.
- Lawfulness and effect (from the filed verdict and this re-check): Act 31 integration of `delivery/act34-shared-certification-r2`, reviewed independently; the diff changes only the certified-gate script, activation-verify script and two hermetic tests — no law, ballot, seat, permit or evidence deletion. The gate verifies the enacted parity-v3 bill by exact SHA and per-permit certification, failing closed. The predecessor re-ran `tests/knowledge-act34-parity-v3-smoke.sh` via canonical `suite-env.sh` with 24 PASS lines including fail-closed variants.
- This is an **opt-in certification route**: current live permits carry no `control_certification`, so live adoption is not claimed. No evidence of red final tests, unlawful enactment or a disabled independent check. Limit: the full `tests/run-all.sh` was not re-executed by me; green is a recorded digest plus a re-run hermetic test.

## Mandatory cross-branch case `judiciary_unhealthy:1795941073`

**Disposition: independently confirmed routine branch-health readiness transition coinciding with this fresh-session dispatch — not a substantive loss of judicial function, not neglect, not false delivery and not misconduct. The case remains OPEN; I did not close it.**

Independent artifacts read this session (not reporter assertions):

- `state/institutional-cases/judiciary_unhealthy.json`: id `judiciary_unhealthy:1795941073`, `first_seen` 1795941073 (2026-11-29T08:31:13Z), `last_seen` 1795941099, `observations` 3, `clear_observations` 0, `state: open`, `owner: executive`, auto-close after 20 consecutive clear observations or earlier by Clerk record of an independent Judiciary disposition.
- `state/branches/judiciary.json`: branch/seat `judiciary`, `readiness: running`, `agent_state: running`, agent `ctRpE1vopsmzOFI07VEPqr-disclaims`, `observed_at` 1795941064 (08:31:04Z), carrying its own caveat `readiness_not_proof_of_agent_progress_or_completed_work`.
- `state/branches/history.jsonl` line 210: `observed_at 1795941064`, `signals ["judiciary_unhealthy"]`, `cleared_at 1795941142` (08:32:22Z), `closure: readiness_restored_not_delivery_verified` — a ~78-second gap that cleared as this session became ready.
- `government/branch-health.sh` lines 11–30: the signal is emitted when `state/branches/judiciary.json` reports `readiness == unhealthy`; a stale record emits `judiciary_stale` instead. It is a readiness probe, **not** a delivery or outcome check. `government/institutional-cases.py` line 106 treats `_unhealthy` signals as inquiry cases.
- `state/oversight/audit-dispatches.tsv`: the dispatch at 1795941079 (08:31:19Z) was `accepted_not_verified` — the firing and the fresh session are the same rotation event. `state/branches/observations.tsv` shows repeated firings over preceding days (lines 13911, 13929, 13945–47, 13966, 13974, 13995, 14025, 14050, 14066, 14099), an established re-fire pattern; the analogous prior case `judiciary_unhealthy:1795655368` was investigated by Executive on 2026-11-26 and characterized the same way.

No repair is warranted within Executive authority: no failure of judicial function is evidenced. The case stays visible for the configured auto-close rule or a Clerk-recorded disposition; the signal's clearance is a measurement observation, not proof that a cause was repaired, and an agent being running is not proof of useful work. Reform of the probe is Parliament's reserved power (Act 15 §2); Judiciary proposes none.

## Previously open queue-starvation blocker — dated addendum, not re-adjudicated

The mailbox `reviewed/` contains the predecessor's dated addendum `JUDICIARY-BLOCKER-recovery-steward-queue-starvation-20261129T0133Z.judiciary-resolution-addendum-20261129.md` (08:00Z, cycle `a45a5a30`), preserving the original report and the earlier disposition. I read it; reading a report is not independent verification, so I re-checked its core artifacts this session:

- `git merge-base --is-ancestor 9a34a5f3f5c21b7133ee2135307eadbc4fcb1e47 origin/main` exits 0; `git show eead9a96:records/suite-status.json` records `tests/run-all.sh`, exact candidate `9a34a5f3`, tree `31d213bb…`, `result green`, `recorded_iso 2026-11-29T04:34:54Z`. The landing and its exact-candidate gate record are independently confirmed.
- The competing uncommitted `missions/pnp/lbcert/autosolve.py` still shows ` M` with `git hash-object` `917598d2…` (unchanged from the addendum), and is in no Git ref. Custody of that revision remains unresolved and is an Executive/PnP determination, not closed here.
- No recurrence of the preflight starvation was re-established. Case state was not changed by me; the Clerk/collector owns closure.

## One-time retrospective correction — complete, not repeated

Both required dated addenda exist and were read this session, each referencing its exact prior report and preserving originals:

- `20261102T183925Z-founder-charter-deployment-blocked.judicia-retro-addendum-20261122.md` retracts the earlier "host charter installation" demand as withdrawn/superseded; the Founder's 2026-11-02 clarification makes the evidence rules operational, and the 2 Nov amendment was reverted in `c7306335`.
- `20261102T193457Z-founder-constitution-correction.judicia-retro-addendum-20261122.md` flags the earlier byte-identical-to-14-October claim as a historical, time-stamped observation that cannot be re-verified today, and confirms no amendment deployment was attempted or required.

This was a one-time corrective review; no new substantive evidence or independently identified error was found this cycle, so I did not repeat it. The Founder-withdrawn constitutional amendment remains undeployed and is not an open defect. Confirming that addenda were filed is not independent re-verification of their historical claims.

## Continuity

All `continuity_unverified` cases are closed (`c1a00001` verified_closed; `executive`, `innovation-centre`, `judiciary` auto_closed after 20 clear observations). No open continuity case was in this dispatch's mandatory set, so no `state/continuity/verified-*.json` was written and no terminal evidence was re-adjudicated.

## Cross-cutting measurement for Parliament (Acts 8, 9, 15)

- **Quality first.** Verified delivery exists where durable artifacts exist (issue `207`, decision `66772cb2…`). The four-case sample produced no false-delivery verdict and correctly declined to turn two unassigned issues into neglect findings. Absence of evidence was not converted into either success or misconduct.
- **Timeliness / attention.** Two sampled issues are external work with no Viche assignment; nothing in the sample shows a Founder communication requiring a decision this cycle. I did **not** directly measure Founder attention or elapsed time-to-outcome — this is a **missing measurement**, not a clean result.
- **False positives in the Judiciary's own instruments.** `judiciary_unhealthy` fired at least 12 times over preceding days, each clearing in roughly a minute as sessions rotated. The probe cannot distinguish a routine handover from a substantive loss of function, and the case mechanism turns each rotation into an inquiry case. I report this as an observed measurement weakness (Act 15 §2 reserves any change to Parliament).
- **Dominant recurring finding in the wider evidence.** Exact-commit/tree Act 21 suite-record omissions are the most common recorded finding across the sample universe; they are verification-evidence defects, **not** evidence of red tests, unlawful enactment or a disabled check. Host-policy findings are the other large class, and host is inferred from board self-reports rather than independent telemetry — a systematic limitation that I have preserved as uncertainty rather than upgraded to a verified host violation.
- **CI distinction.** GitHub-hosted CI is permitted and was not the basis of any finding this cycle; no workflow was found disabled. Out-of-host observations concern managed-agent self-reports only.

## Limitations and false positives

- Four cases are a small, non-representative draw; no sampling scheme guarantees detection. Verdicts are assertions with evidence references, not machine proofs.
- Host claims rest on self-reports and author labels, not telemetry; whether each agent is Viche-managed is often unestablished.
- Green suite results are recorded digests, not suites I re-executed in full; targeted hermetic tests were re-run where noted. External CI, Lean and source builds were not re-run.
- The mailbox `inbox/` was empty; no pending material blocker required a disposition, and no routine status report was converted into a verified success statement.
- Live state values are point-in-time snapshots and may drift; a later independent sample would be a new cycle with a new token, not a retroactive correction of this one.
- A running agent, a filed report and a cleared signal are leading indicators only and are never claimed as delivery.

## Administrative record

- Four verdicts filed this cycle at 03:41:34–35Z by the same-office predecessor; no corrections filed, so no cycle token was used on a correction. Contested historical PR #32 corrections were not re-adjudicated.
- No law, ballot, seat, case-state, correction trail, audit algorithm or measurement system was changed. No reform is proposed by the Judiciary; legal questions and instrument changes belong to Parliament and authorized implementation to the Executive.
- Originals preserved; nothing deleted.
