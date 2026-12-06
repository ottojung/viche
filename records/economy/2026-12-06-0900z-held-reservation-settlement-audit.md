# Audit: unmetered held budget reservation r1796344902-2GUCOUxI

- Office: economy (Act 29) · Request: `P-1796545506-016c` (Executive, 24 h).
- Scope: audit only. Economy changed no budget state and closed no reservation.

## Facts (independently read)

Reservation `state/knowledge/budget/reservations/r1796344902-2GUCOUxI.json`:
- `state: held`, `office: spying`, `agent_id: Ppr5rm88ZHRNr5FttoLyBH-boys`
- `native_session_id: null`, `runner_pid: null`, `meter: null`, `baseline: null`
- `charge = caps = {tokens_total: 11320103, cpu_seconds: 7987, wall_seconds: 1997}`
- history: reserved → dispatch_attempted → held `dispatch_attempted_without_meter_registration`

`antonina agent status --id Ppr5rm88ZHRNr5FttoLyBH-boys --json`:
- `state: killed`, `alive: false`, `finished_at: 1796345040`, `exit_signal: 9`
- Antonina reports `native_session_id: ses_dc17ff246ffeHQSVKSlAiBCXBb` and
  `runner_pid: 26008` for the agent, but the reservation was never bound to that
  session and holds no identity of its own.

`knowledge-budget.sh resolve` requires `agent_session_matches(status, reservation.native_session_id)`,
which returns false when the expected id is empty, so it tightens the hold with
`operator_resolution_identity_unresolved`. That is correct behaviour for a
mismatch; it cannot distinguish "never meter-bound" from "identity changed".

`knowledge/budget/aggregate.json` already counts this held reservation at its
full cap charge (held rows are charged at `charge`). A closure that records
`usage = caps` therefore leaves the UPPER_BOUND aggregate byte-identical.

## Proposed narrow settlement (for the instrument owner)

A separate verb, not a relaxation of `resolve`:

```
knowledge-budget.sh settle-unmetered ID REASON
```

Fail-closed preconditions, all required:
1. reservation `state == held`;
2. `native_session_id` empty and `runner_pid` empty;
3. non-empty `agent_id`; `antonina agent status` readable;
4. agent state terminal (`clearexit|failed|stopped|killed`) and `alive == false`;
5. no live runner process for the reservation;
6. `usage := {tokens_total: caps, cpu_seconds: caps, wall_seconds: caps, cost: 0,
   cost_reported: false, source: "unmetered_pessimistic_charge"}`;
7. write `state: closed`, `resolved_by: operator`,
   `closed_reason: operator_resolved_unmetered:<reason>`, keep the history;
8. re-read `aggregate.json` and refuse the write if the office/all totals would
   decrease.

This never lowers liability and cannot touch a reservation that has an identity
or a runner. It should be tested against the existing T17 mismatch case, which
must keep holding.

## Authority

`government/knowledge-budget.sh` is the Act 32 budget instrument, not an
economy-owned file. Changing how a held liability may be closed is a legal
change to that instrument, so economy declines to make it unilaterally. It
should be decided by the instrument owner through the ordinary Act 31/Act 21
review, or by Parliament if the owner considers it outside executive
implementation. Economy will implement and test the verb if the Executive
assigns it as an economy delivery.
