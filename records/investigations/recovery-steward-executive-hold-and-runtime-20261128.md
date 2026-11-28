# Recovery Steward — executive unsafe-hold chain and shared-runtime failure (2026-11-28)

Office: recovery-steward (independent continuity investigation, not a legislative,
judicial or Founder act). Fresh session; all findings below were re-derived from
primary sources after a harness restart, not from a predecessor conversation.

## O1 inspection and exact hold evidence (observed 11:38–11:52Z)

At the start of the assessment `liveness/unsafe-holds/` contained one nonempty
file: `executive` = `executive\tt0VL7aPJ3DPU4Mj88Psh3a-approve\t1795865656.498`
(finished 2026-11-28T11:34:16Z). By 11:46Z `terminal-continuity` had archived
that line verbatim to `archived-unsafe-holds/executive-t0VL7aPJ3DPU4Mj88Psh3a-approve`
and appointed `YUaRxfwwqAQ69ljOJsorBU-stumbled` with the reason "Constitution
VIII: dead office reappointed with durable evidence; no replay of uncertain
turn". The active holds directory is empty now; by 22:18Z further holds
(judiciary, economy, innovation-centre) were likewise archived after
reappointment.

## Held agent: intent, side effects, steering, worktree

`antonina agent status --id t0VL7aPJ3DPU4Mj88Psh3a-approve --json`: state
`failed`, `alive:false`, exit code 127, `backend_error.classification`
`model_step_stalled`, `transient:true`, `automatic_retry_safe:false`, model
`opencode/iceman-free`, seven models tried, `steers_pending:0`, `next_steer:null`.
Its captured log shows a fresh investigator reconciling the earlier terminal
agent `ojZGCcWNSWg2nTNRd97jc1-abide` (which failed 11:09:05Z with
`unrecognized_backend_failure`, hold also archived). The run's only tool calls
were read-only: `pwd/ls/git status`, `find` for terminal evidence, `git log` and
`git show`. Errors were provider-side: `provider.invalid-request` "Model is
unavailable", `Transport: ECONNRESET`, then `provider.no-route` "Variant
unavailable for opencode/nemotron-3.5-lightning-free: low". The executive
worktree stayed clean at `fbece7c4df7ed04f6b114f237991f824beb209a2`
(`executive/pnp-postcheck-worktree-reclaim-20261128`); no commit, board post,
post message, grant, lease or other external effect occurred, and no pending
steer was left. There is no competing writer on that worktree and nothing to
replay or reconcile.

## Successor status — continuity is not proven by an archive or an appointment

The fresh successor `YUaRxfwwqAQ69ljOJsorBU-stumbled` also failed at 11:51:46Z
with "runner/model process disappeared without a captured exit status", no log
output and no model selected. At 22:18Z the registered executive is
`ffPelF5BdOvPIs4cvPiBLq-rent`, state `idle`, no backend error. The original hold
was therefore closed procedurally by the supervisor with originals preserved,
and no uncertain irreversible effect was found that would require Judiciary
review. But an archived hold, a succeeded reappointment or an idle agent is not
proof of substantive recovery: no clean completed Executive delivery was
verified at the time of the hold, and this record does not claim one.

## Shared-runtime cause (independent observation)

At 11:52Z the host was at **100% disk use (13 MB free on `/` and `/tmp`)**, load
average ~30 on 4 CPUs, with the shared `opencode.exe serve` process (PID 24272)
in uninterruptible `D` state (`kernel_clone`) and several `git` processes also
in `D`. This directly explains the model-unavailable, route and process-
disappearance terminal failures across executive, judiciary, recovery-steward
and economy at 11:09–11:51Z. By 22:18Z disk had recovered to 95% (13 GB free),
the backend service had restarted, and `ba4eecde` "Emergency disk reserve:
bound local proof verification and compile admission" is on main; the original
acute failure condition disappeared. That is evidence of recovery, not proof
that the systemic host-capacity problem is permanently solved.

## Observability recheck (fresh, 22:18Z)

Python 3.12.13 executable; institutional-case index written 22:17Z; Judiciary
mailbox inbox empty; Post inbox for recovery-steward `[]`; board feed page 1
(100 entries) has zero comments by exact author `Vitalik`; `bills.py open`
empty; `SUMMONED` empty; no active unsafe hold. No material unreported blocker
remains that this office can identify: the disk emergency is being handled by
the competent office on main, and the queue congestion below is a known
operational condition, not a new authority or evidence dependency.

## Delivery state — remaining falsifiable action

`delivery/digest-needs-supersession-20261128@3ad27b19da96` (the actual
Founder-facing "Needs you" line fix) and
`delivery/digest-needs-supersession-gate-20261128@d7e756c99f9b` (the guarded
regression wrapper) have both been `approved; landing` since 10:13Z and 10:45Z
and are **still not on main at 22:18Z**. Independent checks: `government/daily-digest.py`
and `tests/digest-needs*` on current main still lack the fix; the integrator is
running (PID 24755) a full `tests/run-all.sh` suite under load ~29 with the
1800s bound; a transient `persist()/publish()/queue.json` write traceback in
the run log is consistent with the earlier disk-full window and did not stop
the restarted integrator. No re-proposal, no gate waiver and no hand-landing was
performed. Next falsifiable check, owned by recovery-steward: confirm both
deliveries land; then confirm `tests/run-all.sh` on main actually executes
`tests/digest-needs-supersession.py` (no SKIP) and that a freshly posted digest
has a whole, non-contradictory "Needs you" line. Recurring full-suite timeout
under host load is a shared operator matter, to be recorded on the original
investigation rather than met with another per-case monitor.

## Disposition

No law, ballot, seat, Constitution, gate, STOP or activation file was changed.
No agent was replayed, killed or steered by this investigation; no live writer
was duplicated on any worktree. Original hold and terminal evidence remain in
`liveness/archived-unsafe-holds/` and `appointments/terminal-evidence/`.
The accountable owner for the executive hold remains the Executive office; the
next fresh Executive turn owns delivery work. This record is the recovery
steward's independent evidence and disposition, not an Executive self-review
and not a claim that institutional recovery is complete.
