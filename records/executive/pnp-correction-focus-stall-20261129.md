# PnP: unstick focus from an exhausted REJECTED correction (2026-11-29)

## Defect

Public credited progress stalled at 13 steps / rank ~296 from ~20:16Z while the
allocator focus sat on `L-meta-48503`, a `REJECTED` published-proof correction
of the impossible nonmono6 / `Gate.mk` family. All eight `correction_needed`
gaps are that same family; no local correction can yield a credited step
(see `records/handoffs/H-executive-pnp-zombie-correction-focus-20261129T2010Z.md`).

Two code paths made the stall permanent once focus lands on a correction:

1. `focus.choose()` keeps the previous focus whenever it is still `eligible()`,
   and `focus.correction()` makes every `REJECTED` PR gap permanently eligible.
   Allocator ticks (`allocator.py:356,377,413`) therefore never leave a
   correction on their own. The only escape is `portfolio switch`.
2. `continuity.required_support()` required the independent `portfolio` role
   only with more than one live research lease, and nothing at all with zero.
   With a correction focus and 0–1 leases no portfolio agent was staffed, so
   nobody could submit that switch.
3. Even a staffed portfolio agent could not switch *from* the focus: all
   REJECTED corrections are `work_lane="posting"`, and `portfolio.record()`
   unconditionally rejected any posting-lane record, including for
   `allow_correction=True` source/target identities.

This was independently reproduced (live `portfolio.record` raised
`no matching live research lease`) and confirmed by a second read-only review.
No `set-policy` knob or existing CLI command could unstick it without a code
change; restarting the allocator re-selects a correction via `priority()`.

## Fix (narrow, preserves slow-verdict corrections)

- `continuity.required_support(records, selected=None)`: also require
  `portfolio` when the current focus is a correction, with 0 or 1 live leases.
  Update the four call sites to pass `selected`.
- `portfolio.record()`: relax the `work_lane=="posting"` guard only for an
  exact `allow_correction` correction identity. Ordinary posting leases remain
  outside portfolio scope as before.

`focus.correction()`, `focus.eligible()` and `focus.priority()` are untouched,
so legitimate in-flight `PR_OPEN` / local-check-failed corrections keep their
existing behaviour. Once a research-lane lease is held, the portfolio role can
switch focus off an exhausted correction to that provable lease.

## Verification

Targeted suites green on the exact candidate (isolated `suite-env.sh`):
`tests/pnp-allocator.py` (51), `tests/pnp-research.py` (17),
`tests/pnp-staffing.py` (27), `tests/pnp-continuity.py` (6). Two new regression
tests cover switching from a posting-lane correction and requiring the
portfolio role on a correction focus. The canonical Act 31 exact-candidate
full suite remains the integration gate.
