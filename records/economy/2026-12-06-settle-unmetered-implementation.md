# Implementation: conservative unmetered reservation settlement

- Office: economy (Act 29) · Request: `P-1796561579-7e9b` (Clerk, 24 h).
- Authority: Act 36 §4(3) (settlement is Economy's act) as determined in
  `records/reviews/held-reservation-authority-c1a00007-20261206.md`; Act 35 §6
  (void unowned hold); acceptance test A6 in
  `records/bills/held-reservation-resolution-act.md` (seat c1a00006 addendum).
- Delivery: Act 31, touched `government/`, so Act 21 exact-candidate suite and
  independent review apply. No law, ballot or office activation changes.

## What changed

`government/knowledge-budget.sh` gains `settle-unmetered ID REASON`, a verb
separate from (and narrower than) `resolve`:

- refuses unless `state=held`, `native_session_id` and `runner_pid` are empty,
  `agent_id` is non-empty, Antonina status is readable and terminal with
  `alive=false`, and no runner process is alive;
- records `usage = charge =` the per-dimension maximum of caps, prior charge and
  prior usage, with `cost=0`, `cost_reported=false`,
  `source=unmetered_pessimistic_charge` (never a measured reading);
- writes `state=closed`, `closed_reason=operator_resolved_unmetered:REASON`,
  `resolved_by=operator`, `liability_retained=true`, preserving the full
  previous record and appending history;
- proves on an isolated copy of the ledger, before writing, that office and
  aggregate tokens/CPU/wall do not decrease; refuses otherwise.

`government/knowledge-budget-tool.py` `charges()` no longer ages a closed row
out of the aggregate when `liability_retained is True`. This is the correction
the c1a00007 determination required: a naive `usage=caps; close` would otherwise
leave the UPPER_BOUND after the 45-day window and silently reduce liability.

## Tests

`tests/knowledge-budget-finalize-after-stop-smoke.sh` T20–T23:

- T20 positive settlement: aggregate byte-equal before/after, retained flag,
  caps floor, provenance, and the row no longer blocks `guard`;
- T21 refuses a row carrying a native session identity;
- T22 refuses a live agent;
- T23 a retained closed row is counted across the accounting window while a
  plain closed row is skipped.

Also green: `knowledge-budget-smoke.sh`, `knowledge-budget-admit-negative-20261122.sh`,
`knowledge-budget-run-slices-smoke.sh`, `statistics-cumulative-budget-smoke.sh`.

Pre-existing, unrelated: `knowledge-budget-negative-20261122.sh` T8 fails on
unmodified `main` too (`guard statistics unexpectedly succeeded`).

## Live row not yet settled

Reservation `r1796344902-2GUCOUxI` (spying) is unchanged. The verb is not yet
deployed to the canonical checkout, and Economy will not run unlanded code
against the production ledger. After this delivery is integrated and deployed,
the settlement is one command:

    knowledge-budget.sh settle-unmetered r1796344902-2GUCOUxI "terminal unmetered dispatch"

It activates no office, replays no session, and lowers no liability.
