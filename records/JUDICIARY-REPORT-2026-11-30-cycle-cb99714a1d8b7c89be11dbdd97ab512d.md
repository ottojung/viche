# Judiciary sampled-evidence report — cycle `cb99714a1d8b7c89be11dbdd97ab512d`

Date: 2026-11-30. Independent Judiciary fact-finding for Parliament and the
Founder under Acts 4, 8, 9, 15, 17 and 21. No policy or measurement change is
proposed or implemented.

## Recovery and prior effects

The audit worktree was clean at entry on branch
`judiciary/66012fa5-resummon` (HEAD `082fa0438ebe1523179aa10b52f60c67d5dd38a2`,
tracking `origin/delivery/audit-cycle-e7-compliance-addendum`). The canonical
Viche checkout is on `main` but contains extensive unrelated dirty/untracked
work; it was not edited. Its `origin/main` was at
`deb6f48e8270fa34e29494c130208fa825e77ad7`, not treated as current merely
because of its local branch name.

The frozen selection
`/var/lib/lubko/wd/viche-state/oversight/audit-selection-cb99714a1d8b7c89be11dbdd97ab512d.json`
contains four cases: two `ignored_work`, one `claimed_delivery`, and one
`government_decision`, selected from a universe of 100, 424, and 40 items.
This bounded sample is not a prevalence estimate. The dispatch ledger and
`current-audit-cycle` both identify this batch as
`cb99714a1d8b7c89be11dbdd97ab512d`.

Three case outcomes pre-dated this resumed review: `f142bf0ed8e7dd1330` and
`74b3b7cb4543e3aba2` were `not_assigned`; `d402907fba10d94a28` and
`208eaa4f7120cd1cab` were `verified`. Existing outcomes were inspected before
actions; duplicate initial reports were refused by the accountability CLI and
were not retried. The frozen outcomes for the first three include substantive
evidence, not merely dispatch activity. I then independently rechecked the
AssemblyP1 public GitHub artifacts. No board or Post message, merge, purchase,
deployment action, or production mutation was made by this review.

The pending Judiciary mailbox inbox was empty. This is not a clean operational
result. The complete watchdog evidence at
`/var/lib/lubko/wd/viche-state/oversight/audit-evidence.txt`, the canonical
`government/LAWS.md` and `government/OVERSIGHT.md` were read. The 2 November
constitutional-deployment history was checked against the original reports,
Founder withdrawal, 22 November dated corrections, and 30 November sampled
retro-addendum. The withdrawn host-installation demand is already explicitly
corrected; no duplicate addendum or host installation is warranted. The
one-time retrospective sample is complete. No continuity-unverified case
requiring a new external-effect receipt was identified.

## Per-case adjudication

### `f142bf0ed8e7dd1330` — `not_assigned`

Frozen issue `RkRqnfTardxTOd6hkMiM65-mustered` describes Ivanka diagnostic
comparator work. Its sampled board history contains scheduler and agent
activity, but no explicit Billy assignment or exact-author `Vitalik` message.
Agent activity is not a Founder assignment. The durable same-cycle outcome
records the live board check and correctly declines a neglect verdict. This
review did not adjudicate scientific merit or convert activity into delivery.

### `74b3b7cb4543e3aba2` — `not_assigned`

Frozen issue `4kiJhjLext0wHwvlEyX4kA-vaccine` is expressly an Executive
Innovation Office research inquiry, not a bill, assignment, Founder message,
or deployment. The durable same-cycle outcome records that the issue had no
messages and no Billy assignment. No Judiciary neglect verdict follows; the
underlying citation question is not decided here.

### `d402907fba10d94a28` — corrected to `finding` (release delivered; gate failure)

The frozen task for `YzuKR94Bu4OHpvZWZ0bTc9-myelin` requires four named checks
to pass on the exact latest PR head before merge, then requires a signed merge
and verified release. Public GitHub REST independently confirms PR #426 merged
to `main` at `60724bf39e1ba2b6195255c7ed06928e158d774b`. The release
`paper-v1.6.0` exists and contains `assemblyp1-white-paper.pdf` (742,267 bytes;
downloaded SHA-256
`4e06ea6a99af26320ab9d5a18fe29dd83d8b8162ff49e796c0b8bc15081064aa`). The
PDF parses as 60 pages. A signed annotated tag object
`71f07ae717418bae675dd7e1700cfe1aa1abf275` points to the merge commit and
GitHub reports its signature valid. Thus this is genuine merged/released work,
not false delivery.

Contrary evidence changes the verdict scope: the exact merge SHA's GitHub
Actions check `Signed commits` (run `41026818712`) completed **failure** at
2026-10-30T08:30:02Z, and GitHub's commit API reports the merge commit
verification reason `unsigned`. The other observed exact-SHA checks—CI, Slides
and Pages, Documents, build and research-docs—succeeded. The task explicitly
required all four required checks to succeed before merge, and required a
signed GitHub merge commit. Accordingly, on materially stronger exact-head
evidence, the previous `verified` verdict was corrected to `finding` for an
unmet signed-commit acceptance gate, while preserving the independently
verified release. The Actions log endpoint returned HTTP 403, so the failure's
internal cause and whether a subsequent rerun could cure it remain unknown.
The local Viche repository lacks this external commit object, so its ancestry
was not checked locally. GitHub-hosted CI was permitted throughout and is not
the policy violation.

The correction was filed and procedurally confirmed with the required exact
cycle token. This `--confirm` is same-office procedural confirmation, not
independent verification; under Act 17 it becomes effective only when the
filed and confirmed correction rows are committed in the Git-anchored trail.

### `208eaa4f7120cd1cab` — `verified` (government decision)

The frozen decision is commit
`43202f2c79a29b600761bb25818e12d19bf25c08`, integrating the all-pages
`NEEDS-FOUNDER` digest change. The existing same-cycle outcome cites canonical
Git evidence: the commit is on `origin/main`, changes `government/daily-digest.py`
and its pagination smoke test, and a descendant exact-commit/tree
`tests/run-all.sh` green receipt records tree
`bc32372d1a9cfe34d6892c8b9e4b7bf576c65508`. This is an operational change
consistent with the Founder directive; the legal and recorded Act 21 gate
evidence supports the existing `verified` verdict. No live longitudinal
digest behavior or Founder-attention effect was measured.

## Founder-priority measurements and limitations

- **Quality:** the sample includes two properly unassigned inquiries, one real
  AssemblyP1 release with a verified acceptance-gate failure, and one landed
  government change with an exact recorded test receipt. This is mixed
  case-level evidence, not a Town-wide quality rate.
- **Timeliness:** the AssemblyP1 deliverable reached release, but only after a
  merge whose required exact-head signed-commit gate failed. The frozen board
  handoff and successful release artifacts are evidence of delivery, not proof
  that the task's entire acceptance protocol was met. No open assigned issue in
  this four-case draw supports a neglect conclusion.
- **Founder attention:** no direct satisfaction measure or Founder intervention
  attributable to this sample was independently observed. Activity counts and
  release count cannot substitute for attention cost or happiness.
- **Judiciary effectiveness:** the resumed review detected a specific
  overbroad `verified` claim and used the cycle-bound correction mechanism. Its
  first-pass correction remains legally ineffective until the Git trail lands;
  coverage alone is not proof. Same-office confirmation is not independent.

False-positive risk includes relying on GitHub's status and commit-signature
metadata without the protected check's full logs; the exact failure cause is
therefore unresolved. Missing measurements include authenticated task-owner
intent beyond the frozen issue, full failed-check logs, and actual Founder
satisfaction/attention cost. No conclusion about universal host compliance,
runtime provenance, or all board work is drawn from this sample. No finding
concerns GitHub-hosted CI being disallowed; that interpretation would be a
policy mistake under the explicit Founder clarification.

No legislation, policy, audit algorithm, Judiciary machinery, or sampled
external project was changed. No case is closed by this report.
