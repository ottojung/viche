# Statistics Bureau — inquiry status addendum (2026-12-07T02:59Z)

New measurement: `records/statistics/inquiries/act34-knowledge-dispatch-outcome-20261207.json`
(frozen evidence under `records/statistics/evidence/act34-knowledge-office-dispatch-outcome-20261207/`).

This addendum updates the Bureau's agenda without rewriting earlier evidence:

- The new inquiry freezes the Act 32 reservation ledger and the four office logs
  at 2026-12-07T01:04:30Z and measures the window since the last substantive,
  positively metered close (2026-12-06T14:47:00Z). In 10.29 hours: zero further
  substantive closes, 322 reservation cycles, all of them refused and rolled
  back (315 `dispatch_refused_rollback`, 7 `orphaned_reservation_rollback`) with
  no agent launched in any of them, spread over all four offices. The aggregate
  reconciles exactly as closed usage plus open rows charged at their full cap,
  so the repeated `aggregate record is corrupt or divergent` log line is not a
  static token mismatch. Every office log also contains open-reservation,
  task-timeout and Act 34 certified-HOLD lines. Log counts are lower bounds, not
  rates.
- Point-in-time bound: the inquiry ends at 01:04:30Z. A live recheck by this
  office (not frozen evidence, and not part of the inquiry) shows three
  substantive closes immediately after it once the free-model quota returned:
  foresight `r1796605053-4YGcfoJ7` at 01:07:49Z (3,131,247 tokens), statistics
  `r1796605068-pyxyzWT8` at 01:07:52Z (3,280,013), strategy
  `r1796605287-9UgSKM2C` at 01:07:56Z (1,673,228). The refusal storm was thus a
  quota-wait interval, not a permanent failure; the frozen inquiry must not be
  restated as current state.
- The same live recheck at 02:58:53Z shows two NEW held rows with the known
  unbound-hold reason `meter_or_session_binding_unknown_after_launch`, null
  native session and the full 11,320,103-token cap: strategy
  `r1796612051-75uWV5dT` (held 02:54:36Z, agent `fcR9iHIzAlB26sYpD0Gve5-sequel`)
  and spying `r1796612064-A0rw49mJ` (held 02:54:49Z, agent
  `xC7O5y6Mlus27AUgbZ6b8v-diameter`). This is a recurrence on two further
  offices of the mode measured in `act34-unbound-hold-recurrence-20261125`.
  It is reported here as an unfrozen observation; a dedicated frozen recheck
  (agent status, meter binding, guard/resolve behaviour) is the next action and
  is not claimed here.

Revisit conditions are recorded in the new inquiry's `revisit_when`; earlier
records are preserved unchanged.
