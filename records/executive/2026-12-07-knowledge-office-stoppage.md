# Knowledge-office stoppage — observed state and repairs

Recorded: 2026-12-07T19:20Z by the Executive office; corrected 19:55Z.
Founder issue: `oQVt1wqWjgmajenJPJfMXi-drugs` ("knowledge offices stopped
unnoticed since Dec 1 — restart now and remove the cause").

This record states only what was independently observed. It does not claim
that the stoppage is repaired.

## Verified observations

1. **No knowledge-office work is running.** At 2026-12-07T19:15Z,
   `antonina agent list --running` showed only the Executive agent and one
   P vs NP `method` support agent. `pgrep -af knowledge` matched no
   knowledge-office process, and `/run/service` contains no knowledge-office
   service directory.

2. **The gate checks pass when invoked directly.** At 2026-12-07T19:16Z the
   shared verifier and budget guard both returned success for all four
   enacted offices:
   - `government/knowledge-activation-verify.sh {statistics,foresight,strategy,spying}` → OK
   - `government/knowledge-budget.sh guard {…}` → `guard ok: <office>`

3. **The boot-independent office logs show repeated failures**, not a clean
   idle. Last lines from `/var/lib/lubko/wd/viche-state/boot-independent/`:
   - `knowledge-statistics.log` (mtime 19:18:56Z): repeated
     `Viche: independent knowledge-statistics task failed (exit 1)` and
     `Viche statistics: budget guard refused activation`.
   - `knowledge-foresight.log` (mtime 19:18:55Z): the same budget refusal plus
     `Knowledge appointment forbidden without valid, office-specific,
     unexpired authorization`.
   - `knowledge-budget.log` (mtime 04:40Z): four session-bound reservations
     kept as full holds, e.g.
     `held r1796612064-A0rw49mJ: native session identity changed; keeping full hold`
     (`r1796615737-bQAntbP4`, `r1796615742-9CPuY2Sa`, `r1796612051-75uWV5dT`
     likewise). Identity changes keep the conservative full-cap hold rather
     than releasing debt.

4. **The guard/log discrepancy is now explained as contention plus model
   exhaustion, not a gate defect.** Rechecked at 2026-12-07T19:55Z: the direct
   guard returns `guard ok` for all four offices and there is no open
   reservation in `state/knowledge/budget/reservations` (all are terminal, so
   the session-bound holds no longer block). The office `dispatch.log` files
   record the remaining refusal: `antonina: run: no model available, nothing
   was dispatched` for every model in the free-only allowlist, all
   `quota_exhausted until 2026-12-08T00:53Z`. Do not treat observation 2 as
   proof that the offices are operational.

## Repair work since landed

Three Executive branches carried the repairs for this failure and all are now
on `main` (verified as ancestors of current `main`):

- `exec/kb-office-repair-20261207` (`8c07d150`) landed as `c6a9256d`:
  serialize the budget guard and abandon failed dispatches
  (`government/knowledge-budget.sh`, `knowledge-office-cycle.sh`, smoke test).
- `exec/kb-turn-timeout-20261207` (`63677a98`) landed as `8cb44f64`: bound the
  session-binding wait and reconcile identified stops
  (`knowledge-budget.sh`, `knowledge-office-cycle.sh`,
  `terminal-continuity.sh`, tests).
- `exec/kb-office-restart-20261207` (`61275df0`) landed as `63d67888`: surface
  knowledge-office model blockage in the daily digest
  (`government/daily-digest.py`, test).

## Next accountable action

Model admission is the remaining blocker, not permits, the budget guard or the
Act 34 gate. The free-only allowlist
(`state/knowledge/free-allowlist/antonina/config.json`) contains only
`opencode/*` models, all quota-exhausted until 2026-12-08T00:53Z; the boot cycle
retries each minute and its backoff markers are already in the past. After
quota returns, verify that all four offices actually dispatch and post their
live agent IDs. If any still fails, that is the next defect to investigate.
Provider breadth is tracked by Founder issue `ppGNECpg9sGxoig3n6mHQ8-chased`
(Ministry of Economy). The stoppage remains open until the offices run.

---

Merged 2026-12-08: this corrected version supersedes the earlier "discrepancy
unresolved" observation 4 and the "not yet landed" repair section; the
duplicate addendum on the previous main copy is preserved in Git history
(a0ad5da1) and its content is incorporated above.
