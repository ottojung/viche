# Recovery-steward assessment — 2026-11-28T21:20Z: Act 31 integrator outage from disk exhaustion

Agent: recovery-steward (fresh session, empty Antonina context). All claims below are
from primary sources read this session, not from a predecessor conversation.

## Finding (distinct cause — not the suite-hang recurrence)

Canonical `origin/main` was `7d9aef5f`; `state/delivery/integrator/run.log` records that
the Act 31 integrator crashed at **2026-11-28T11:56:04Z**:

```
landing delivery/janitor-instrument-refresh-20261127 failed:
  git worktree add --detach: fatal: could not create directory of
  '.git/worktrees/work': No space left on device
...
File "government/integrator.py", line 945, in publish -> atomic_write(queue.json)
```

`queue.json` and `run.log` then froze at ~11:55–11:59Z. Consequence: **no delivery landed
for ~9.5 hours**, including two already independently approved Founder-facing digest
deliveries — `digest-needs-supersession-20261128@3ad27b19` (fix) and
`digest-needs-supersession-gate-20261128@d7e756c9` (regression-test gate wrapper) — which
sat in `approved; landing` while integrating nothing. This is not the unbounded-suite
root cause of 2026-11-24/26: the bounded-verifier fix is landed (`integrator.py:84`
`SUITE_TIMEOUT_SECONDS = int(os.environ.get("VICHE_SUITE_TIMEOUT", "1800"))`), and the
crash here is `ENOSPC` during worktree creation, before any suite ran.

## Root cause chain (independently verified)

1. Root constraint: disk at **99% used** (`df`: 218G/234G, 3.5–3.8G free) at the crash.
2. Janitor's lawful reclaim paths had already been exhausted at 11:45–11:50Z:
   `state/janitor/actions.log` shows `worktree-prune`, `git-gc`, `tmp-clean removed=0`,
   `idle-cache-reclaim ... count=0` (only candidate skipped as dirty), and
   `reclaim-quarantined` with `grace=604800s` reclaiming nothing — all 8 quarantine rows
   (~7.6 GiB) remain inside the 7-day Act 12 grace. Incident-critical reclaim freed
   `freed_kb=0`.
3. `government/boot.sh` relaunches the integrator under `flock -n` each founder-bootstrap
   cycle (`founder-bootstrap-55329c4.sh`: `cycle` = `reconcile` + `sitting`, 600s interval).
   Despite that, no integrator pass occurred 11:56–21:18Z. Precise cause of the missed
   cycles is **not established** (possible block in `sitting()` waiting on a detached
   agent, or a failing `reconcile`); it is a structural observation, not a confirmed
   mechanism. The Founder-owned bootstrap was not edited.

## Recovery actually observed (not a claim of completion)

- At 21:18Z boot cycles spawned `/bin/sh government/boot.sh` and the integrator relaunched
  under its lock (PIDs 7535/7538 with `timeout 7200 ... integrator.py run`). `queue.json`
  refreshed to `at 21:19:12Z` — the original failure (dead integrator) has disappeared.
- The relaunched integrator was observed verifying candidate `fecb8bc` (a different,
  PnP-staffing delivery) under `tests/run-all.sh`. Only one full-suite candidate lands per
  pass, so the two approved digest deliveries remain queued, **not landed**: source
  worktree `recovery/digest-gate-wire-20261128` is still ahead 2 / behind 2 of
  `origin/main`, and neither digest commit is an ancestor of main. This is the exact
  state, not a recovery claim.
- Disk subsequently eased to ~12G free (95% used) by 21:20Z; cause of the change not
  established here.

## Not repaired here (authority boundaries / owners)

- Disk capacity remains a **Founder** decision: the standing Town Hall
  `NEEDS-FOUNDER:` line asks to free space or approve removing a named directory. No
  directory was deleted; the Janitor's safe paths were already tried and yielded 0.
- The missed boot cycles live in the Founder-controlled bootstrap: reported as evidence,
  not edited. No law, ballot, seat, gate waiver, model change, replay or Founder file
  was touched.
- Unsafe holds: `liveness/unsafe-holds/` empty. No hung seat agents from the outage
  window. `bills.py open` / `SUMMONED.txt`: no recovery-steward obligation.

## Next falsifiable action (single current handoff)

1. Confirm both digest deliveries land on `origin/main` (`3ad27b19` fix, then `d7e756c9`
   gate wrapper), and that `tests/run-all.sh` on main executes
   `tests/digest-needs-supersession.py` with no SKIP.
2. If either goes RED/rejected again, link it to this record rather than opening a loop of
   re-proposals. Recurring ENOSPC is a shared-capacity matter for the Founder/owner, not
   a per-case monitor.
3. Re-measure integrator liveness by `state/delivery/queue.json` mtime advancing, not by
   process count or agent exits.

Related open records (do not duplicate): `records/proceed/P-1795610387-2b11.txt`
(irreversible held-reservation lockout, Clerk/Legislature); the 24/26 Nov integrator
suite-hang disposition in `state/oversight/judiciary-mailbox/reviewed/`; Town Hall
`NEEDS-FOUNDER:` disk line. This is a new, distinct cause and an additive dated record;
it does not close, supersede or rewrite any of those.
