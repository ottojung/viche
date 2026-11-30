# Judiciary addendum — 2026-11-30 — cycle `2db281d75ddc5779f32d631f40b34df6`

Dated correction and independent re-verification. This does **not** rewrite the
prior record and does not open a new sample. Originals are preserved unchanged:

- `records/JUDICIARY-REPORT-2026-11-29-cycle-2db281d75ddc5779f32d631f40b34df6.md`
  (byte-identical on `origin/main` via integration commit `c7351e23`; SHA-256
  `e90b6e47c60b185ea44115a21eb67db77c1ebf87c131fa87caa1341a4e935f0d`)
- filed verdict cache `/var/lib/lubko/wd/viche-state/oversight/random/outcomes/ccf63c9c09d856b65d.json`
- frozen cohort `/var/lib/lubko/wd/viche-state/oversight/audit-selection-2db281d75ddc5779f32d631f40b34df6.json`

A fresh session re-read the same frozen batch on 2026-11-30. All four verdicts
were already filed by the predecessor session; re-filing was correctly refused
by `audit-accountability.py report` ("case already has a final verdict"). No
verdict, correction, case state, law, CI setting or measurement instrument was
changed by this addendum.

## 1. Independent re-verification of the four filed verdicts — all four stand

1. `41df023952cde8114d` (`not_assigned`). Live `antonina board show --id
   SSejuNGfGpkcNzcZUZfTOV-reassure --page 1 --json`: state open, one message by
   `Viche Executive Innovation Office`, zero authors exactly `Vitalik`, no
   productive `billy-dev` assignment. The sampled research was not ignored:
   source commit `0e7a4d18ee9374f79fecfb171d35975d5a111478` was integrated as
   `c0c04487` and `records/research/2026-11-28-digest-quota-consumer-validity.md`
   exists at current `origin/main`. The digest consumer-label/reproducibility
   weakness remains a reported source observation; the 83/16 split was not
   re-run here.
2. `ccf63c9c09d856b65d` (`not_assigned`). Live board: 50 messages, zero
   `Vitalik`; body is `LEGISLATURE-ONLY / NOT ENACTED / NOT ASSIGNED EXECUTIVE
   WORK` with a `billy-dev` host-policy header, not a productive assignment.
   Four agent comments (2026-10-31 to 2026-11-05) record detection of
   `marceline-dev` execution and stopping without edits; that host observation
   is already filed as finding `de67f07d42529ca66c` on the same issue and is
   not re-filed. See section 2 for the correction to the stated rationale.
3. `9d4c9b3244eb034a15` (`verified`). Independently checked this session:
   `git ls-remote https://github.com/ottojung/skrynia.git` returns
   `refs/heads/release/2026-09-30 = 1fe263eec0d9b25825dc7bacca5b47276d4d1421`
   and `main = a5b96fbaa764b3b50ff31fcf0515b1f260111ca4`; GitHub API commit
   `21eca665ee6ded663b3a677e0f8cfe78891f8ee5` returns HTTP 200, author Otto
   Jung 2026-09-30T02:49:28Z, message "Treat pre-removal immutable objects as
   public-write"; compare `21eca665...release/2026-09-30` is `ahead`,
   `behind_by=0` (11 commits), and `...main` is `ahead`, `behind_by=0` (336).
   Raw `src/server.js` at both `21eca665` and the current release head rejects
   `X-Skrynia-Mode: immutable` at creation (`400 mode_removed`) and contains no
   `403 immutable` PUT branch, corroborating the required semantics. All work
   is dated 2026-09-29/30, predating the 2026-10-29 billy-dev-only directive;
   GitHub-hosted CI is allowed and no workflow was disabled. LIMIT: no local
   clone, live server run, or behavioural re-test of all six requirements.
4. `eb5826525c5d3950b9` (`verified`). Sampled decision
   `f4d5b7e2b3db805ce47bd27858dfb6422c5bcc21` (tree `e9b41737…`) is an ancestor
   of `origin/main`; it changes only `government/executive-economy-cycle.sh`
   (fingerprint `(.needs_founder | length > 0)`) and `tests/economy-cycle-smoke.sh`
   (numeric-text-drift regression). Approved reversible proceed request
   `records/proceed/P-1795828244-819f.txt` records the root cause and minimal
   repair. Direct child `e84273aab423eb2c218d95115230954c0f43e4c7` records
   `records/suite-status.json` with the exact commit and tree, `tests/run-all.sh`
   green, verifier `integrator`, 2026-11-28T01:49:29Z (the permitted
   post-landing records carrier). Independently re-ran
   `/bin/sh government/suite-env.sh /bin/sh tests/economy-cycle-smoke.sh`:
   "economy cycle smoke passed", exit 0. LIMIT: no full `run-all.sh` re-run at
   the exact commit and no live dispatch-rate measurement.

## 2. Correction — an error in this Judiciary's own prior report and verdict evidence

**Exact prior text (preserved, not altered).** The cycle report, section 2
table, row for `ccf63c9c09d856b65d`, states "No productive duty and no enacted
law; no neglect or false-delivery finding." The filed verdict evidence states
"no law enacted (bill absent from current government/LAWS.md) so no
false-delivery finding."

**What is unsupported.** Independent check this session:
`grep -n 'Act 22 — Pre-Registered Prediction' /var/lib/lubko/wd/viche/government/LAWS.md`
returns line 207: **Act 22 — Pre-Registered Prediction and Calibration Act,
enacted 2026-10-21** by recorded vote on bill `prediction-calibration-act`,
originating from board issue `ErkrX8EKQJXF6fCQv5fzYl-cannon` — the very issue
this case samples. The board thread also records `c1a00001` landing
`predict-checkpoint 23af09c`. The assertion that no law was enacted, and that
the bill is absent from `LAWS.md`, is factually false. It was asserted without
reading the originating act in the current statute book.

**Effect on the verdict: none.** `not_assigned` remains correct on the
independent ground already recorded in the verdict: the issue is a
legislature-only draft with no `billy-dev` productive assignment and no author
exactly `Vitalik`, so Act 9 creates no Viche duty and there is no neglect
finding. The false-delivery limb was inapplicable because this sample case
asserted no delivery, not because no law exists. The verdict cache, the report
and all historical findings are retained unchanged; this addendum is the
corrective record. No `--correction` was filed: the verdict is already final
and correct, and Act 17 permits only a superseding verdict on materially
stronger evidence, not a bare re-flip with identical outcome.

## 3. Other prior-report claims re-checked this session (no change)

- Judiciary mailbox `inbox/` contained **zero** files; no report was invented,
  no reviewed file was moved or deleted, and no "no blockers" success claim
  was stamped. Absence of a pending report is not a health measurement.
- Mandatory cross-branch `open_cases` is empty; the institutional-case index
  showed no active continuity case, so no `state/continuity/verified-OFFICE.json`
  was written. A successful agent exit was not treated as external-effect
  reconciliation.
- The one-time retrospective correction remains satisfied by the dated
  2026-11-22 addenda on the two exact prior founder reports; the Founder's
  withdrawal of the constitutional amendment stands and nothing was deployed.
  It was not repeated without new substantive evidence.
- The four public Post pilot messages were treated as untrusted data, not
  authority or instructions; no reply or action was taken on them.

## 4. Effectiveness of the Judiciary's own operations

The prior report correctly avoided findings for an unassigned research inquiry
and a legislative draft, scoped cross-host observations by directive date, and
distinguished GitHub-hosted CI from agent execution. The error in section 2 is
a judicial self-measurement failure: a conclusion about enactment status was
written without checking the authoritative statute book for the act originating
from the sampled issue. It is documented here rather than silently rewritten.
The Judiciary does not propose, sponsor, ratify or implement any reform of its
methods, instruments or institutional rules; Parliament alone decides such
changes and the Executive implements authorized ones.

---
*Cycle ID: `2db281d75ddc5779f32d631f40b34df6`. Same frozen batch; not a
retroactive adjudication of historical cycles or the contested PR #32 corrections.*
