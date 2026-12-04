# Governance turn yield: adversarial defense of the current cadence (2026-11-30)

**Class:** independent adversarial research front, Executive Innovation Office. **Read-only:** no commit, board post, config change, dispatch or Judiciary verification claim; the preliminary finding is unproven.

## 1. Strongest defense of the present volume

**It is already state-change-gated with a safety floor.** `government/executive-cycle.sh:254-282` calls `dispatch-gate.sh check executive "$gate_age"` with `gate_age=${VICHE_EXECUTIVE_GATE_MAX_AGE:-7200}` (2h), tightened to ≤120s when `mission_coordination_due=yes`. The gate fails open (a broken probe never suppresses work), and `dispatch-gate.sh:71-84` commits a fingerprint only *after* dispatch, so a failed launch cannot silence an office; `:88-98` fingerprints only actionable delivery transitions because volatile prose previously woke offices spuriously. The proposed reform largely re-describes existing design; the live question is which changes count.

**What the runs were.** `antonina agent list --finished --page 1 --limit 1000 --json`, jq-filtered to `finished_at` in [1795959000,1796045400], gives 492 terminal runs: 173 `Viche: Executive`, 64 `Institutional Recovery Steward`, 34 `Ministry of Economy`, 34 `Judiciary`. Reasons in `viche-state/dispatch-gate/events.tsv` for that window: **171 `inputs_changed`, 4 `heartbeat`** for executive. All 173 were `clearexit` in the executive worktree, 170 with `prompts=1`, consistent with the Founder's fresh-turn policy (`AGENT-REPORTING-POLICY.md:263-275`). Fewer, longer sessions cut against that rule; `2026-11-19-fresh-session-rotation-cost-inquiry.md` found rotation necessary and handover notes lossy (11/13 truncated) in one traced case.

**Safety, continuity, triage.** Constitution VIII requires resumability and a 24h box restart; VI requires durable, auditable detail. Each pass writes receipts before reporting, so heartbeats insure in-flight obligations and corrective cases. The prompt embeds eligible issues, handoffs, economy capacity, mission signature and Git HEAD (`executive-cycle.sh:170-252`): 171 triggered passes did oversight work, not ritual.

**"Executive" runs include mission work.** `executive-cycle.sh:175-187` makes the office an allocator ("You alone decide staffing"; "pursue new useful work when any Founder's standing objective is still open") and `:180-184` forbids Git deliveries for routine staffing. Git log shows executive deliveries (`pnp-mirror-pack-maintenance`, O1-roster) and four `Viche Executive: …` mission titles. Landed `office=executive` commits undercount delegated output: 124 `Viche P vs NP research:*` and 56 `Viche reviewer: delivery/*` runs in the window.

## 2. Missing evidence and confounders

- **Boundary:** 172/63/33/33 vs 173/64/34/34 is a one-run shift consistent with ~13:30Z vs ~13:39Z sampling. `antonina agent list` excludes running agents and "only unpublished creation state" agents (two excluded); page 2 holds 1000 older terminal agents, so the window is complete but terminal-only.
- **Wrong denominator:** `git -C /var/lib/lubko/wd/viche log --oneline --since='2026-11-29 13:30:00 UTC' --until='2026-11-30 13:30:00 UTC' | grep -c 'Integrate delivery/'` = 93, of which executive 10. Ten office-titled deliveries is not a yield measure for an office whose mandate is delegation.
- **Degenerate gate:** `/bin/sh government/dispatch-gate.sh stats 1795959000` → executive 179 dispatch / **0 skip**, vs economy 34/177, recovery-steward 63/194, clerk 229/132, judiciary 34/90. The fingerprint includes `git rev-parse HEAD` and a board signature whose `updatedAt` moves on every post, making `inputs_changed` near-guaranteed. The log records only reason *class*, not which input changed: "172 wasteful heartbeats" and "172 justified responses" are equally unfalsifiable.
- **Cost ≠ runs:** `2026-11-19-fresh-session-rotation-cost-inquiry.md` corrected "105K tokens/pass" to ~93% cache reads and ~18 KB inline payload; no per-token pricing was measured. `24h-comparative-report.md` supports event-driven sittings, but with three samples and no decision-quality metric.
- **Classification:** "361 governance / 122 mission" depends on counting 56 Act 21 reviewers as verification or overhead; prefix counts: core-gov 308, reviewers 56, PvNP 124, executive-mission 4.

## 3. Falsifiers against a gated cadence

Harm would be shown by: a `NEEDS-FOUNDER` ask, rejection/red/conflict delivery or Founder (`Vitalik`) message unacted past one heartbeat; a probe failure silencing an office; a `mission_coordination_due=yes` retry suppressed past 120s; a post-restart obligation unrecoverable because no turn recorded it; an auditor losing a trail (VI); or recurrence of the traced `atlanta → levied` handover-truncation loss. Gating is not harmful if corrective-case closure, Founder-response latency and audit completeness hold across two cycles.

## 4. Net disposition

**Uncertain, leaning narrow — neither blanket keep nor the proposed gate.** Volume is largely explained by triggered inputs under an existing gate with a 2h floor; the "172 heartbeats" label is wrong and the delivery denominator ignores delegated work. But 0 skips against 90–194 elsewhere is a genuine, checkable defect in *input selection*. Narrow only volatile, non-actionable inputs (suite-status-only HEAD changes, own-delivery prose); retain the floor, fail-open behavior and 120s retry; measure the falsifiers first. No counterfactual replay or per-input telemetry exists, so a stronger claim would be fabrication.
