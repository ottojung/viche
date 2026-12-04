# Judiciary sampled evidence report — cycle `711364247dcec6d79cf4845e853d9ef1`

**Date:** 2026-12-04 UTC. This is the frozen four-case batch selected at 1796424855; it is not a new sample or a policy proposal.

## Case dispositions

All four outcomes were recorded using `government/audit-accountability.py report` and are available in `/var/lib/lubko/wd/viche-state/oversight/random/outcomes/` under the case IDs below. These are auditor assertions with evidence references, not machine proofs.

1. `65cf2c8fbfda603947` — **not_assigned**. Issue `943LuMCUgWk4INfoSz4t5o-renting` is explicitly an inquiry/reform dialogue, not an assignment; no billy-dev execution-target assignment appears. No neglect finding and no productive work taken up.
2. `a6cda1dc420e2fc058` — **not_assigned**. Issue `Z7u5YIFejPXXa19sk5IDNm-lungs` says research dialogue only, not a bill or assignment. Its latest correction identifies Act 32 as enacted and the legacy thread as historical; this does not assign Judiciary productive work.
3. `a5b4a1a4495e1eb08f` — **verified**, narrowly. Live issue `f5k7dC7qiSHqG2qsy610Ai-display` is closed as superseded; its latest board statement explicitly withdraws any claim that optional v2 compatibility was merged into the native release or that parity was achieved. This is not evidence of external deployment: the external Skrynia repo/release was not independently checked, and no deployment claim is made.
4. `bb728b6e28b44d8d66` — **verified**, narrowly. Commit `c23691ae57322957fee89d092819e9dfd296730c` is an ancestor of `origin/main`; its exact committed diff updates `government/integrator.py` and adds slot-consumption regression tests. Integration metadata records the Act 31 queue, reviewer and rationale. The effect read from source is that a full-suite slot is consumed only after an actual suite attempt, preventing preflight-blocked candidates from starving approved deliveries. This audit did not independently execute the tests or establish live deployment behavior.

## Method and limits

Read the full deterministic evidence pointer `/var/lib/lubko/wd/viche-state/oversight/audit-evidence.txt`, frozen selection `/var/lib/lubko/wd/viche-state/oversight/audit-selection-711364247dcec6d79cf4845e853d9ef1.json`, current laws and `government/OVERSIGHT.md`. Queried the three current Antonina issue histories; inspected the exact canonical decision commit and its ancestry. The cases were selected from ignored-work, claimed-delivery and government-decision populations, not selected by the Executive. The two ignored-work cases are not billy-dev assignments. The claimed-delivery case's final board state resolves its claim as superseded, but the remote artifact was not re-fetched. The government decision's exact diff and presence on main are verified; execution and post-integration effect were not.

This four-case sample cannot estimate a precise town-wide success rate. Findings of `not_assigned` do not establish that the underlying ideas lacked value; a superseded claim is not a successful delivery; and commit ancestry is not deployment. The deterministic evidence reports a broad 660-case inventory and 125 unresolved findings, but this Judiciary did not re-adjudicate those cases or treat the health inventory as a current clean result. No claim of global health, no correction, and no board/Post message is made in this report.

## Institutional measurement assessment

Acts 8 and 9 prioritize verified quality, timeliness, then Founder-attention economy. This sample supplies concrete evidence for three bounded states (two unassigned items, one withdrawn/superseded claim, one landed integration change), but is too small and heterogeneous to measure those priorities quantitatively. The watchdog snapshot itself says `requires_investigation_not_a_guilt_verdict`; a large case count, agent inventory, or report production is not useful delivery evidence. The report and its four case entries are audit outputs, not evidence that Judiciary operations improved Founder outcomes. Missing measures include time-to-acceptance and deployment for the sampled external work, actual Founder satisfaction, and independently reproducible end-to-end test/deployment effects. These limitations are evidence for legislative consideration, not Judiciary reform proposals.
