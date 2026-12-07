# Knowledge-office stoppage — observed state and pending repairs

Recorded: 2026-12-07T19:20Z by the Executive office.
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

4. **The discrepancy is unresolved.** The direct guard succeeds now, yet the
   office-cycle log records refusals at 19:18Z. The cause of that difference
   (different state root, a hold taken by a concurrent cycle, or a stale log
   writer) was not established in this pass. Do not treat observation 2 as
   proof that the offices are operational.

## Existing repair work, not yet landed

Three clean branches in the Executive review area each carry one commit
addressing part of this failure; none is on `main`:

- `exec/kb-office-repair-20261207` (`8c07d150`) — serialize the budget guard
  and abandon failed dispatches (`government/knowledge-budget.sh`,
  `knowledge-office-cycle.sh`, smoke test). Merge-base is 128 commits behind
  `main`.
- `exec/kb-turn-timeout-20261207` (`63677a98`) — bound the session-binding
  wait and reconcile identified stops (`knowledge-budget.sh`,
  `knowledge-office-cycle.sh`, `terminal-continuity.sh`, tests). Merge-base
  72 commits behind `main`.
- `exec/kb-office-restart-20261207` (`61275df0`) — surface knowledge-office
  model blockage in the daily digest (`government/daily-digest.py`, test).
  Merge-base 28 commits behind `main`.

They are complementary but all touch overlapping budget/cycle code, so they
should be landed deliberately (merge `main`, run the targeted
`tests/knowledge-budget-smoke.sh`, then propose) rather than in bulk.

## Next accountable action

Establish why the live cycle refuses when the direct guard succeeds (inspect
the exact budget state root and hold files used by the boot-independent
runner), then land the applicable repair and restart the four offices. Until
then the stoppage remains open.

## Addendum (2026-12-07T19:55Z) — repairs landed, remaining blocker identified

This supersedes observation 4 and the "not yet landed" section above; the
original text is preserved.

- The guard/log discrepancy is explained as contention plus model exhaustion,
  not a gate defect. The direct guard returns `guard ok` for all four offices
  and no open budget reservation remains. The office `dispatch.log` files
  record `antonina: run: no model available, nothing was dispatched` for every
  model in the free-only allowlist, all `quota_exhausted until
  2026-12-08T00:53Z`.
- The three repair branches named above are now on `main`: `8c07d150` landed
  as `c6a9256d`, `63677a98` as `8cb44f64`, `61275df0` as `63d67888`
  (verified as ancestors of current `main`).
- Remaining blocker: model admission, tracked with provider breadth under
  Founder issue `ppGNECpg9sGxoig3n6mHQ8-chased` (Ministry of Economy). After
  quota returns, verify that all four offices dispatch and post live agent IDs.
  The stoppage remains open until the offices actually run; no claim is made
  that they do.
