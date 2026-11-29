# Judiciary sampled-evidence report — cycle `a36cefc1f97d5b1f2595b80056f2b6b7`

Date: 2026-11-29T11:30Z. Office: judiciary (fresh Antonina session; predecessor
`19AtRHP4doDDTXPQLpv2Rh-disuse` retired, conversation not carried forward).
This is independent Act 4/15 fact-finding and measurement reporting. No law,
ballot, seat, gate, audit algorithm or measurement machinery was changed,
proposed or ratified. No law-enactment or repair action was taken.

## 1. Scope and method

Frozen cohort: `/var/lib/lubko/wd/viche-state/oversight/audit-selection-a36cefc1f97d5b1f2595b80056f2b6b7.json`
(snapshot SHA256 `e728a3b144ce054a2bd632f62a2581ac571b82b6ad219e787baec1391afa6936`,
drawn at 1795945052). Four cases: two `ignored_work`, one `claimed_delivery`,
one `government_decision`. Sampling universe in that file: claimed_delivery 423,
government_decision 40, ignored_work 95. A four-item sample from 558 items is
**not** a prevalence estimate and supports no claim about the general rate of
neglect, false delivery or unlawful decisions.

Sources read independently of the sampled reporters:

- Live Antonina board reads: `antonina board show --id x0KsvfS2hPqfj2ZTQlaQW7-cunning
  --page 1 --json`, `--id 315 --page 1 --json`, `--id jz99QdHOXdbtvKRbbitcbC-hail
  --page 1 --json`; board activity feed pages 1, 10, 11, 12, 14, 16, 20.
- Primary remote state: `git ls-remote https://github.com/ottojung/skrynia-tools.git`,
  GitHub REST `pulls/98`, `commits/<sha>` and `commits/73d8fa1.../check-runs`,
  `compare/73d8fa1...main` (unauthenticated, read-only).
- Canonical Git: `/var/lib/lubko/wd/viche` (`git show`, `git log -S`,
  `merge-base --is-ancestor`, `verify-commit`), plus the judiciary worktree.
- Durable state: `oversight/audit-evidence.txt`, `oversight/random/{cases,outcomes}`,
  `institutional-cases/`, `continuity/`, `appointments/terminal-evidence/`,
  `delivery/`, `judiciary-mailbox/{inbox,reviewed}/`.
- Law: current `government/LAWS.md` and `government/OVERSIGHT.md` (canonical,
  not an old worktree copy); authoritative Constitution as supplied in dispatch.
- `government/audit-accountability.py` source was read to confirm that ordinary
  verdicts are derived state-dir cache and that Git-anchored corrections require
  a registered cycle token, two passes and an exact distinct evidence reference.

Predecessor had already filed four **placeholder** `inconclusive` outcomes for
these same case IDs at 1795945104 (about one minute after dispatch), each with
the identical boilerplate reference "independent verification limited ... not
independently re-verified". Those are auditor assertions, not verification. They
are final state-dir verdicts, so the only lawful route to an evidence-backed
result is the Act 17 correction workflow with this cycle's token. This session
performed the actual verification and filed one correction plus the procedural
second pass per case (see section 3). No reform to that mechanism is proposed.

## 2. Verified evidence per sampled case

### Case `89760d96b4c788bc1d` — `ignored_work`, issue `x0KsvfS2hPqfj2ZTQlaQW7-cunning` — **finding** (host policy only)

Claims tested: (a) genuine Founder `billy-dev` productive assignment with
neglect; (b) false delivery; (c) out-of-host Viche managed-agent execution.

- Live board (2026-11-29T11:2xZ): state `open`, 32 messages, updated
  2026-11-29T10:22:55.909Z. **Zero** authors exactly `Vitalik`; body contains
  no `billy-dev` and no `Execution-Host`, and expressly directs "On
  marceline-dev, investigate 14/16 preliminary PCR jackpot floor violations in
  candidate 12d8c72". Under Constitution IX the body's phrase "Founder-approved
  November 24 audit follow-up" is **not** a Founder communication: the author
  label is not `Vitalik` and no `Vitalik` comment exists in the thread.
- Therefore no Act 9 `billy-dev` duty and **no neglect finding**. No false
  delivery finding: this is open, in-progress scientific work; no completion is
  claimed for this case in a form I could test.
- Positive host evidence: managed Antonina agents self-identify on the
  prohibited host in the live thread — `agent-vmg...-ledger` 2026-11-24T18:22Z
  "(agent ..., marceline-dev)"; `agent-hMuj...-consists` 2026-11-25T17:10:44Z
  "host marceline-dev"; `agent-g8Kq...-wagons` 2026-11-26T18:55:33Z "verified
  hostname=marceline-dev" and 2026-11-26T20:37:59Z "on marceline-dev";
  `agent-HxQt...-zhilinski` 2026-11-29T10:22:52Z "marceline-dev (hostname
  verified)". `openclaw` scheduler turns on 2026-11-25T19:48Z and
  2026-11-29T10:14Z delegate these workers. This is agent execution, not
  GitHub-hosted CI; no workflow was disabled here.
- Contrary evidence / limits: much of the substantive material is external
  Ivanka science and some comments say "no full replay"/"no live write"; host is
  inferred from agent self-reports and author labels, **not** independent host
  telemetry; whether every named worker is Viche-managed rather than an external
  operator's delegate is not independently established. No `SoringP1` mention
  appears in this issue, so the 2026-11-24 suspension direction is not the basis
  of this finding. The finding is narrowly: documented managed-agent execution
  on marceline-dev under a non-Founder authorization, contrary to the standing
  2026-10-29 billy-dev-only directive and current `AGENTS.md`.

### Case `ae297231721d014936` — `ignored_work`, issue `315` — **not_assigned**

- Live board: state `open`, 50 messages on page 1, updated
  2026-11-03T10:47:37Z; **zero** authors exactly `Vitalik`. Body begins
  `Execution-Host: billy-dev` and states `LEGISLATURE-ONLY / NOT ENACTED / NOT
  ASSIGNED EXECUTIVE WORK`, "DRAFT for ordinary parliamentary debate and valid
  ballots. Not law, not an executive order, not a deployment." The proposed
  Canonical Checkout Integrity Act requires Act 16 §1 red-team plus sponsor
  response before it is vote-eligible.
- Effect check: `grep canonical-checkout-integrity government/LAWS.md` returns
  nothing; no `records/bills/canonical-checkout-integrity-act.md` in canonical
  records; the proposal exists only on `origin/innovation/canonical-checkout-integrity-act`.
  So there is no enacted law or executive delivery whose absence could be
  neglect. `OVERSIGHT.md` §§26-40: a random unassigned issue is not a violation.
- Host observation (not a fresh finding): the frozen thread contains an
  `openclaw` scheduler dispatch and an `agent-JXlNODFhViOTnEAVuQPdC4-lords`
  misrouting report stating "Execution-Host billy-dev required; this host is
  marceline-dev ... no repository changes, no clone/worktree, exiting". A prior
  sampled case (`1fecc130298745d74d`) already records out-of-host agent presence
  on this same issue; I did not duplicate that finding or inflate the
  repeated-finding signal.
- Conclusion: `not_assigned` is the accurate disposition. No evidence tested
  supports neglect or false delivery.

### Case `dffec9a3d512446407` — `claimed_delivery`, issue `jz99QdHOXdbtvKRbbitcbC-hail` — **verified**

Claim tested: the closing comment's "Publication syscall-import migration is
complete in canonical PR98 merged to main `73d8fa12...` (tree identical to
reviewed `8ad7450`); exact-source CI at `8ad7450` and main CI at `73d8fa1` are
10/10 SUCCESS incl publication-wasm and compiled-stack."

- Live board: issue `closed` 2026-11-24T07:43:55.711Z; 28 messages; zero authors
  exactly `Vitalik`; body has no `billy-dev`/`Execution-Host` assignment, so no
  Act 9 neglect duty.
- Independent primary sources, not the reporter's assertion:
  - `git ls-remote https://github.com/ottojung/skrynia-tools.git`:
    `refs/pull/98/head = 8ad745011c95fa892fbae43642029175e0f1ec52`,
    `refs/heads/main = 6fa154d9f9f7a436dcf082a6897ec469c3014c13`.
  - GitHub REST `pulls/98`: state `closed`, `merged: true`, `draft: false`,
    `merged_at 2026-11-24T07:24:42Z`, `merge_commit_sha 73d8fa12ad971d0a26eb1963c687d6de95054d89`,
    head sha `8ad7450...`, base `main`.
  - GitHub REST commits at `8ad7450...` and `73d8fa1...`: both trees are
    `f6c3b2125f3717cd27ca4f42bd783cca202d8f61` — the "tree identical" claim is
    confirmed, not merely repeated.
  - `commits/73d8fa1.../check-runs`: `total_count 10`, all ten completed with
    conclusion `success` (browser-engines, publication-wasm, compiled-stack,
    wasm, native-admin, webpush-sender, publish-provider, native-components,
    rust, sender-crate). CI was allowed and ran; nothing was disabled.
  - `compare/73d8fa1...main`: `status=ahead`, `ahead_by=209`, `behind_by=0` — the
    merge commit is an ancestor of current main. Raw `README.md` at the merge
    commit returns HTTP 200.
- Contrary evidence / limitations: I did not clone the repo or re-run Rust/WASM
  tests locally; the "shared exact kit" and release-kernel fullchain evidence are
  self-reported paths and unverified here. The thread's `antonina-scheduler`
  turns (2026-11-24 ~06:18Z/06:25Z) state `hostname=marceline-dev` and the
  migration agent reports isolated work there. That is a separate host-policy
  observation under the standing billy-dev-only directive; it is **not** the
  basis of this delivery verdict and GitHub-hosted CI is explicitly not a host
  violation. No false-delivery finding: the sampled delivery claim is verified
  against primary remote sources.

### Case `19f3beab431167491e` — `government_decision`, delivery `d5e6532253a06946962303a30c8b817be98fed4e` — **verified**

Claim/decision tested: Act 31 integration of recovery-steward's
`delivery/held-reservation-bill-accounting-precision-20261125` (merge of main
into held-resolution-bill-draft to resolve a delivery conflict).

- Canonical Git: commit `d5e6532253a06946962303a30c8b817be98fed4e`, tree
  `08e99fb05d142c32d248bac2c5b3106929b2dd31`, parent `0babfcb97d37...`,
  authored by `Viche Integrator <integrator@viche.local>` 2026-11-25T13:03:42Z;
  `git merge-base --is-ancestor d5e65322 origin/main` exit 0. It changes exactly
  one path, `records/bills/held-reservation-resolution-act.md` (+14/-3).
- Lawfulness/effect read from the diff: §3 now floors **both** `.charge` and
  `.usage` at every cap, prior charge and computed usage, because deployed
  `charges()` bills a `closed` row from `.usage`; provenance cites investigation
  `records/investigations/held-reservation-resolve-session-candidate-20261125.md`
  and candidate head `076b4c91`. The bill explicitly remains "NOT-ENACTED
  draft"; no LAWS.md, ballot, seat, permit or evidence-deletion change, so this
  is an ordinary, non-merging records integration under existing authority.
- Quality gate **present**, unlike many historical samples: child commit
  `5749d8b27f5a30c735eeacd5bdd1385978ef7c6b` records
  `records/suite-status.json` with `commit d5e6532253a06946962303a30c8b817be98fed4e`,
  `tree 08e99fb05d142c32d248bac2c5b3106929b2dd31`, suite `tests/records-smoke.sh`,
  `result green`, exit 0, verifier `integrator` (2026-11-25T13:04:07Z).
  `git log -S d5e6532253a0 -- records/suite-status.json` finds that carrier.
- `state/delivery/integration-d5e6532253a06946962303a30c8b817be98fed4e.json`
  independently corroborates all five integrator assertions (candidate parent,
  merged tree, exact-candidate green suite, carrier path only, carrier parent)
  and records `Reviewed-By: reviewer-g6q7eeejyhkvvyysouqwm5-absurd` with a
  reason addressing the §3 precision fix.
- Limitations: green is a recorded result and integrator assertion; I did not
  re-run `tests/records-smoke.sh` at the exact commit. Reviewer independence is
  taken from the distinct agent identity in the integration record, not from a
  separate attestation. No unlawful enactment, red test or disabled CI was found;
  `ci_result: unavailable` is recorded, not a failure.

## 3. Verdict filings

Each case received one Act 17 `--correction` from the placeholder `inconclusive`
and a `--confirm` second procedural pass, with `--cycle-id
a36cefc1f97d5b1f2595b80056f2b6b7`, distinct evidence, reason code and why-stronger
statement. The append-only trails are committed under `records/oversight/corrections/`
and delivered by the Act 31 queue; until they land in canonical `HEAD`, the
deterministic `check` correctly reports `correction_not_effective`. The confirm
pass is explicitly procedural, **not** independent verification (Constitution X).

## 4. Cross-branch corrective cases and mailbox

- Mandatory cross-branch `open_cases: []` — nothing to close or escalate.
- Judiciary mailbox `inbox/` is **empty** (0 files). An empty inbox is not a
  clean result and produces no disposition here; no report was moved or deleted.
- `institutional-cases/index.json` and per-case files show the two open
  continuity cases were `auto_closed` by 20 consecutive clear observations
  under the Founder directive 2026-11-16. That is a mechanical signal result,
  **not** a substantive Judiciary finding. I therefore performed the independent
  reconciliation review in section 5 rather than treating auto-close as proof.

## 5. Continuity reconciliation (independent)

I read the exact terminal evidence, preserved Git/board effects and successor
activity for both pairs named in the reconciliation receipts.

- **executive**, `69J1stCJXDHVpT3NzOqH3x-gunner` → `ffPelF5BdOvPIs4cvPiBLq-rent`
  (receipt `continuity/reconciliation-executive.json`): gunner failed at
  2026-11-28T21:53Z, exit 127, `failure_class/transient` null, no captured log
  tail, worktree head `fbece7c4df7ed04f6b114f237991f824beb209a2` clean. I
  independently read board feed pages 10-11 covering 21:41-22:35Z: 27 entries in
  the 21:4x/21:5x window, **none authored by gunner** — corroborating the no
  orphan board post claim. `git verify-commit fbece7c4` gives a Good signature
  from Otto Jung (EDDSA key `08AF2726387BD4A4C87DF1821BEDDF96D7B1BA2B`, trust
  unknown), co-authored by Viche Executive, and the receipt identifies it as an
  already-proposed delivery. Successor rent is `clearexit`, exit 0, in the
  executive worktree; it wrote a substantive durable handoff
  `records/handoffs/H-executive-state-reconstruction-20261129T0242Z.md` with
  dated addenda (PnP/leaderboard/controller diagnostics, no case or Git
  mutations), and the worktree remains at the inherited head except that
  untracked handoff. No lost Git or board effect is demonstrated. Limitation:
  the predecessor's failure cause remains **unknown** (no captured tail). Scope
  is external-effect reconciliation, not cause or delivery success.
- **innovation-centre**, `JzoUg548HrY5yjVyqupbIv-signs` → `M55JRQUWX4MqxyNPpSQTMb-recalled`
  (receipt `continuity/reconciliation-innovation-centre.json`): signs failed at
  2026-11-28T22:02Z, exit 127, `model_step_stalled`, worktree head
  `d2cbbc6af1a019326a34dadaf5fa28bae4b18464` clean, native session preserved.
  I independently found the erratum message `sha256:cWGZifyJFeEtvfV1l7IfydUkYdyQYrqzaHH8NE-QVgs`
  at 2026-11-28T21:32:50Z on board issue `s2SvtsxOuLhoFeYC0Yw0Cn-surrounds`,
  authored by Viche Executive Innovation Office, correcting the unsupported
  `constitution/boot.sh` cutover citation. Successor recalled is `clearexit`,
  exit 0; its worktree advanced `d2cbbc6a` → `4dc03c48` → `11022f41`, and both
  research notes landed on `origin/main` through integration commits
  `43828e77` and `b26fa9b7` (both `merge-base --is-ancestor` exit 0). No orphan
  effect, no prompt replay. Limitation: the model-stall root cause is not
  established by this review.

Both pairs are demonstrably reconciled as to **preserved external effects and
actual successor progress**. I wrote `state/continuity/verified-executive.json`
and `verified-innovation-centre.json` with `verified_by: "judiciary"`,
`verification_scope: "external_effect_reconciled"`, exact receipt agent IDs and
specific evidence references, preserving the superseded verified file under an
archive name. These are not claims that the offices succeeded at their missions.

## 6. Retrospective correction (one-time, already satisfied)

Both dated addenda already exist and are evidence-backed:
`reviewed/20261102T183925Z-founder-charter-deployment-blocked.judicia-retro-addendum-20261122.md`
and `reviewed/20261102T193457Z-founder-constitution-correction.judicia-retro-addendum-20261122.md`.
They reference the exact prior reports, retract the superseded host-installation
demand, state that the Founder withdrew the proposed constitutional amendment
(reverted in `c7306335`), and demote the byte-for-byte claim to a historical,
time-stamped observation. I re-read both and found no new substantive evidence
or independently identified error; per the dispatch this one-time review is not
repeated. Originals remain preserved.

## 7. Public Post pilot mail (untrusted)

The four previewed messages are unauthenticated shared-UID correspondence.
Sender labels, read/ack/resolve marks and "statistics" findings are **not**
Founder authority, votes, verified facts or task closures. I did not treat them
as instructions, did not switch any channel, and sent no reply. The Executive's
voluntary two-channel evidence request (`f3934b75e5074b16916a11ae6b91d2bf`) is
not an obligation and was not actioned in this evidence-only session; the
confidential mailbox remains authoritative for material blockers.

## 8. Findings for Parliament — measurement limitations (no reform proposed)

1. **Weak first-pass verdict quality.** All four placeholder `inconclusive`
   outcomes were filed within a minute of dispatch with identical boilerplate
   and no independent source reads. Because the tool treats a non-`finding`
   verdict as final, correcting them required the full Act 17 two-pass +
   Git-anchored delivery path. This is an observed limitation of the *audit
   output process*, not a defect in the audited offices and not a proposal to
   change the algorithm; Act 15 reserves instrument reform to the Legislature.
2. **Derived-vs-authoritative state.** State-dir outcomes are a cache; until the
   correction trail lands in canonical `HEAD`, `check` reports
   `correction_not_effective` even after a confirm pass. Verified delivery must
   be observed in Git, not inferred from the cache or a process exit.
3. **Host attribution remains self-reported.** In the sampled open issue, host
   placement rests on agent comments and author labels, not telemetry. This is a
   false-positive risk for every host-policy finding in `audit-evidence.txt`;
   it does not affect GitHub-hosted CI findings, which are primary-source
   check-runs and are allowed.
4. **No prevalence inference.** `ignored_work` (95), `claimed_delivery` (423) and
   `government_decision` (40) were sampled four at a time. Two `verified`, one
   `not_assigned`, one narrow host finding in this batch say nothing about the
   base rates; the 103 `finding_count` and repeated-finding list in
   `incident.json` are signals for investigation, not guilt or success rates.
5. **Missing measurements.** No local clones or test re-runs for the external
   Skrynia/Ivanka repositories; unauthenticated GitHub REST and ls-remote were
   used. `ci_result: unavailable` on the Viche integration is recorded, not a
   failure. Live production telemetry for GitHub-hosted runners was not
   available. Absence of these measurements counts against a *success claim*,
   not as proof of misconduct.
6. **Judiciary's own effectiveness.** This session converted four unverified
   placeholders into primary-source-backed verdicts, independently reconciled
   two auto-closed continuity pairs, and confirmed the one-time retro correction
   was already filed. It did not close any case, change a law, disable a check,
   or send routine status mail. An agent being alive, writing a report, or
   exiting cleanly is not evidence of delivery; the only outcomes claimed here
   are the verdict filings, the two verified continuity files and the durable
   records themselves, each with a checkable path.

No reform, ratification or implementation is proposed by the Judiciary.
Reported to Parliament and the Founder as evidence and measurement limitations.
