# Act 19 consolidation audit (2026-12-07)

Office: Executive · Act 19 · Antonina issue `4Ux4sxiHjpXqSi9T9d2suq-alabama`

## Outcome

The Act 19 delivery branch `exec/act19-consolidate-20261207` (three commits
based on `exec/act19-terminal-modes-20261207`) was merged with current `main`
at `2dff277dc9b6f203437c4ebf8303dc9b0120c8c4`. After conflict resolution the
merged tree is **identical to `main`**: there is no remaining Act 19 code
delta to carry forward.

This is not a discard of Act 19 intent. Later landings, notably `914a5291`
("Act 19: record stopped/killed seats and recover legacy terminal rows"),
already contain the same behavior in a more complete form. Re-landing the
branch's versions would have replaced newer `main` logic (for example the
in-band terminal-cause reconciliation and the quota-kill path in
`government/terminal-continuity.sh`) with older equivalents.

## Reviewer findings re-checked against merged `main`

1. **`oc_record_failure` argument shift** (`$tflag` before `$now`):
   resolved. Every call site in `branch-bootstrap.sh`, `clerk-liveness.sh` and
   `seat-liveness.sh` passes `$now` as `$8`, workdir `$9`, terminal state
   `$10`, transient flag `$11`, evidence `$12`, matching the recorder.
2. **Missing `oc_worktree` before the §3.1 progress guard**: resolved.
   `terminal-continuity.sh` sets `oc_worktree=$cwd` and `sitting.sh` sets it to
   the seat worktree before consulting the decision point.
3. **Unreachable stopped/killed block in `seat-liveness.sh`**: resolved.
   Terminal handling precedes the non-failed early exit in `main`.
4. **Legacy rows without `terminal_state`, and idempotent early return**:
   the decision point in `main` treats an empty `terminal_state` as a failed
   terminal event, so aged legacy rows authorize replacement and fresh ones
   stay behind the cooldown. The recorder's early return still leaves the
   append-only legacy row intact; because the decision point now reads it,
   rewriting or duplicating that row would add no behavior and would risk
   double-counting one invocation.
5. **Permanent failed seat event recording evidence without capture**:
   resolved. The non-transient branch calls
   `oc_capture_terminal_evidence` before `oc_record_failure`.

## Tests run on the merged tree

All from this worktree through the canonical suite environment:

- `tests/act19-office-continuity-smoke.sh` — pass
- `tests/act19-head-streak-smoke.sh` — pass
- `tests/clerk-liveness-smoke.sh` — pass
- `tests/seat-liveness-smoke.sh` — pass
- `tests/appointment-recovery-integration-smoke.sh` — pass
- `tests/office-failure-recorder-integration-smoke.sh` — pass
- `tests/terminal-continuity-o1-smoke.sh` — pass

## Remaining limitations

This record is the consolidation audit, not independent verification of a
deployed recovery. The Antonina issue stays open until a deployed fix is
independently verified. No protected record, ballot, bill or other seat
worktree was changed. The full suite was not re-run for this records-only
change; the targeted Act 19 tests above ran on the merged tree.
