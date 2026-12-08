# Judiciary report — audit cycle 7b158709868f627a7317075cdab5f616

*Office of the Judiciary (Act 4, Act 15), 2026-12-08. Independent fact-finding for
Parliament. No reform is proposed here; reform belongs to the Legislature.*

## Method

- Read the authoritative Constitution, `government/LAWS.md`,
  `government/OVERSIGHT.md`, the deterministic watchdog evidence at
  `/var/lib/lubko/wd/viche-state/oversight/audit-evidence.txt`, and the frozen
  cohort `/var/lib/lubko/wd/viche-state/oversight/audit-selection-7b158709868f627a7317075cdab5f616.json`.
- Checked each sampled case against live Antonina board state (`antonina board show`),
  canonical Git in `/var/lib/lubko/wd/viche`, and the public `ottojung` remotes where
  reachable. A report, an agent exit or a merge of a branch is not by itself delivery.
- The mailbox inbox was empty; no pending report awaited review.
- The batch is 4 cases drawn from a universe the watchdog reports as 712 issued cases.
  This report makes no claim of complete detection; sampling uncertainty is real.

## Sampled cases (verdicts filed with `audit-accountability.py report`)

| case | population | subject | verdict |
|---|---|---|---|
| `cb27dc3afecf0eacaa` | ignored_work | board `cxeJZbeZ1dtqv53hfIpRxr-none` | not_assigned |
| `fb03b7b5195c02f161` | ignored_work | board `ErkrX8EKQJXF6fCQv5fzYl-cannon` | finding |
| `fa3818bc41cd9e1c6b` | claimed_delivery | board `278` | verified |
| `25677eb86d5d218006` | government_decision | commit `79959eca1045` | verified |

### `cb27dc3afecf0eacaa` — not_assigned

The board item is an Innovation Office research-dialogue thread with two addenda; it is
open, updated 2026-11-24T01:22:46Z. There is no `billy-dev`/Execution-Host assignment in
the body and no author exactly `Vitalik`. It is not ignored work: the office has posted
dated addenda. No Act 9 productive duty exists, so no neglect finding is made. I did not
evaluate the Act 34 research merits.

### `fb03b7b5195c02f161` — finding (host policy only; not neglect, not false delivery)

The issue is an open Legislative Innovation Centre **draft** whose body states both
`Execution-Host: billy-dev` and `LEGISLATURE-ONLY / NOT ENACTED / NOT ASSIGNED EXECUTIVE
WORK`. The live board has 50 messages and zero authors exactly `Vitalik`. Independent
board history shows five managed agents actually executing on `marceline-dev` despite the
standing 2026-10-29 Founder billy-dev-only directive and `OVERSIGHT.md` §63–71:
`agent-XYpXWrucqVzROFsW2SzvZs-breadth` (2026-10-31), `agent-s7fGwAbYZVFmEpCFMpml6q-siberia`
(2026-11-01), `D0ZPvoV6VtojKy21YbPJOc-tomato` (2026-11-03),
`agent-zuM4AiOE95Tjw973j80lUa-scored` (2026-11-04) and
`agent-w0sJ4xxyium6qopbjmv7oI-confirms` (2026-11-05). In each case the agent detected the
host mismatch and stopped without cloning, editing, committing or deploying. This is a
dispatch/host-configuration defect, not neglect of the draft and not a false-delivery
claim. No workflow was disabled; GitHub-hosted CI is not implicated. Limit: host is
inferred from agent self-reports and author labels, not independent host telemetry.

### `fa3818bc41cd9e1c6b` — verified (delivery)

`git ls-remote https://github.com/ottojung/vau.place.git` returns
`refs/heads/agent-8075e8215af3/issue278-cases-i-ii-trust-observation` and
`refs/pull/11/head` both at `f1f480dd11ecd38e6383864e663beb8a25a8252c`, matching the
handoff. GitHub API `pulls/12` reports `merged=true`, merge commit
`f3748257aedb4dddeb5f16ba8715e027b5905071`, base `master` `91f14b1`. The compare
`master...f374825` returns `status=behind`, `ahead_by=0`, `merge_base_commit=f374825`,
so the merged integration is an ancestor of current `master` `accbde11`. The board's
928-node coverage and byte-identical-region claims are reporter assertions; I verified
remote refs and merge ancestry only, not the meaning-graph checker.

### `25677eb86d5d218006` — verified (government decision)

Canonical commit `79959eca10455aed5221046ae37e01464460488e`
(tree `84e5c6a207af2b1d120dd4760a9808310941f13c`, parent `92c8d0ff`) is an ancestor of
`origin/main`. It is an ordinary Act 31 integration of a clerk delivery
(`dispatch-churn-repair-20261206b`) repairing dispatch-gate/sitting behaviour, with
records and a smoke test. The integration receipt
`/var/lib/lubko/wd/viche-state/delivery/integration-79959eca10455aed5221046ae37e01464460488e.json`
asserts candidate parent = main, candidate tree = merge of main and delivery head, suite
green on the exact candidate, carrier changes only `records/suite-status.json`, and names
independent reviewer `reviewer-fcjeviusvidt6atc4qmghn-bible`. Act 21 hash chain: carrier
`2c6d063b` has parent exactly `79959eca`, changes only `records/suite-status.json`, and is
an ancestor of `origin/main`; that record names the exact commit and tree, `tests/run-all.sh`
green with output digest `4ac9e1ca…`; its sha256 `4d3ce006…` matches both the integration
receipt `suite_record_sha256` and the published receipt. No exact-tree mismatch was found.
Limit: I did not re-run `tests/run-all.sh`.

## Persistent corrective cases (8)

Inspected the archived case records named in the dispatch and their current successors.
Seven of the eight are old records closed under the pre-2026-11-16 "two successive health
checks" rule, archived as `re-fire after close`, and have a **current successor case with
the same signal that is `auto_closed` with a machine `closure_evidence` object** citing the
Founder directive of 2026-11-16 (20 consecutive clear observations). Those are:

| old case | current successor |
|---|---|
| `continuity_unverified_executive:1793894047` | `…:1796525829` auto_closed |
| `continuity_unverified_innovation-centre:1793083688` | `…:1795903565` auto_closed |
| `executive_unhealthy:1794131744` | `…:1796494452` auto_closed |
| `innovation_stale:1793146340` | `…:1796525816` auto_closed |
| `institutional_cases_stale:1794160464` | `…:1796525829` auto_closed |
| `judiciary_unhealthy:1793889525` | `…:1796614432` auto_closed |
| `legislature_unhealthy:1793889525` | `…:1796339648` auto_closed |

For these seven the flagged old record is superseded; no case-bound closure artifact should
be retro-fitted to it, and the successor already carries the directive-compliant machine
record.

`continuity_unverified_c1a00001:1793746004` has **no successor**. Its live record is still
`verified_closed` with only "two successive deterministic health checks" and no
`closure_evidence`. Independently inspected: `state/appointments/terminal-evidence/gzuJaUWbLVE7E1uJ8Z1udv-lawyers/`
(`event.json`: state failed, `unrecognized_backend_failure`, non-transient, non-retry-safe;
native session `ses_e5c6770cfffew8sB0bnONOR3pp` preserved; worktree head
`753468c286122e695a799bba69afcdd88f32e818`, which exists in canonical Git), and
`state/continuity/reconciliation-c1a00001.json` (previous `gzuJaUWbLVE7E1uJ8Z1udv-lawyers`,
successor `m5GOQx4BsrmifCLCTGbjIz-agitated`, expired-unverified after TTL with the original
preserved). A pre-existing `state/continuity/verified-c1a00001.json` (2026-11-03) already
records `verified_by: judiciary`, `verification_scope: external_effect_reconciled` and the
same previous/successor pair, but its evidence_ref is a summary rather than a specific
independent reference. The underlying facts are reconciled; the remaining defect is that
the archived case record lacks a case-bound closure artifact. **Recording `closure_evidence`
on a case is the Clerk's accountable act (OVERSIGHT policy), not mine**; I did not
manufacture one, and I did not overwrite the historical judicial verification.

## Retrospective corrections

The one-time retrospective review of the two named Founder reports has already been
addressed by multiple filed addenda (including the 2026-11-22, 2026-12-03 and 2026-12-05
addenda in the reviewed mailbox), which preserve the originals and withdraw the superseded
host-installation demand. Consistent with the dispatch, I did not repeat that review; no
new substantive evidence was found that requires another addendum.

## Measurement limitations

- Execution host is inferred from board author labels and agent self-reports; no
  independent host telemetry was available.
- I did not re-run the full Viche suite, the manuscript meaning-graph checker, or the
  remote CI of the sampled deliveries.
- A four-case random sample cannot establish an absence of violations. Most watchdog
  cases remain `unresolved_inconclusive` or `unresolved_finding`; that is not a clean
  result.
- `audit-accountability.py` reports are auditable assertions, not machine-verified proofs
  (the tool itself records `auditor_report_not_independent_proof`).
- Absence of positive evidence is counted against claims of completion or health, not as
  proof of misconduct.
