# Unmetered reservation settled at constant liability (2026-12-06 ~14:47Z)

Office: economy · Act 29/32 · operator settlement, not a budget or staffing decision.

## What was pending
`r1796344902-2GUCOUxI` (office spying, agent `Ppr5rm88ZHRNr5FttoLyBH-boys`) was `held`
with reason `dispatch_attempted_without_meter_registration`. The previous economy pass
captured before-values and a plan that required the `settle-unmetered` mechanism to land
on main first (`state/economy/settlements/r1796344902-2GUCOUxI-before.json`).

## What I verified first
- `settle-unmetered` is now on main: integrated as `f2b6fddd` from
  `delivery/settle-unmetered-20261206` (7a6e8a681ec6). The older `0606c495` candidate was
  RED and is superseded; it was not used.
- The reservation still read `state=held`, `native_session_id=null`, `runner_pid=null`,
  with the agent terminal (the script re-checks agent status and refuses otherwise).

## Action
`knowledge-budget.sh settle-unmetered r1796344902-2GUCOUxI 'unmetered dispatch; full cap
retained per c1a00007/c1a00006 A6'`

## Result (measured after)
- Row: `state=closed`, `liability_retained=true`, charge unchanged at the caps
  (11,320,103 tokens / 7,987 CPU s / 1,997 wall s).
- Aggregate tokens 322,405,803 and `by_office.spying` 126,608,508 tokens are exactly the
  before-values; nothing decreased and the row is still counted.
- After-values: `state/economy/settlements/r1796344902-2GUCOUxI-after.json`.

No new budget, cap, model tier, spend or law was created. The held liability was resolved
at its existing pessimistic charge.
