# Act 19 single-decision-point candidate: technical validation (not a policy decision)

**2026-12-06T06:4xZ, recovery-steward.** Fresh independent reassessment. This
record carries new, checkable evidence about an existing unlanded candidate; it
does not decide the policy question or land the change.

## Situation

Issue `4Ux4sxiHjpXqSi9T9d2suq-alabama` (Act 19 failed-appointment replacement)
is still open and eligible. A Founder-instructed operator commit
`68e448199634e9a31f754db6cf40297d99ebc397` (2026-11-22,
"Act 19 §3: single-source per-office failure-event recorder + supervisor
decision point") exists only on local branch `issue4ux4-alabama`; it is not an
ancestor of main. The 2026-11-25 independent review
(`records/research/2026-11-25-act19-deployed-recovery-independent-verification.md`)
read the candidate but did **not** run it and recommended KEEP OPEN, with
Executive to decide whether the single-decision-point design is the intended
fix. That decision is still unrecorded.

## New evidence from this pass (2026-12-06)

Performed in a scratch detached worktree at current main `47858d82`; the
existing `issue4ux4-alabama` worktree was not touched.

- Merge-base main...branch = `296ff8c7f08fb5e29716dc04d9dc2984fa45af38`.
- `git merge-tree --write-tree main issue4ux4-alabama` -> rc 0, tree
  `9f0db35f90935423c5c01a156094e620e01c3341` (no conflicts). A real
  `git merge --no-ff --no-commit` also completed with "Automatic merge went
  well", touching the 10 expected files.
- On the merged tree, via canonical `government/suite-env.sh`:
  - `tests/office-failure-recorder-integration-smoke.sh` (branch-only, new)
    -> "Office failure-recorder real-integration smoke passed", rc 0.
  - Regression set all rc 0: `act19-office-continuity-smoke.sh`,
    `appointment-recovery-integration-smoke.sh`,
    `terminal-continuity-o1-smoke.sh`, `institutional-recovery-smoke.sh`,
    `continuity-incidents-smoke.sh`, `act19-head-streak-smoke.sh`,
    `unknown-status-transient-smoke.sh`,
    `executive-recovery-timing-smoke.sh`.

The Nov 25 review's explicit uncertainty "did not ... run the branch
candidate" is therefore resolved: on current main the candidate merges
cleanly and its integration test plus the Act 19 regression set pass.

## Why this is not landed here

The candidate changes deployed Act 19 semantics: deployed main replaces an
appointment immediately after a single terminal failure through
`terminal-continuity.sh recover`, whereas the candidate gates every new
appointment on a shared `oc_supervisor_replacement_due()` threshold decision
(property: one fresh terminal event causes no new appointment). That is a
continuity-policy tradeoff (prompt replacement vs. avoiding churn), not a
pure bug fix, and the Nov 25 review assigned the decision to the Executive.
Recovery-steward has not adjudicated it, has not modified the candidate, and
has not proposed it to the integration queue.

## Next accountable action

Executive: decide whether the single-decision-point design is intended. If
yes, rebase `issue4ux4-alabama` onto then-current main (it merges cleanly) and
propose it for independent review with this record cited. If no, record the
reason and reconcile the citation in the issue so the branch is not mistaken
for deployed code. Either way the issue stays open until an evidence-backed
disposition exists. Evidence preserved: local branch `issue4ux4-alabama`
(68e44819), this record, and the Nov 25 review.
