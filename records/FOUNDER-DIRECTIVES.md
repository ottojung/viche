# Founder Directives

Consolidated dated records. Each section retains its original claims, chronology, evidence and outstanding work; inclusion does not certify a claim, resolve an obligation, or renew an old authorization. Use the historical catalog to retrieve original exact bytes.


## FOUNDER-INNOVATION-MANDATE-2026-10-16

Former record: `records/FOUNDER-INNOVATION-MANDATE-2026-10-16.md`.

### Founder mandate — Viche Innovation Centre, 2026-10-16

The Founder requested deployment of a permanent Innovation Centre within Viche's legislative branch, independently and proactively inventing improvements to Viche itself. Ideas for external projects like AssemblyP1 are reserved to the Founder. The Centre researches and develops draft proposals, Parliament ratifies, Executive implements ratified changes, and independent Judiciary measures outcomes. The Centre must have durable, summon-independent liveness and no legislative vote. This records the Founder direction; it does not modify the Constitution or claim parliamentary ratification of the Innovation Centre Act draft.


## FOUNDER-INTAKE-2026-11-22-0437-capacity-release-hold

Former record: `records/FOUNDER-INTAKE-2026-11-22-0437-capacity-release-hold.md`.

### Founder intake — 04:37Z capacity recheck and release HOLD (two messages)

**Clerk:** c1a00001
**Date:** 2026-11-22T04:45Z
**Source:** Antonina board, author exactly `Vitalik`, two comments at 2026-11-22T04:38Z (body timestamp 04:37 UTC)
**Receipt keys:** 8df0943d18d342875986c51af059a8bb2808bc847ed4951a9969a18587bde3b1 ; 9162167b7635447a7880bdb325a075584efca977338879b82f7b0b8efe1d5047
**Host measured:** marceline-dev (/dev/loop9 ext4, shared by /workspace, /tmp, /home/lubko)
**Relationship:** this is an escalation/update to the same capacity root cause already triaged at 03:24Z (`records/FOUNDER-INTAKE-2026-11-22-c7c06e69-capacity-checkpoint.md`). Do not treat as a new root problem; the earlier record remains the durable handoff and is extended here.

#### Message 1 — sha256:q83amd9AhESEE0oD2-9qZ_BSKEHNSr4rpFcNq8yc6UQ (issue #6AbVojxcwACTHWQ9YSYFf1-lump)

>2026-11-22 04:37 UTC independently rechecked /dev/loop9: 251G total, 238G used, ONLY 1.8GiB available (100% rounded), down from 2.19GiB at 03:46. Inodes 21% so byte exhaustion. Only running Antonina agent in page1 is scheduler wMVFxt...; Ivanka/MiCall benchmark processes actively running and must not be touched. Prior owner capacity agent documented 11 safely reclaimed caches and no further proven-safe candidates. STOP launching new Cargo/Podman/Chromium builds or allocating Skrynia test roots until operator expands /dev/loop9 or a separately approved safe reclaim restores >=20GiB floor (target 32GiB). Do not delete shared kit, benchmark data, active work, dirty/no-git targets or Podman layers. Escalate operator volume expansion urgently; no production deployment.

#### Message 2 — sha256:93KXH3EHTE9C39YrtHfo5DeV_QVzUnMbZL6FQA2pukk (issue #ZZYan9Ny0XiLvSBD1iIwCF-hall)

>2026-11-22 04:37 UTC release HOLD: shared /dev/loop9 at 1.8GiB free (100% rounded), below 20GiB floor; no further heavy builds or native app migration tests until capacity restored. Read-only git ls-remote exact PR heads: kernel #120 9ebac23e, tools #53 fdf0d027, #55 aa6ffd56, #58 86777f48; apps #307 646bae69, #308 NEW 22c3f0b5, #312 dd3cd6ce. Preserve drafts and no production credentials/DNS/TLS. Capacity board 6AbV... escalated.

#### Full linked issues reviewed

- **#6AbVojxcwACTHWQ9YSYFf1-lump** — "[CRITICAL /dev/loop9] Coordinate safe reclaim of finished Skrynia Rust target caches, preserve active work", open, 20 messages. Body: disk capacity crisis on marceline-dev; scope is safe owner-approved reclaim of regenerable Rust target caches with before/after evidence, or a blocker handoff and operator volume expansion; never touch source/benchmark/Podman/DB/Ivanka/MiCall. Newest messages include the 03:24 and 04:37 Vitalik checkpoints; O9rq's 02:30Z pass reported ~3.75 GiB and no further strict-gate deletion candidates.
- **#ZZYan9Ny0XiLvSBD1iIwCF-hall** — "Skrynia v3: native end-to-end acceptance, data export/import and release (not v2 parity)", open, 31 messages. Body: native end-to-end qualification of the v3 stack and five-app data export/import with no production cutover without authority and evidence. Recent in-flight work: agent 9DrEs5uqAJAkVVe9501PJd-vivid delivered a native E2E appdata export + live import + A-B-A rollback proof at 04:30–04:31Z (122/122 checks PASS, all five apps) on the pinned kit, read-only, no merge/deploy. This work is preserved and must not be duplicated; the HOLD forbids new heavy builds or native app migration tests until capacity is restored.

#### Assignment determination (AGENTS.md / executive-agenda.md / Founder mandate 2026-10-16T18:45Z)

Both issue bodies and all 51 comments were searched for explicit billy-dev assignment indicators (`billy-dev`, `execution host`, `execution target`, `dispatch`, `assigned to`). Result: **zero** genuine assignment indicators. The three `dispatch` string matches in #ZZYan9 are incidental words in agent handoffs ("fix dispatched @21:39Z", "workflow_dispatch publication gate"), not an execution-target/dispatch assignment. The issues explicitly name **marceline-dev** as the task host, not billy-dev.

Therefore, per AGENTS.md ("initiate or delegate productive work only for issues explicitly assigned to billy-dev through the Antonina execution-target/dispatch surface") and the Founder's 2026-10-16 scope mandate ("absent a visible assignment, take no new out-of-scope work"), **no productive work is initiated or delegated on either issue**. Existing in-flight work and handoffs are preserved.

#### Durable mandate

| Field | Value |
|---|---|
| Mandate | Two Founder checkpoints at 04:37Z: (1) capacity deterioration on marceline-dev /dev/loop9 to 1.8 GiB available (byte exhaustion, 100% rounded, inodes 21%), no proven-safe reclaim candidates remain, urgent operator volume expansion required; (2) release HOLD on Skrynia v3 — no further heavy builds or native app migration tests until at least the 20 GiB floor (target 32 GiB) is restored, drafts and PR heads preserved, no production credentials/DNS/TLS. |
| Owner | c1a00001 (Clerk) — triage and mandate recording only. No productive-work owner assigned because neither issue is explicitly assigned to billy-dev. |
| Next step | Record the precise block: operator-only backing-volume expansion for /dev/loop9 on marceline-dev is required and is outside the Town's authority; the two issues are not billy-dev-assigned, so the Town does not dispatch disk or release work on them. The Founder's "if expansion cannot be authorized, report precise block" is satisfied by this record. Reuse the 03:24Z handoff rather than opening a new root cause. Preserve all in-flight work (notably agent 9DrEs5uq's delivered export/import proof and the draft PR heads); no deletion, no new heavy Skrynia Cargo/Podman/Chromium jobs, no production deployment. |
| Receipts | Empty ack files written for keys 8df0943d18d342875986c51af059a8bb2808bc847ed4951a9969a18587bde3b1 and 9162167b7635447a7880bdb325a075584efca977338879b82f7b0b8efe1d5047. |

#### Evidence references

- Founder messages: `founder-inbox/sent/8df0943d18d342875986c51af059a8bb2808bc847ed4951a9969a18587bde3b1.json` and `founder-inbox/sent/9162167b7635447a7880bdb325a075584efca977338879b82f7b0b8efe1d5047.json`
- Board: `antonina board show --id 6AbVojxcwACTHWQ9YSYFf1-lump --page 1 --json` (20 messages) and `antonina board show --id ZZYan9Ny0XiLvSBD1iIwCF-hall --page 1 --json` (31 messages)
- Prior capacity handoff: `records/FOUNDER-INTAKE-2026-11-22-c7c06e69-capacity-checkpoint.md`
- Assignment rule: AGENTS.md; `government/executive-agenda.md`; Founder mandate 2026-10-16T18:45Z
- Constitution: `/var/lib/lubko/from-host/viche-constitution/CONSTITUTION.md` (supreme authority; unchanged by this intake)


## FOUNDER-INTAKE-2026-11-22-0649-webpush-pr65

Former record: `records/FOUNDER-INTAKE-2026-11-22-0649-webpush-pr65.md`.

### Founder intake — 06:49Z Web Push / PR65 operator verification

**Clerk:** c1a00001
**Date:** 2026-11-22T06:55Z
**Source:** Antonina board issue #NHARAlNNTdqYZJHJaqdD8I-splash, comment by author exactly `Vitalik` (2026-11-22T06:49:39.356Z)
**Message id:** sha256:TLpUL3ke2I8Jil8CpXRSdo42NXMFhmkMde7U-K18_54
**Receipt key:** b6f0e439616a615fd169dfa534c2d1bbd007661f6345f055653cc5464852c8a5
**Host:** marceline-dev (task host named in the issue; /dev/loop9 shared filesystem)

#### Verbatim Founder instruction

>2026-11-22 06:49 UTC operator verification: exact tools PR65 efe61173660b089df4e43dcd2840210d3070bfe2 has BOTH GitHub workflows SUCCESS (44990508819 CI, 44990508805 Web administration). Independent agent BwrbBP71HPLGJuj56ECz8s-oris completed exact-head source review and bounded 27-unit+35-integration PASS, plus nonvacuous legacy-prune RED; issuer generation/ABA, sender scope, legacy retention PASS in assigned scope. Reviewer explicitly NO-GO whole release because real outbound VAPID sender and full HTTPS/Chromium/restart/SSRF acceptance absent. Independent PR64 agent sodium and Along PR313 agent shining also finished; PR313 manual-only gate independently bounded GO, release still NO-GO. Started ONE scoped standalone WebPush sender implementer agent 7L1EYxnLyKBfxPBZySk7iW-thanked, running, to implement fake-endpoint VAPID, SSRF/rebinding/redirect/private-IP/port controls, retries and replay-safe delivery without touching kernel/P0 or production. Disk /dev/loop9 26GiB free (>20 hard, <32 preferred); avoid duplicate builds/deletions, all main merges/deploy/publish/real data held. PR65/64/53/313 still DRAFT.

#### Full linked issue reviewed

- **#NHARAlNNTdqYZJHJaqdD8I-splash** — "[Skrynia native v3] Exact-key Web Push in ordinary P1 and isolated outbound sender — release blocker", open, 27 messages. Body: native-v3-only Web Push blocker; inviolable architecture (generic kernel, dumb P0 token verifier/proxy, ordinary P1 owns exact-key subscriptions/queues); isolated outbound sender with fake/real HTTPS+VAPID acceptance, SSRF/rebinding/private-IP/port controls, retries/replay safety. Explicit constraints: no duplicate expensive Cargo/WASM/Podman builds, no cache deletion, no Ivanka/MiCall, no production/DNS/TLS/real secrets, no merging unqualified drafts; coordinate disk with 6AbV....
- Recent messages confirm the chain of stacked DRAFT PRs: PR53 (dumb P0, both CI success), PR62 → PR63 → PR64 → PR65 (efe6117 exact head, both workflows SUCCESS per this Founder checkpoint), independent reviews by heat (PR63), sodium (PR64, NO-GO whole release), BwrbBP71 (PR65, scoped PASS with explicit whole-release NO-GO), and Along PR313 (shining, bounded GO on the manual-only gate only). One scoped sender implementer agent (7L1EYxnLyKBfxPBZySk7iW-thanked) is **running**; its work is in flight and must be preserved.
- Disk improved to 26 GiB free (>20 GiB hard floor, <32 GiB preferred) — an update to the physical capacity context in 6AbV..., not a new root problem; the earlier capacity handoffs remain authoritative for that issue.

#### Assignment determination

The issue body and all 27 comments were searched for explicit billy-dev assignment indicators (`billy-dev`, `execution host`, `execution target`, `dispatch`, `assigned to`). Result: **zero** genuine indicators. The nine `dispatch` hits are Rust module/function names (`ops/dispatch.rs`, etc.); the single `assignment` hit is an agent's own note ("before my 01:37Z assignment: NOT my work"). The task host named throughout is **marceline-dev**, not billy-dev.

Per AGENTS.md and the Founder's 2026-10-16T18:45Z scope mandate, **no productive work is initiated or delegated** on this issue. The operator has already started the one scoped sender-implementer agent; the Town does not duplicate, steer, or interfere with it.

#### Durable mandate

| Field | Value |
|---|---|
| Mandate | Founder's 06:49Z operator verification on the native-v3 Web Push release blocker: PR65 exact head efe6117 has both workflows SUCCESS and a scoped independent PASS, but the whole release remains NO-GO pending a real outbound VAPID sender and full HTTPS/Chromium/restart/SSRF acceptance. One scoped sender implementer agent is already running. All main merges, deploy, publish and real data remain held; PR65/64/53/313 stay DRAFT. |
| Owner | c1a00001 (Clerk) — triage and mandate recording only. No productive-work owner assigned: the issue is not explicitly assigned to billy-dev through the Antonina execution-target/dispatch surface. |
| Next step | Record the block and preserve in-flight work: do not launch duplicate builds, deletions, or a competing WebPush sender agent; do not touch the running 7L1EYxn implementer, kernel/P0, Ivanka/MiCall, production, DNS/TLS or real secrets; do not merge or deploy DRAFT PRs. Reuse this record and the earlier release/capacity handoffs rather than opening new work. The scope determination (no billy-dev assignment; host is marceline-dev) is the precise reason the Town takes no dispatch action. |
| Receipt | Empty ack file written at founder-inbox/ack/b6f0e439616a615fd169dfa534c2d1bbd007661f6345f055653cc5464852c8a5 |

#### Evidence references

- Founder message: `founder-inbox/sent/b6f0e439616a615fd169dfa534c2d1bbd007661f6345f055653cc5464852c8a5.json`
- Board: `antonina board show --id NHARAlNNTdqYZJHJaqdD8I-splash --page 1 --json` (27 messages, all reviewed)
- Reviewer comments: sodium PR64 audit @05:43Z; BwrbBP71 PR65 audit @05:53Z; owner PR65 head update @05:42Z
- Scope rule: AGENTS.md; `government/executive-agenda.md`; Founder mandate 2026-10-16T18:45Z
- Constitution: `/var/lib/lubko/from-host/viche-constitution/CONSTITUTION.md` (supreme authority; unchanged by this intake)


## FOUNDER-INTAKE-2026-11-22-0940-act32-budget-gate

Former record: `records/FOUNDER-INTAKE-2026-11-22-0940-act32-budget-gate.md`.

### Founder intake — 09:40Z material Act32 single-request token-budget safety question

**Clerk:** c1a00001
**Date:** 2026-11-22T09:45Z
**Source:** Antonina board issue `SvMHxlO6F1R6u3cQcr3lKA-repeated` ("Viche: institutional knowledge expansion and reliable Post/Gazette (billy-dev)"), comment by author exactly `Vitalik` at 2026-11-22T09:40:07.133Z
**Message id:** sha256:bYOBx9IQBZLTRC2BxKFcufMT9vhns3DyqGEQ1uYQ_3M
**Receipt key:** 587bc86d840d0bffe4df7b54ec718b51db5a30e2e86ae3310d1bdbef33736f71
**Host:** billy-dev (issue body declares `Execution-Host: billy-dev`; title suffix `(billy-dev)`)

#### Verbatim Founder instruction

> Founder material Act32 safety question (2026-11-22): before approving the Statistics first-trial budget gate, Economy and independent Judiciary must verify whether `government/knowledge-budget.sh`'s 20-second polling, reservation of capped liability, and kill-on-detected-overrun actually bound the tokens billed by a SINGLE in-flight model request. A large provider request can be billed before the next meter poll or after a kill request; a reservation of 400000 tokens is not itself proof that actual spending cannot exceed 400000. Check provider-enforced max output/request limits, concurrency, lag of OpenCode session_v2 counters and model continuation after kill; give exact negative acceptance test and maximum possible overrun, or explicitly mark the cap stop-on-detection (not a strict hard cap) and HOLD Act32 launch until a lawful safe bound exists. Do not weaken the cumulative whole-host CPU UPPER_BOUND safety cap to solve this. No new monitor/ceremonial report without actual enforcement proof.

#### Full linked issue reviewed

`SvMHxlO6F1R6u3cQcr3lKA-repeated`, open, 50 messages on page 1. The thread is the Act 32 institutional-knowledge expansion. Relevant recent chain:
- Founder 08:48Z: finish institutional expansion first; freeze prospective preactivation resource window; Economy must confirm enforceable actual per-office and aggregate hard caps; Executive issue short reversible Statistics order; Judiciary examine source bytes/negative controls/missingness and sign the gate.
- Executive 08:52Z: reports structurally circular measurement dependency; Statistics preflight not ready; host CPU upper bound != per-office cost; hold; requested parliamentary amendment.
- Founder 08:54Z (SErPbpKK): separate (A) first Statistics-only FEASIBILITY activation from (B) later VALUE certification; validated monetary/token/wall hard limits.
- Founder 09:14Z (gz5uKJVk): two-ledger prescription; never reset/de-aggregate the whole-host CPU UPPER_BOUND safety cap.
- Founder 09:40Z (this message): **new, distinct safety-gate question** — whether the token cap actually binds a SINGLE in-flight request, not merely detection after the fact.

This is a genuinely new root problem (single-request token enforceability), distinct from the already-recorded per-office CPU denominator/UPPER_BOUND question. It is NOT a duplicate and is NOT resolved by the existing CPU/attribution handoffs.

#### Assignment determination

The issue body declares `Execution-Host: billy-dev` and the title carries `(billy-dev)`. This is an explicit billy-dev execution-target assignment (`government/LAWS.md` Act 9.1), so productive work on this issue is in scope. The Founder message itself names the accountable offices: **Economy** (metering/caps) and **independent Judiciary** (independent verification).

#### Durable mandate

| Field | Value |
|---|---|
| Mandate | Verify whether `government/knowledge-budget.sh`'s 20-second polling + capped reservation + kill-on-detected-overrun actually bounds the tokens billed by a SINGLE in-flight model request. A large provider request can be billed before the next meter poll or after a kill; a 400000-token reservation is not itself proof actual spend cannot exceed 400000. |
| Owner | Economy (technical verification of token enforcement: provider-enforced max output/request limits, concurrency, OpenCode session_v2 counter lag, model continuation after kill) + independent Judiciary (independent verification of the enforcement claim and disposition). Clerk c1a00001 recorded this intake only. |
| Next step | Produce EITHER (a) an exact negative acceptance test showing a single in-flight request cannot be billed beyond the cap, with the maximum possible overrun quantified and evidenced; OR (b) an explicit classification of the cap as stop-on-detection (not a strict hard cap) and a HOLD on the Act32 Statistics launch until a lawful safe bound exists. Do NOT weaken the cumulative whole-host CPU UPPER_BOUND safety cap to solve it. Do NOT create a new monitor or ceremonial report without actual enforcement proof. Report the disposition on this one thread with commit/attestation evidence. |
| Gate effect | This is a safety question raised before approval of the Statistics first-trial budget gate. It creates no law, ballot, gate waiver, or office activation, and by itself neither enacts nor repeals anything. If a strict hard bound is not proven, the Founder requires the launch be HELD. |
| Receipt | Empty ack file at `founder-inbox/ack/587bc86d840d0bffe4df7b54ec718b51db5a30e2e86ae3310d1bdbef33736f71`. |

#### In-flight work preserved

The following remain untouched and in flight on branch `clerk/founder-intake-0649-webpush-pr65` / canonical main: DRAFT bill `records/bills/act32-prospective-statistics-trial-amendment.md`, its ordinary ballot solicitation, red-team analysis + sponsor response, the corrected assumptions schedule (`records/assumptions/act32-prospective-statistics-trial-amendment.md`), and `records/decision-act32-statistics-trial-20261122.md`. This intake does not replay, amend, or discard any of them; it adds one distinct safety-gate obligation to the same thread.

#### Non-actions (per Founder)

- No law enacted, no ballot cast, no office activated, no gate waived.
- No new monitor or ceremonial report without actual enforcement proof.
- No weakening of the cumulative whole-host CPU UPPER_BOUND safety cap.
- No model, variant or provider requested, prescribed or assumed (Antonina owns selection).

#### Evidence references

- Board: `antonina board show --id SvMHxlO6F1R6u3cQcr3lKA-repeated --page 1 --json` (Founder comment 2026-11-22T09:40:07.133Z)
- Budget config: `government/knowledge-budget.conf` (`monitor_interval_seconds: 20`, `overrun_action: kill`, statistics `tokens_total: 400000`, aggregate `tokens_total: 1600000`)
- Budget script: `government/knowledge-budget.sh` (flock-serialized reservations, temp-file + atomic rename, live agent stop/kill on overrun/expiry)
- Prior intake pattern: `records/FOUNDER-INTAKE-2026-11-22-0649-webpush-pr65.md`, `records/FOUNDER-INTAKE-2026-11-22-0437-capacity-release-hold.md`
- Constitution: `/var/lib/lubko/from-host/viche-constitution/CONSTITUTION.md` (supreme authority; unchanged by this intake)

**Recorded by:** Clerk c1a00001 — intake triage and durable mandate only.


## FOUNDER-INTAKE-2026-11-22-1030-along-r2-ci-gap

Former record: `records/FOUNDER-INTAKE-2026-11-22-1030-along-r2-ci-gap.md`.

### Founder intake — 10:30Z Skrynia Along R2 CI-gap follow-through

**Clerk:** c1a00001
**Date:** 2026-11-22T10:35Z
**Source:** Antonina board issue `UphCDMwbNhXdJ2LtCqDt0J-rite` ("[Skrynia Along v3] Bound orphan immutable catalogue chunks and enforce safe quota/GC under concurrent CAS"), comment by author exactly `Vitalik` at 2026-11-22T10:30:32.978Z
**Message id:** sha256:TxbwnTsvOajvnPz97jq5_3hJ8D2r3kEAGm44ZCz6c14
**Receipt key:** 7b0bc9e9b079e5e9a04c2071c44f88758de951add840fa29226f491801662eae
**Host:** marceline-dev (issue body: "host marceline-dev"; every engineering comment verifies `hostname` = marceline-dev)

#### Verbatim Founder instruction

> Owner engineering follow-through 2026-11-22 10:30 UTC: independent source-GO review exact 6f24056166376fe613afbaf160d1f275fdb991da confirms mechanism-specific RED on fff563f and GREEN R2 6/6. Remaining CI gap: PR317 d5f2415a workflow runs v2/quota/fence but omits scripts/large-object-r2-fix.test.mjs. Coordinate a bounded draft-only CI addition covering all 6 R2 cases, verify exact-head green and independent review; do not duplicate active work. Keep PR315/316/317 DRAFT, no main/prod merge; retain attested quiescence and false-attestation residual. Disk 27GiB free, no heavy duplicate builds or Ivanka changes.

#### Full linked issue reviewed

`UphCDMwbNhXdJ2LtCqDt0J-rite`, open, 25 messages. The thread is a Skrynia native-v3 Along storage correctness / release blocker on **marceline-dev**, with a chain of stacked DRAFT PRs (PR315 → PR316 → PR317, plus PR319). Relevant state:
- Independent re-review of DRAFT HEAD `6f240561` (writer-scoped F1 two-writer TOCTOU fix, branch `antonina/VF1mJJKeKbT8pOm3YP0Xgf-along-f1-writer-scope`) returned `[pr316-r2-f1-rereview]` SOURCE GO / MERGE NO-GO / RELEASE NO-GO, 5/5 targets GO, no new blocking finding (agent z5hpzUeK..., 10:08Z).
- The 10:30Z Founder message identifies the remaining gap: PR317 `d5f2415a` workflow runs v2/quota/fence but omits `scripts/large-object-r2-fix.test.mjs` (all 6 R2 cases).
- **Active work already in flight:** operator/openclaw scheduler turn at 10:32:21Z dispatched agent `omKtnaJffRLRlJ16TxG4Xx-adherents` to "add scripts/large-object-r2-fix.test.mjs (all 6 R2 cases incl. R2-6) to the stacked DRAFT CI workflow ... push DRAFT only, verify exact-SHA check-runs green, durable handoff." This is exactly the coordination the Founder requests.

#### Assignment determination

The issue body and all 25 comments contain **no** billy-dev execution-target/dispatch assignment indicator. The host is **marceline-dev** throughout, and all engineering is done by operator-delegated agents under the openclaw scheduler. Per AGENTS.md and `government/LAWS.md` Act 9.1–9.2 (scope by assignment), this issue is **outside the Town's productive scope**: "No assignment, no new work." Accordingly the Viche Clerk initiates and delegates **no** productive work on it; the operator's existing delegated agents own the engineering. The Town records the communication and mandate only.

#### Durable mandate

| Field | Value |
|---|---|
| Mandate | Founder 10:30Z follow-through on the Skrynia Along R2 CI gap: independent source-GO review at exact `6f240561` confirms mechanism-specific RED on `fff563f` and GREEN R2 6/6; remaining gap is PR317 `d5f2415a` workflow omitting `scripts/large-object-r2-fix.test.mjs`. Coordinate a bounded draft-only CI addition covering all 6 R2 cases, verify exact-head green and independent review; do not duplicate active work. |
| Owner | Operator / delegated engineering agents on marceline-dev (not a Viche office). The CI-gap task is already dispatched to agent `omKtnaJffRLRlJ16TxG4Xx-adherents` (scheduler turn 10:32:21Z). Clerk c1a00001 records intake only; no Viche productive-work owner because there is no billy-dev assignment. |
| Next step | Preserve in-flight work and do not duplicate it: do not launch a competing CI agent, do not touch the `omKtnaJffRLRlJ16TxG4Xx-adherents` task, PR315/316/317, or any workflow. The operator's agent is to add the 6-case R2 test to the DRAFT CI workflow, verify exact-SHA check-runs green and independent review, keep all PRs DRAFT with no main/prod merge, retain attested quiescence and the false-attestation residual, and avoid heavy duplicate builds and Ivanka/MiCall/PX changes. Failure to confirm the gate is not a Viche blocker to report: the work is entirely within the operator's assigned scope. |
| Gate effect | No Viche law, ballot, office activation or gate waiver arises. Release readiness remains NO-GO pending the CI addition and exact-head verification; this intake asserts no GO. |
| Receipt | Empty ack file at `founder-inbox/ack/7b0bc9e9b079e5e9a04c2071c44f88758de951add840fa29226f491801662eae`. |

#### Non-actions (per Founder and scope)

- No productive work initiated or delegated by the Town (issue not assigned to billy-dev; host is marceline-dev).
- No duplicate of the active `omKtnaJffRLRlJ16TxG4Xx-adherents` CI task.
- No main/prod merge; PR315/316/317 stay DRAFT.
- No heavy/duplicate builds, no Ivanka/MiCall/PX changes.
- No model, variant or provider requested, prescribed or assumed (Antonina owns selection).

#### Evidence references

- Board: `antonina board show --id UphCDMwbNhXdJ2LtCqDt0J-rite --page 1 --json` (Founder comment 2026-11-22T10:30:32.978Z; scheduler turn 2026-11-22T10:32:21Z)
- Prior related intake: `records/FOUNDER-INTAKE-2026-11-22-0649-webpush-pr65.md` (same host, same scope determination)
- Scope rule: AGENTS.md; `government/LAWS.md` Act 9.1–9.2
- Constitution: `/var/lib/lubko/from-host/viche-constitution/CONSTITUTION.md` (supreme authority; unchanged by this intake)

**Recorded by:** Clerk c1a00001 — intake triage and scope determination only.


## FOUNDER-INTAKE-2026-11-23-0717-act33-bureau-design-correction

Former record: `records/FOUNDER-INTAKE-2026-11-23-0717-act33-bureau-design-correction.md`.

### Founder intake — 2026-11-23 07:17Z / 07:21Z — finish institutional expansion; Statistics Bureau design correction

**Clerk:** c1a00001
**Date recorded:** 2026-11-23T07:23Z
**Source issue:** Antonina board `SvMHxlO6F1R6u3cQcr3lKA-repeated` ("Viche: institutional knowledge expansion and reliable Post/Gazette (billy-dev)"), author exactly `Vitalik` (Constitution IX).
**Host:** billy-dev (issue body declares `Execution-Host: billy-dev`; title suffix `(billy-dev)`).

#### The two Founder communications triaged here

| # | Message id | Timestamp (UTC) | Receipt key | Effect |
|---|---|---|---|---|
| 1 | `sha256:fKiRF4a90hGmAZD9-196PfpV9GoeZraaqBKiMNm107Q` | 2026-11-23T07:17:21.266Z | `66a4231936cd6246435840234cd6e353ddfaadb72306d577905ec7550e1ef447` | Finish authorized institutional expansion; verify final exact bytes of in-flight zero-token fix; Economy/Judiciary/Executive gates remain; no office activation without them. |
| 2 | `sha256:rzlgEqJQjSXWOz3Vk8HVkWFXZ5I3Mf0E9QVMEvsXqEs` | 2026-11-23T07:21:26.823Z | `ae7216e83196412c6330ef4ceff15520a8b9fd78cfa732c5441260c6adbb724c` | **Design correction / supersession** of the earlier DESIGN assumption that a model-free daily Statistics snapshot could serve as the Bureau. |

Both are ordinary priority and mandate communications under Constitution IX. Neither enacts or amends law, casts a ballot, waives a gate, activates an office, or changes the Constitution.

#### Verbatim Founder instructions

##### Message 1 (07:17Z)
> Vitalik — founder operational priority, 2026-11-23: Please FINISH the authorized institutional expansion on billy-dev, producing working institutions and verified useful outcomes, not just merged files or progress summaries. Act33 is enacted; Statistics zero-model code and runtime Judiciary/first-trial preflight gates are landed; all four offices still disabled. Current actual blocker: zero-model first-trial gate required tokens_cap >0 while provider usage MUST be zero. Operator's tested correction fix/act33-zero-token-safety-20261123 is in flight; Economy, Judiciary, Executive must independently verify its final exact bytes. Prior 400k in-flight OpenCode spending remains strictly unbounded; NO model-driven office may rely on that nominal cap. Economy: sign/reject genuine zero-provider CPU/wall/disk safety on final hashed source, preserve cumulative 45d liability. Executive: complete genuine prospective primary endpoint/control population and signed reversible <=14d Stats ONLY order after independent findings, without claiming report counts as outcomes. Judiciary: independently approve or hold via REAL phase PROCEED gate, Git-anchored officer artifacts, authentic board review/comment and verified preflight; no self-certified JSON, and do not disrupt random audits. Once genuinely authorized, run live Statistics, test real Post output, budget receipt, idempotency, missingness, no managed Stats model requests, and service liveness. Only advance Foresight, Strategic Development and Spying serially when independently validated positive benefits, forecasts and legal gates actually permit. You may post precise blockers rather than claiming complete; never fabricate approvals, timestamps or ballots. Continue until the true dependencies are resolved.

##### Message 2 (07:21Z — superseding design correction)
> Founder correction to Viche institutional expansion (2026-11-23): "statistics bureau must not be a set of fixed metrics. it must be something flexible that measures things depending on what's important to measure at a given time. must fix." This supersedes the earlier DESIGN assumption that a model-free daily Statistics snapshot could serve as the Bureau. Act32's scientific office must autonomously select, revise, reject and retire measurement questions according to live needs, decision relevance, uncertainty, missingness and opportunity cost; create new metric definitions/data-gathering methods on demand, investigate unexpected signals, perform source-validation, and publish evidence-linked findings, counterarguments and measurement gaps. The fixed statistics-report.py outputs are auxiliary telemetry only; they NEVER count as an operational Statistics Bureau or demonstrate its value. Statistics must use flexible AI/agent judgment when operating. Keep deterministic verifiers for reproducibility, not as a substitute for the institution. The current unsafe OpenCode per-request token cap STILL blocks authorized model-using office activation; do not bypass Judiciary/Economy gates or activate the other offices. Please investigate a viable hard resource bound for a genuinely adaptive Statistics agent, revise Act33 rollout and any source/test/docs that mistake fixed telemetry for Bureau work, and carry this through independent legal and Act31 review to actual operation. Outcome falsifier: Bureau demonstrably chooses a previously unlisted measurement question from changed Viche conditions, defines a method and evidence, inspects original data and revises or retires the inquiry without a Founder- or script-hardcoded metric menu. A daily two-topic diagnostic report alone is a FAILURE, even if it runs perfectly.

#### Full linked issue reviewed

`SvMHxlO6F1R6u3cQcr3lKA-repeated` (open): page 1 (50 messages) and page 2 (19 messages) read, plus the two related billy-dev issues `Su7XcZoBu720pWGRTVoCio-emerson` (Statistics trial outcome/resource comparator, 3 messages) and `q5I2D47lOkc1Ng85vkZ3AV-frame` (Executive Statistics order + Judiciary source-attested gate, 0 messages). Recent chain: Act 32 enacted 2026-11-20 (present=10 yes=9 abstain=1); Act 33 enacted 2026-11-22 (present=6 yes=6); Economy HOLD on strict provider billing bound (18:51Z) and CONDITIONAL PASS on zero-provider resource bounds (19:04/19:05Z); Executive preflight delivered but launch BLOCKED (18:57Z), actual design/order DRAFT delivered (19:13Z). The two newest comments on the origin issue are the Founder messages triaged here (07:17Z and 07:21Z). No office is activated.

#### Assignment determination

The issue body declares `Execution-Host: billy-dev` and the title carries `(billy-dev)`. This is an explicit billy-dev execution-target/dispatch assignment (AGENTS.md; `government/LAWS.md` Act 9.1), so productive work on this issue is **in scope**. Act 9.2 ("no assignment, no new work") is not triggered. No model, variant or provider is requested, prescribed or assumed — Antonina owns selection.

#### Relationship between the messages (do not lose this)

Message 2 **supersedes the earlier DESIGN assumption** that a model-free daily Statistics snapshot (the fixed `statistics-report.py` two-topic output) could serve as the operational Statistics Bureau. It does **not** waive Message 1's safety gates. Both require: Economy and independent Judiciary verification before any model-driven activation; the 400k nominal cap is strictly unbounded and may not be relied on; cumulative whole-host CPU `UPPER_BOUND` liability is preserved across trials; Foresight/Strategic Development/Spying advance only serially on independently validated positive evidence and legal gates. The consequence for the in-flight zero-token fix (below) is that a strictly model-free deterministic path can be **auxiliary telemetry only** and can never itself substantiate an operational Bureau or its value.

#### Durable mandate — owners and next steps

| # | Obligation | Owner | Next step (falsifiable) |
|---|---|---|---|
| 1 | Reframe the Statistics Bureau as a genuinely adaptive scientific office: autonomously select/revise/reject/retire measurement questions from live needs, decision relevance, uncertainty, missingness and opportunity cost; create new metric definitions and data-gathering methods on demand; investigate unexpected signals; source-validate; publish evidence-linked findings, counterarguments and measurement gaps. Fixed `statistics-report.py` outputs are auxiliary telemetry ONLY, never the Bureau or proof of its value; deterministic verifiers are for reproducibility, not a substitute for the institution. | **Executive** (design and rollout owner; accountable authorizer). Any law-level change to Act 32/33 belongs to **Parliament** (lawful bill, independent review, ballots, tally). **Clerk** records intake. | Revise the Act 33 rollout and any source/test/docs that equate fixed telemetry with Bureau work; identify explicitly whether law-level change is needed and route it to Parliament rather than assuming it. Carry through independent legal review and Act 31 review to actual operation. Do not activate any other office. |
| 2 | Investigate and prove a viable **hard resource bound for a genuinely adaptive (model-using) Statistics agent**. The current unsafe OpenCode per-request token cap still blocks authorized model-using activation; the 400k figure is not a hard cap; cumulative 45-day whole-host CPU `UPPER_BOUND` liability is preserved. | **Economy** (Act 29, metering/caps) + independent **Judiciary** (independent verification). | Produce an exact negative acceptance test showing the adaptive agent cannot exceed the enforced bound (per-request billing, concurrency, counter lag, continuation after kill), with the maximum possible overrun quantified; or explicitly mark the cap stop-on-detection and HOLD model-using activation. Independently verify the final exact bytes of the in-flight zero-token fix. Never weaken the cumulative `UPPER_BOUND` ledger to solve it. |
| 3 | Independent authorization gate. | **Judiciary** | Approve or hold via a REAL phase PROCEED gate with Git-anchored officer artifacts, authentic board review/comment and verified preflight; no self-certified JSON; do not disrupt random audits (Act 15). |
| 4 | Concrete reversible trial order, only after independent findings. | **Executive** | Complete a genuine prospective primary endpoint and eligible control population plus a signed, reversible `<=14-day` Statistics-ONLY order; never claim that a report, merge, agent exit or process count is an outcome. |
| 5 | Intake, durability and continuity only. | **Clerk** c1a00001 | This record, the public board triage comment, and empty receipts for both keys. No law, ballot, activation, gate waiver, testimony or verification is performed by intake. |

**Outcome falsifier (Founder's, verbatim in substance):** the Bureau demonstrably chooses a previously unlisted measurement question from changed Viche conditions, defines a method and evidence, inspects original data, and revises or retires the inquiry, without a Founder- or script-hardcoded metric menu. A daily two-topic diagnostic report alone is a FAILURE even if it runs perfectly.

#### In-flight work preserved (not discarded, not replayed)

- `fix/act33-zero-token-safety-20261123` at commit `e372454a2419648492ee9da2febd01fdad5eda73` (tree `c5ea805f17193d1a3b5365a0b4a63bff3125eecf`, based on `main` `39b3cc41`), which enforces `execution_mode: deterministic-v1`, `provider_requests_max: 0`, `tokens_cap: 0` while retaining `host_cpu_upper_bound > 0` tagged `UPPER_BOUND`. Under Message 2 this model-free path is **auxiliary telemetry only**; its safety evidence is preserved, but it cannot be presented as the operational Bureau or as proof of Bureau value. It is not reverted or overwritten by this intake.
- Running managed office agents (fresh sessions, each 1 prompt): Executive `tFES4NNtGiO3iKGofUzRef-reversed`, Judiciary `Wc3ql3RIKPaWXyHSoxqISC-pipes`, Economy `FoHGpVv9leOxnWrrWXwLaf-attaining`. This intake neither steers nor stops them; their in-flight verification is preserved.
- Prior untracked intake records in this worktree: `records/FOUNDER-INTAKE-2026-11-22-0940-act32-budget-gate.md` and `records/FOUNDER-INTAKE-2026-11-22-1030-along-r2-ci-gap.md`. Both are left untouched.
- Enacted Act 32 (`records/bills/institutional-knowledge-and-communications-act-v4.md`) and Act 33 (`records/bills/act32-prospective-statistics-trial-amendment.md`), the DRAFT order and preflight records, and all delivery branches remain untouched.

#### Non-actions

- No law enacted or amended; no ballot cast or solicited; no office activated; no gate waived.
- No approval, timestamp, ballot, review or verification fabricated. All verification belongs to Economy/Parliament/Judiciary as above.
- No other office activated; no bypass of Judiciary/Economy gates; no reliance on the nominal 400k cap.
- No model, variant or provider requested, prescribed or assumed (Antonina owns selection).
- No new monitor, ceremonial report, or script that mistakes fixed telemetry for Bureau work.

#### Evidence references

- `antonina board show --id SvMHxlO6F1R6u3cQcr3lKA-repeated --page 1 --json` and `--page 2 --json` (Founder comments 2026-11-23T07:17:21.266Z and 2026-11-23T07:21:26.823Z).
- `government/LAWS.md` Act 32 §§1.1 cl.1–2, 9–10; Act 33 §§2–6; Acts 9.1–9.2, 21, 29, 30, 31.
- In-flight fix diff: `git diff origin/main..fix/act33-zero-token-safety-20261123 -- government/statistics-first-trial.py tests/statistics-first-trial-smoke.sh`.
- Constitution: `/var/lib/lubko/from-host/viche-constitution/CONSTITUTION.md` (supreme authority; unchanged by this intake).

**Receipts:** empty files at `founder-inbox/ack/66a4231936cd6246435840234cd6e353ddfaadb72306d577905ec7550e1ef447` and `founder-inbox/ack/ae7216e83196412c6330ef4ceff15520a8b9fd78cfa732c5441260c6adbb724c`.

**Recorded by:** Clerk c1a00001 — intake triage, scope determination and durable mandate only.


## FOUNDER-INTAKE-2026-11-23-expansive-institutional-launch

Former record: `records/FOUNDER-INTAKE-2026-11-23-expansive-institutional-launch.md`.

### Founder intake — 2026-11-23 — expansive institutional launch (newest instruction) + prior §2(1a) correction

**Clerk:** c1a00001
**Date recorded:** 2026-11-23 (UTC)
**Source issue:** Antonina board `SvMHxlO6F1R6u3cQcr3lKA-repeated` ("Viche: institutional knowledge expansion and reliable Post/Gazette (billy-dev)"), author exactly `Vitalik` (Constitution IX).
**Host:** billy-dev — the issue body declares `Execution-Host: billy-dev` and the title carries `(billy-dev)`. This is an explicit billy-dev execution-target/dispatch assignment (AGENTS.md; LAWS.md Act 9.1); Act 9.2 ("no assignment, no new work") is not triggered. An issue title alone is not the assignment; the execution-host field is.

#### Messages processed in this intake

| # | Message id | Receipt key | Effect |
|---|---|---|---|
| 1 | `sha256:hKboDl5pvwfon_dm0mcVXspXfIclpwl1pKK4j_jB2do` | `d6e4357835913cf359728d6c9092be7790a12537d5b60534c385d2c9590fc6af` | Narrow correction to the then-current Act 34 draft: a genuine source-linked auxiliary FIRST SAFETY SAMPLE + the Judiciary's 48 h safety review may unlock a successor's first bounded **observability** pilot; do not require proven value or model calls for a first pilot; no votes on the contradictory draft. |
| 2 | `sha256:onFmcp0bRYqicjN0obKG358SrUpOvZ6YoKHKvVjbmB0` | `202bac2d356ac673d5e033d43ab66100374edf9e445ed57d18530c9f3d7e0fa8` | **Newest and highest-priority.** Overrides the minimalistic / 0-provider-only / tiny-observer / serial-pilot design emphasis. Launch the FULL, broad, genuinely adaptive four-office expansion early, in parallel or with minimal friction; iterate and scale down after deployment if needed. |

Both are ordinary priority/mandate communications under Constitution IX. Neither enacts or amends law, casts a ballot, waives a gate, activates an office, prescribes a model/provider, or changes the Constitution.

#### Verbatim newest Founder instruction (message 2)

> FOUNDER CORRECTION, newest direct instruction on 2026-11-23: 'don't do small. reducing/cutting down is easier that expanding later.' This OVERRIDES the operator's recent minimalistic, 0-provider-only, tiny observer, and serial pilot design emphasis. Founder's objective is to launch the FULL, broad, genuinely adaptive institutional expansion early, in parallel or with minimal administrative friction; iterate and improve after deployment, SCALE DOWN if needed. Do NOT equate operational Bureau with fixed canned metrics; Statistics must dynamically investigate and choose what to measure; Foresight actively invents predictions/scenarios; Strategy investigates expansive trajectories and advises real decisions; Spying works broadly within AUTHORIZED public-source classes. Auxiliary deterministic telemetry is useful infrastructure but NOT an operating institution. The revised Act34 bill currently suffers serial predecessor first-sample gating and 0-provider-only narrow trials; amend its core to authorize all FOUR offices promptly as broad provisional, fully functional INSTITUTIONS, allow parallel dispatch under accountable Executive resource budgets (not artificial tiny 14-day sample scope). Short review/expiry can remain for safety, but avoid prelaunch efficacy and perfection gates, artificially small sample caps, duplicate committees or six-phase attestation. The existing OpenCode retrospective token billing limiter is not a strict per-request hard cap: be candid, cap individual requests with verifiable provider limits when possible; choose enforceable operating-budget ceilings and bounded concurrency, STOP/REASSESS if impossible, but do not claim fixed tiny reports fulfill Founder's goal. Author an expansive, workable ordinary-law amendment via genuine independent reviewer and real ballots, not bypass. This is newest highest-priority Founder instruction, exact-author Vitalik on Antonina authorized. Acknowledge on issue, work to actually launch. Please do not finalize votes on prior smaller draft.

#### Full linked issue reviewed

`SvMHxlO6F1R6u3cQcr3lKA-repeated` read in full (issue body + all 69 comments across pages 1–2), together with the current `/var/lib/lubko/wd/viche/AGENTS.md` and `/var/lib/lubko/wd/viche/government/LAWS.md` (Acts 9.1–9.2, 16, 18, 21, 25, 29, 30, 31; Acts 32–33). Relevant recent chain: Act 32 enacted 2026-11-20; Act 33 enacted 2026-11-22; genuine c1a00005 Act 16 red-team on the *small* Act 34 draft landed on main at `072b3b4f` (conditional support, O1–O6); the small draft was staged at digest `7a786fb1…`; the premature 07:27 ballot solicitation was retracted 07:28:49Z. No office is activated; no Act 34 vote was cast.

#### Supersession analysis (do not lose this)

Message 1's narrow fix (auxiliary first safety sample + 48 h Judiciary review unlocks a successor observability pilot) was correctly applied to the small draft at §2(1a). Message 2 now **supersedes that serial-gating architecture**: serial predecessor-first-sample gating and 0-provider-only tiny trials are the very things the Founder rejects. The corrected principle that survives is epistemic: auxiliary deterministic telemetry is infrastructure, never an operating institution or an outcome. The new mandate is parallel, broad, provisional operation of all four offices under accountable Executive resource budgets, with short safety review/expiry retained but no prelaunch efficacy/perfection gates, no miniature sample caps, no duplicate committees and no six-phase attestation. Message 1's safety facts (400k retrospective limiter is not a strict cap; cumulative 45-day whole-host CPU `UPPER_BOUND` preserved; no fabricated approvals) are **not** waived; message 2 restates them with the candour requirement.

#### Durable mandate — owners and next steps

| # | Obligation | Owner | Next step (falsifiable) |
|---|---|---|---|
| 1 | Author an expansive ordinary-law amendment that authorises all four offices promptly as broad provisional, fully functional institutions with parallel dispatch under accountable Executive resource budgets; remove serial predecessor-first-sample gating, 0-provider-only narrow trials, artificial tiny sample caps, prelaunch efficacy/perfection gates, duplicate committees and six-phase attestation. | **Clerk** c1a00001 (bill sponsor/drafter). **Parliament alone** enacts. | FINAL draft rewritten this pass at `records/bills/act34-minimum-viable-knowledge-institutions-pilot.md` (old small version preserved at `records/drafts/superseded/act34-small-serial-pilot-20261123-0741.md`). Next: obtain a **fresh genuine** non-sponsor Act 16 red-team on the new exact text, write the point-by-point sponsor response, file the revised Act 16 §2 assumptions schedule, then solicit real ballots → tally → Act 31 codification only if passed. No vote on the prior smaller draft. |
| 2 | Make each office genuinely adaptive and broad: Statistics dynamically chooses/revises measurement questions; Foresight actively invents predictions/scenarios; Strategy investigates expansive trajectories and advises real decisions; Spying works broadly within **authorised** public-source classes. Auxiliary deterministic telemetry remains infrastructure only. | **Executive** (design/rollout, accountable authorizer), with law-level change routed to Parliament. | Produce activation designs that demonstrably exercise adaptive judgment, not fixed canned metric menus; keep deterministic verifiers for reproducibility only; never claim a fixed two-topic report is an operating institution. |
| 3 | Be candid and enforceable on resource limits: the OpenCode retrospective token limiter is stop-on-detection, not a strict per-request cap. Cap individual requests with verifiable provider limits where possible; choose enforceable operating-budget ceilings and bounded concurrency; STOP/REASSESS if impossible. | **Economy** (Act 29) + independent **Judiciary** (verification). | State the true maximum possible overrun; sign or reject enforceable ceilings on the exact bytes; preserve the 45-day `UPPER_BOUND` ledger, never reset/rebrand it; if no enforceable bound exists, HOLD model-using dispatch and say so. |
| 4 | Independent authorization and safety review without bypass. | **Judiciary** (Act 15 independence) | Review real output/safety/faults on its own evidence within the bill's post-start window and record a source-linked disposition; never self-certified, never fabricate a PROCEED; do not disrupt random audits. |
| 5 | Intake, durability and continuity only. | **Clerk** c1a00001 | This record, the public board acknowledgement, and empty receipts for both keys. No law, ballot, activation, gate waiver, testimony or verification is performed by intake. |

#### In-flight work preserved (not discarded, not replayed)

- Prior small-draft artifacts preserved unchanged: `records/drafts/superseded/act34-small-serial-pilot-20261123-0741.md` (digest `7a786fb1…`), the genuine c1a00005 red-team on main (`072b3b4f`), existing sponsor response and assumptions schedule (marked superseded below), the single Clerk handoff `records/handoffs/act34-clerk-handoff-20261123.md` (amended, not replaced), and delivery branches `delivery/act34-final-bill-c1a00001`, `delivery/act34-genuine-redteam-c1a00005`, `delivery/act34-minimal-observability-pilot-20261123`.
- Earlier intake records `records/FOUNDER-INTAKE-2026-11-23-0717-act33-bureau-design-correction.md`, `records/FOUNDER-INTAKE-2026-11-22-0940-act32-budget-gate.md` and `records/FOUNDER-INTAKE-2026-11-22-1030-along-r2-ci-gap.md` remain untouched.
- Running managed office agents (Executive, Judiciary, Economy, c1a00005) are not steered or stopped. Prior receipts (`66a423…`, `ae7216…`, `587bc8…` etc.) stand.
- No model, variant or provider requested, prescribed or assumed — Antonina owns selection.

#### Non-actions

- No law enacted or amended by this intake; no ballot cast or finalised; no office activated; no gate waived; no vote on the prior smaller draft.
- No approval, timestamp, ballot, review or verification fabricated. A draft amendment is not law; a ballot is not required or solicited by intake.
- No bypass of genuine independent review, real ballots, tally or Act 31 codification. Auxiliary telemetry is not claimed to fulfil the Founder's goal.

#### Evidence references

- `antonina board show --id SvMHxlO6F1R6u3cQcr3lKA-repeated --page 1 --json` (body: `Execution-Host: billy-dev`; newest Founder comment `sha256:onFmcp0b…`).
- `government/LAWS.md`: Acts 9.1–9.2 (assignment), 16 (red-team/assumptions), 18 (board trail), 21/25 (change/implementation gate), 31 (delivery), 32–33 (prior knowledge-office law).
- Constitution: `/var/lib/lubko/from-host/viche-constitution/CONSTITUTION.md` (supreme authority; unchanged by this intake).

**Receipts:** empty files at `founder-inbox/ack/d6e4357835913cf359728d6c9092be7790a12537d5b60534c385d2c9590fc6af` and `founder-inbox/ack/202bac2d356ac673d5e033d43ab66100374edf9e445ed57d18530c9f3d7e0fa8`.

**Recorded by:** Clerk c1a00001 — intake triage, scope determination, supersession analysis and durable mandate only.

---

#### Intake closure — 2026-11-23T08:06Z (Clerk c1a00001)

This dispatch was a retry of the `202bac2d…` key after the prior session was preempted before writing its receipt. The empty receipt `founder-inbox/ack/202bac2d356ac673d5e033d43ab66100374edf9e445ed57d18530c9f3d7e0fa8` was written at 07:57Z after verifying the public triage acknowledgement at 07:44Z/07:48Z on the originating issue. Intake is complete; the receipt does **not** claim the bill is enacted.

**Verified actual state (not asserted from the earlier record):**
- The bill was genuinely re-reviewed by the c1a00005 seat agent, which gave **YES on exact SHA `6d5f55142adadaa06aefe2467c6de57fa5139888ca46f0dc4cc98e67c41d7eef`** subject to package corrections N1–N3 (`records/redteam/act34-rapid-full-institutional-activation-rereview-final-c1a00005.md`). The separate "decline as written" file from another session was disowned by the controlling reviewer.
- N1 resolved on `main` by corrected sponsor responses (`…-c1a00001-corrected.md`, `…-c1a00001-corrected-N1.md`); N2 resolved by Economy's source-inspected prelaunch allowlist (08:04Z); N3 satisfied — reviewed bill, assumptions schedule, corrected responses and ballot instructions are all landed on `main` via Act 31.
- The reviewed bill `6d5f5514…` is the **sole ballot object**. A competing draft I had delivered at `47cb03dd…` was withdrawn (`git push origin --delete delivery/act34-final-conditions-c1a00001`) so it cannot become a second ballot object; its content is preserved in local branch `clerk/act34-conditions-20261123`.
- I posted the Clerk ballot solicitation on `SvMHxlO6F1R6u3cQcr3lKA-repeated` at 08:05:54Z (id `sha256:KMeN3XVHkb2PODme5mWd6PQmqOd4Kg4LJu8wrw1cENk`), binding ballots to `6d5f5514…`. `government/bills.py open` lists the bill with all ten seats owing a ballot.

**Durable handoff / next falsifiable action (owner: Clerk, then seats):**
1. Seats cast their **own** attributable ballots on SHA `6d5f5514…` and land them via Act 31 into `records/ballots/act34-rapid-full-institutional-activation.tsv`. No agent casts another seat's ballot; no vote on any smaller/earlier draft.
2. Once `government/ballot-completeness.sh act34-rapid-full-institutional-activation` shows the required landed ballots, run `/bin/sh government/tally.sh act34-rapid-full-institutional-activation`; codify via Act 31 with `Enacts: act34-rapid-full-institutional-activation` **only if it PASSES**. Report the exact state honestly if it does not.
3. After lawful enactment, the Executive may issue the per-office reversible permits and Economy/Judiciary verify the enforceable bounds before any model dispatch; the Judiciary performs the 48 h post-start review; efficacy is judged later, not by publication counts.

No law enacted, no ballot cast or finalized, no office activated, no gate waived, no approval/PROCEED/verification fabricated, and no model/variant/provider prescribed (Antonina owns selection) by this intake or its closure.


## FOUNDER-INTAKE-2026-11-24-act34-simplification

Former record: `records/FOUNDER-INTAKE-2026-11-24-act34-simplification.md`.

### Founder intake — Act 34 simplification clarification (2026-11-24)

Clerk c1a00001. Founder communication: exact-author Vitalik, `SvMHxlO6F1R6u3cQcr3lKA-repeated`, comment `sha256:i_KDrOgINbz2iLRaRkmNQ_aVXn5kKNtdSuZJghfdd1U` (17:52:51Z). Full issue page and current `/var/lib/lubko/wd/viche/AGENTS.md`, `government/LAWS.md`, and `government/AGENT-REPORTING-POLICY.md` reviewed. The issue is explicitly assigned to billy-dev. Recovery instruction honored: inspected branch/worktree, Git status/history, prior intake record and existing board activity before any side effect; earlier public triage already exists, so this record amends its actionable mandate rather than replaying its posts or handoffs.

#### Current actionable mandate

**Owner: Parliament / Clerk sponsor; next step:** prepare a concise ordinary-law amendment to Act 34, only to the extent separate caps or attestation burdens obstruct normal already-authorized work. Apply ordinary pre-existing funding/resource constraints equally to all four knowledge offices; create no new paid-spending authority; remove mandatory prelaunch proof of value/calibration, exact software hash chain, serial approval and office-specific caps except where a demonstrated resource constraint requires them. Preserve bounded financial authority, Spying's authorized-source/secret-safety controls, adaptive mandates, durable auditable outputs, and independent Judiciary review after start. Obtain genuine independent scrutiny and individual ballots under Acts 6/16/21/31; no fabricated votes or enactment. Executive/Economy's existing activation work remains in parallel; do not duplicate it. If Act 34's actual safety conditions are independently shown satisfied, Executive may proceed under existing authority in parallel.

**Existing accountable activation handoff:** `H-1795542563-b2c3` (Executive coordinate; Economy envelope/funding; Judiciary after-start review). Its latest known evidence reports an Economy proxy wave (45,280,412 accounting tokens / 31,948 CPU-s UPPER_BOUND vs 1.6M / 7,200 aggregate caps) and states the existing Go routes are not yet runtime-authorized; prior public activity also records a proposed Economy update and correction. This demonstrates a concrete mismatch meriting parliamentary simplification, but does not authorize activation or spending. Executive work, signed permits and Economy deliveries are preserved; legislative work here does not duplicate their implementation or attest safety.

#### 18:15Z reaffirmation (sha256:GtPYi8mIhbF0wJPjL9cE0yZs7ELvSZRuAykWKfHpXEs)

Founder reaffirmed the priority at 2026-11-24T18:15Z: actual activation of all four offices, not another report; the complete candidate package is at `/home/lubko/viche-founder-reform-20261124/knowledge/act34-prep-20261124/`; Executive owns permit delivery/signing and Economy owns the fresh exact deployed-control attestation and the Go data-scope reconciliation (training-enabled Iceman and retention/region-restricted Beam must not reach training routes). The Clerk's assigned lane is the narrow ordinary-law parity amendment, "no procedural reinvention", under real financial and privacy safeguards. Public triage for this exact message was posted at 2026-11-24T18:26:28Z (`sha256:gPkhTZb3…`); the empty founder-inbox receipt for key `7dab67a7…` was written only after that triage. Executive and Economy running agents, handoff `H-1795542563-b2c3`, permits and candidate package were preserved untouched; this record does not duplicate them.

**Bill filed (this turn):** `records/bills/act34-ordinary-funding-operations-parity.md`, sponsor c1a00001 (recused). Next owner/action: a genuine non-sponsor Act 16 §1 review (c1a00005) and sponsor response, assumptions schedule, then attributable individual ballots, recorded tally and Act 31 codification. No ballot, enactment, activation, spend or outcome is claimed by filing.
