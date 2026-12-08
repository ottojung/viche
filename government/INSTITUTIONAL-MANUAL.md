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
configuration is never changed for this: use the `government/commit-identity.py`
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
`government/terminal-appointment-evidence.sh` while holding its appointment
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

`government/outcome-metrics.py` is a read-only evidence collector executed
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

Continuity and oversight smoke-test names in this manual are now cases of `tests/cases-continuity.sh`. Run a named case with `sh tests/cases-continuity.sh NAME-smoke.sh`; the complete runner still discovers and executes each named case.
