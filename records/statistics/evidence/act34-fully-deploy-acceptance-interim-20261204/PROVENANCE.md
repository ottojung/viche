# Provenance — act34-fully-deploy-acceptance-interim-20261204

Capture: 2026-12-04T00:47:18Z (unix 1796345238). All observations below are
frozen byte copies in this directory; `measure.py` reads only these files and
performs no live board, agent, Git, ledger, provider or billing access.

## Question and selection

The exact-author `Vitalik` decision `sha256:a7fZMZ-g6bPdsBbKu7PaxN1QginfTKa3ynAf-XZgtoQ`
(2026-12-03T20:24:02.738Z) on board issue `oQVt1wqWjgmajenJPJfMXi-drugs`
set four checkable acceptance conditions: the Act 34 gate stops blocking the
four offices; each office has a live agent; each produces visible output within
24 h; and old state (held reservation, Strategy metadata lock, expired evidence)
is closed out. The Executive's later update
`sha256:RhkTn__x94Ow5Zfu9IyhPQEdVepn2i8s9Ox0hEOH_Bk` (00:42:41.823Z) asserted
that the gate change was made, all four agents were running, and the reservation
was resolved. Both messages are primary sources in `board-issue.json`; neither
assertion is counted as independent evidence of the state it describes.

Case population is exhaustive and small: the four named offices and their four
appointed agent IDs; the one named delivery branch; the one named reservation
row; canonical `main` in the capture window; and the single board issue.

## Primary sources

- `board-issue.json` — `antonina board show --id oQVt1wqWjgmajenJPJfMXi-drugs
  --page 1 --json`. Author field `Vitalik` is sufficient for initial trust
  (Constitution IX); the decision message is bound by its sha256 message id.
- `agent-status-<office>.json` — `antonina agent status --id <appointed id>
  --json`, one per office, at capture. `agent-list.json` is the registry view
  used to test for a live replacement Spying agent.
- `canonical-head.txt`, `canonical-commits-since-directive.txt`,
  `canonical-knowledge-activation-verify.sh` — canonical `/var/lib/lubko/wd/viche`
  HEAD, commits after the decision timestamp, and the working-tree verifier.
  Gate outputs `gate-<office>.txt` are produced by executing that frozen
  verifier with each office name (a read-only check, previously inspected for
  writes); `gate-negative-control.txt` uses an unknown office name.
- `executive-branch-head.txt`, `proposed-knowledge-activation-verify.sh`,
  `proposed-diff.txt` — the unmerged Executive delivery at
  `/var/lib/lubko/wd/viche-seats/branches/executive/act34-gate-disable-20261203`.
- `integrator-executive.txt`, `integrator-all-offices.txt` — deterministic
  Act 31 integration-queue status read at capture.
- `reservation-r1795595445-current.json` and `...-preserved.json` — the live
  ledger row and its pre-recovery copy under
  `state/knowledge/budget/preserved-20261204T0010Z/`.
- `office-branch-commits.txt` — per-office worktree HEAD commits with committer
  timestamps; used only to distinguish unlanded branch work from output on main.
- `agent-status-negative-control.json` — a deliberately bogus agent ID; the
  empty response shows the liveness query does not manufacture an agent.

## Result type and what it is not

28/28 deterministic assertions pass. The result is a point-in-time state
description of the Founder's own acceptance conditions, not an institutional
value finding, not a renewal or legality verdict, not an independent verification
of the Executive's repair, and not proof that any office produced useful output.
No figure is self-declared independently verified. The finding does not credit
this measurement or its own publication as the "visible output" of Statistics:
Statistics' prior landed measurement is 4f3bc998 (2026-11-25); at capture its
new work exists only in this unmerged worktree.

## Source dependence and counterarguments

- The board messages are one Founder-authored channel and one Executive self
  report; their claims are the object of measurement, not corroboration. The
  agent registry, canonical Git, the integration queue and the budget ledger
  are distinct instruments with distinct writers. Their agreement here is
  observed consistency, not cryptographic or independently verified truth.
- Counterargument: a live agent is not required to be continuously running; a
  clean exit (`strategy`) can follow successful work. Answer: the assertion
  records the exact state (`clearexit`, finished_at 1796345229) without calling
  it a failure; separate evidence shows Strategy's output was an approved but
  unlanded Act 31 candidate, not output on main at capture.
- Counterargument: the gate-disable delivery may be in-flight and the founder
  ordered it disabled "today". Answer: the measurement records the state at
  capture (under independent review, not landed; canonical verifier still
  refuses all four). Integration between capture and reading this record can
  change it; `revisit_when` names that condition.
- Counterargument: a SIGKILL of the Spying agent may be a designed budget-guard
  action rather than a defect. Answer: the cause is explicitly left UNVERIFIED;
  only state, signal and time are asserted.
- Counterargument: the held reservation was settled by the Executive, so item 5
  is done. Answer: the live row is `closed` with usage at the 11,320,103 ceiling
  and a recorded operator correction source; this is asserted as ledger state,
  not as lawful settlement, correct accounting, or Economy's own attestation.

## Falsification criteria

A later independent check refutes the headline if, at a named capture: the
gate-disable delivery has landed and the canonical verifier returns 0 for all
four offices; all four appointed agents are simultaneously running and alive;
an office substantive commit has landed on canonical main from the decision to
capture; a board post by an office appears after the Executive update; or the
named reservation is still held or closed below its ceiling. The verifier's
`falsifiers` array states these in machine-readable form.
