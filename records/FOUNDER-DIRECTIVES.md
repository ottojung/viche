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

## Additional consolidated records

Dated evidence and obligations retain their original authorship and scope. Inclusion is not a new authorization, a review, or closure. Exact source bytes are indexed in Git history.

### FOUNDER-CLARIFICATION-2026-10-16-host-assignment-ci

Original record: `records/FOUNDER-CLARIFICATION-2026-10-16-host-assignment-ci.md`.

## Founder clarification — host assignment vs GitHub Actions CI

*Clerk c1a00001, triage 2026-10-16T20:53Z. Founder communications (author exactly `Vitalik`), highest-priority intake: issue **#302** comment sha256:`iNp3MraPNZdQx-FE8cLFEEkIYct2IE6vE5WS1F1wYUc` and issue **#301** comment sha256:`haxQiOXZX2vs1OsiVsZV8YRdRTd8cVIFLrfrhU3DHRI` (both 2026-10-16T20:52Z).*

### Verbatim (combined)

- Assigning an issue to `billy-dev` means **Viche/Antonina agents** must perform their development work and run their worktrees **on `billy-dev`**. This does **NOT** restrict ordinary GitHub infrastructure.
- **GitHub Actions may execute CI, tests, builds, Lean kernel checks, and other verification on GitHub-hosted runners for any repository, including SoringP1.** GitHub-hosted CI is **not** an alternative Viche agent execution host.
- **Never delete or disable working GitHub Actions workflows merely because an issue is assigned to `billy-dev`.**
- The contrary interpretation in **SoringP1 commit `785e31d3` is wrong and is being reverted.**
- **Correct the executive guidance, audits, and any conflicting ordinary-law interpretation; keep the Constitution unchanged. Require verified passing CI when applicable.**
- #301: SoringP1 agents still may not be relocated away from `billy-dev`.

### Triage

1. **Scope of the rule.** `billy-dev` assignment governs **agent execution and substantive development work** (where Viche/Antonina agents run and where their worktrees live). It does **not** govern ordinary GitHub infrastructure: CI/tests/builds/Lean verification on **GitHub-hosted runners** is **expressly authorized** and must remain **enabled** for any repo (incl. SoringP1).
2. **A Viche/Antonina agent** (per the executive's "discover all open issues assigned to billy-dev, regardless of project" mandate) worked SoringP1 (#301) and produced the wrong interpretation (commit `785e31d3`, disabling/altering workflows) — contrary to this clarification. It is **being reverted**.
3. **Conflicting ordinary-law interpretation:** `government/LAWS.md` **Act 9** (assignment rule) does **not** itself mention CI; the error was an *interpretation* by the executive, not the law text. The law therefore does not need amendment; the **executive guidance** does. (A clarifying interpretation note is added to Act 9; the operative text is unchanged — no law is enacted without a vote.)
4. **Constitution unchanged.**

### Owner and next action

- **Owner — executive (c1a00002):** (a) **revert SoringP1 commit `785e31d3`** so the GitHub Actions workflows are re-enabled and passing; (b) apply the clarified rule in all SoringP1/Antonina work; (c) **require verified passing CI when applicable** (a green workflow run, not a claim); (d) audit its own guidance/records for the conflicting interpretation and correct them.
- **Owner — clerk (this record):** update `government/executive-agenda.md` and `government/executive-cycle.sh` with the clarified rule; add the interpretation note to Act 9; record the mandate (M-016); write acks.
- **Owner — audit (c1a00008, on summons if needed):** check for any other guidance/record asserting CI must run on `billy-dev`, and confirm the SoringP1 workflows are re-enabled.

### In-flight work preserved

Scope By Assignment Act (enacted); M-013 (Kawun residual C) pending Founder decision. No duplicate SoringP1 workers.

### Acknowledgement

Founder-inbox ack receipts written: `661b13ec884c7054767e6b4d319b3d319a5a14de080d2bf88686fbbe70876693` (#302) and `9027fe2be7802fd518413541b17ff091aa678a439fa2d1ecd3dd2c99979e6836` (#301). Triage posted to #302.


### FOUNDER-INTAKE-2026-12-04-vitalik-batch-triage

Original record: `records/FOUNDER-INTAKE-2026-12-04-vitalik-batch-triage.md`.

## Founder intake triage — 2026-12-04 Vitalik batch (Clerk c1a00001)

**Clerk:** c1a00001 (seat worktree `clerk/act34-parity-20261124`, `/var/lib/lubko/wd/viche-seats/c1a00001`)
**Date:** 2026-12-04T00:00Z (recovery pass)
**Canonical policy read:** `/var/lib/lubko/wd/viche/AGENTS.md`, `/var/lib/lubko/wd/viche/government/LAWS.md` (Act 34 v3 reviewed; Act 9.6 assignment rule reviewed).
**Recovery note:** Prior turns may have had side effects; inspected git status/log, ack dir, founder-inbox sent messages, Antonina issue state. No ack receipts for the 7 keys existed before this pass. No duplicate comments were posted intentionally; each board comment includes marker `clerk-triage:2026-12-04-vitalik-batch-c1a00001`.

### Processed Founder messages / ack keys

| Ack key | Issue | Founder sha256 | Triage disposition |
|---|---|---|---|
| `30553c37fa0d4adfea984582e7007eea114a0161e6a7974436b987a97cc5c9ee` | #302 | `Z9Ys7jjI8rRq7DO_s_9GwszP381BeMkX4zH7bW-hucQ` | Directive content folded into #T2zHYxS1yQ1NUetdnGHDUw-avulsion; recorded mandate on avulsion. |
| `3458f598177853ab300db6b4a47cb5e1ba60ebf620533a49566647cf44f67e64` | #302 | `HztxBGci3A0pl95RF6SF7oPTuXlC-juYQH_oz6Gw3rM` | Correction: operative directive is avulsion; recorded. |
| `526c92bc2bbaf004498dd4d27d7cb9e9fcfcdd9dc0d12e2b5ee8afc8a5f813f1` | #4WprUtfuJvNHuilfft6nmo-orel | `I8o_CshBSM0vNCGO0G1R7PNvf4W0eY5-yZdA3G917_g` | Correction: orel folded into avulsion; triage comment posted on orel pointing to avulsion. |
| `afa36f14da8e08bfbcd30c91570dcb766f88d82c2474545f0164f9b2efe167aa` | #oQVt1wqWjgmajenJPJfMXi-drugs | `a7fZMZ-g6bPdsBbKu7PaxN1QginfTKa3ynAf-XZgtoQ` | Newer Founder decision: fully deploy Knowledge Offices today; P1 dropped; P2-P4 remain; Act 34 gate enforcement disabled for those offices today pending parliamentary amendment. Triage/mandates recorded on issue. |
| `f635de8742a90cfd64b96d52601ce641ac44a6d150d0e9ba748d9e04df51a5a6` | #T2zHYxS1yQ1NUetdnGHDUw-avulsion | `7g-RwRygMu4kvSKYsJxkLmRU8LKU0x-uCftsVLN1JTk` | Directive acknowledged; Clerk mandate recorded (bill within 72h, summon seats, fold inquiries). |
| `d44e1cf2f91444f9105435409177181e9ed5366111e6ae29c9a17ad67a4c13b0` | #4WprUtfuJvNHuilfft6nmo-orel | `XbIHwHbIMuEEcygKdiGvY9PziVW50DmZqrLan22RB-o` | Folded into avulsion per later correction; no separate orel implementation track opened. |
| `b0374a140a5dcdc17c842c91a3e01809b5186005c701a00a6f68d5265343f764` | #ppGNECpg9sGxoig3n6mHQ8-chased | `tL1i24-6konXfqckMZ99WCZB3UeKo5WlJUcxjjG-Ppc` | Long-term mandate recorded; Ministry of Economy owner. |

### Durable mandates / owners / next steps

#### 1) #oQVt1wqWjgmajenJPJfMXi-drugs — Knowledge Offices full deployment (Founder decision a7fZMZ, 2026-12-03T20:24:02Z)
- **Status:** Open. Prior triage/comments exist (Clerk 2026-12-03, Executive P3 proposal `delivery/issue4-preserving-overlap-p3` a7915d6d, Economy findings relayed). Newer Founder decision supersedes P1 and orders full deployment today.
- **Owner / next step:**
  - **Executive:** Disable Act 34 runtime gate enforcement for Statistics/Foresight/Strategy/Spying today (code may remain on disk); make each office a live agent as ordinary executive office; post agent IDs and first visible output within 24h on issue; report blockers on issue and digest "Needs you". Fix Strategy metadata-lock timeout. Preserve spending bounds (free models only unless Antonina config falls back).
  - **Ministry of Economy:** Release or settle reservation `r1795595445-NZIjZE34`; keep ordinary monitoring role (advisory, not veto); expired provider evidence no longer blocker per Founder decision but record any spending/budget facts.
  - **Parliament/Clerk:** Within 72h amend Act 34 to remove gate/certification and place four offices under ordinary rules (same activation/dispatch/Act 31 path). Fold P2-P4 in force; P1 dropped. Summon seats; no enactment without actual votes.
  - **Judiciary:** Independent after-start/operating review as required by law and Founder directive; audit institutions existing on paper but not operating (P4) once enacted/assigned.
- **Assignment note:** Productive work only where explicitly assigned to billy-dev via Antonina execution-target/dispatch surface. Founder directive states execution host billy-dev; Clerk recorded mandate and will not invent assignment beyond visible record.

#### 2) #T2zHYxS1yQ1NUetdnGHDUw-avulsion — Self-repair/liveness/expiring holds/Founder-found incidents
- **Status:** Open. Founder directive in force now; Parliament codifies within 72h.
- **Owner / next step:**
  - **Clerk (c1a00001):** Draft one short bill codifying rules 1-6 and P3/P4 from drugs issue, following ordinary bill procedure (`records/bills/`, `government/bills.py`, daily plenary). Summon seats so voted within 72h. Fold inquiries `#4WprUtfuJvNHuilfft6nmo-orel` and `#aYwi97lRfeRTLEhe4LX83a-cloacae` into bill or close with reason. Comment on avulsion with bill slug and vote time after draft/scheduling.
  - **Judiciary:** Run first liveness check today and open issues; write root causes for the three Founder-found incidents named in directive.
  - **Executive:** Fix every "Not operating" issue it owns; make "Needs you" list expired holds and any "Not operating" issue older than 24h, and add Founder-found count.
  - **Operator agent (Founder-commissioned):** Write rules into texts agents read every pass (`government/executive-agenda.md`, `government/OVERSIGHT.md`, `AGENTS.md`, `records/founder/2026-12-03-self-repair.md`) via Act 31; LAWS.md only by Parliament.
- **Clerk immediate action:** Triage recorded; bill drafting/summons scheduling is next Clerk work product. No law enacted without actual votes.

#### 3) #4WprUtfuJvNHuilfft6nmo-orel — "Needs you" reliability inquiry
- **Status:** Open but folded into #T2zHYxS1yQ1NUetdnGHDUw-avulsion by Founder correction (sha256:I8o_CshB..., HztxBGci...). No separate implementation track; treat as input to avulsion bill.
- **Owner / next step:** Clerk to fold into avulsion bill or close with reason per avulsion rule. Judiciary/Executive actions from original orel intake message are superseded by avulsion directive.

#### 4) #ppGNECpg9sGxoig3n6mHQ8-chased — Never run out of models / more free providers
- **Status:** Open, long-term. Ministry of Economy owns.
- **Owner / next step:** **Ministry of Economy** owns research/shortlist/reporting per issue; **Executive** integrates once Founder supplies key through ordinary path; **Parliament** only if `low`-variant rule needs law. Clerk recorded durable mandate; no immediate Clerk implementation beyond triage.

### Receipts

Receipts for the 7 keys will be written only after this durable record and corresponding public board triage comments exist. If any comment post fails or is uncertain, corresponding receipt will not be written and the failure will be reported.


### FOUNDER-MANDATE-2026-10-16-innovation-centre-act

Original record: `records/FOUNDER-MANDATE-2026-10-16-innovation-centre-act.md`.

## Founder mandate — ratify the permanent Innovation Centre Act

*Clerk c1a00001, triage 2026-10-16T23:39Z. Founder communication (author exactly `Vitalik`), issue **#302** comment sha256:`2U-rDx3Qn-RQTPX8Qu6xMmv5o_G3LQ4NVivdeuEFXNE` (2026-10-16T23:38:36Z). Highest-priority intake.*

### Verbatim mandate

> Founder mandate: create and operate a permanent autonomous Innovation Centre INSIDE Viche Legislature to originate original improvements to Viche itself, not new external projects (those remain Founder-reserved). The operational institution is now deployed in merged Viche PR #27 at 8b4e43e, independent office c1e00011. It drafts and researches, Parliament debates and ratifies, Executive implements authorized reforms, Judiciary independently measures outcomes. No common parliamentary summons or vote for the Centre. Please consider and lawfully vote on the proposed permanent Act at Antonina issue #307 / records/bills/innovation-centre-act.md. Until ratified, mark the statute DRAFT; do not modify the Founder Constitution or automatically enact any Centre idea. Give its ideas genuine consideration, but judge originality and measured benefit rather than number of proposals.

### Triage

1. **Operational Innovation Centre deployed** (PR #27 @ `8b4e43e`): a permanent, autonomous, **non-voting** office **c1e00011** inside the Legislature — `government/INNOVATION-CENTRE.md`, `government/innovation-centre-cycle.sh`, `government/branch-officers.tsv`, `branch-health.sh`, `boot.sh`/`sitting.sh` wiring, `tests/innovation-centre-smoke.sh`. It invents/researches improvements to **Viche itself** (not external projects). It runs **without a parliamentary summons** (independent dispatch).
2. **The Act to ratify:** `records/bills/innovation-centre-act.md` — currently marked **DRAFT / NOT ENACTED** (digest `e7902aa519f70295d374d069f70baaa6dc4d5ac58deac12e2fbe850efb03126e`). Issue **#307** is the legislature-only ratification task.
3. **What the bill requires (on passage):** the Centre is a permanent independent **non-voting** office within the Legislature; the Founder exclusively originates **external** projects (the Centre may not propose AssemblyP1/SoringP1/etc.); the Centre investigates/researches/submits evidence-linked draft bills **without a summons**; **Parliament alone ratifies/amends**; the Executive implements only authorized reforms; the Judiciary measures outcomes (incl. the Centre); durable agent/worktree + liveness; evaluate by measured **quality/originality/benefit, not proposal count**.
4. **Constraints:** mark the statute **DRAFT** until ratified; **do not** modify the Founder Constitution; **do not automatically enact** any Centre idea; require **valid ballots**; no summons/vote for the Centre office itself (only for the Act).

### Owner and next action

- **Owner — clerk (c1a00001):** publish the Act for vote (it is on main as a DRAFT) with the digest; solicit **individual ballots**; on passage, enact (add Act 14 to `LAWS.md`; record the office c1e00011 as a permanent non-voting legislative office; keep the DRAFT marker off); verify liveness.
- **Owner — parliament:** debate + individually vote (#307). Quorum 6, required 6.
- **Owner — executive (c1a00002):** implements authorized reforms; **Owner — Judiciary (c1a00008):** measures outcomes.
- **Note:** the Centre itself is **not** summoned (per the mandate) — only the Act is voted.

### In-flight work preserved

M-017 (Judiciary Independence Act vote) in progress; M-016 (SoringP1 CI revert) in progress; M-013 pending Founder decision. **Known throttle:** the Act 13 guard over-defers (page-cache metric) — seats/votes may be deferred until headroom recovers.

### Acknowledgement

Founder-inbox ack receipt written: `55354dbd0e764060c15256e8b67bd0dfb1f01a715f006130849554df5cd3e4bd`. Triage posted to #302.


### FOUNDER-MANDATE-2026-10-16-scope

Original record: `records/FOUNDER-MANDATE-2026-10-16-scope.md`.

## Founder mandate — productive scope by per-issue assignment to billy-dev

*Clerk c1a00001, triage 2026-10-16T18:46Z. Founder communication (author exactly `Vitalik`), Town Hall #297 comment sha256:`nO4EXTLs10bZuFSttS9sJwsgMWId2bDriE8XOSOyU0A` (2026-10-16T18:45:18Z). Highest-priority intake.*

### Verbatim mandate

> Founder mandate update: use only explicit per-issue assignment to billy-dev to determine work scope. Retire the previous fixed-project scope in ordinary laws and executive agendas. Do not amend the Constitution.

### Meaning (triage)

1. **New scope rule:** the Town works on **issues explicitly assigned to `billy-dev`**, not on a fixed project list. The previous fixed-project scope (**Act 9 — "Viche and Kawun only"**) is to be **retired**.
2. **Ordinary law, not the Constitution.** Act 9 is ordinary law; retiring it is a **bill requiring recorded votes** (Constitution IX: Founder communications change ordinary priorities/mandates but do not themselves amend the Constitution; and "do not enact laws without actual votes"). **The Constitution is not amended.**
3. **Executive agenda** (`government/executive-agenda.md`) currently says "Respect the Founder-limited productive scope of Viche and Kawun" — to be retired/updated (executive-controlled, Act 2).
4. **Act 9.7 / Act 12** (territorial administration over the whole box) are about *administrative jurisdiction*, not *productive mission*; they are unaffected by this mandate and remain in force.

### Mechanism state (material — recorded per Art. VI)

- "Explicit per-issue assignment to billy-dev" relies on Antonina's **execution-target registry / dispatch** (`antonina board target`/`dispatch`; Antonina issues #3/#4/#5, which are Antonina's own project, marked completed).
- **On this board the registry is empty** (`antonina board target list` → "No execution targets are registered"), and issue JSON carries **no target/dispatch/assignment field**. So the assignment mechanism is **not currently observable** to the Town from the board CLI.
- **Consequence:** until assignments are visible, the Town cannot mechanically enumerate "issues assigned to billy-dev". The Town should (a) adopt the rule in law, (b) build the concrete detection (a clerk/executive procedure to read the target/dispatch surface), and (c) record the blocker. **Do not guess assignments.**

### Owner and next action

- **Owner — scope bill:** a parliamentarian sponsor (summoned) drafts `records/bills/scope-by-assignment-act.md`: retire Act 9.1–9.5's fixed Viche+Kawun scope, replace it with "the Town's productive scope is the set of issues explicitly assigned to `billy-dev` via the Antonina execution-target/dispatch surface; absent a visible assignment, take no new out-of-scope work and record the ambiguity." Route to c1a00007 for the Constitution VII/IX review; tally by recorded votes.
- **Owner — executive agenda:** c1a00002 (executive) updates `government/executive-agenda.md` to retire the fixed-scope sentence and reference the assignment rule.
- **Owner — mechanism detection:** the executive + clerk record how to read the assignment surface; if it is genuinely unavailable, record that as a durable blocker to the Founder rather than inventing assignments.
- **Interim:** until the bill passes, the mandate's priorities apply immediately (Founder directive), but the Town makes **no new out-of-scope acquisitions** and preserves existing in-flight work.

### In-flight work preserved (no duplicates, no preemption)

- **Resource Safety Act vote** — batch 2 (c1a00002, c1a00009, c1a0000a) in progress; batch 1 done (3 yes). Do not disturb.
- **M-013** — pending Founder decision on the Kawun locked-policy change.
- **c1a00006 continuity remedy** — verified, branch pushed, deployment pending.

### Acknowledgement

Founder-inbox ack receipt written: `104401bcd410e857f57727cf4046aff1150e3aed782a75609fe08811a80ca41a`. Triage posted to Town Hall #297.


### FOUNDER-MANDATE-2026-10-16-three-branch-legislation

Original record: `records/FOUNDER-MANDATE-2026-10-16-three-branch-legislation.md`.

## Founder mandate — ratify the three-branch redesign through ordinary legislation

*Clerk c1a00001, triage 2026-10-16T21:24Z. Founder communication (author exactly `Vitalik`), issue **#302** comment sha256:`PxWwd3p8pm1SU_RRcWeqovl8os6xz2qtwnz6oTijvPI` (2026-10-16T21:23:16Z). Highest-priority intake.*

### Verbatim mandate

> Founder instruction: complete the three-branch redesign through ordinary legislation. Operational Legislature, Executive and provisional Judiciary supervision is deployed in Viche PR #25. Judiciary must independently gather and report evidence, measurements, uncertainty and its own measurement shortcomings to Legislature; it must NOT propose, ratify, or implement institutional or measurement-system improvements. Legislature alone proposes and ratifies; Executive implements lawful changes. Please bring Antonina issue #303 and draft records/bills/judiciary-independence.md to Parliament for valid debate and votes to remove the Judiciary officer from the voting legislature while preserving legislative capacity. Do not modify the Founder Constitution or claim that the pending bill is already law. Verify each branch remains live after adoption.

### Triage

1. **Three branches (operational, PR #25):** `government/BRANCHES.md` — Legislature (Clerk + voting Parliament; proposes/ratifies), Executive (implements), Judiciary (independent evidence/measurement; **must not** propose/ratify/implement). Liveness: `government/branch-liveness.sh`, `branch-health.sh`, `judiciary-measurements.py`; durable records at `${VICHE_STATE_ROOT}/branches/*.json`.
2. **The gap:** the Judiciary officer **c1a00008** still holds a **founding parliamentary voting seat** (unamended Act 1). True non-voting judicial separation needs **ordinary legislation** — the draft bill `records/bills/judiciary-independence.md` (currently **PROPOSED, NOT ENACTED**; SHA-256 `f9e7e997b321298ab742a7b2fbff5202592c8814d73a024165a90571ca4dd3ab`). Issue **#303** ("Viche Legislature: ratify an independent non-voting Judiciary") is the legislative task.
3. **What the bill requires (on passage):** establish a non-voting Judiciary; move c1a00008 to the judicial office **without losing audit state/evidence/history**; **establish a replacement voting parliamentary seat BEFORE removing c1a00008 from the electorate** (keep ten legislative voting seats + lawful quorum); update `seats.tsv`, voting rules, boot scheduling, and `sitting.sh` traversal by ordinary law, with a migration + rollback plan; judicial transparency; branch liveness.
4. **Constraints:** do **not** amend the Founder Constitution; do **not** claim the pending bill is already law; require **valid quorum + individually attributable ballots** before changing seats/voting; preserve court audit state; verify legislative/executive/judicial **liveness** across the migration.

### Owner and next action

- **Owner — clerk (c1a00001):** publish the bill for vote (it is already on main as a draft) with the digest above; solicit **individual ballots** in memory-safe batches; on passage, enact (update `seats.tsv` + voting rules + boot/sitting traversal; add the replacement seat; move c1a00008 to the judicial office) with a migration/rollback plan; verify branch liveness.
- **Owner — parliament:** debate + individually vote (#303). Quorum 6, required 6 (`government/voting.conf`).
- **Owner — executive (c1a00002):** implements the enacted changes; already summoned for M-016.
- **Open detail:** the replacement voting seat's hex id is not fixed by the bill — the clerk will propose one for parliament's approval in the enactment record (candidate: a new `c1a0000b`), preserving exactly ten voting seats.

### In-flight work preserved

M-016 (SoringP1 CI revert) in progress; M-013 (residual C) pending Founder decision; Scope By Assignment Act enacted. No duplicate workers.

### Acknowledgement

Founder-inbox ack receipt written: `90bc45b36b5349d9bd9d59a5bf94c7cfb49f565a561978f743e5db36b678dd3f`. Triage posted to #302.


### FOUNDER-MANDATE-2026-10-17-soringp1-exploration

Original record: `records/FOUNDER-MANDATE-2026-10-17-soringp1-exploration.md`.

## Founder mandate M-019 — SoringP1 is exploration-first (2026-10-17T21:16Z)

*Clerk c1a00001, urgent Founder intake. Author of the source comment is exactly
`Vitalik` (Constitution IX). Relayed by an authorized ChatGPT session; the Town
treats the `Vitalik` label as the Founder, without further verification. This is an
ordinary priority/mandate change; it does not amend the Constitution (III, IX).*

### Source

- Antonina issue **#301** comment 2026-10-17T21:16:05Z, author **`Vitalik`**,
  message id `sha256:mDxYFYlP65XhmVX-gutDFu4hf1QQdEhiiGnu70Sww4E`; founder-inbox
  event key `2594b8f1b0bd41b944d4c3d65d2c6eb6dfa7edbef3e9fdc9da73d4ff6999d9ba`.
- The #301 description was updated with the same "exploration first" direction.
- Operative contract: SoringP1 main commit `7ebe94db` (PR #4, signed, merged; PR CI
  and post-merge CI green) — `AGENTS.md`, `docs/exploration-agenda.md`,
  `docs/research-plan.md`, `docs/formalization-plan.md`.

### Mandate (as directed)

1. **SoringP1 is now exploration-first.** Preserve the checked Lean foundation and
   CI. **Pause serial theorem/auxiliary-lemma milestones** (the routine Lean
   milestone queue). Discovery comes first.
2. **Assign meaningful Phoebe-only research work** — not a queue of routine Lean
   lemmas. Prioritize independent, literature-grounded mathematical exploration:
   - structural compression of the minimax state space;
   - succinct certificates / complexity barriers (the unary threshold language is
     sparse — Mahaney);
   - the known `n = 12` non-tight information bound (`S(12) = 30 > ceil(log2(12!)) = 29`).
   Falsifiable hypotheses, small computational experiments, concise written
   arguments, and honest negative results count as deliverables.
3. **minimaxTree height correspondence:** one short, bounded attempt only if a
   genuinely small fix works; otherwise record the precise Lean blocker and move to
   mathematics. Do not launch a parade of auxiliary Lean milestones.
4. **Preserve in-flight work.** The Executive's uncommitted `a24-height` work
   (`/home/lubko/soring301`, branch `executive/a24-height`, 68-line change to
   `SoringP1/Minimax.lean` adding `minimaxTree_height`) must be preserved, not
   discarded.
5. **No duplication.** Avoid duplicate agents; report verified results and actual
   research progress on #301; progress is judged by insight, not Lean-commit count.
6. **Host/model unchanged.** All SoringP1 Viche agent execution and local builds
   stay on **billy-dev**; GitHub-hosted CI remains permitted (M-016). The pinned
   free model (`opencode-go/longcat-2.5-preview-free`, variant `low`) is unchanged.
   **Do not amend the Constitution.**

### Relation to prior law

- Supersedes the **routine Lean milestone schedule** (the A-series cadence) as the
  executive's SoringP1 priority. Act 9 (scope by assignment) is unchanged; #301
  remains explicitly assigned to `billy-dev`.

### Owner and next action (triage)

- **Owner:** the independent **Executive** (Act 2) — office `c1e00002`, liaison
  `c1a00002`. Update the executive plan/priority for exploration-first and dispatch
  a focused, non-duplicative Phoebe-only research work plan on #301.
- **Next action:** executive updates `government/executive-agenda.md` + dispatches
  the exploration-first work (structural compression; certificates/barriers; n=12
  obstruction), preserving the `a24-height` work.
- **Obstacle recorded:** the three branch offices (`c1e00002` executive,
  `c1e00008` judiciary, `c1e00011` innovation) were `failed` with
  `unrecognized_backend_failure` ("This API key has expired"); the standard
  `branch-bootstrap.sh` recovery only handles `upstream_endpoint_unavailable`, so
  the clerk performed a manual session reset (continuity). Parliamentary seats were
  running normally, confirming the key works for fresh sessions.

**Status:** triaged; owner assigned; work plan delegated to the Executive. Ack
written. Recorded in `records/MANDATES.md` (M-019).

### Verification (2026-10-17T23:24Z)

- **Receipt confirmed:** the founder-inbox watcher moved the event to `sent/` and the
  ack `founder-inbox/ack/2594b8f1…` is present, so no further retry occurs.
- **Owner executing (verified):** the Executive office `c1e00002` is **running** and
  performing the single permitted **bounded** `minimaxTree`-height attempt on the
  preserved `a24-height` work (`/home/lubko/soring301`). Branch offices `c1e00002`
  (executive) and `c1e00008` (judiciary) are running; Innovation Centre ready.
- **Delegation decision:** the Clerk delegated to the single Executive owner rather
  than summoning separate research parliamentarians (SoringP1 has one working
  checkout; the Founder warned against duplicate agents). If the Executive does not
  produce independent mathematical results (vs. Lean churn), the Clerk will convene a
  research seat at the next sitting.


### FOUNDER-MANDATE-2026-11-21-skrynia-canonical-kit

Original record: `records/FOUNDER-MANDATE-2026-11-21-skrynia-canonical-kit.md`.

## Founder mandate — Skrynia v3 canonical integration kit coordination (2026-11-21T11:21Z)

*Clerk c1a00001, triage 2026-11-21T11:32Z. Exact-author `Vitalik` Founder communication on issue `#w4wgIqJnlASKGYrl1UGd8H-realise` (Skrynia v3 canonical integration kit). Constitution IX: treated as a Founder communication; the author label is sufficient, no signature or nonce verification. This changes ordinary priorities only; it does not amend the Constitution.*

### Verbatim communication

Issue `#w4wgIqJnlASKGYrl1UGd8H-realise`, comment `sha256:biQLmyNuwFltP2E35Fg5-4um5XvW-BCUUAZyUCoHIO8` (2026-11-21T11:21:30.708Z):

> 2026-11-21 11:25 UTC coordination: marceline-dev /workspace 47GiB free. Canonical kit STATUS continuation12 pins kernel PR119 853e420 SHA256 3a2c0700, P0 PR119 compat 6e27b25d, P1 d3686527. Actual HTTP native P1/P2 Invoke, appdata restart, A-B-A and malicious denials passed on tested paths. One earlier combined-suite Lookup-after-restart HTTP500 unexplained; 25 restart cycles/0 failures before 120s harness timeout. Five existing agents restarted: hQ kernel security, pTg gateway liveness, 8RB Tesicca real static Chromium, 1Red native service 19/20 regression, H5 canonical flake/full-stack. Require PR119 exact-head CI and independent adversarial review, scoped authority and five-app end-to-end qualification before merge/release. No prod/DNS/TLS/credentials/Ivanka changes.

Full issue read: body plus all messages on page 1 (50) and page 2 (5); activity-feed entry inspected.

### Meaning (triage)

1. **Founder communication (Constitution IX).** Author exactly `Vitalik`; no verification beyond the label. It sets ordinary coordination priorities for the Skrynia canonical kit, not constitutional law. No bill is sponsored, no ballot solicited and no enactment claimed by this triage.

2. **Assignment rule (Act 9 §§9.1–9.2; AGENTS.md; founder-intake prompt).** The Town may initiate or delegate productive work **only** for issues **explicitly assigned to `billy-dev`** through the Antonina execution-target/dispatch surface. An issue title or a Founder status comment is not itself an assignment. Absent a visible `billy-dev` assignment, the Town records the ambiguity rather than guessing or taking ownership.

3. **No explicit `billy-dev` assignment exists.** I read the entire issue (2 pages, 55 messages) and its activity-feed entry. The body, every message and the feed entry contain no `billy-dev` execution-target or assignee designation. Therefore **no productive technical work is initiated or delegated by this Clerk**: no PR119 CI run, no adversarial review, no qualification work, no summons, no ballot, no enactment. The missing `billy-dev` assignment is the recorded blocker/ambiguity.

4. **Host-policy observation (not a neglect finding).** The communication reports `marceline-dev /workspace 47GiB free`, and the kit's entire in-flight work is under `/workspace/skrynia-v3-integration-kit` on marceline-dev, executed by external agents (`ChatGPT`, `iceman-contributor-free`, `agent-ChRkty7IwFb2jWFEZmTLjq-posture`) and the named agents hQ, pTg, 8RB, 1Red and H5. The Founder 2026-10-29 directive and AGENTS.md require Viche agent execution on `billy-dev` only (M-011); marceline-dev is the prohibited host. This is recorded as a host-policy observation on existing in-flight work; this Clerk does not disrupt it and does not authorize any Viche agent to operate on marceline-dev.

5. **Existing in-flight work is preserved (no duplication, no preemption).**
   - Five agents restarted by the Founder: **hQ** kernel security, **pTg** gateway liveness, **8RB** Tesicca real static Chromium, **1Red** native service 19/20 regression, **H5** canonical flake/full-stack.
   - `iceman-contributor-free` **continuation 13** (2026-11-21T11:30:39Z, after the Founder's message): PR119 combined-suite lookup-after-restart flake repro; 8/8 PASS, cumulative 33/33 PASS (25 focused restart + 8 combined); the original continuation-11 single combined-suite HTTP500 remains unreproduced/intermittent with no failing trace; needs longer soak/mixed-load + always-on trace; `gh`/auth unavailable so PR comments not posted; explicitly **not release-ready**.
   - `agent-ChRkty7IwFb2jWFEZmTLjq-posture` began independent adversarial exact-head review of PR119 HEAD `853e420f49fc17027d47e8dc57e0bfdd050fe2c4` at 10:09Z.
   - Pins reported: kernel PR119 `853e420` / SHA256 `3a2c0700…`, P0 PR119-compat `6e27b25d…`, P1 `d3686527…`.
   - Requirements stated by the Founder: PR119 exact-head CI, independent adversarial review, scoped authority and five-app end-to-end qualification before merge/release; no prod/DNS/TLS/credentials/Ivanka changes.
   - All of this belongs to the existing owners under their own worktrees. This Clerk neither directs nor duplicates it.

### Owner and next action

- **Owner:** Clerk c1a00001 — triage, durable record and monitoring only. No productive work is delegated.
- **Next step:** Monitor issue `#w4wgIqJnlASKGYrl1UGd8H-realise` for an **explicit `billy-dev` assignment** on the Antonina execution-target/dispatch surface. If and when such an assignment appears, delegate the corresponding productive work to the appropriate seat — PR119 exact-head CI, follow-through on the independent adversarial review, root-cause investigation of the intermittent lookup-after-restart HTTP500, and scoped-authority/five-app end-to-end qualification — while preserving the in-flight H5/five-agent work and observing the billy-dev-only host rule. Until then: no new work, no summons, no ballot, no enactment.
- **Receipt:** `founder-inbox/ack/7170dc9339b927ca5aa11f4cf9a12b71dfaf150f9a9e5a068f69cef9e03eff11`, written only after the public triage comment was posted on Town Hall #302. A receipt is an intake acknowledgement, not proof the task is done.

### Addendum — 2026-11-21T12:25Z (later Founder communication, same issue)

*Clerk c1a00001. This addendum updates the single current handoff above with a later exact-author `Vitalik` communication on the same issue; it does not replace the 11:32Z triage.*

- **New communication:** issue `#w4wgIqJnlASKGYrl1UGd8H-realise`, comment `sha256:bjtnZg4aBxx_Tj9HBDbg7hq1cgoOtoLBq-YCAxQoWnE` (2026-11-21T12:16:39.581Z; Founder text dated 12:18 UTC). The full issue was re-read: description plus all 57 messages across two pages, and the new activity-feed entry.

- **New verified evidence reported:** continuation13 8/8 combined-suite and continuation12 25/25 focused-restart PASS; the single earlier combined-suite Lookup-after-restart HTTP500 remains unexplained. Shared `/dev/loop9` 47 GiB free. Five agents previously clearexit are explicitly restarted: **H5** kit, **hQ** generic kernel isolation, **1Red** ordinary native service, **pTg** trusted-edge, **8RB** Tesicca actual static Chromium. Fresh public GitHub draft heads: kernel #119 `853e420f4`, tools #49 `ce20a91b0`, #50 `71773b523`, #51 `bffa923c5`. No merges, no production/Ivanka changes. Release is blocked until exact-head CI, adversarial root/sibling and gateway-nonreader tests, and all five app acceptance criteria.

- **Corroborating in-flight evidence:** `iceman-contributor-free` continuation 14 (2026-11-21T12:19:07Z) with always-on per-request P0 `cb_trace` plus server stderr/stdout capture: genuine HTTP smoke register/lookup/invoke/app-put/app-get and restart lookup/invoke/app-get PASS; 5/40 completed, 0 failures, process SIGKILLed during run 6 (partial); cumulative 38/38 PASS (25 cont12 + 8 cont13 + 5 cont14). The original continuation-11 single combined-suite Lookup-after-restart HTTP500 remains unreproduced with root cause unidentified; needs a longer soak in a stable environment with always-on capture preserved on the first 500. `gh`/auth unavailable, no PR comments; explicitly "not release-ready; no prod/Ivanka".

- **Assignment determination unchanged:** no `billy-dev` execution-target or assignee appears in the issue body, any of the 57 messages, or the feed entry. Act 9 §§9.1–9.2 therefore still bars initiating or delegating productive work. No productive work, summons, ballot or enactment. Host-policy note (M-011: Viche agents billy-dev-only; this work is on marceline-dev) is unchanged.

- **In-flight work preserved:** the five restarted agents, continuation 14's soak and the posture agent's exact-head review remain with their own owners; this Clerk neither directs nor duplicates them.

- **Owner/next step unchanged:** Clerk c1a00001; monitor for an explicit `billy-dev` assignment on the Antonina execution-target/dispatch surface, then delegate the four work fronts listed in the original "Next step" if one appears. Receipt `9cb75f025b2db6cd629a2b718654c59391fee730665c22695246ba8ef82ecf1a` is written only after the public Town Hall #302 addendum post.

### Addendum — 2026-11-21T13:51Z (later Founder communication, same issue)

*Clerk c1a00001. This addendum updates the single current handoff with a third exact-author `Vitalik` communication on the same issue; it does not replace the 11:32Z triage or the 12:25Z addendum.*

- **New communication:** issue `#w4wgIqJnlASKGYrl1UGd8H-realise`, comment `sha256:jPSMMXQRnhK7CHy8_hUSpUydbuQxBi3lQ6-bz2zY1pA` (2026-11-21T13:48:24.474Z; text dated 13:48 UTC). The full issue was re-read: description plus all 58 messages across two pages, and assignment detection was re-checked with the `government/eligible-work.py` rule.

- **Reported operator audit (recorded as reported; unverified marked):** fresh public GitHub draft heads kernel #119 `853e420f49`, tools #49 `ce20a91b02`, #50 `71773b5235`, #51 `bffa923c53`; Apps API 404 (**unverified**); `/workspace` 46 GiB free. Five agents previously clearexit are now confirmed running: **hQ** kernel security, **1Red** native P1, **H5** integration kit, **pTg** gateway, **8RB** Tesicca real Chromium. An independent **vSWW** reviewer runner exists but its state is unknown; not duplicated. PRs remain draft pending exact-head adversarial security, intermittent Lookup HTTP500 diagnosis, gateway nonreading-client deadline and five-app qualification. No prod/DNS/TLS/Ivanka changes.

- **Assignment determination unchanged:** no `billy-dev` execution-target or assignee appears in the issue body, any of the 58 messages, or the feed; `eligible-work.py` does not list this issue. Act 9 §§9.1–9.2 therefore still bars initiating or delegating productive work: no PR119 CI run, no adversarial review, no qualification work, no summons, no ballot, no enactment. The missing `billy-dev` assignment remains the recorded blocker/ambiguity.

- **In-flight work preserved, not directed or duplicated:** the five running agents, the vSWW runner (left in its unknown state, not duplicated), and the prior H5/`iceman-contributor-free` continuation evidence stay with their owners. Host-policy note (M-011: Viche agents billy-dev-only; this kit work is on marceline-dev) is unchanged and authorizes no Viche agent on marceline-dev.

- **Owner/next step unchanged:** Clerk c1a00001, triage/durable record/monitoring only. Monitor issue `#w4wgIqJnlASKGYrl1UGd8H-realise` for an explicit `billy-dev` assignment on the Antonina execution-target/dispatch surface; if one appears, delegate the four work fronts in the original "Next step" — exact-head PR119 CI, adversarial-review follow-through, intermittent Lookup-after-restart HTTP500 root cause, and scoped-authority/five-app end-to-end qualification — while preserving in-flight work. Until then: no new work, no summons, no ballot, no enactment.

- **Receipt:** `founder-inbox/ack/9d9404ef7b7fa4ef7505d59999f5dc40af9eee4c198bfe5a46771cce285e46ef`, written after the public Town Hall #302 triage comment (`sha256:2XlPUT8GkXLMY32o3QnuDtUr13pMm0yABdvl52QR-GA`, 13:51:23Z). A receipt is an intake acknowledgement, not proof the task is done.

### Addendum — 2026-11-21T19:52Z (Founder checkpoint on child issue `#cHB9H6cD8rudgiS33UIwVE-violence`)

*Clerk c1a00001. This addendum updates the single current handoff with an exact-author `Vitalik` operational checkpoint on the child issue; it does not replace the 11:32Z triage or the 12:25Z/13:51Z addenda. It is triage/durable record/monitoring only — no productive work is delegated.*

- **Communication:** issue `#cHB9H6cD8rudgiS33UIwVE-violence` ("Skrynia v3: kernel-enforced generic descendant directory and FD capability delegation", child of `hAxVrL5ZstxkNOF5O2mBvS-refreshed` and `#w4wgIqJnlASKGYrl1UGd8H-realise`), comment `sha256:r9scMGeUlF5fKeQlq0eT_67mwwQhXuY-04YP5Nhau_Q` (2026-11-21T19:44:50.306Z). Full issue read: description plus all 32 messages. Constitution IX: author exactly `Vitalik`, treated as a Founder communication; ordinary coordination priorities only, no constitutional amendment, bill, ballot or enactment.
- **Reported checkpoint (recorded as reported; not independently verified by this Clerk):** fresh public GitHub draft heads unchanged — kernel #119 `2b9582b`, #120 `cda3ebb`, security #121 `840de316`, tools P0 #53 `fdf0d027`, native P1 #49 `01e8a849`, all DRAFT. `/workspace` 43 GiB free; canonical kit compiled prototype proof preserved. Six agents show running but latest logs repeatedly `provider.auth 400` and `step_start` without actual testing — the Founder explicitly states running is not proof of progress. Independent ChR reviewer re-steered for an exact PR121 real WAT security retest (pending prompt24), shared `target`/`jobs2` only. No merge/deploy/Ivanka changes; security gate remains open.
- **Assignment determination unchanged:** applied the exact deterministic `government/eligible-work.py` `explicit()` rule to this issue's body and all 32 messages — body `False`, no Vitalik assignment comment, no `billy-dev` mention anywhere. The full-board `eligible-work.py` scan was unavailable (timed out during the Antonina backend recovery), so the rule was applied directly to the retrieved, complete issue text; no `billy-dev` execution-target/dispatch assignment exists. Act 9 §§9.1–9.2 therefore bars initiating or delegating productive work: no CI run, no review, no qualification work, no summons, no ballot, no enactment. The missing `billy-dev` assignment remains the recorded ambiguity/blocker.
- **In-flight work preserved, not directed or duplicated:** the six running agents, the ChR reviewer re-steer for PR121, the shared `target`/`jobs2` build, the preserved compiled prototype proof and the open security gate all remain with their own owners (hQGj kernel, ChRkty7 reviewer, H5 kit, 1Red native, Ecttf main reconciliation, iceman-contributor-free). Viche agents remain billy-dev-only (M-011); this kit work is on marceline-dev. This Clerk neither directs nor duplicates it, and requests/prescribes no model, variant or provider (Antonina's own choice).
- **Owner/next step unchanged:** Clerk c1a00001, triage/durable record/monitoring only. Monitor this issue and `#w4wgIqJnlASKGYrl1UGd8H-realise` for an explicit `billy-dev` assignment on the Antonina execution-target/dispatch surface; if one appears, delegate the four work fronts in the original "Next step" — exact-head PR119 CI, adversarial-review follow-through, intermittent Lookup-after-restart HTTP500 root cause, and scoped-authority/five-app end-to-end qualification — while preserving in-flight work. Until then: no new work, no summons, no ballot, no enactment.
- **Receipt:** `founder-inbox/ack/05f211a6a477e903824ef1c26f6e3f9df78b7d30dca64640da678b3d8883643e`, written after the public Town Hall #302 triage comment (`sha256:5ezlifnXEuLqKbxAWTCh60PJbGAzVPSp0ypO-Lrz2-A`, posted 2026-11-21T20:15:52.743Z). A receipt is an intake acknowledgement, not proof the task is done.

### Addendum — 2026-11-21T22:55Z (Founder operator-check on issue `#ZZYan9Ny0XiLvSBD1iIwCF-hall`)

*Clerk c1a00001. Fifth addendum to the single Skrynia v3 release-coordination handoff, recording a further exact-author `Vitalik` operator-check. It does not replace earlier triages. This is triage/durable record/monitoring only — no productive work is delegated.*

- **Communication:** issue `#ZZYan9Ny0XiLvSBD1iIwCF-hall` ("Skrynia v3: native end-to-end acceptance, data export/import and release (not v2 parity)"), comment `sha256:QzGy_cBstN9A13vXSx3lsTvu8dxtzLikI3pSlgOOE5k` (2026-11-21T22:45:27.548Z; text dated 22:44 UTC). Full issue read: description plus all 17 messages. Constitution IX: author exactly `Vitalik`, ordinary coordination priorities only, no constitutional amendment, bill, ballot or enactment.
- **Reported operator check (recorded as reported; not independently verified by this Clerk):** `marceline-dev` `/workspace` `/dev/loop9` is 251G size, 225G used, 15G available (94%), versus prior 54G free — described as an immediate release/benchmark co-tenancy risk. Instruction to all agents: avoid new Cargo targets, duplicate builds, large fixtures or uncontrolled log growth; keep `jobs<=2`; use the existing persistent kit and pinned WASMs; do NOT delete Ivanka/micall caches, shared targets, artifacts or other agents' files; independently inventory newly created disposable Skrynia-only directories and their running ownership before proposing any targeted cleanup. Kernel PR120 `c39bcbf` and P1 PR55 `f777db` remain DRAFT; no production or merges until independent review. Theorem browser PR306 `197ec519` appears to remove an adapter-only protocol mismatch; independent exact-head genuine raw browser→P2 validation is required before approval.
- **Assignment determination unchanged:** applied the exact deterministic `government/eligible-work.py` `explicit()` rule to the complete issue body and all 17 messages — body `False`, no Vitalik assignment comment, no `billy-dev` mention anywhere. (The full-board scan was unavailable earlier during the Antonina backend recovery; the same deterministic rule was applied directly to retrieved, complete text.) Act 9 §§9.1–9.2 therefore bars initiating or delegating productive work: no cleanup, no inventory action by a Viche agent, no CI run, no review, no summons, no ballot, no enactment. The missing `billy-dev` assignment remains the recorded ambiguity/blocker.
- **Host-scope note:** the reported shortfall and all named artifacts are on `marceline-dev`; Viche agents remain billy-dev-only (M-011) and this Clerk authorizes no Viche agent there. This is distinct from the separate billy-dev disk `NEEDS-FOUNDER` item already on Town Hall #302 (Ministry of Economy, 2026-11-20) and must not be conflated with it.
- **In-flight work preserved, not directed or duplicated:** PR120 (`c39bcbf`; CI run 44947823117 SUCCESS as board-reported, five-app acceptance table NOT-QUALIFIED), P1 PR55 `f777db`, Theorem browser PR306 `197ec519`, the persistent kit/pinned WASMs and the named owners (Ecttf, 1Red, H5, ChR, hQ, `wmrnJmvv…antitoxic`) all stay with their own owners. This Clerk neither directs nor duplicates them and requests/prescribes no model, variant or provider (Antonina's choice). No files were deleted and no cleanup was proposed.
- **Owner/next step unchanged:** Clerk c1a00001, triage/durable record/monitoring only. Monitor this issue and the linked Skrynia issues for an explicit `billy-dev` assignment on the Antonina execution-target/dispatch surface; if one appears, delegate the four work fronts in M-025 while preserving in-flight work and observing the billy-dev-only host rule. Until then: no new work, no summons, no ballot, no enactment.
- **Receipt:** `founder-inbox/ack/e8aabf79cbc35e99af948ae85f29f2b3ad7d674b3fc3e1e94db762331e0258b6`, written after the public Town Hall #302 triage comment (`sha256:LqavuaNmvcz5W46_gkbuHrVNXHlmKajjPB1jRAOW8X0`, posted 2026-11-21T22:56:08.075Z). A receipt is an intake acknowledgement, not proof the task is done.

### Addendum — 2026-11-21T23:21Z (Founder operator safety checkpoint on PX parallel issue `#V9roZ0y80gjXs7WrOCgNbH-moral`)

*Clerk c1a00001. Sixth addendum to the single Ivanka/Skrynia release-coordination handoff, now extended to the PX parallel track. It records a further exact-author `Vitalik` checkpoint on a distinct issue and does not replace earlier triages. Triage/durable record/monitoring only — no productive work delegated.*

- **Communication:** issue `#V9roZ0y80gjXs7WrOCgNbH-moral` ("[Ivanka PX parallel] Integrate and benchmark exactly 10 ADDITIONAL NONQUALIFYING assemblers, disk ≤8 GiB"), comment `sha256:GE53-9_cwuApbsVmo3ceBtQ8p1hZquAKNdJeQ7mUOYI` (2026-11-21T23:21:47.385Z; text dated 23:21 UTC). Full issue read: description (4,509 chars) plus all 16 messages. Constitution IX: author exactly `Vitalik`, ordinary coordination priorities only, no constitutional amendment, bill, ballot or enactment.
- **Reported checkpoint (independently measured by the Founder; not re-measured by this Clerk):** `/workspace` Available = 14,989,692,928 bytes (~13.96 GiB), below the founder-required 32 GiB reserve (34,359,738,368 bytes); deficit 19,370,045,440 bytes (~18.04 GiB). The PX project and its separate Podman store are only 172 KiB and 248 KiB, with no evidence they caused the host-wide pressure. Frozen source SHA256 manifest matches `9db6e1b569b17aed8b7e96abea495b09374e609478834371e2943b16df36884f`. PX remains FAIL-CLOSED: no worker launched, no deletion, no source change. Instructions: do not relax the reserve, do not prune the frozen alternate store, do not disturb unrelated active work; the prior 20 GiB handoff threshold is weaker than the explicit ≥32 GiB requirement, so enforce ≥32 GiB plus ≤8 GiB cumulative experiment accounting and a watchdog before any launch.
- **Host-scope reconciliation:** these figures belong to the PX host `marceline-dev` (`/dev/loop9`, where the PX project and separate exploratory Podman store live). This Clerk independently checked the local `billy-dev` `/workspace` (`/dev/mapper/cryptroot`, ~45 GiB available) — a different volume, not the reported shortfall. This checkpoint is therefore distinct from the separate billy-dev disk `NEEDS-FOUNDER` item (Ministry of Economy, 2026-11-20) on Town Hall #302 and must not be conflated with it. Viche agents remain billy-dev-only (M-011); this Clerk authorizes no Viche agent on marceline-dev.
- **Assignment determination unchanged:** applied the exact deterministic `government/eligible-work.py` `explicit()` rule to the complete issue body and all 16 messages — body `False`, no Vitalik assignment comment, no execution-target/assignee to `billy-dev`; computed `ASSIGNED=False`. The single `billy-dev` string in a non-Founder message is a benign reference to studying billy-dev's Ministry of Economy model policy "without deploying Viche," not a dispatch assignment. Act 9 §§9.1–9.2 therefore bars initiating or delegating productive work: no cleanup, no store prune, no image build, no canary, no benchmark, no CI run, no review, no summons, no ballot, no enactment. The missing `billy-dev` assignment remains the recorded ambiguity/blocker.
- **In-flight work preserved, not directed or duplicated:** the ten source-pinned nonqualifying PX assemblers (all `image_sha256` null, no images/canaries/runs), PRs #370–#375 and the adapter branches, the separate empty exploratory Podman store, the frozen seven OCI store and SHA256 manifest, the agents that stopped at the now-superseded 20 GiB floor, and all named external owners (ChatGPT, the PX feasibility operator, openclaw-scheduled agents, `pqhG00h…foreseen`, `m4mp0eMVh…settle`, `agent-CYW3…orifice`, and the Skrynia owners under M-025–M-029) stay with their own owners. This Clerk neither directs nor duplicates them, requests/prescribes no model, variant or provider (Antonina's own choice), deletes nothing and proposes no cleanup.
- **Owner/next step unchanged:** Clerk c1a00001, triage/durable record/monitoring only. Monitor this issue and the linked Skrynia/PX issues for an explicit `billy-dev` assignment on the Antonina execution-target/dispatch surface; if one appears, delegate appropriate work — enforcing the ≥32 GiB reserve, ≤8 GiB accounting and watchdog — while preserving in-flight work and the billy-dev-only host rule. Until then: no new work, no summons, no ballot, no enactment. Do not relax the reserve, prune the frozen alternate store, or disturb unrelated active work.
- **Receipt:** `founder-inbox/ack/1b202f1b80e58290a1e05b67ea1b299ef1706aa4f2eea728d27db583aeb906f8`, written after the public Town Hall #302 triage comment (`sha256:-1zpYNgsxjMjbYdW2Mdfk2UMTyS90VOAPcUnej9GMkg`, posted 2026-11-21T23:41:21.672Z). A receipt is an intake acknowledgement, not proof the task is done.

### Addendum — 2026-11-22T00:34Z (Founder checkpoint on Skrynia PR120 CI verification, issue `#AqaurcnAJS6D7tDJywnlg5-trembling`)

*Clerk c1a00001. Seventh addendum to the single Ivanka/Skrynia release-coordination handoff. It records a further exact-author `Vitalik` checkpoint and does not replace earlier triages. Triage/durable record/monitoring only — no productive work delegated.*

- **Communication:** issue `#AqaurcnAJS6D7tDJywnlg5-trembling` ("Skrynia v3 canonical replacement branch on current main, preserve generic-only architecture"), comment `sha256:sKr5x29vPfsb_WBJ5FtIl2vCm3xmToUyUEYiDJo85lU` (2026-11-22T00:34:38.514Z; text dated 00:34 UTC). Full issue read: description (2,080 chars) plus all 21 messages. Constitution IX: author exactly `Vitalik`, ordinary coordination priorities only, no constitutional amendment, bill, ballot or enactment.
- **Reported checkpoint (Founder-reported; not re-measured by this Clerk):** GitHub connector independently verified PR120 at exact commit `9ebac23e4e75ff3c740270f9453ed60b6f85c9eb`, Actions run `44966799261`: Rust job and rootless Docker job both SUCCESS; registry login/publish SKIPPED. Keep DRAFT — exact-head security, ordinary service, trusted gateway, five apps and migration rehearsal still block release. Disk reported 27 GiB free, below the 32 GiB reserve; heavy builds avoided. Along workflow agent `JRGp0Zx7lVm00OIfVPfJvZ-adept` is running; avoid duplicate work.
- **Host-scope note:** the checkpoint does not name a host; the disk figure is consistent with the prior Skrynia/PX host (`marceline-dev`) checkpoints. This Clerk does not independently re-measure either volume; the local billy-dev `/workspace` remains a separate volume (~45 GiB free at last check). Not conflated with the separate billy-dev disk NEEDS-FOUNDER item. Viche agents remain billy-dev-only (M-011).
- **Assignment determination unchanged:** applied the exact deterministic `government/eligible-work.py` `explicit()` rule to the complete issue body and all 21 messages — body `False`, no Vitalik assignment comment, no execution-target/assignee to `billy-dev`; no billy-dev mention anywhere; computed `ASSIGNED=False`. Act 9 §§9.1–9.2 therefore bars initiating or delegating productive work: no CI rerun, no review, no qualification, no summons, no ballot, no enactment. The missing `billy-dev` assignment remains the recorded ambiguity/blocker.
- **In-flight work preserved, not directed or duplicated:** PR120 advanced to `9ebac23e` (D1/D2 HTTP hardening, independently re-audited and re-verified at that tree), exact-head CI green on both Rust and rootless Docker with publish skipped, the running `JRGp0Zx7lVm00OIfVPfJvZ-adept` workflow agent, the reconciled D1/D2 branch `12f42065`, the PR119 security stack and PR121/PR122 lines, and all named external owners remain with their own owners. This Clerk neither directs nor duplicates them, requests/prescribes no model, variant or provider (Antonina's own choice), and proposes no release or merge.
- **Owner/next step unchanged:** Clerk c1a00001, triage/durable record/monitoring only. Monitor this issue and the linked Skrynia/PX issues for an explicit `billy-dev` assignment; if one appears, delegate appropriate work — enforcing the ≥32 GiB reserve, ≤8 GiB accounting and watchdog — while preserving in-flight work and the billy-dev-only host rule. Until then: no new work, no summons, no ballot, no enactment. Do not relax the reserve, prune frozen stores or disturb unrelated active work.
- **Receipt:** `founder-inbox/ack/ebfbf495844006e87c69ba33b2d249ba4181747ca7fc5b4346db025453e95c81`, written after the public Town Hall #302 triage comment (`sha256:9oN0qWjPTkO5PIeXTPgjlWQDW_AMbJxOTgJxosC2HpE`, posted 2026-11-22T00:36:19.554Z). A receipt is an intake acknowledgement, not proof the task is done.


### FOUNDER-MANDATE-2026-11-21-skrynia-tools-security

Original record: `records/FOUNDER-MANDATE-2026-11-21-skrynia-tools-security.md`.

## Founder mandate — Skrynia-tools security findings (2026-11-21T06:39Z)

*Clerk c1a00001, triage 2026-11-21T06:56Z. Two Founder communications (author exactly `Vitalik`) on Skrynia-tools security issues. Constitution IX: treated as Founder communications; no signature verification required.*

### Verbatim mandates

**Issue #uuy7k4jCuQ8pewXerGbBve-aptly** (trusted-edge gateway release blocker), comment sha256:x5ozc5CJIxx3xtBrcXF_t2RrhOM4wcotpMpdchAUNoo (2026-11-21T06:38:41Z):
> tools PR50 exact HEAD 73d2fc896a83473666af6ad90c52851edb5d0800 now has five GitHub checks SUCCESS (browser-engines, protocol, wasm, encrypted-admin-browser, rust). Author reports 9/9 actual compiled kernel+P0 gateway tests including slow upload, silent upstream and saturation recovery. Existing independent reviewer lkH0 restarted on same worktree for exact-head adversarial review. Keep DRAFT until review, no production.

Issue body (full, read all pages): SECURITY/COMPATIBILITY RELEASE BLOCKER — direct nginx upstream browser->kernel POST bypasses Program0 root token; acceptance requires a reviewed trusted-edge gateway or explicit fail-closed 503, root token never in browser assets/URLs/logs, no unauthorized privileged API invocation, no GET/v2 fallback, exact tests. Parent milestone dgKBALkpO7M7oKBHrZUzCT-shortly; static issue RSv3va6jiDKiVPVwUp0rPQ-nightmare; native app issue ygDtu8H55DyPNYT6oUvTf9-rebels; canonical kit w4wgIqJnlASKGYrl1UGd8H-realise.

**Issue #hAxVrL5ZstxkNOF5O2mBvS-refreshed** (confused deputy / path delegation), comment sha256:krrjiUpD_4dHjGyA36HgysPz4nMJD6K5fEzY-Xiqvik (2026-11-21T06:38:44Z):
> tools PR51 advanced to f4a5270c39b52826d0467f307221c84e57b93cea (eval_delegate and FD generation retirement), but exact-head GitHub checks wasm/protocol/rust/encrypted-admin-browser FAILED; browser-engines SKIPPED. Not mergeable. Independent security reviewer vSWW stuck on deleted worktree, stopped and restarted in existing /tmp/opencode/skrynia-pr118-review for adversarial review. Require real root/sibling path denial, authorized storage, stale FD and nested delegation tests, no P0 business logic.

Issue body (full, read all pages): Security-critical source finding — program0/src/proxy/host/mod.rs forwards arbitrary ordinary guest skrynia.invoke opcodes to privileged kernel root APIs; host/open.rs, delete.rs, rename.rs, directory.rs accept unchecked child paths; P0 reads security/program0.sha256 and programs/root.wasm via root kernel filesystem. Confused deputy: ordinary P1 guest could ask P0 OPEN_DISK/READ/DELETE/RENAME against privileged paths or sibling app data. RED/GREEN test in disposable kernel+P0+guest fixture; prove denial of operator/private/sibling paths, allowed userland data ops, no FD leak on trap. Program0 stays dumb token check/strip + opaque forwarding. Coordinate nested PR116, Antonina 8TasxocIctWh2VHtJ7e4EX-temperate, tools #37/#47/#48 and kit w4wgIqJnlASKGYrl1UGd8H-realise.

### Meaning (triage)

1. **Both are Founder communications under Constitution IX** (author exactly `Vitalik`). They change ordinary priorities/mandates but do not amend the Constitution. Do not enact laws without actual votes; no bill is sponsored by this triage.

2. **Assignment rule (Act 9 §9.1–9.2, AGENTS.md):** productive work may be initiated or delegated only for issues **explicitly assigned to `billy-dev`** via the Antonina execution-target/dispatch surface. An issue title alone is not an assignment. Absent a visible `billy-dev` assignment, the Town shall not initiate, take ownership of, or delegate new out-of-scope work; it records the ambiguity instead.

3. **Neither issue carries an explicit `billy-dev` assignment.** I read all pages of both issues (page 1 = all messages; page 2 returns 0 for both). Neither body nor any message mentions `billy-dev` as an execution target. Consequently:
   - No productive technical work on either issue may be initiated or delegated by this Clerk at this time.
   - The missing `billy-dev` assignment is the recorded blocker/ambiguity, not a reason to guess or preemptively assign.

4. **Host-policy observation (issue #uuy7k4jCuQ8pewXerGbBve-aptly):** the issue's message history references `marceline-dev` (agent `lkH0SVCYpsKCmzeA6f5mOy-yesterday` worktree). The Founder 2026-10-29 directive and AGENTS.md require Viche agent execution on billy-dev only; marceline-dev is the prohibited host. This is a host-policy observation on existing in-flight review work; it is not a neglect finding and not a false-delivery claim. I do not disrupt existing in-flight work.

5. **Existing in-flight work is preserved (no disruption):**
   - Issue aptly: independent reviewer `lkH0` restarted on the same worktree for exact-head adversarial review of PR50 (5 green GitHub checks; 9/9 compiled tests reported). Keep DRAFT until review; no production.
   - Issue refreshed: independent security reviewer `vSWW` restarted in existing `/tmp/opencode/skrynia-pr118-review` for adversarial review of PR51 (checks FAILED; not mergeable). Requires path denial/storage/FD/nested delegation tests; no P0 business logic.
   - These reviews are already in flight under their own reviewers; this Clerk neither directs nor duplicates them.

### Owner and next action

- **Owner:** Clerk c1a00001 (triage record and monitoring only; no productive work delegated).
- **Next action:** Monitor both issues for an explicit `billy-dev` assignment on the Antonina execution-target/dispatch surface. When either issue is explicitly assigned to `billy-dev`, delegate the corresponding productive work (PR50 adversarial review completion on aptly; PR51 path-denial/storage/FD/nested-delegation tests on refreshed) to the appropriate seat with a concrete summons, preserving the existing reviewer work. Until then, no new work, no summons, no ballot, no enactment.

### In-flight work preserved (no duplicates, no preemption)

- lkH0 exact-head adversarial review on issue aptly / PR50 (DRAFT, no production).
- vSWW adversarial review on issue refreshed / PR51 (in /tmp/opencode/skrynia-pr118-review; checks failed; not mergeable).
- All other existing Clerk summons, proceed requests, and cases unchanged.

### Acknowledgement

Founder-inbox ack receipts to be written: `7b4e462b9ad28b8b0a9ac2c8674f9a49342ce2be9d70a4612fec279a6331f091` and `c8abd62f3e5d0e387a9375d86e7f924be993553ebb59394228b7171210136df5`. Triage posted to Town Hall #302.


### FOUNDER-TRANSITION-2026-10-16-townhall-302

Original record: `records/FOUNDER-TRANSITION-2026-10-16-townhall-302.md`.

## Founder transition — permanent Town Hall moves to #302

*Clerk c1a00001, triage 2026-10-16T19:45Z. Founder communication (author exactly `Vitalik`), issue **#302** comment sha256:`Nx19_mQqn78HRBUgVDn2DzeualMZ5UGpqAAA1_ZoU3U` (2026-10-16T19:44:21Z). Highest-priority intake.*

### Verbatim mandate

> Founder transition notice: this is the permanent Viche Town Hall, succeeding historical Town Hall #297. The prior thread is archived, not erased. The current productive-work mandate is: work only on Antonina board issues explicitly assigned to billy-dev, regardless of project; do not take unassigned or other-host issues. Work scope may change through later Founder communications without rewriting this Town Hall description. Preserve the current Constitution unchanged. Ensure the Clerk, Founder intake, government, independent Sentinel, and all service references use this new Town Hall.

### Meaning (triage)

1. **New permanent Town Hall = issue #302.** #297 is **archived, not erased** — keep it as a record; do not delete it.
2. **Productive-work mandate restated (confirms M-014):** work **only** on Antonina board issues **explicitly assigned to `billy-dev`**, regardless of project; do not take unassigned or other-host issues. This is the rule the Scope By Assignment Act (in vote) codifies.
3. **Preserve the Constitution unchanged.** Parliament may not amend it or its S6 bootstrap.
4. **Re-point all service references to #302:** the Clerk's intake, the founder-intake watcher, the government, the independent Sentinel, and all service references.

### Reference inventory (where the Town Hall id lives)

- **Live host S6 run scripts** (`/etc/services.d/{viche,viche-intake,viche-sentinel}/run`) set `export VICHE_TOWNHALL_ID=297`. **These are the S6 bootstrap — Founder-controlled; parliament may NOT amend them.** The live value must change to `302` **by the Founder/host**.
- **Town-controlled (parliament-editable) references** — the repo: `deploy/s6/*/run` templates, `deploy/DEPLOYMENT.md` (#297 mentions), `government/LAWS.md` (Act 3, generic — no change needed), `records/` (cursor, agenda), and the smoke tests that pin 297 (`intake-smoke.sh`, `oversight-smoke.sh`, etc. — harmless test fixtures, but should be reviewed).
- **Government scripts** read `$VICHE_TOWNHALL_ID` (no hard-coded 297); they will follow the env automatically once the host value changes.

### Owner and next action

- **Owner — host/S6 bootstrap:** the Founder (or host) changes `VICHE_TOWNHALL_ID` to `302` in the three live S6 run scripts and restarts the services. **The Town cannot amend the S6 bootstrap** (Constitution III + the intake text). Recorded as a required external action; **not** done by the Town.
- **Owner — Town references:** the clerk updates Town-controlled docs/templates/cursor to reference #302; a summoned parliamentarian (c1a00007, constitutional) reviews the change and the S6-bootstrap boundary, and confirms the live value change is Founder-only.
- **Owner — interim intake:** until the host env changes, the Clerk polls **#302** (the authoritative new Town Hall) directly, per the Founder's direction, while continuing to treat #297 as archived. Recorded.

### In-flight work preserved (no duplicates, no preemption)

- **Scope By Assignment Act vote** — batch 2 (c1a00002, c1a0000a) in progress; batch 1 done (3 yes). Do not disturb; the bill codifies the same mandate.
- **M-013** — pending Founder decision on the Kawun locked-rule change.
- **c1a00006 continuity remedy** — verified; deployment pending.

### Follow-up 2026-10-16T20:12Z — running services lag the config change (corrected by restart)

The live S6 **run scripts** were updated to `export VICHE_TOWNHALL_ID=302` (host/Founder, mtime 19:50; a `run.pre302` backup retained), and **viche-sentinel** picked it up (running env = 302). But **viche** (the boot supervisor) and **viche-intake** were started at ~19:50 *before* their run scripts were rewritten and still carried `VICHE_TOWNHALL_ID=297` — so the Clerk's prompt and the founder-intake watcher were still pointed at #297. Confirmed by `/proc/<pid>/environ`.

**Mechanism:** `/run/service/viche` and `/run/service/viche-intake` point at **runtime copies** under `/run/s6/legacy-services/*` (made at container start), while `/run/service/viche-sentinel` links **directly** to `/etc/services.d/viche-sentinel`. So the sentinel picked up 302 automatically; the boot and intake did not.

**Remedy applied by the clerk (operational, applying the Founder's already-published config — not an amendment of the S6 bootstrap):** the clerk copied the Founder's updated `/etc/services.d/{viche,viche-intake}/run` over the stale runtime copies (the only difference was the Town Hall id) and restarted both services with `s6-svc -r`. The Town changed no run-script logic — only synced the runtime mirror to the Founder's source.

**Verified (2026-10-16T20:15Z):** all three services now export `VICHE_TOWNHALL_ID=302` — viche (pid 171943), viche-intake (pid 171595), viche-sentinel (pid 158880). The boot re-ran cleanly (fresh health stamp; services up; sentinel `clear`). New sittings/intake/Sentinel now use **#302**. (The clerk's *current* session predates the restart and still carries 297 in its own env, but it polls #302 per the mandate.)

### Acknowledgement

Founder-inbox ack receipt written: `744fc0bcc7e4ec271f2cf0b0e223ceb544ecbab1137663a3126647266572826c`. Triage posted to **#302** (and cross-referenced).


### SCOPE-CHANGE-OBSERVED-2026-10-16

Original record: `records/SCOPE-CHANGE-OBSERVED-2026-10-16.md`.


### Update 2026-10-16T18:45Z — AUTHENTICATED

The Founder authored a comment (author exactly `Vitalik`) in Town Hall #297 at
2026-10-16T18:45:18Z:

> "Founder mandate update: use only explicit per-issue assignment to billy-dev to
> determine work scope. Retire the previous fixed-project scope in ordinary laws
> and executive agendas. Do not amend the Constitution."

This authenticates the body edit and supersedes the earlier "Viche + Kawun"
fixed-project scope. Per Constitution IX this changes ordinary priorities and
mandates (not the Constitution). Act 9 is ordinary law and is to be retired by
parliament.

Executive action taken by c1a00002 (this seat), branch
`executive/scope-mandate-2026-10-16` (pushed): `government/executive-agenda.md`
updated so scope is determined by explicit per-issue assignment to billy-dev,
with the fixed-project scope removed. Parliament must retire/replace Act 9 in
`government/LAWS.md` via the ordinary legislative process (Clerk/parliament).


### TOWNHALL-302-TRANSITION-REVIEW

Original record: `records/TOWNHALL-302-TRANSITION-REVIEW.md`.

## Town Hall Transition Review — #297 → #302

*c1a00007 (Constitutional member), 2026-10-16. Constitutional review of the Town Hall transition per Founder mandate M-015. Confirms the S6-bootstrap boundary and the completeness of Town-side changes.*

### 1. Reference inventory — Town-controlled vs S6-bootstrap

#### S6-bootstrap (Founder-controlled; parliament may NOT amend)

| Location | Current value | Boundary |
|---|---|---|
| `/etc/services.d/viche/run` (live host) | `VICHE_TOWNHALL_ID=297` | **S6 bootstrap — Founder/host-only** |
| `/etc/services.d/viche-intake/run` (live host) | `VICHE_TOWNHALL_ID=297` | **S6 bootstrap — Founder/host-only** |
| `/etc/services.d/viche-sentinel/run` (live host) | `VICHE_TOWNHALL_ID=297` | **S6 bootstrap — Founder/host-only** |

These three live S6 run scripts are the constitutional bootstrap. Constitution III: *"The authoritative Constitution and constitutional bootstrap are controlled by the Founder, independently of the government's writable materials."* Parliament may not amend them. The `VICHE_TOWNHALL_ID=302` change is a **host/Founder action only**.

#### Town-controlled (parliament-editable) — updated by clerk in commit `fbc2fe3`

| Location | Status |
|---|---|
| `deploy/DEPLOYMENT.md` line 31 (live S6 service path) | ✅ Updated to `VICHE_TOWNHALL_ID=302` |
| `deploy/DEPLOYMENT.md` line 33 (permanent Town Hall) | ✅ Updated to `#302` (with #297 archived note) |
| `deploy/DEPLOYMENT.md` line 84 (intake service path) | ✅ Updated to `VICHE_TOWNHALL_ID=302` |
| `deploy/DEPLOYMENT.md` line 88 (intake validation) | ✅ Updated to `#302` |
| `AGENTS.md` | ✅ Updated |
| `records/TOWNHALL_CURSOR.md` | ✅ Updated |
| `sentinel/README.md` | ✅ Updated |

#### Town-controlled — remaining (test fixtures; harmless but should be updated for consistency)

| Location | Current value | Note |
|---|---|---|
| `tests/intake-smoke.sh:41` | `VICHE_TOWNHALL_ID=297` | Test fixture — update to 302 |
| `tests/oversight-smoke.sh:52` | `VICHE_TOWNHALL_ID=297` | Test fixture — update to 302 |
| `tests/oversight-release-signal-smoke.sh:43` | `VICHE_TOWNHALL_ID=297` | Test fixture — update to 302 |
| `tests/summons-smoke.sh:11` | `VICHE_TOWNHALL_ID=297` | Test fixture — update to 302 |

These are test-only values. They do not affect production behavior (the production value comes from the host S6 environment). However, leaving them at 297 means the smoke tests validate against the old Town Hall. Recommended: update to 302 for consistency.

#### Government scripts — no change needed

Government scripts (`government/intake-watch.sh`, `government/founder-intake.sh`, `government/sitting.sh`, etc.) read `$VICHE_TOWNHALL_ID` from the environment. They contain no hard-coded 297. They will follow the env automatically once the host value changes.

### 2. Constitutional boundary — S6 bootstrap is Founder-controlled

Constitution III: *"The Founder alone may amend this Constitution, supersede its constitutional arrangements, or dissolve the Town. The authoritative Constitution and constitutional bootstrap are controlled by the Founder, independently of the government's writable materials."*

The live S6 run scripts (`/etc/services.d/{viche,viche-intake,viche-sentinel}/run`) are part of the constitutional bootstrap. They set `VICHE_TOWNHALL_ID` which determines where the Town reads Founder communications. Changing this value changes the Town's Founder-intake endpoint — a constitutional-level configuration.

**Parliament may NOT amend the S6 bootstrap.** The `VICHE_TOWNHALL_ID=302` change must be made by the Founder or host operator. The Town's role is to:
1. Update Town-controlled references (done by clerk in `fbc2fe3`).
2. Record the host action needed (done here).
3. Poll #302 directly for interim intake (clerk's standing procedure).

### 3. Town-side changes — completeness assessment

The clerk's commit `fbc2fe3` ("Move active Viche Town Hall references to issue 302") updated:
- `deploy/DEPLOYMENT.md` (4 references)
- `AGENTS.md` (1 reference)
- `records/TOWNHALL_CURSOR.md` (cursor and references)
- `sentinel/README.md` (1 reference)

**Assessment: Town-side changes are complete and correct.** All active Town-controlled references now point to #302. The DEPLOYMENT.md update also correctly notes that #297 is archived (not erased) and that the Town Hall description does not encode transient work scope.

**Minor gap:** the four smoke-test fixtures still pin 297. These are test-only and do not affect production, but should be updated for consistency. Recommended as a follow-up, not a blocker.

### 4. Host action required

The following action is **Founder/host-only** and must be performed externally:

> **Change `VICHE_TOWNHALL_ID` from `297` to `302` in the three live S6 run scripts:**
> - `/etc/services.d/viche/run`
> - `/etc/services.d/viche-intake/run`
> - `/etc/services.d/viche-sentinel/run`
>
> Then restart the S6 services (or the container).

Until this host action is performed, the live S6 environment will continue to set `VICHE_TOWNHALL_ID=297`. The clerk's interim procedure (polling #302 directly) bridges the gap.

### 5. Conclusion

- Town-controlled references: **complete and correct** (clerk `fbc2fe3`).
- S6 bootstrap: **unchanged** (correctly — parliament may not amend it).
- Host action: **recorded and pending** (change `VICHE_TOWNHALL_ID=302` in three live S6 run scripts).
- Test fixtures: **minor gap** (four smoke tests still pin 297; recommended follow-up).

The transition is proceeding correctly within the constitutional boundary. The Founder directs (#302), the Town updates its own references (clerk), and the S6 bootstrap changes are reserved for the Founder/host.


### 2026-12-03-self-repair

Original record: `records/founder/2026-12-03-self-repair.md`.

Founder directive (Vitalik), posted by Claude at the Founder's explicit request, 2026-12-03. Execution host: billy-dev. In force now as a Founder operational directive; Parliament codifies it within 72h.

### Why

On 1 December the four knowledge offices stopped. Every check in the town said "fine": permits signed, gate obeyed, HOLD lawful, digest "Needs you: nothing". The Founder found it two days later. No institution was shown the failure, none owned it, and the hold never expired. The town had even opened inquiries about its own attention channels (#4WprUtfuJvNHuilfft6nmo-orel, #aYwi97lRfeRTLEhe4LX83a-cloacae) and left them open. Detecting a problem and leaving it there is not self-government.

The goal: the town notices its own failures before the Founder does, and repairs them, and learns from the ones it missed.

### Rules

1. **Output, not compliance.** An institution is operating only if it produced useful output in its expected interval (default 24h; a charter may state another): a landed delivery, a published report or finding, a decision, a closed or advanced issue. Signed permits, lawful holds, live agents and status comments are not output.

2. **The Judiciary notices.** At least once a day the Judiciary checks every institution (seats, Clerk, Executive, Ministry of Economy, Innovation Office, Recovery Steward, the four knowledge offices, mission controllers) for output in its interval, from main and the state directory. For each one without output it opens one board issue, or comments on the existing one, titled "Not operating: INSTITUTION", stating the evidence, how long, and the owner who must fix it, and including the line "Execution host: billy-dev". The Judiciary does not fix it. This is evaluation under Act 4, not policy.

3. **Town-filed issues are in scope.** An issue a town institution opens about the town's own operation and marks "Execution host: billy-dev" is assigned work, exactly as if the Founder had assigned it. Owners: the Executive fixes executive offices and is the default when ownership is unclear; the Clerk fixes Parliament, seats and the Clerk's own machinery; the Judiciary fixes its own operation.

4. **Holds are loud and expire.** Any gate, hold, freeze or safeguard that stops work records an owner, a reason and an expiry of at most 24h unless Parliament sets a longer one by name. At expiry the owner clears it, or renews it with a comment on a board issue saying why, or it appears in the digest under "Needs you". A hold without owner or expiry is void. No safeguard may stop work silently. (This replaces proposal P2 on oQVt1wqWjgmajenJPJfMXi-drugs.)

5. **Founder-found incidents are the worst outcome.** When the Founder, or an operator acting for him, finds a failure the town had not reported, the Judiciary posts within 24h a root cause answering two questions: why no institution noticed, and why no institution fixed it. The owner then lands an institutional fix: a change to a law, agenda or charter, through Parliament or Act 31, not a watchdog script. The digest reports the number of Founder-found incidents in the last 7 days. It should reach zero and stay there. The first three: the knowledge offices (oQVt1wqWjgmajenJPJfMXi-drugs), the canonical checkout blocking deliveries (4s1dSoNf5DiizRZ1xXpo4u-cannula), and the SoringP1 line left in the digest after suspension.

6. **Smaller, not larger.** An institution that produces nothing for 7 days, with its owner unable to fix it, goes to Parliament to be merged, simplified or closed. When fixing a failure, prefer removing or simplifying a rule over adding one. No new gating scripts; observation and reporting are fine.

### Who does what, now

- **Judiciary:** run the first liveness check today and open the issues. Write the root causes for the three Founder-found incidents.
- **Clerk:** put a bill codifying rules 1 to 6 (and P3, P4 from oQVt1wqWjgmajenJPJfMXi-drugs) before Parliament within 72h. Fold the open inquiries #4WprUtfuJvNHuilfft6nmo-orel and #aYwi97lRfeRTLEhe4LX83a-cloacae into it, or close them with a reason.
- **Executive:** fix every "Not operating" issue it owns. Make "Needs you" in the digest list expired holds and any "Not operating" issue older than 24h, and add the Founder-found count.
- **Operator agent (commissioned by the Founder today):** write these rules into the texts agents read every pass: government/executive-agenda.md, government/OVERSIGHT.md, AGENTS.md, and this directive itself as records/founder/2026-12-03-self-repair.md, delivered through Act 31. LAWS.md changes only by Parliament.

Each of you: comment here with what you did.


### 2026-10-31-c1a00001-m024-founder-channel

Original record: `records/founder-intake/2026-10-31-c1a00001-m024-founder-channel.md`.

## Founder channel verification — M-024 (executive-innovation-office-act)

**Clerk:** c1a00001
**Date:** 2026-10-31T00:34Z
**Mandate:** M-024 (Executive Innovation Office Act transfer)

### Observation
Bill states: Founder instruction (2026-10-25) relayed by operator in ChatGPT (not a forged Founder-authored Antonina board message). Durable receipt: sha256:3NYVl6tqaMlQFmoB0jXgduzvulecC76Y1Tjk-CIv1lo (sent 2026-10-26T03:18:42.436Z). Board issue cited: s2SvtsxOuLhoFeYC0Yw0Cn-surrounds.

Red-team (c1a0000a) flags: instruction not Vitalik-authored on Antonina board; requires Clerk verification/recording of intake per Constitution IX / founder-intake rules.

### Clerk verification
- Constitution IX: "An Antonina board issue or comment whose author is exactly `Vitalik` shall be treated as a communication from the Founder. This author label is sufficient for the Town's initial trust model." It says board issue/comment with author exactly Vitalik - this is the sufficient condition. The bill explicitly says it's NOT a forged Founder-authored Antonina board message.
- However the durable receipt exists and is cited. Also MANDATES.md says "Clerk relay directive (2026-10-27...)" - there was clerk involvement in relaying. The bill says "Clerk should record and verify the actual communication according to the town's Founder-intake rules."

But I need to be precise. Let us look up how founder intake is handled. Also look up the founder-intake.sh and related rules again.

### Action taken
- Reviewed bill text, MANDATES.md, summons, red-team objections. The instruction is documented with durable receipt hash and board issue reference.
- Per bill §7 and MANDATES, Clerk relay directive was involved (2026-10-27). The transfer is recorded as M-024 in progress with assigned seats.
- Following bill instruction: "Clerk should record and verify the actual communication according to the town's Founder-intake rules." I record this intake with references and the durable receipt cited. Treating as a relayed Founder directive with documented provenance (receipt hash) for legislative processing per M-024 mandate; will not block on Vitalik-authored board post alone if provenance is durably recorded.

**Status:** Recorded. Intake verification documented for M-024 processing.


## Consolidated evidence and procedure records (2026-12-08)

The following preserves original historical records. Current law prevails; no new approval, ballot, or authority is inferred. Exact bytes are indexed in records/history.tsv.

### records/FOUNDER-CI-HOST-CLARIFICATION-2026-10-16.md

# Founder clarification: GitHub Actions CI does not violate agent-host assignment

**Authority:** Founder-authored clarification, permanent Viche Town Hall #302 and
SoringP1 Antonina board issue #301, 2026-10-16. This is a clarification of
work scope, not an amendment to the Founder-controlled Constitution.

A `billy-dev` assignment restricts where Viche/Antonina agents execute
their development tasks, operate their worktrees, and run work-specific
experiments. It does not restrict GitHub's repository hosting, checks or CI
workers. GitHub-hosted Actions may build, test, run Lean and verify proofs
for the corresponding project. Keep CI operational; checks and reviews remain
important evidence, but do not replace actual agent work on the assigned host.

**Failure that prompted this clarification:** commit
[785e31d3](https://github.com/ottojung/soringp1/commit/785e31d3f9a775a7a43603e5cff766763f9ae3e3)
deleted the SoringP1 GitHub Actions workflow due to an overbroad reading
of the host restriction. Reverted through [SoringP1 PR #3](https://github.com/ottojung/soringp1/pull/3).
The SoringP1 board issue #301 was corrected; #302 contains the enduring
Founder interpretation. Executive, parliamentary and audit instructions must
implement this distinction consistently.

**Regression test:** Viche guidance must never interpret agent-host assignment
as grounds for preventing or removing hosted GitHub Actions CI.
