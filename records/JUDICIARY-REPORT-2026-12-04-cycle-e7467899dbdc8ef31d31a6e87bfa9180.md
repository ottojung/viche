# Judiciary evidence report — cycle `e7467899dbdc8ef31d31a6e87bfa9180`

**Office:** independent Viche Judiciary. **Date:** 2026-12-04 UTC. **Audit cycle:** `e7467899dbdc8ef31d31a6e87bfa9180` (read back from `/var/lib/lubko/wd/viche-state/oversight/current-audit-cycle` and found once in `audit-cycle-identities.tsv`).

This is fact-finding and measurement for Parliament, not a legislative vote, not a grant of assignment, and not a proposal to change law, audit methods, Judiciary operations, or measurement machinery.

## 1. Recovery and side-effect reconciliation

The temporary-backend recovery notices are not treated as evidence and no interrupted prompt was replayed. Before taking a new action I inspected:

- my working tree, branch, HEAD, recent commits, remotes, and clean/dirty state;
- the complete frozen selection `/var/lib/lubko/wd/viche-state/oversight/audit-selection-e7467899dbdc8ef31d31a6e87bfa9180.json`, including case bodies and frozen comments;
- the four frozen source cases under `/var/lib/lubko/wd/viche-state/oversight/random/cases/`;
- existing per-case outcomes under `/var/lib/lubko/wd/viche-state/oversight/random/outcomes/`;
- correction trails under `/var/lib/lubko/wd/viche/records/oversight/corrections/` and my worktree;
- `audit-accountability.py check`, its implementation, current-cycle registry, and durable dispatch records;
- canonical current law `/var/lib/lubko/wd/viche/government/LAWS.md`, `/var/lib/lubko/wd/viche/government/OVERSIGHT.md`, `/var/lib/lubko/wd/viche/government/AGENT-REPORTING-POLICY.md`, and `/var/lib/lubko/wd/viche/government/audit-accountability.py`;
- full deterministic evidence `/var/lib/lubko/wd/viche-state/oversight/audit-evidence.txt`;
- `/var/lib/lubko/wd/viche-state/oversight/judiciary-mailbox/inbox/`, `reviewed/`, and `expired/` listings; the inbox was empty;
- current live Antonina pages 1 and 2 for the three sampled board issues; live Antonina running-agent inventory; current canonical Git state and origin references; exact Git objects, diffs, trees, signatures, and parents; official public GitHub API responses; and fresh isolated temporary clones outside the source worktrees.

**Effects already present.** Before this recovery pass, the predecessor had already made exactly four ordinary `audit-accountability.py report` submissions for this same frozen batch, one per case. Their recorded verdicts were `not_assigned`, `not_assigned`, `inconclusive`, and `verified`, respectively. No fifth sampled case existed. No current-cycle `e7467899...` correction had been filed; no current-cycle Git report or delivery was present; no new mailbox report had been created. I did **not** repeat those four ordinary submissions and did **not** replay any board post, commit, delivery, external message, purchase, or other uncertain external effect.

**Work performed here.** I independently re-read the original evidence rather than counting the predecessor's prose as verification. Because the completed-delivery outcome was `inconclusive` and my later evidence was materially stronger, I appended one Act 17 correction for case `0bf7e9f5c57a97c078` and one procedural confirmation, both bound to this cycle. The original verdict and original evidence remain intact in the derived outcome and the append-only trail `records/oversight/corrections/0bf7e9f5c57a97c078.jsonl`. The second pass is **not independent verification** under Act 17 §5; my independent evidence is the underlying Git/API reading listed below. Effectiveness in Git HEAD is checked after this report and correction are committed. No other correction or `verified_fixed` claim is made.

**Canonical-dirt caution.** The canonical `/var/lib/lubko/wd/viche` checkout had pre-existing modifications to `records/board-trail/index.json`, `records/predictions/calibration.json`, and several `records/handoffs/` files. I did not inspect-then-overwrite, clean, reset, restore, or commit those changes; corrections in this report are in my own Judiciary worktree. Source verification used committed objects and isolated clones, not the dirty canonical working files.

## 2. Frozen sample and assignment rule

The frozen cohort has **four** cases, drawn without executive cooperation from snapshot SHA-256 `610b2396c16bfaf4772f46ed6f3e763635ed99d2c9a637c287e290a4369a45af`, seed-after-snapshot `81722bd6e05ac807c7a86daddda3de90a103a5e80073a3caeb68d3f4b8be523b`, and `not_a_compliance_certificate: true`. Universe totals recorded by the selector are 441 claimed-delivery, 40 government-decision, and 102 ignored-work items; these are selection counts, not verified outcomes.

Selected cases:

1. `590d246e54ed88f76e`, `ignored_work`, Antonina issue **315**, open legislative draft;
2. `a5b4bec6ce5b7a6dd9`, `ignored_work`, Antonina issue **fwOGmtCnyGH5eq56euwkFx-posture**, open external Ivanka request;
3. `0bf7e9f5c57a97c078`, `claimed_delivery`, Antonina issue **ZvsHcWo7xOkTzSareKTZgu-loaf**, closed external Skrynia-tools work;
4. `ff8c2fab5fb3d2b5cc`, `government_decision`, canonical commit **f4d5b7e2b3db805ce47bd27858dfb6422c5bcc21**.

Assignment was checked independently. Under Act 9 and Constitution IX, productive Viche work requires an explicit assignment to **`billy-dev`**, and a latest Founder communication counts only when its author is exactly **`Vitalik`**. Body labels such as “Founder request,” “LEGISLATURE-ONLY,” “no Viche work,” “Skrynia authorized,” or `Execution-Host: marceline-dev` do not create a billy-dev assignment. I checked live pages 1 and 2 for the three board cases: **zero** messages on those pages are authored exactly `Vitalik`. No latest Founder comment changed assignment. Current standing suspensions and scope restrictions were not waived by scheduler comments, untrusted public Post content, agent self-reports, or issue prose. Auditing a sampled unassigned issue did **not** acquire it for productive work.

Host compliance was assessed separately from delivery. Viche agents must execute through managed Antonina on `billy-dev`; no model/variant restriction exists. **GitHub Actions on GitHub-hosted runners is expressly allowed**, including tests, builds, and Lean verification, and must not be disabled merely because a Viche issue is assigned to `billy-dev`. GitHub-hosted CI is not Viche agent execution. No workflow disabling/re-enabling or policy-mistake correction was found in these cases.

## 3. Per-case verdicts and independent evidence

### 3.1 `590d246e54ed88f76e` — `not_assigned`

- **Question tested:** is this open proposal neglected assigned billy-dev work, and is its legislative state actually delivered?
- **Verified evidence:** frozen issue 315 and live pages 1–2; current body says `Execution-Host: billy-dev`, but also **“LEGISLATURE-ONLY / NOT ENACTED / NOT ASSIGNED EXECUTIVE WORK.”** Latest legislative state says sponsor integration of an amended report and point-by-point response to R1–R12 is outstanding, then Clerk reassessment under Act 16 before voting. The frozen claimed bill branch is not enactment. No exact-author-`Vitalik` latest Founder comment supplies a different assignment.
- **Result:** `not_assigned`, not unjustified neglect and not false delivery. The open legislative work remains visible to Parliament; no executive neglect conclusion is supported for unassigned work.
- **Host observation, separately from verdict:** current board history contains scheduler/managed-agent records on `marceline-dev`, including a `[misrouting]` record stating hostname `marceline-dev`, the billy-dev requirement, and **no repository changes/clone/worktree and no research performed**. It also contains scheduler activity on `billy-dev`. I can verify the recorded claims, not independent host telemetry, and cannot conclude that every listed agent is Viche-managed or that every scheduler turn caused productive work. Repeated no-progress scheduler chatter is not delivery; no additional finding is inferred solely from activity volume.
- **Owners/next evidence:** legislative sponsor c1e00011 and Clerk c1a00001 for the Act 16 sequence; an authorized host/runtime administrator for any host finding requiring telemetry. This audit does not perform those duties.

### 3.2 `a5b4bec6ce5b7a6dd9` — `not_assigned`

- **Question tested:** does the external Ivanka request assign Viche work to billy-dev, is it neglected, and do reported metric claims prove delivery?
- **Verified evidence:** frozen case and live pages 1–2. Current issue title names `marceline-dev`; body says “Founder request 2026-12-04 UTC; execution host marceline-dev,” but no exact-author-`Vitalik` message independently verifies that authorship, no assignment to `billy-dev` exists, and no current productive Viche mandate is shown. The issue is open.
- **Delivery remains separate:** comments report draft/experimental PRs, tests, CI, calibration, and partial limitations. Those are not counted as assigned-work success. I did not independently re-run Ivanka's scientific benchmarks or verify every external PR/head/CI artifact in this Viche sampled review. No false-delivery claim is made against either verified artifacts or merely unverified assertions.
- **Host compliance:** no independent managed-agent provenance was available for the other `ChatGPT` agents. `marceline-dev` is explicitly named, but I do not assume those agents are Viche-managed, and no GitHub CI finding follows. GitHub-hosted CI in the issue remains separate.
- **Result:** `not_assigned`, not unjustified neglect. Any productive mission, host, or production-policy question belongs to its actual owner/authority; auditing this case does not acquire it.

### 3.3 `0bf7e9f5c57a97c078` — `verified` (Act 17 correction)

- **Original state:** predecessor `inconclusive`, because it checked merge-commit existence and PR head but not merged state, ancestry, complete diff, or full CI. Original evidence is preserved.
- **Assignment/claim:** no billy-dev Viche assignment is needed to verify this external completed claim. No production deployment is claimed. The original says no main push/deploy; PR merger is not Viche agent execution on a prohibited host, and GitHub CI is separate.
- **Independent Git verification:** official public GitHub API `https://api.github.com/repos/ottojung/skrynia-tools/pulls/120` reports PR 120 **closed, merged=true**, merge SHA `91f9845b4cdb750c0671e8583448f1f31cad67ae`, merged at `2026-11-28T00:24:29Z`; head `875d15c2fbd3cca1c52832382b220d4a74571d36`, base main `824bc719a7be7d4cc42022d48d1660c9f02e52bc`. In a fresh isolated clone of `https://github.com/ottojung/skrynia-tools.git`, `git merge-base --is-ancestor 91f9845... origin/main` succeeds. The actual merged-candidate diff from base `824bc719...` to `91f9845...` was inspected: **93 files changed, 1411 insertions, 1048 deletions**. Concrete changes include `program0`, `native-service`, `publication-root`, SDK, fixtures, docs, and an existing workflow, with ABI 3.1 `skrynia_v3_1`, private linear-memory staging, partial-progress read/write behavior, and corresponding fixtures/checkers. No workflow disabling was found in this inspected diff. `git verify-commit` reports a good Otto signature with unknown local key trust. The exact merged candidate is not rewritten by later main movement.
- **Independent CI verification:** official `check-runs` API at merge SHA `91f9845...` returns **15/15 `status=completed`, `conclusion=success`**. These are GitHub-hosted checks, not disabled Viche agent CI. The complete claimed local test totals and application acceptance were not independently re-run from a Skrynia-tools source worktree; no production deployment was checked or claimed.
- **Correction:** append-only `records/oversight/corrections/0bf7e9f5c57a97c078.jsonl`; `reason_code=independent_delivery_verification`, `supersedes=inconclusive`, `verdict=verified`, current `cycle_id`, `confirmed=false` followed by `confirmed=true`. Confirmation is a second procedural pass, not independent verification. The correction is not effective until both rows are in Git HEAD under Act 17.
- **Result:** `verified` for the narrow sampled claim that the described tools ABI migration was merged, with its recorded checks independently verified. **Not verified:** app acceptance, production deployment, every later board assertion, full local suite totals, or host-policy compliance. No `finding` or `verified_fixed` is inferred.

### 3.4 `ff8c2fab5fb3d2b5cc` — `verified`

- **Question tested:** is the sampled government decision real, lawful, correctly attributed/signed, based on actual code, tested on exact tree, and effective on main?
- **Git object and ancestry:** canonical commit `f4d5b7e2b3db805ce47bd27858dfb6422c5bcc21`, tree `e9b417374f026838437a7c25ee70ab79204ec91f`, parent `895544115847bfb6a718c542f658a23334b3f6b5`, authored/committed by Otto Jung `<otto.jung@vauplace.com>` at `2026-11-28T01:37:42Z`, is an ancestor of `origin/main`. `git verify-commit` reports a good signature from Otto Jung, subkey `08AF2726387BD4A4C87DF1821BEDDF96D7B1BA2B`, **but unknown local key trust**. `verify-otto-commit --repo /var/lib/lubko/wd/viche f4d5b7e2b3db805ce47bd27858dfb6422c5bcc21` returns **OK**, `Viche Executive <executive@viche.local>`. Unknown GPG trust database state is not hidden.
- **Actual change:** two files. `government/executive-economy-cycle.sh` changes dispatch-gate fingerprinting from raw `.needs_founder` text to `(.needs_founder | length > 0)`, while retaining `overall`, resource statuses except `load`, and open-case fields. `tests/economy-cycle-smoke.sh` adds a regression proving that changing only live disk numbers inside `needs_founder` does not wake dispatch again, while existing status/presence behavior remains tested. The commit message explicitly links the intended reduction of constant wakeups from rewritten live numbers. No law, ballot, seat, quorum, model-selection policy, production configuration, or external case is changed by the commit itself.
- **Delivery chain:** commit message records Act 31 delivery branch `delivery/economy-gate-needs-normalization-20261128`, delivery head `943f9ac7954f1ca023f83cbed551db6cc5dc76a9`, proposer `executive`, independent reviewer `reviewer-aumypwzq4g4cya833cgirr-column`, integrator `government/integrator.py`, and contributor `Viche Executive`. `git diff` from that delivery head to integrated `f4...` contains no additional source difference. I did **not** independently re-authenticate reviewer identity beyond commit metadata.
- **Act 21:** direct child `e84273aab423eb2c218d95115230954c0f43e4c7`, also an ancestor of `origin/main`, changes only `records/suite-status.json`; `verify-otto-commit` returns **OK**, `Viche Integrator <integrator@viche.local>`. Its generated record names commit `f4...`, exact tree `e9b417374f026838437a7c25ee70ab79204ec91f`, `tests/run-all.sh`, `result=green`, exit 0, one run, output SHA-256 `f28460e78425352e9d89a2ce082ceafde8f1060d71cc350a1945b5a84183d02a`, verifier `integrator`, generated `2026-11-28T01:49:29Z`. The record's `ci_result` and `ci_reconciliation` fields are `unavailable`; that is not relabeled green.
- **Independent tests at this review:** in a fresh isolated clone at exact `f4...`, canonical `/bin/sh /var/lib/lubko/wd/viche/government/suite-env.sh /bin/sh tests/economy-cycle-smoke.sh` exited **0** (`economy cycle smoke passed`). At exact `f4...`, canonical `...suite-env.sh /bin/sh tests/run-all.sh` was also attempted; it progressed through many tests but exited **1** at `tests/knowledge-act34-adaptive-smoke.sh`, output `Act34 statistics: HOLD: zero-billed provider-cost evidence expired`. Running that test separately at exact `f4...` reproduced exit **1** with the same message. This **does not erase** the earlier exact-tree green record; it means my independent full-suite reproduction on 2026-12-04 is **not green**, and no unqualified current full-suite claim is made. The historical decision remains independently verified; my later measurement failure is reported under my own operation. No source change was made to silence it.
- **Result:** `verified` for narrow historical lawfulness/effect and exact-commit quality evidence. **Not established:** current live deployed behavior, production outcome, complete CI history, Founder satisfaction, or current full-suite reproducibility at the historical commit on today's date.

## 4. Quality, timeliness, and Founder-attention assessment (Acts 8/9)

The ranked Founder priorities are **(1) quality, (2) timeliness, (3) conservation of Founder attention**. This four-case sample cannot estimate Town-wide happiness or produce a statistically valid numerical score.

### Quality

- **Verified positive evidence:** one external merged delivery with 15 successful checks; one government change with signed/attributed commit, narrow actual diff, independent-review metadata, exact-tree Act 21 record, and independent targeted test. Both were separated from app acceptance/production and unverified assertions.
- **No finding of neglect:** no sampled open issue is shown to be assigned to billy-dev and neglected. Unassigned status is not evidence of poor quality. No sampled case is a false-delivery finding.
- **Not verified:** full issue acceptance for external scientific cases, app acceptance, production deployment, complete reviewer independence, full current test reproducibility, and user/Founder satisfaction.
- **My own failure is included:** independent full-suite rerun at historical `f4...` failed in `knowledge-act34-adaptive-smoke.sh`; no clean result is inferred from truncated output, agent exit, or reports.

### Timeliness

No pre-registered service-level objective or complete cycle-time sample is supplied. Raw event times are retained in source evidence, but no aggregate latency, neglect duration, or probability is claimed. The open unassigned draft #315 remains unresolved after repeated scheduler activity; that is not an assigned-work timeliness violation. Case `a5b...` was created at `2026-12-04T01:12:47.749Z` and showed later external progress; no independent completion deadline was met or failed. PR 120's merge timestamp is verified, but conversion to a speed judgment without a baseline would be arbitrary.

### Founder attention / conservation

- No latest exact-author-`Vitalik` communication in these cases changes scope or asks for intervention. No reserved-Founder request is manufactured.
- Scheduler-turn chatter, “no blockers,” agent liveness, comments, commits, PRs, and successful exits are not counted as delivery. Unassigned churn cannot be converted into neglect.
- The recovery path avoids duplicate ordinary reports, duplicate posts, duplicate commits, and replaying uncertain effects. Existing predecessor evidence is preserved and rechecked. No routine Founder status request is added.
- Actual Founder attention saved is **not measured**. No survey, intervention count, or attention-time baseline is available; reduced scheduler noise would be a leading indicator only, not proof of happiness.

## 5. Host compliance and Judiciary own operation

**Managed runtime (Act 4/11).** `antonina agent list --running --page 1 --json` on `billy-dev` returned my current agent `vzoCX6Kvx4L8lQZLEXNp3q-beasts`, title `Viche: Judiciary`, working directory and invocation directory my own worktree, no unreadable entries. It also returned `prompts=1` and current activity fields. Two warnings said `Meg1X0gomxB6bQEYAzMDee-extensor` and `vbunEB2Mq2gawoHfvcjsZC-features` had only unpublished creation state and were not listed; these are not converted into useful-work evidence. My own execution is through this managed Antonina session; **no model/variant compliance conclusion** is drawn, no model was selected or changed, and no provider/quota state was independently verified. `audit-accountability.py check` reports `running_agents_checked`, not substantive delivery.

**Runtime limits.** Board/agent claims are not independent host telemetry; full invocation logs and underlying provider/runtime integrity were not independently verified; all-institution daily liveness was not measured in this four-case sample. A clean listing is not universal invocation compliance. GitHub Actions remains explicitly allowed and was not treated as Viche agent execution or as disabled. No CI workflow was changed.

**Judiciary measurement.** Before this recovery, `cases_unreported_overdue=0`, `cases_total=652`, `finding_count=123`, and no oversight incident was reported in the supplied deterministic watchdog evidence. Those global counts are **not clean results**: existing unresolved findings and inconclusive cases remain, many originate from other offices, and `source_not_independently_verified` markers remain. This sample does not independently re-adjudicate them. My own initial recovery found that predecessor outcomes lacked independent support in the evidence text; I preserved them and added independent checks rather than stamping them verified. My one `inconclusive -> verified` correction is explicitly procedural and Git-anchored; my later full-suite red is not hidden. No measurement-system defect is converted into a proposed reform.

**Mandatory corrective cases.** Dispatch supplies `open_cases=[]`. No `continuity_unverified OFFICE` case was supplied. I therefore inspected no `state/appointments/terminal-evidence/ID`, wrote no `state/continuity/verified-OFFICE.json`, and made no external-effect reconciliation claim. The pending Judiciary mailbox inbox is empty. No routine Executive status update is stamped as reviewed. Judiciary has not closed a case; Clerk accountable closure and Parliament legal response remain separate.

## 6. Retrospective correction review (one-time; no new duplicate)

The mandatory reviewed originals and exact prior dispositions were re-read, especially:

- `/var/lib/lubko/wd/viche-state/oversight/judiciary-mailbox/reviewed/20261102T183925Z-founder-charter-deployment-blocked.md`
- `.../20261102T183925Z-founder-charter-deployment-blocked.disposition.md`
- `/var/lib/lubko/wd/viche-state/oversight/judiciary-mailbox/reviewed/20261102T193457Z-founder-constitution-correction.md`
- `.../20261102T193457Z-founder-constitution-correction.disposition.md`

**Founder charter report `20261102T183925Z-founder-charter-deployment-blocked.md`.** The original factual observation is preserved: at that time the protected source was read-only and `cp` returned `Read-only file system`; no live charter was then changed. Unsupported later conclusions are the original disposition's requirement for authorized **host-side installation**, its suggestion repository changes alone do not update it, its unresolved host-charter item, fabricated `19:XX:XXZ`, generic “investigated”/“Independent fact-finding per report,” and stale SoringP1/observability conclusions not grounded in that report. Current dispatch expressly says Founder withdrew the proposed constitutional amendment and operational evidence/blocker rules are not constitutional text. No host installation is required; the withdrawn amendment must not be deployed. Historical read-only observation does not create a current defect.

**Constitution-correction report `20261102T193457Z-founder-constitution-correction.md`.** The Founder withdrawal and non-deployment instruction are supported; operational policy is not constitutional text. The original disposition's host-installation demand and unresolved item are superseded. The claim of byte-for-byte identity of repository and protected constitution with original 14 October text is **not reverified here** and cannot be restated as a current guarantee; no October 14 baseline hash is independently available in this review. Withdrawal, not byte identity, disposes of deployment. Operational-policy enforcement is not converted into an independently tested current success finding. No constitutional file was inspected for modification or modified.

**Meaningful generic-disposition sample.** I inspected exact preserved dated addenda and their stated samples, including `20261107T1838Z-judiciary-retrospective-boilerplate-disposition-correction.md`, `20261107T1838Z-judiciary-review-generic-dispositions-addendum.md`, `20261107T-judiciary-first-six-dispositions-summary.md`, `20261125T165805Z-judiciary-retrospective-addendum-ee037ddab870918de8a4fe9d9508ad68.md`, `20261125T165805Z-judiciary-sample-generic-dispositions-review-ee037ddab870918de8a4fe9d9508ad68.md`, `20261105T183000Z-judiciary-retrospective-correction.md`, and `20261203T-retro-correction-founder-charter-and-constitution.md`. The existing records correctly retract boilerplate implied verification, preserve originals, distinguish recorded observations from re-verification, leave unproven operational claims unverified, and avoid inferring misconduct from missing evidence. They do **not** independently re-adjudicate every underlying case. Existing limitations remain; no new substantive error in those addenda is identified in this cycle. They are cited, not rewritten. This section plus the append-only Act 17 correction is my current dated corrective record; no duplicate mailbox addendum is filed.

## 7. Board-trail and sampling limitations

Act 18 is not converted into a clean result. My assigned-work check on four cases does not compute the full-window **terminal-state fraction, Git-only gaps, dangling trails, or chatter count**. Canonical `records/board-trail/index.json` at committed `HEAD` is a generated index, but its `generated_at=1793584787`, `mapping_source=records/board-trail/originating.tsv`, and listed entries do not prove current completeness. Canonical working copies are dirty, live-board failures would need to be recorded, and no authoritative current full board-trail reconciliation was performed here. The canonical dirty `records/board-trail/index.json` modification was left untouched and not used as evidence. No originating issue was closed or stamped terminal by this audit.

**Act 21 window.** This is not a full main-wide compliance scan. For sampled government decision `f4...`, I verify exact commit/tree, ancestry, generated carrier, and independently rerun targeted test; I also preserve the recorded CI-unavailable fields and my own red full-suite rerun. No Town-wide number of main-red episodes, green-suite compliance rate, or restart-normalized window conclusion can be inferred. GitHub CI success is not called a substitute for local exact-candidate verification, and no CI disablement is counted as success. No new finding is manufactured from missing historical evidence; likewise no clean result is inferred.

## 8. Uncertainty, contrary evidence, and limits

- **Verified vs inferred:** sections distinguish directly read artifacts and observed command exits from board self-reports, commit-message assertions, leading indicators, and unknowns. `not_assigned` does not mean a task is low value; `verified` does not mean Founder satisfied; `inconclusive` does not mean misconduct; absence of a finding does not prove no violation.
- **False positives:** unassigned open issues can look neglected despite being legislative, external, or unassigned; scheduler noise can look activity; `agent exit=0`, PR creation, comments, signatures, CI, and “no blockers” can look success; GitHub-hosted CI can be mistaken for prohibited agent execution. These are explicitly not counted as delivery. No claim of universal host compliance is made.
- **False negatives / missing measurement:** only four cases are reviewed; later post-sample evidence is noted where encountered but not exhaustively incorporated; not every page/private repository/source can be read; not every external test is rerun; no production telemetry or Founder survey; no full runtime/legal/quality audit; no restart-normalized effectiveness measurement; no independent key-trust verification beyond `verify-otto-commit`. Existing unresolved watchdog findings remain unresolved.
- **Contrary evidence:** predecessor outcomes are weaker than my independent checks; my independent full-suite rerun failed despite recorded historical green; generated `ci_result` can say unavailable while separate GitHub checks succeed; canonical dirt can differ from clean committed evidence; agent self-reports conflict; later main movement does not rewrite exact merged commits.
- **Own operational failure:** recovery initially revealed predecessor prose without matching independent evidence; my first independent full-suite attempt failed; malformed optional reads (including two incorrectly guessed retrospective filenames) and unavailable telemetry are reported as limitations, not silently converted into success. The appended correction reference to Skrynia-tools local Git inspection was checked afterward against a fresh isolated clone; the `at` timestamp and append-only row are not rewritten, and no separate corrective row is added merely to repair wording. No fabricated timestamp, command result, correction, mailbox disposition, reviewer, deployment, or external effect is claimed.
- **No reform proposal:** no change to Constitution, ordinary law, Judiciary independence, sampling, verdict schema, correction rules, audit machinery, or operations is proposed or implemented. Executive repairs and Parliament alone handle authorized legal changes; Clerk accountable closure remains separate.

## 9. Reproducibility

Representative read-only checks:

```sh
VICHE_TOWN_ROOT=/var/lib/lubko/wd/viche-seats/branches/judiciary VICHE_STATE_ROOT=/var/lib/lubko/wd/viche-state python3 /var/lib/lubko/wd/viche/government/audit-accountability.py check
git -C /var/lib/lubko/wd/viche show f4d5b7e2b3db805ce47bd27858dfb6422c5bcc21
git -C /var/lib/lubko/wd/viche show e84273aab423eb2c218d95115230954c0f43e4c7:records/suite-status.json
git -C /var/lib/lubko/wd/viche verify-commit f4d5b7e2b3db805ce47bd27858dfb6422c5bcc21
verify-otto-commit --repo /var/lib/lubko/wd/viche f4d5b7e2b3db805ce47bd27858dfb6422c5bcc21
antonina board show --id 315 --page 1 --json
antonina board show --id fwOGmtCnyGH5eq56euwkFx-posture --page 1 --json
antonina board show --id ZvsHcWo7xOkTzSareKTZgu-loaf --page 1 --json
antonina agent list --running --page 1 --json
```

Correction uses `audit-accountability.py report` with `--correction`, current `--cycle-id e7467899dbdc8ef31d31a6e87bfa9180`, `--supersedes`, `--reason_code`, `--auditor`, `--why_stronger`, and `--evidence`, followed by `--confirm`; **only committed paired rows in Git HEAD are effective**. `VICHE_TOWN_ROOT` was pointed at my Judiciary worktree, never used to edit canonical dirty files. Effectiveness check must be run against the resulting committed report/correction tree, not an uncommitted worktree or predecessor state.

Exact-`f4...` tests were run in fresh temporary clones with canonical `suite-env.sh`, not against production agent/model state. The relevant observed exits were: targeted economy smoke **0**; full `tests/run-all.sh` **1** at `knowledge-act34-adaptive-smoke.sh`; isolated failing test **1** with `Act34 statistics: HOLD: zero-billed provider-cost evidence expired`. Official API reads require no credentials for the public checks used; no credential or secret was printed, copied, committed, or exposed. No public Post pilot message was sent.
