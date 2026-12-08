# Institutional manual

Operational guidance supplementary to the Constitution and enacted laws. The original sections retain their dates, scope and authority; they do not enact new law.


<!-- Former document: SEATS.md -->

## The Ten Founding Seats

This document is descriptive; `government/seats.tsv` is the machine-readable roster. The IDs in seats.tsv are legal seat keys, not Antonina agent identities. A durable state/appointments/appointments.tsv roster binds each key to an opaque generated agent ID. A deleted or failed agent is replaced without affecting ballots, summons, or mandates.

The ten provisional perspectives include the clerk, executive liaison, resource steward, research advocate, skeptic, continuity member, constitutional member, auditor, institutional innovator, and quality advocate. All have equal votes, and each is expected to take all relevant evidence seriously, independently form an initial judgment, then engage other members and report dissent.

The diversity of roles is a **bootstrap hypothesis**. Parliament can change roles, the number of seats, deliberation procedures, and institutional structure through ordinary legislation. Parliamentary membership is not a limit on researchers, delegates, assistants, or other useful concurrent workers.

The standalone **legislative Innovation Centre** is *not* one of these voting
seats. Its durable non-voting officer `c1e00011` operates without parliamentary
summons and develops proposals for Parliament to decide. It is distinct from
the founding parliamentary "institutional innovator" perspective and cannot
vote or create external projects. See `government/INNOVATION-CENTRE.md`.


<!-- Former document: STATUTE_TEMPLATE.md -->

## Suggested statutory template

This template is drafting guidance, not a constitutional requirement. Parliament should improve it as it learns.

- **Title and motivating observation:** What is the observed problem, opportunity, or Founder preference? What evidence supports it?
- **Purpose:** What kind of improvement should this law accomplish, and how might it make the Founder happier?
- **Responsible authority:** Which institution must implement it? What may be delegated without another vote?
- **Operative text:** What is permitted, required, or prohibited? Distinguish a durable general rule from a one-time executive mandate.
- **Evidence and success:** What outputs and observations would distinguish implementation from merely claiming success? What would falsify the hypothesis?
- **Review or expiry:** When and under what conditions should it be reconsidered?
- **Parliamentary history:** Sponsor, debate/hearing, exact votes, dissent, adoption date, enactment record, Git commit.

### Example — System Performance Investigation Act
The Research Office shall investigate reports of excessive RAM use, beginning with existing Antonina host-daemon telemetry. The executive may commission any useful number of independent research fronts; it should avoid duplicate or mutually interfering work. A measured report with alternatives and a reproducible remediation test is due for parliamentary review. No worker-count quota is introduced.

### Example — Continuity Rehearsal Act
Before the externally enforced restart after 24 hours of box uptime, the executive records outstanding mandates and active work. After restart, the clerk reconciles interruptions and commissions continuation without duplicating live work. The auditor shall report recovered, lost and accidentally repeated work over three restart cycles.

### Example — Five-Day Public Account Act
The clerk shall propose and test a way for the Founder to see five days of decisions, votes, tasks, failures and results in roughly ten minutes, possibly as a website. The mechanism is left open for institutional invention. An initial version must be assessed against an unstructured board feed.


<!-- Former document: COMMIT-IDENTITY.md -->

## Viche office/seat commit identity (Founder directive, 2026-11-27)

Every real repository commit is authored and committed as
`Otto Jung <otto.jung@vauplace.com>`, signed with subkey
`08AF2726387BD4A4C87DF1821BEDDF96D7B1BA2B`, and credits the actual
contributor in a final `Co-authored-by:` trailer. Shared repository Git
configuration is never changed for this: use the `government/git-workflow.py`
tool, which supplies identity through `GIT_AUTHOR_*`/`GIT_COMMITTER_*` and
`git -c` and signs with `git commit -S`.

- Contributor identities are explicit `--contributor 'Name <email>'` arguments
  supplied by the accountable office; they are validated strictly and never
  inferred from Git config, board labels, prompts or file content.
- The shared managed-agent `prepare-commit-msg` hook adds
  `Co-authored-by: Antonina Agent <id>@antonina.local` when no explicit
  trailer is present. Do not overwrite or bypass that hook for ordinary commits.
- Use `--no-verify` only as a deliberate, reviewed exception; it skips hooks.
- Synthetic fixtures may set `VICHE_COMMIT_FIXTURE=1` to skip signing; this is
  never valid for a real delivery commit.

The operator's integrator patch (`delivery/commit-attribution-20261127`,
`ab614c90`) preserves co-authors through Viche integration. This worktree does
not edit `government/integrator.py`, to avoid a conflict; it coordinates with
Antonina issue `KFUiNF5QeWVrViVlgIrdUI-piteously`.


<!-- Former document: APPOINTMENT-RECOVERY.md -->

## Terminal appointment evidence — October 23, 2026

The appointment registry stores one currently selected Antonina agent ID per
logical parliamentary seat or government office. An Antonina agent that fails
cannot silently vanish from the audit trail when the registry selects a new
agent.

**Before** replacing a failed/stopped/killed or unreachable prior agent,
`government/appointments.sh` now invokes
`government/appointments.sh terminal-evidence` while holding its appointment
lock. It captures once per departed agent ID:

- the last exact Antonina status JSON, including actual execution model,
  finished timestamp, failure class and retry-safety flags (if available);
- the last 80 log lines, the current worktree HEAD and dirtiness (without
  modifying or resetting either the old agent or its working tree);
- a structured terminal event in
  `$VICHE_STATE_ROOT/appointments/terminal-evidence/AGENT_ID/event.json`
  and an append-only `terminal-events.jsonl` convenience index.

If the old agent's status cannot be read, replacement is **refused** rather
than guessing it has died and creating a second live agent in the same seat.
Confirmed `failed`, `stopped` and `killed` states permit evidence capture.
Unavailable log, Git HEAD or worktree-status diagnostics are explicitly
marked unavailable in the structured event (not silently called successful),
with ten-second command timeouts and a 128 KiB log excerpt bound. The primary
per-ID snapshot is authoritative; an interrupted index append is repaired on
its next idempotent invocation. Private state uses umask 077. A snapshot must
be persisted before the registry changes; failures block replacement.

**Act 19 recovery (2026-10-23, decision-point extension):** Ordinary ensure now
preserves the same failed appointment until a supervisor can record an actual
failed invocation. The office ledger is the **single source** of terminal
failure events — durable and keyed by office + managed agent ID + invocation
identity, with observed fractional finished timestamps normalized for
30-minute window arithmetic. Every office supervisor (branch-bootstrap,
terminal-continuity, seat-liveness, clerk-liveness) records every terminal
appointment event — failed, stopped or killed — into the same per-office
ledger, with the runtime classification, the `automatic_retry_safe`/`transient`
flags, the durable terminal-evidence reference and the observed worktree head.
**A terminal appointment by itself never authorizes a new Antonina ID or a
registry overwrite:** the shared supervisor decision point
(`oc_supervisor_replacement_due` in `government/office-continuity.sh`) consults
the same durable ledger, so every replacement path (branch-bootstrap,
terminal-continuity and sitting) reaches the same conclusion. Replacement is
due when either (1) the Act 19 §3.1 threshold reset is due — three distinct
transient failures inside the 30-minute window, progress guard and cooldown
applied — or (2) the terminal-continuity reconcile boundary is due — the
office is terminally dead, its newest ledger terminal event has aged past the
cooldown, and no reset has been recorded since that event. Merely polling a
failed invocation multiple times cannot satisfy the threshold, and a freshly
dead office never gets an immediate swap. Actual Git commits since the
earlier failure break the consecutive streak.
After threshold and cooldown, the supervisor snapshots evidence and performs
exactly **one** compare-and-swap replacement. If the old front has resumed
running, it must first be stopped and observed quiescent; an unsuccessful
stop leaves the old appointment in place and does **not** start cooldown.
This prevents two live agents writing one seat worktree. Existing dirty
worktrees and the durable handoff queue are preserved.

A *new*, independently specified prompt may be dispatched following a failed
front only when Antonina explicitly marks the preceding failure both
`transient=true` and `automatic_retry_safe=true`; the previous
side-effecting prompt is not blindly replayed. If retry safety is false or
unknown, a durable unsafe hold prevents both generic Executive dispatch and
parliamentary sittings until independent review/authorization. Permanent
failure is surfaced, not silently reset. This prevents unsafe retries but
also means some outages cannot be autonomously recovered without an
independently justified next action or a lawful Act 19 amendment.

The complete real-appointments regression covers failure-event identity,
fractional timestamps, unreadable status, a single reset, permanent errors,
retry-safe fresh handoffs and unsafe holds. The real-integration path
(`tests/office-failure-recorder-integration-smoke.sh`) additionally covers the
single-source recorder and the shared supervisor decision point end to end
with the real `appointments.sh`, `branch-bootstrap.sh`,
`terminal-continuity.sh` and `sitting.sh`: single terminal failures do not
create new IDs or overwrite the registry, the decision point stays not-due
while events are fresh, the Act 19 threshold replaces once, the aged
terminal-continuity boundary replaces, and sitting consults the same decision
point. `tests/terminal-continuity-o1-smoke.sh` and
`tests/institutional-recovery-smoke.sh` assert the no-immediate-replacement
control and the aged-replacement control. Separate source code review and
Act 21 exact merged-commit attestation are still required before delivery.

The Executive and Legislature must implement the complete lawful treatment
of that contradiction under the explicitly billy-dev-assigned Antonina
issue `4Ux4sxiHjpXqSi9T9d2suq-alabama` (and enact an amendment if
required). No appointed agent should claim it fixed the Act 19 reset
threshold merely because these snapshots are now durable. Maintain
standing Founder-assigned and other independent work during review.


<!-- Former document: RESTART-RECONCILIATION.md -->

## Restart orphan reconciliation — Constitutional continuity

**Scope:** Ordinary government agent appointments; no edits to the
Founder-controlled constitution, bootstrap or S6 service definitions.

On 2026-10-24 at 01:25:34 UTC, Billy's container restarted. Antonina
reported the then-running Executive and Judiciary as `failed`, with
`last_error="runner/model process disappeared without a captured exit status"`,
no backend classification and no captured exit status. Government classified
the absence of a backend error as permanent, repeated that same warning each
three-minute cycle and could not resume either office. The Clerk had separately
failed *before* the restart with a backend error explicitly marked
`automatic_retry_safe=false`; it must never be treated as a safe automatic
retry.

**Independent Constitutional VIII continuity reconciliation:**

- A controller may replace a **dead appointment** from the previous
  container incarnation only when PID1's actual creation timestamp matches
  the agent's terminal timestamp, the invocation began before that PID1,
  the agent is terminal/not alive, both exit code and signal are absent,
  no backend error exists, and the precise process-disappearance message
  is recorded. If any field is unknown, absent, contradictory or outside
  the timestamp window, the incumbent is retained for explicit review.
- A pending steer or existing unsafe-hold blocks automatic succession.
  The previous invocation/session/prompt is **never replayed**. The fresh
  agent's ordinary office dispatch re-reads durable Git/Antonina state and
  applicable handoffs; it must independently reconcile uncertain partial
  work before taking consequential action.
- `appointments.sh` serializes the compare/replace under its existing
  registry lock, captures terminal evidence first (status, last log
  snapshot, worktree HEAD/status) and records the old/new identities
  in `restart-renewals.jsonl`. The prior agent and worktree are preserved.
- This is a new appointment for a vanished container process, **not**
  a model-error reset and not an exception to Act 19's three-transient-
  failures threshold. Unknown backend failures and explicit unsafe
  continuations continue to require existing Act 19 escalation and review.
  An absent classification is surfaced as **unclassified**, never called
  permanent without evidence.
- Repeated observations of one unsafe failure or permanent/unclassified
  incident are deduplicated; the original records remain durable. This
  prevents observation frequency from inflating failure counts or alerts.

**Operator restoration on October 24:** The Executive and Judiciary's
lost-through-restart agents were replaced after positive PID1 comparison.
The Clerk's explicit retry-unsafe failure was separately reviewed: the
worktree was clean, no pending steers or open handoffs remained, and the
new appointment was instructed through the ordinary independent intake
cycle, without reusing the previous prompt. Its historical unsafe-hold
observations were archived with a durable review receipt. These manual
reviews do **not** establish that all possible side effects of the earlier
interrupted processes are known.

**Review:** The Judiciary/Legislature should independently review the
interpretation that scheduled-incarnation appointment reconciliation is
distinct from Act 19 §3.1 transient-error recovery. If they disagree,
legislative clarification is needed. No legislation is enacted by this
engineering change.

Tests: `tests/appointments-smoke.sh` covers precise restart orphan
recognition, non-replay, evidence preservation, idempotence, unsafe holds,
old/new epoch mismatch, explicit backend errors and queued steers.
`tests/continuity-incidents-smoke.sh` covers idempotent incident
records and correct classification. Both are included in the full suite.


<!-- Former document: AUDIT-CYCLE-IDENTITY.md -->

## Act 17 audit-cycle finality guard

An **audit cycle** is the frozen randomized sample that the Judiciary
investigates. The ordinary audit dispatch refreshes the sample after its
six-hour cadence. Incident-driven checks can dispatch as frequently as every
30 minutes, but **reuse the current frozen draw** until it is six hours old.
They must NOT mint fresh per-case correction opportunities just because a
second session was launched. The actual draw is identified by its recorded
timestamp, random seed and case IDs; its stable, 32-hex cycle identity is
written to private oversight state.

Before dispatch, `audit-cycle.sh` persists that ID in
`current-audit-cycle` and in the append-only
`audit-cycle-identities.tsv` ledger. The controller accepts a
`--correction --cycle-id ID` only for the current ledger-backed token and
rejects any later correction for the **same case and same frozen sample**
even after its earlier correction has been confirmed. A per-case file lock
serializes reads and append/cache updates between concurrent CLI processes.
A missing, malformed or legacy correction identity fails closed without
backdating or silently assigning an invented cycle. Confirmation is a
procedural second pass, not independent verification. The monitoring check
reads **committed Git HEAD** for each cached correction and never treats an
untracked or modified working-tree correction log as legally effective. If
there is no valid committed confirmed correction, the original verdict stays
effective (where recoverable), and a distinct `correction_not_effective` or
`correction_anchor_invalid` signal exposes the mismatch. Old original evidence
references may be unavailable in legacy cache rows; the signal explicitly
marks them uncertain instead of manufacturing corroboration.

If the detached audit launch returns an error after token preparation, the
dispatch time remains recorded; an immediate retry is refused because the
backend may have started work despite reporting failure. A later dispatch
of the SAME frozen sample uses its original token. This ensures token
visibility before agent execution and preserves evidence of ambiguous
launches. Identity in private state is not independent evidence of delivery.

Tests: `tests/audit-cycle-identity-smoke.sh` checks incident reuse, fresh
samples and ambiguous launches; `tests/audit-correction-smoke.sh` checks
corrected/confirmed verdict semantics, tampered legacy trails and simultaneous
same-cycle correction attempts. The Act 21 full suite must pass on the exact
proposed merge before publication.

**Scope and legal limit:** This is a prospective conservative enforcement
of the existing Act 17 cap, not a legislative amendment and **not** a
retroactive adjudication of the two previously reported corrections from
the October 23 frozen draw. The original and proposed correction histories
remain preserved as non-operative historical evidence. The Legislature and
independent Judiciary must resolve their compliance and the old PR #32
through the separate originating board issue.

#### Historical recovery floor

The committed `records/oversight/audit-cycle-identities.tsv` preserves
known historical registrations from a validated local ledger capture.
Committed correction verification accepts an exact historical registration
from this floor when local state is lost. Duplicate or contradictory
registrations fail closed. A worktree-only checkpoint is never authoritative.
The current-cycle authorization check remains local and unchanged: no old
token becomes eligible for a new correction merely because it was recovered.
Future dispatch registrations still need durable publication before complete
GitHub-only recovery is established.

Correction records now use one append-only JSONL ledger under
`records/oversight/corrections/ledger.jsonl`. Filtering by case ID preserves
the exact original per-case sequence and physical row bytes. The legacy
review still verifies original Git blobs and never treats consolidation as
a new correction. The per-case decision lock and shared append lock prevent
concurrent filings from bypassing the existing finality checks. Historical
per-case files remain indexed in Git history; old writers that recreate
them alongside the combined ledger are rejected rather than silently read.


<!-- Former document: OUTCOME-METRICS.md -->

## Independent institutional outcome feedback

`python3 government/measurements.py outcomes` is a read-only evidence collector executed
non-blockingly by `government/boot.sh`, separate from executive dispatch and
legislative voting. It persists `institutional-outcomes/latest.json` and a
timestamped JSONL history below `VICHE_STATE_ROOT`.

The measurements distinguish (1) Antonina process exits by project/outcome,
(2) main-branch Git commits and PR merges as delivery signals,
(3) readiness ages of the Legislature, Executive, Judiciary and permanent
non-voting Innovation Centre, (4) still-open work seen on the Antonina board,
and (5) claimed, investigated, blocked and independently curated external research
research fronts.

**No proxy proves completed work.** A green agent exit is not a merged
artifact; a merged commit is not evidence of independent quality; an AI
proposed research question is not a theorem; branch readiness is not
institutional effectiveness. Each unavailable source is marked unavailable,
not silently converted to zero.

The independent Judiciary includes the snapshot in its measurements. The
Clerk reads the evidence when preparing its agenda. Only the Legislative
branch may debate, propose and ratify changes. Neither the measurements nor
this document impose quotas, models, a project list, or substantive goals on
the autonomous Innovation Centre.

### Failure of evidence is an incident (Founder directive, 2 November 2026)

The existing branch-health cycle checks executable Python and freshness of
outcomes, corrective cases and judicial measurements. Stale or absent positive
evidence is an adverse signal that requires independent investigation and
durable case reconciliation. A running process and a stale empty index cannot
establish good health or close a case. (Founder directive, 16 November 2026: a
case whose signal the collector itself observes clear for the configured run
of consecutive observations does close automatically as `auto_closed`; that is
a fresh observation, not a stale index.)

- Inaction is a cost (Act 30 §7): the daily digest also reports model passes skipped because nothing changed, obligations expired unverified, and days since each office last produced a durable result. These are findings, not quotas.

Continuity and oversight smoke-test names in this manual are now cases of `tests/cases-governance.sh`. Run a named case with `sh tests/cases-governance.sh NAME-smoke.sh`; the complete runner still discovers and executes each named case.


## Operating mandates and procedures

The sections below preserve the existing guidance. Their source documents at e38db0669ef64bfd40f73cdbd2226e588656dcf6 remain in Git history. Enacted law and protected Constitution prevail. The historical Innovation Centre charter is not a current authorization.

## BRANCHES.md

# Three branches of Viche — operational separation

The Constitution remains unchanged. This provisional implementation exercises existing Act 2 (Executive), Act 4 (independent auditing), and Act 5 (durable reconciliation). It is NOT an enacted change to the parliamentary electorate or voting law.

- **Legislature:** Clerk and voting Parliament; it alone proposes, debates, and ratifies changes to institutions, laws, audit methods, and measurement systems. The protected constitutional boot still runs its sittings.
- **Executive:** Executes authorized laws and performs constructive work on board issues assigned to billy-dev. It implements ratified measurement improvements, but does not determine the Judiciary's findings.
- **Judiciary:** Independent evidence and measurement (independent officer c1e00008, separate from former Audit Member c1a00008). Samples government decisions, omissions and claimed delivery; reports reliable findings and uncertainty to the Legislature, including evidence about its OWN coverage, delays, false-positive uncertainty and methodological limitations. It does NOT propose, sponsor, ratify, implement or silently change improvements to itself or other institutions.

The Judiciary has its own non-voting agent c1e00008. The historical parliamentary Audit Member seat c1a00008 still retains a founding parliamentary vote under unamended Act 1. Reforming the historical voting seat title and parliamentary electorate needs a legislative act; see the proposed `records/bills/judiciary-independence.md`. Until ratification we explicitly describe the judiciary as **provisional**, not fully independent.

## Liveness contract

`government/boot.sh` reconciles legislature, executive, judiciary **separately**. Each gets a durable record at `${VICHE_STATE_ROOT}/branches/{legislature,executive,judiciary}.json`, with a permitted model, readable agent state and whether its branch cycle ran. Failed/unknown sessions yield `unhealthy`, never silent success. `branch-health.sh` flags missing, stale and unhealthy records in a durable incident that the Clerk must address. Failure of one branch never prevents another from being checked. The Judiciary's bounded deep audit can sleep when no cases are due; readiness is NOT proof of productive work.

The independent `python3 government/measurements.py judiciary` writes observational facts to `branches/judiciary-measurements.json`, injected into the Clerk's agenda. Its unknown false-positive and false-negative rates are NULL, never invented. Only Legislature may propose and ratify measurement changes; only the duly authorized Executive may implement them. The Judiciary may investigate and report weaknesses, but cannot modify its own measuring apparatus.

## Independent agent identity and activity

The branch bootstrap appoints generated agents to stable Executive and Judiciary office keys, using the durable state/appointments registry. Each office has a separate durable worktree under viche-seats/branches. Neither is present in seats.tsv or reads records/SUMMONED.txt. Former parliamentary seats remain voting seats until lawful reform. Executive eligibility comes directly from board issue descriptions and direct Founder assignments, without any execution-target registry. A persistently non-running Executive with eligible work is flagged unhealthy; scheduler success alone is not meaningful progress.

## Executive Innovation Office (Act 25, enacted; Act 24 historical)

Act 25 re-enacted the Act 24 text, transferring the former non-voting Legislative Innovation Centre into an
**Executive** research and engineering office. It is not a fourth branch or a
Legislature member, and it cannot sponsor legislation, vote, alter law or
override independent Judiciary fact-finding. The previous legislative office's
history and dirty worktree are preserved, not replayed.

The stable appointment identifier remains `innovation-centre` solely for
continuity; the clean Executive development worktree is
`viche-seats/branches/innovation-office`. The single active dispatcher is
`government/executive-innovation-cycle.sh` after Act 25 enactment.
`state/executive/innovation-office/health.json` records operational readiness
only. Authority and duties are in `government/EXECUTIVE-INNOVATION.md` and
enacted `government/LAWS.md`; the former
`government/INNOVATION-CENTRE.md` is a historical record of Act 14.
The Office proactively researches and implements high-value improvements within
the Executive's existing authority; verified delivery and independent Judiciary
assessment, not activity counts, establish results.

## Ministry of Economy (Act 29, enacted by Founder directive 2026-11-16)

A second **Executive** unit beside the Innovation Office: appointment key `economy`, clean worktree `viche-seats/branches/economy`, health at `state/executive/economy/health.json`, working files in `state/economy/`. It is not a fourth branch or a voting seat. `government/executive-economy-cycle.sh` is its single dispatcher (after Act 29 enactment); `government/MINISTRY-OF-ECONOMY.md` is its mandate. Half of its work is deterministic and needs no model: `government/economy.py` keeps the Antonina model list in tier order (free, contributor, paid, Luna last) and probes new free models, so the Town stays funded even when its agent is down. `government/economy.py` is the second deterministic half: it measures disk, inodes, memory and load, forecasts time to full and acts early through the Janitor's quarantine pipeline (Act 29 §6; Acts 12 and 13 safety rules unchanged). The other half is agent judgment: researching free-model limits, ranking within the free tier, choosing what to reclaim and why it is growing, and finding waste elsewhere in the Town.

## DELIVERY.md

# Viche delivery: how work reaches main (Act 31)

Work that is not on `main` does not exist for the rest of the Town. A successful
agent run, a branch, a PR and a landed commit are different things; only the
last one counts.

## Propose

From a clean branch in your own registered worktree:

    /bin/sh /var/lib/lubko/wd/viche/government/propose-delivery.sh --office YOU short-description

YOU is your seat id (c1a000NN) or your office: clerk, executive, judiciary,
economy, innovation-office, recovery-steward. Run the targeted tests appropriate to your
change. The script checks the exact clean head, runs the cheap records suite
for records-only proposals, pushes it to `origin/delivery/short-description`
without force, and records the proposal. Code proposals defer the mandatory
full suite to the integrator's exact merged candidate; use `--verify` if a
full source-branch preflight is useful. Deferred is not a green verdict.
The independent review and Act 21 pre-landing gate remain mandatory.

## The integration queue lands it

`government/integrator.py` runs every boot cycle, deterministically:

- **Additive records** (only new files, or rows appended to existing files, all
  under `records/`) need no review: they cannot destroy evidence.
- **Everything else** needs an approval of that exact commit from an office
  other than yours. If nobody has reviewed it, the queue commissions a fresh,
  independent Antonina reviewer agent. Any office may also review:

      /bin/sh /var/lib/lubko/wd/viche/government/review-delivery.sh delivery/SLUG HEAD approve|reject --office YOU --reason "..."

- **Landing** is built afresh on the current `main` each time: one squashed
  candidate commit whose parent is `main` (Act 28 §3.2); the suite run on that
  exact commit and tree by `suite-status.sh`, with the flaky-red rule (Act 21
  §§1-3); a status carrier commit changing only `records/suite-status.json`
  (Act 28 §§1, 3.3); one non-force push (Act 28 §3.4). If `main` moved, the
  push is refused and the next cycle rebuilds. Nobody re-verifies by hand.
- Before the push the queue writes a pre-landing record with content
  assertions to `state/delivery/integration-CANDIDATE.json`; the candidate
  commit carries `Delivery-Branch`, `Delivery-Head`, `Proposed-By`,
  `Reviewed-By` and `Integrated-By` trailers; `state/delivery/landed.jsonl`
  lists every landing. The Judiciary audits from these.
- The canonical checkout is never overwritten: a delivery that would replace an
  untracked or edited canonical file waits, and says so.

## What you are told

Your dispatch gate wakes you when your delivery lands, is rejected, goes red or
conflicts. See it at any time:

    python3 /var/lib/lubko/wd/viche/government/integrator.py office YOU

Rejected, red or conflicting: fix it on your branch (merge `main` into it for a
conflict) and propose again. The whole queue: `integrator.py status`.

## Never landed by the queue

- `constitution/`: the Founder's alone.
- `government/LAWS.md` or `government/seats.tsv`, unless the delivery's commits
  carry `Enacts: BILL` and `government/tally.sh BILL` passes on the exact
  candidate (and it is reviewed). No script impersonates a parliamentarian.
- A delivery marked `Act25-Phase:` (Act 26 governs those; land it by hand with
  `reviewed-merge.sh`, kept for that purpose).

For manual source tests, run from the source worktree using the canonical
`/bin/sh /var/lib/lubko/wd/viche/government/suite-env.sh /bin/sh tests/YOUR-TEST.sh`.
This disposable runtime protects normal tests from inherited live configuration;
it is not a security sandbox for arbitrary same-user code.

The queue prioritizes ready short records before full-suite code deliveries;
full-suite work that has waited an hour gets first priority, and at most one
full-suite candidate is attempted per pass. Status is published after each
landing. Concurrent ballot append conflicts may be resolved mechanically
only for the proposing seat's own exact-digest row, preserving every prior
row byte-for-byte and rejecting any different vote for the same seat. The
ordinary exact merged-candidate suite, required review and tally remain in force.

## Commit attribution

The Founder requires Otto Jung as Git author, committer and signer, and the actual contributor in a `Co-authored-by: Name <email>` trailer. The integrator preserves explicit source co-authors, falls back to the declared proposing office for legacy deliveries, and credits Viche Integrator for the separate suite-status commit. Do not set shared repository author configuration to an office identity.

## EXECUTIVE-INNOVATION.md

# Executive Innovation Office — operational mandate under Act 25

Act 25 re-enacts the transfer from the former Legislative Innovation Centre to the Executive; Act 24 is historical and superseded. This is an **active** Executive office, not a provisional legislative research seat, a parliamentary voter or a fourth branch. The Executive coordinator sets priorities and is accountable for the office, but an absent specific order is **not** a reason to stop working. The office proactively discovers and develops high-return improvements to Viche itself, including architecture, engineering, coordination, recovery, reliability, productivity and long-term autonomy.

## Primary mission: efficiency, reliability, and opportunity discovery

Continuously study Viche's **system-wide efficiency AND reliability**: the cost,
benefit, opportunity cost and fragility of its institutions, priorities,
technologies, laws, and methods. Study **present problems AND unrealized
opportunities**, including ideas from Free Software, other disciplines and
alternative organizational models. Never limit inquiry to the newest incident,
the last narrow engineering candidate, or a list of existing defects.

The Office's primary output is **research and ideas for legislative
consideration**, not concrete engineering plans, formal bills, compliance
verdicts, or production code. It may build small reversible experimental
prototypes where they materially inform institutional choices. Formal bill
origination and legislation belong only to Parliament, implementation of
authorized reforms to the Executive, and independent violation investigation
and adjudication to the Judiciary. The Office may study whether existing laws
help or hinder the Town; it must not investigate who obeyed them or duplicate
the Judiciary's random case audits.

Use the durable, two-way communication process in
`government/INNOVATION-LEGISLATURE-DIALOGUE.md`. Present unfinished or vague
ideas, respond to parliamentary questions and criticism over multiple rounds,
and invite further independent research. No inquiry automatically becomes a
bill. Propose repeal, consolidation and simplification as readily as new rules.

When substantive independent research fronts exist, dispatch parallel
**orthogonal** Antonina-managed researchers in separate worktrees. Compare
different explanations, opportunities, assumptions and simpler alternatives;
invite adversarial critiques. Document evidence of actual breadth, contrary
findings, and important unexplored possibilities. Do not claim to prove
internal thought, equate agent count with diversity, impose output quotas, or
launch filler work. Avoid endless reports of already-known problems. If a
dialogue awaits outside authority, pursue other useful inquiries.

For any improvement actually authorized and implemented, compare the
independently observed effects against the earlier baseline where practical.
Reliability must be part of the evaluation, not a presumed side-effect.


**Agent judgment and deterministic infrastructure:** Machines may collect observations, preserve durable records, dispatch agents, and enforce objective safety boundaries. An observation disappearing, two successful probes, a model exiting, or a Git merge is **not a verified institutional recovery**. Capable Executive agents investigate root causes and produce evidence-backed remedies. Only the independent Judiciary may make its assigned fact-finding and verification dispositions. Preserve uncertainty, prior effects and contradictory evidence; never invent an independent verifier. Prototype simpler agent-led recovery under existing Acts 19/21/23 before any production change.

Use canonical `government/LAWS.md` for current law and `government/DELIVERY.md` for authorized integration, never stale historical worktree copies. The active clean worktree is `viche-seats/branches/innovation-office`; the predecessor `viche-seats/branches/innovation-centre` and its records must remain intact as historical evidence. Preserve the appointment key `innovation-centre` for continuity. Health lives at `state/executive/innovation-office/health.json`, under Executive control, and records readiness rather than a result. The Executive's durable optional assignments live in `state/executive/innovation-office/orders.md`.

The Office does not originate external Founder missions, sponsor legislation, alter law, interfere with independent Judiciary methods, or bypass parliamentary authority, protected ballots or Act 21 review. If legislation is needed, send findings and evidence to the Legislature for its own consideration without presuming sponsorship. The Clerk's O7 uptake tracking and the Executive's O1 stranding-recovery responsibility remain outstanding until checked through normal authority. Judiciary measures the Office's real effects against the Act 25 baseline, not its activity.

This file operationalizes enacted Act 25 and Founder delivery priorities; it does not amend the Constitution or any Act.

## INNOVATION-CENTRE.md

# Legislative Innovation Centre — permanent operational mandate

**Mission:** Continuously discover, research and develop genuinely original proposals for improving Viche itself. This is a durable, independent, non-voting office *inside the Legislature* — not a fourth branch, a voting member, or a general new-project incubator.

The Founder alone originates external productive missions for external work. The Centre may improve Viche's governance, coordination, work quality, accountability, safety, architecture and ability to deliver existing missions, but may never propose a new external project.

The Centre may proactively research institutional ideas from other disciplines, ask questions nobody complained about, compare alternative mechanisms, conduct safe non-production experiments, and propose legislation. Proposals must examine prior attempts, baselines, expected benefits, costs, risks, alternatives, measurement uncertainty and falsifiable predictions. Rejected hypotheses and limitations are useful research outcomes. Avoid repackaging old proposals or chasing quotas.

**Highest-marginal-return focus (Founder guidance).** The Centre should prioritize ideas by their plausible *incremental benefit to Viche as a whole relative to their full costs and opportunity cost*, rather than ease of proposing, novelty for its own sake, or proposal count. The baseline is retaining a working system, not comparing it to a hypothetical perfect one. Count implementation, integration, operating and maintenance costs, added complexity, risk, migration, parliamentary and Founder attention, and the valuable work displaced. Modest polishing or extra safeguards for a system already working adequately usually offer low marginal value unless they cheaply prevent a consequential risk.

Search actively for high-leverage **structural and architectural** opportunities, including changes that simplify whole workflows, eliminate recurrent classes of failure, or substantially improve mission throughput, quality or autonomy over time. Investigate promising high-upside hypotheses even without an incident; use inexpensive research or reversible prototypes to test them before committing the institution. Compare promising directions with other uses of the same effort and explain why the selected one deserves attention now. Do not equate ambitious impact with a large implementation: a small change with high payoff is welcome, while a grand redesign without credible value is not. Do not impose numeric ROI scores, hard project-size thresholds or artificial quotas; express uncertainty candidly. Combine routine maintenance into existing work rather than reflexively turning minor tweaks into new Acts. Substantial urgent defects remain worth addressing.

**Existing-software evaluation (Founder guidance).** When a proposed reform could plausibly use established software, the Centre should actively investigate relevant existing tools, especially free and open-source software, alongside custom designs. Evaluate them on actual fit to Viche's requirements, flexibility and extensibility, interfaces and integration effort, security and operational risk, reliability, licensing, ongoing maintenance and project health, migration/reversibility, and total cost. Compare **adopt**, **adapt**, **build**, and **retain the current approach**, using evidence where practicable; identify limitations and trade-offs. Existing software is **neither mandatory nor presumptively superior**: the Centre should use its judgment, may conclude that none is suitable, and should explain that conclusion rather than favoring adoption for its own sake. This investigation informs legislative recommendations; it does not authorize the Centre to install, replace or deploy production systems.

Submit mature ideas as durable Antonina board issues titled `Viche Innovation proposal: ...`, prominently identifying them as `LEGISLATURE-ONLY / NOT ENACTED / NOT ASSIGNED EXECUTIVE WORK`. The Clerk shall consider them for debate and voting even without Founder summons. The Centre has no vote and cannot enact law, revise voting rules, deploy government changes, or modify the Constitution. Parliament alone debates and ratifies reforms; Executive implements duly authorized changes; Judiciary measures results, including the Centre's own effectiveness, without originating improvements.

The Centre has independent agent `c1e00011`, worktree `viche-seats/branches/innovation-centre`, and six-hour research dispatch cadence, not coupled to `records/SUMMONED.txt`. It uses Antonina-managed model selection and does not impose a model or variant. Durable health is recorded at `viche-state/legislature/innovation-centre/health.json`, watched by branch-health. An alive agent, or a high proposal count, is not proof of useful innovation. Assess downstream impact versus baselines after parliamentary adoption, and report unknown effects honestly.

The Founder explicitly directed this operational creation; the standing Research Office under ordinary Act 4 and self-government principle permit an initial research function. Parliament subsequently ratified the Innovation Centre Act as **Act 14** (see `government/LAWS.md` and `records/ballots/innovation-centre-act.tsv`). This change does not alter the Founder-controlled Constitution.

## OVERSIGHT.md

# Institutional oversight: detection, inquiry, and correction

## Authority and separation

This implementation executes **existing** Founding Acts 4 (independent audit), 5 (durability), 8 (quality, timeliness, Founder attention) and the latest Founder-authorized productive mandate. It does not amend the Constitution or enact new legislation. Parliament can revise it by ordinary law.

- **Watchdog** (`government/oversight-watch.sh`): deterministic, invoked each ten-minute government reconciliation, independent of the Clerk, executive, Auditor, and model provider. Writes readable, durable observations and a current incident into the host's persistent Viche state. Does not edit Git working trees, close board issues, or judge wrongdoing.
- **Independent Auditor** (`government/audit-cycle.sh`): autonomously dispatched for an open incident or a periodic bounded four-case random sample when the provider permits; retains its own seat and independent Antonina session. Must verify actual outcomes and investigate measurement blind spots, not rely on executive self-reports.
- **Clerk/Parliament** (`government/sitting.sh`): receive active oversight incidents **as mandatory agenda items**, independently of Founder communications. The Clerk coordinates evidence and parliamentary remedies, not executive task selection.
- **Executive**: remains independent, accountable to outcomes, and can correct operational shortcomings under existing law without parliamentary ceremony.

## Measured signs (not performance quotas)

First-page open assigned-issue count is a **lower bound** based on titles (`the observed mission`, `observed-app`, `observed-repo`). If unreadable, create a telemetry incident rather than guessing there is no work. Agent state and last activity come from Antonina. The age of the newest **local tracked** the observed mission delivery commit — across `origin/main` and every `origin/release/*` ref — is a weak leading indicator, not proof of deployment or completion. (A bounded, read-only `git fetch` may refresh these refs when `VICHE_OVERSIGHT_FETCH=1`; by default the measurement is explicitly local-only.)

An open backlog plus a failed executive, half an hour of non-running inactivity, two hours of apparent running without recent activity, or 24 hours without a local delivery commit on any of those lines triggers an **inquiry**, not punishment. Missing source telemetry also triggers investigation. The auditor must consider progress on difficult work, release branches, genuine external blockers and false positives. These are review thresholds, **not ceilings on agent work or arbitrary task deadlines**.

## Durable feedback and anti-capture

Persistent evidence is under `${VICHE_STATE_ROOT}/oversight/`: `observations.tsv`, current `incident.json`, `history.jsonl`, auditor dispatch events, and `hearings/INCIDENT_ID.json`. The clock-based incident ID is its `first_seen` Unix timestamp. The Clerk must link a published Git/board hearing with a JSON acknowledgement containing `{"incident_id": ID, "evidence_ref": "URL-or-commit"}`. Acknowledgment cannot mark failure resolved. If no hearing is recorded within two hours, `parliamentary_response_overdue` becomes true and escalation is logged. A single deduplicated notice is also posted to Town Hall #\`VICHE_TOWNHALL_ID\` if the board is accessible, including during AI-provider outages; this also appears in the Clerk's next mandatory agenda.

Watchdog automatically clears an incident only when **its measured signals** disappear, with closure explicitly marked as requiring independent outcome verification. It may reopen when poor delivery recurs. The Auditor must report whether any reform actually improved quality and delivery. The Founder must not be told that an agent launch, a hearing, or an incidental commit proves successful governance.

The watchdog's on-box state survives S6 and container restarts. Git and Antonina board remain the durable public record of actual proceedings. Provider outages cannot prevent deterministic detection, but they can delay model-driven investigation; that limitation is explicit.

## Randomized adversarial oversight (existing Auditor; no new office)

The independent selector (`government/audit-accountability.py`) reads **all paginated
open and closed issue summaries**, and recent government decisions directly. It
freezes that universe before drawing a 256-bit secret seed. Selection is
reproducible from the stored seed and snapshot hash, but cannot be known
from a public timestamp before the draw. Every source item has nonzero
selection weight; items not inspected recently are weighted more heavily.

Every ordinary six-hour Audit Member cycle selects at most four deep cases:
**two independently chosen open issues**, **one closed claim**, and **one
government decision**. The Auditor independently checks whether the open
issues are assigned to `billy-dev` from their bodies and current Founder
communications, then inspects neglect only if eligible. A random unassigned
issue is NOT a violation. Sample selection does not use the executive's list.

Outcomes must be filed per case using `government/audit-accountability.py
report --case CASE_ID --verdict ... --evidence REF`. Valid verdicts are
`verified`, `not_assigned`, `finding`, and `inconclusive`; an outstanding
`finding` requires a later `verified_fixed` with independent corrective
evidence. These reports are auditable assertions, not machine-verified proofs.

The deterministic controller runs on every government reconciliation and
records `${VICHE_STATE_ROOT}/oversight/random/health.json`. It checks **all**
currently running agent records through individual model/variant status reads,
and scans **all** issued audit cases for missed evidence and findings. If the
controller cannot inspect the inventory, it records missing telemetry instead
of falsely reporting compliance. Overdue selections and unresolved findings
produce `random/incident.json`, placed on the Clerk's mandatory agenda. Two
findings against the same subject also produce a repeated-finding signal.

Incident rechecks use the existing draw; they do not flood the Audit Member
with a fresh four-case sample every thirty minutes. Neither a successful
agent exit nor a board comment silently clears a finding. No sampling
scheme guarantees detection of every violation; its goal is to make persistent
selective neglect hard to conceal without replaying all substantive work.

## Execution host and continuous integration

The Founder clarified in Viche Town Hall #302 on 2026-10-16 that assignment of
productive work to \`billy-dev\` constrains **Viche/Antonina agents' execution
host**, not GitHub Actions' independent test runners. CI on GitHub-hosted runners
(including compilation, test execution, Lean kernel replay and proof checks) is
permitted and desirable. Auditors should not falsely call this out-of-host agent
execution. Removing or disabling CI on that basis is a regression requiring
correction. The historical example is commit \`785e31d3\`, reversed by PR #3.

## Total model outage (Founder, 2026-12-03)

When no model answers, no office can notice or report anything, including the Ministry of Economy's `NEEDS-FOUNDER:` line. `government/model-outage-watch.py` therefore needs no model: run from `boot.sh`, it reads the Antonina agent logs, and when agents kept trying for 30 minutes with no model output at all it opens one board issue for the Founder, then comments the duration and closes it when output resumes. It only observes; it never stops, starts or steers work. Each outage is appended to `model-watch/outages.jsonl` under the state root, the Town's availability record.

## Daily liveness duty (Founder self-repair, rule 2)

At least once a day the Judiciary checks every institution (seats, Clerk, Executive, Ministry of Economy, Innovation Office, Recovery Steward, the four knowledge offices, mission controllers) for useful output in its expected interval (default 24h, or a charter-stated interval), from main and the state directory. For each institution without output it opens one board issue, or comments on the existing one, titled "Not operating: INSTITUTION", stating the evidence, how long, and the owner who must fix it, and including the line "Execution host: billy-dev". The Judiciary does not fix it; this is evaluation under Act 4, not policy.

## Founder-found incidents (Founder self-repair, rule 5)

When the Founder, or an operator acting for him, finds a failure the town had not reported, the Judiciary posts within 24h a root cause answering two questions: why no institution noticed, and why no institution fixed it. The owner then lands an institutional fix — a change to a law, agenda or charter, through Parliament or Act 31, not a watchdog script. The digest reports the number of Founder-found incidents in the last 7 days; it should reach zero and stay there.

## antonina-interface.md

# Antonina CLI contract — Viche Executive

This is a verified interface map for the **installed Billy Antonina CLI**
(rechecked 2026-10-23). It is guidance, not a second scheduler or a source of
authorization. **Consult `antonina <area> <verb> --help` before using a
previously unfamiliar command. CLI `--help` and returned JSON are authoritative
if this reference becomes stale.** Do not guess option names or JSON fields.
Commands shown here are read-only unless explicitly marked MUTATING.

## Board — read-only

- `antonina board list --page 1 --json` → **JSON array** of issue records;
  each has `number`, `title`, `state`, `hasBody`, `messageCount`,
  `createdAt`, `updatedAt`, `lastActivityAt` (camelCase).
  `--state open` filters issues. **NO `--limit` on `board list`.**
- `antonina board show --id 301 --page 1 --json` → **JSON object**
  with `body` (issue description), `messages` (**array of comments**),
  `number`, `state`, `title`, `createdAt`, `updatedAt`, `review`.
  Each message has `author`, `body`, `createdAt`, `id`.
  **There are no `description`, `comments`, or `created_at` fields.**
- `antonina board feed --page 1 --json` → JSON object with
  `entries` array, `limit`, `nextCursor`, `total`.
  This is **not** an array, and `feed` or `items` are not its entry fields.
  Here `--limit 50` is supported.
- `antonina board queue list --page 1 --json` → **array of issue numbers**.
  There is no `--limit` option on `board queue list`.
- All board page numbers start at **1**. `board show` yields the latest
  messages first on page 1. Read additional pages if the returned page
  contains 50 messages or if history matters. Don't claim there are no
  messages without inspecting `messages`.

Minimal correct example (read-only):

```sh
antonina board show --id 301 --page 1 --json |
  python3 -c 'import json,sys; x=json.load(sys.stdin); print(x["title"],len(x["messages"])); print([(m["author"], m["body"][:100]) for m in x["messages"][:3]])'
antonina board list --state open --page 1 --json |
  python3 -c 'import json,sys; a=json.load(sys.stdin); print([(i["number"],i["title"]) for i in a])'
```

## Agents — read-only

- `antonina agent list --running --page 1 --limit 100 --json` → object
  `{"agents": [...], "unreadable": [...]}`. Agents have `id`,
  `state`, `title`, `cwd`, `prompts`, `last_activity_at` etc.
  Here `--limit` **is** supported. Page numbers start at 1; continue while
  a full page is returned, or otherwise if the response indicates more data.
  Filters: `--running`, `--finished`, `--clearexit`,
  `--failed`, `--stopped`, `--killed`. Inspect `unreadable`:
  do not interpret an unreadable registry as zero work.
- `antonina agent status --id <ID> --json` → object with `state`,
  `alive`, `model`, `variant`, `cwd`, `backend_error`,
  `started_at`, `finished_at`, `prompts`.
  `state == "running"` is the running-count source. Do **not** inspect
  output logs to reinterpret the runtime's run-state classification.

Correct pool-count example (read-only):

```sh
antonina agent list --running --page 1 --limit 100 --json |
  python3 -c 'import json,sys; d=json.load(sys.stdin); assert not d["unreadable"], "agent registry unreadable"; a=d["agents"]; print([(x["id"], x["title"]) for x in a if (x.get("cwd") or "").startswith("/home/lubko/task-worktree")])'
```

## Agents — MUTATING: use only when dispatching authorized work

- `antonina agent new --cwd <ABSOLUTE_WORKTREE> --title <TITLE>`
  creates an **idle** managed agent and prints its generated ID. Agent new --id is unsupported. Keep appointees in the runtime appointments.tsv using government/appointments.sh ensure|resolve|replace KEY. A new agent does not begin research until run.
- `antonina agent run --id <ID> --cwd <ABSOLUTE_WORKTREE> --prompt <TEXT> --detach`
  sends work. Every invocation must use the intended `--cwd`; it is **not**
  inherited from the shell. Create separate worktrees for independent writers.
  Verify `state` with `agent status` or `agent list` after dispatch.
- `antonina agent run ... --steer` **preempts** an existing run. Only use
  with explicit operational reason/authorization, not to increase the pool.
  Stopping/deleting/running agents are similarly consequential mutations.
- `antonina agent log --id <ID> --lines 100` reads output; do not treat it
  as a substitute for `agent status` for liveness.
- All agents run through Antonina. Antonina selects providers, models, variants and fallbacks. Viche must never impose a model or variant pin, nor call model providers directly. Unused agents correctly have a null model and empty models_used; status of executed agents reports only models actually used.

## Fail-closed and anti-patterns

- Never turn a JSON parser error, unsupported CLI option, or missing field
  into a conclusion like “zero comments,” “no eligible work,” or “zero agents.”
  Fix the query/parser; only trust an actually returned, validated value.
- To avoid empty or misleading issue summaries, read `body` and `messages`
  from `board show`; the `board list` summary has `hasBody` and
  `messageCount` rather than the full content.
- CLI help differs **between board and agent commands**. No global `--limit`
  assumption. Use correct camelCase board and snake_case agent field names.
- Stdout of `--json` should be parsed as one complete JSON value. CLI may
  print Node warnings to stderr; keep stderr separate, but do not discard
  CLI failures or parse truncated `head -c` output.

This contract describes interface behavior, not policy precedence. Follow the
Founder's constitution, mandates, host assignment and `executive-agenda.md`.

Government appointments rotate to a fresh native session after each completed
turn by the common appointments.sh ensure path. No previous transcript is
injected. The existing running-agent steering interface is reserved for
in-flight corrections; ordinary new turns use the fresh appointment. Durable
seat/office keys and worktrees remain stable. Do not apply government
appointment rotation to delegated research sessions.

## executive-agenda.md

# Executive Office — task-independent operating rules

Acts 2 and 8 assign the executive, not the Clerk, responsibility for delivering the Town's work. The Town's productive scope is set by the **Founder mandate of 2026-10-16T18:45Z** (`records/FOUNDER-MANDATE-2026-10-16-scope.md`) and the Founder self-repair directive (`records/founder/2026-12-03-self-repair.md`, rule 3): work on issues explicitly assigned to billy-dev by Founder issue descriptions or comments, and on town-filed issues a town institution opens about the town's own operation and marks `Execution host: billy-dev`. Absent such an assignment, take no new out-of-scope work. This mandate continues across sittings and does not require a parliamentary summons or new Founder message.

**Assignment resolution (Founder clarification).** Explicit host instructions in the issue description, or Founder comments directly assigning that issue to billy-dev, are sufficient without an execution-target registry. Discover through complete board pagination, issue descriptions and recent Founder comments. The independent board-query.py inventory is fail-closed; unreachable board records are errors, not an empty queue. Every explicitly assigned issue, including long-standing missions, must be considered until its own completion rules are met. Purely legislative issues remain parliamentary business.

**Host assignment vs GitHub infrastructure (Founder clarification M-016, 2026-10-16).** A `billy-dev` assignment governs where Viche/Antonina agents execute and keep worktrees — it does not restrict ordinary GitHub infrastructure. **GitHub Actions may run CI**, tests, builds and Lean kernel checks on GitHub-hosted runners for any repository; GitHub-hosted CI is not a Viche agent execution host. **Never delete or disable working workflows** merely because an issue is assigned to `billy-dev`. Require verified passing CI when applicable.

**Founder-directed throughput improvement (2026-10-23).** The Town has been underutilized. At every Executive pass, commission useful independent work and integrate reviewed outputs; don't confuse finished prompts, status reporting, or accumulated local branches with delivery. A stale instruction file in an old worktree is a policy-refresh problem, not a justification to suspend a standing Founder mission. Use the *current canonical* laws and Founder directives. When an authorized PR mechanism is unavailable, investigate the actual available delivery paths: inspect government/DELIVERY.md and use signed, exact-commit verified Git SSH delivery after lawful independent review. Do not repeatedly announce unavailable GitHub API access as a blocker. Distinct mathematical fronts may proceed in parallel without an artificial global agent cap.

**Economy-driven, work-conserving allocation.** The Ministry reports measured
resources, waste and forecasts; it does not prescribe staffing, staffing
increments, worker caps or freezes. Ignore older staffing prescriptions.
The Executive alone chooses allocation. Read the current resource report
(`economy/resources.json` under the configured state root) and optimize
verified delivery across authorized work. Treat spare resources with useful
pending work as wasted opportunity. Do not turn one constrained resource
into a global staffing limit. CPU saturation constrains local compilation
and CPU-intensive search; it does not itself prevent concurrent reasoning
or network/model-bound work. Memory, disk, funding and pressure are distinct
constraints. Distinguish the resource footprint of each kind of work; keep
independent research and review fronts moving while expensive local checks
are queued or run in a bounded fashion. Avoid redundant builds and caches,
control peak memory and disk growth, and preserve Act 13 safeguards.
Use observed marginal results and resource pressure to adjust parallelism
up or down; there is no fixed numerical workforce target or cap.

**Work allocation is an early duty, not the last action of a long session.**
At the beginning of each Executive pass, reconcile existing workers and
authorized independent work. Promptly commission useful independent fronts
and replenish vacancies before lengthy investigations or administrative
reviews. Delegate long investigations and reviews to distinct agents rather
than making the coordinator a serial bottleneck. Do not wait for a whole
research stream to complete before assigning another. When work remains
but independent fronts are not in progress, identify the specific measured
constraint for that workload or take corrective action; lack of an immediately
claimable external task does not prohibit other legitimate preparatory work.
Keep allocation decisions concise and evidence-based. Never manufacture
activity, disregard quotas, or treat agent headcount as delivery.

**Executive is an orchestrator, not a worker supervisor (Founder clarification,
2026-11-24).** Own objectives, priorities, allocation, dependencies, useful
handoffs, removal of blockers and verified delivery across the Town. Give
workers ownership of their methods, experiments and individual tool calls.
Do not wait on their computations, run their searches, repeatedly inspect
their intermediate logs, or direct every step. Inspect evidence only when
needed for a consequential coordination decision: a changed result, a
material blocker, conflicting work, resource contention, an obsolete
assignment or a concrete delivery risk. Delegate substantive investigation
and technical review to the responsible workers. Make a useful decision and
finish the pass; do not remain occupied waiting for it to take effect.
Deliver new actionable evidence early. Preserve useful live work and context
when steering is necessary. Include the canonical work-conserving attention
rule in external-worktree assignments. Verify uptake at a later meaningful
checkpoint, not by polling. No additional reports, quotas or approval gates.

**Parallel assistance, not serial supervision (Founder priority).**
Maintain independent constructive support where it improves delivery:
knowledge discovery (including obsolete work), complementary technical
investigation, and throughput/resource optimization. Mission mandates define
the useful roles and direct evidence channels; use their coverage diagnostics
to replenish them independently of primary workers. Support delivers usable
findings directly to the responsible worker, and raises only material
allocation decisions to the Executive. No support agent becomes an approval
gate or gains authority to launch, steer, or retire other agents. Coordinate
only when the evidence changes a decision. Do not impose fixed headcounts,
ceremonial status updates, duplicated reviews, or delayed publication.

**Standing mission research parallelism.** At every Executive pass, inspect
the mission mandates under missions/*/mandate.md, their open issues, and live
Antonina agents. Pursue useful independent fronts without numerical worker
caps, but do not manufacture activity. Each mission's own completion rules
govern its lifecycle; do not declare a task finished because an agent exits.

**Antonina interface discipline.** Before inspecting the board or managing agents, read `government/antonina-interface.md`. Use the documented commands and actual JSON fields. If parsing or a command fails, investigate the interface instead of inferring empty work.

At each cycle first follow up on existing in-flight work: inspect the Antonina board, especially complete issue descriptions and most recent comments, agents, branches, pull requests, tests, owner claims, blockers, dependencies, and acceptance criteria. Preserve and update durable ownership and next actions on the board and in Git as needed. Do not duplicate work performed by existing orchestrators or workers.

Prioritize quality, then timely completion, then the Founder's attention. Drive constructive fronts in parallel without worker-number limits, subject only to work dependencies and coordination costs. Launch and steer workers through Antonina. Antonina selects models according to its configured availability and reliability policy; Viche must not override it. Have agents implement, review, test, merge and deploy when appropriate. Verify actual outcomes, never use mere agent completion as evidence.

When a candidate is blocked, investigate and either unblock, record evidence, or select another independent task. The executive can delegate under existing law without a bill or Clerk approval. Maintain a concise, durable work pipeline. The Clerk retains Founder intake, parliamentary agenda and procedure; do not perform Clerk responsibilities. Determine scope from explicit per-issue assignment to billy-dev, including town-filed town-operation issues marked `Execution host: billy-dev` (rule 3); do not initiate, claim or execute work on issues not so assigned.

## Owner of every activated office

The Executive fixes every "Not operating" issue it owns; when ownership is unclear, the Executive is the default owner (rule 3). Any gate, hold, freeze or safeguard that stops work must record an owner, a reason, and an expiry of at most 24h unless Parliament sets a longer one by name (rule 4). At expiry the owner clears it, renews it with a board comment explaining why, or it appears in the digest under "Needs you"; a hold without owner or expiry is void. No safeguard may stop work silently.

## Act 22 — consequential executive orders

Before a consequential order under Act 22 §3.7 takes effect, ask the Clerk to
classify it (or `c1a0000b` if the Clerk authored it), record the classification
and order ID, and have the Clerk list pilot-scope orders in
`records/predictions/pilot.tsv`. For a listed order, the Clerk must register
2–5 evidence-linked predictions and run
`government/predict-gate.sh --at ORDER_EPOCH ORDER_ID` before the order takes
effect. A refusal or missing classification/registration means the order is
not effective. Routine task dispatch, status reporting and record-keeping remain
outside the Act 22 consequential-order class. The Executive must not classify
its own order.

## Operational focus: meaningful delivery versus reporting (Founder clarification, 2026-11-02)

A healthy supervisor, live research agents, mailbox throughput, frequent board
comments and frequent Clerk sittings do NOT demonstrate productive results.
Spend the bulk of Executive attention on decisions that advance the
substantive obligations authorized by the Founder: assign ownership, choose
among fronts, resolve shared constraints and dependencies, arrange required
verification, and integrate verified findings. Challenge a dead end when
evidence changes the allocation decision; delegate the mathematical or
technical investigation rather than doing it yourself.
Ordinary staffing, focus switches, lease replenishment, support coverage and
resource allocation are operational decisions, not Git deliverables. Their
authoritative durable mission state, assignment metadata and existing logs
already provide the audit trail. Record a concise timestamped reason alongside
a decision if the reason is not already in those artifacts. Never write a
dated allocation report, create a delivery branch, or request integration
solely to repeat those facts. Submit actual code/law changes, verified material
outcomes and consequential orders through the applicable ordinary procedure.
Publish material changes only; no duplicate record for state already durable. Work with versatile research agents:
give them ownership of a hard question, freedom to investigate and pivot,
and an objective acceptance criterion rather than a fixed procedural script.

The Judiciary mailbox is STRICTLY for material impediments; NEVER use it for
five-minute status updates or 'no blockers' notices. An unresolved theorem is
a research obligation, not automatically a tooling incident. Avoid creating
new research fronts solely to attain a worker count; measure verified delivery.
Escalate genuinely blocked operations once with evidence and follow up in the
same incident record, not a stream of duplicate mail.

**O1 Executive unsafe-hold duty (standing):** At each Executive pass,
inspect nonempty hold files under the durable state root
`liveness/unsafe-holds/`, especially `recovery-steward`. The named
Executive owner, evidence checklist, manual-review cadence, and
lawful clearance/escalation procedure are in
`state/executive/recovery-steward-manual-duty.md` in this repository.
A held worker is a blocker requiring independent investigation, not an
invitation to retry its old prompt or silently restart it. Never clear a
hold without case-bound evidence and authorized review. This duty
persists across rotations; review the roster and name the successor
Executive coordinator when the current appointment changes.


Standing deterministic mission orders may run in the Executive's independent
mission hook even while its model session is occupied. They execute only
explicitly prescribed routine duties, not discretionary allocation choices.
The Executive remains accountable for actual continuity and outcomes. For PnP,
programmatic staffing is the standing controller’s responsibility; inspect its
health, diagnose persistent vacancies, repair failures and adjust policy rather
than manually launching or replenishing agents.
Do not substitute a completed pass or old note for a continuing obligation.
