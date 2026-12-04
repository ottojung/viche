# Monotone resubstitution and held-target probes (2026-12-04 UTC)

This is experimental research, not a posting generator. No lease mutation,
Lean certificate, exact-value assertion, or credit is claimed.

## Techniques

- `mono_resub.py`: force an internal pivot to zero and one, calculate the
  exact observable care mask, and enumerate replacement expressions over
  non-descendant wires (including wires later in the original topological
  order). Rebuild the entire DAG, merge equal truth tables, remove dead
  gates, and independently replay every resulting full truth table.
  Neutral and one-gate uphill moves are permitted. 60 generated controls.
- `dual_resub.py`: two incomparable cut wires, four forced-output tables,
  joint care constraints and replacement pairs; 60 generated controls.
- `canonical_sat.py`: monotone boundary SAT, exact-live gates, ordered
  predecessors and canonical ready-gate ordering, boundary uniqueness.
  Independent forward enumeration checked 15 nontrivial 3-input monotone
  controls at and just below their minima. The exact-live encoding is
  not an unrestricted paid circuit lower-bound certificate.
- `held_residual.py`: existing free-complement binary search, selected
  five-input restrictions/contractions and NPN propagation, with independently
  replayed positive witnesses. Numeric exclusions only, no kernel bridge.
- `direct_floor.py`: bounded direct native probes at 10 and 11 gates.
- `offer_resub.py`: fixed-budget wider witness improvement experiment,
  prioritizing a historical desk snapshot's offerable targets. The snapshot
  is not current authorization to acquire or publish.

## Held results

| Gap | Previous constructive upper | New constructive upper | Numerical lower after residual search |
| --- | ---: | ---: | ---: |
| L-meta-79820 | 17 | 14 | 11 |
| L-meta-79856 | 15 | 14 | 11 |

The residual script began at 10 and 10 in its selected numerical library,
not the separate prior 11 and 10 snapshot. Across 41 canonical residuals
it returned 19 completed numerical exclusions and 22 found witnesses.
Six canonical SAT probes exhausted their individual 65-second budgets;
none is evidence of unsatisfiability.

## Reproduce

On billy-dev, with the town checkout at `/var/lib/lubko/wd/viche`, enter this
directory and set `PYTHONPATH=/var/lib/lubko/wd/viche`. PySAT is needed for
the SAT probes. Run `python3 mono_resub.py --test`,
`python3 dual_resub.py --test` and `python3 canonical_sat.py --test`.
Then `python3 mono_resub.py --seconds 150`,
`python3 dual_resub.py --seconds 120`, and
`python3 canonical_sat.py --seconds 65`. The residual/direct probes use
`binary_live` compiled from the existing `ordered_live/binary_live.c`
with `cc -O3`; build it into this directory before running their scripts.
The historical witness corpus is `live_signal/paid-results.json`, and
the residual library and earlier exclusions are under `ordered_live`.
The broader benchmark reads the local gaps cache for ordering. All
experiments write local result JSON, use finite time/node budgets, and
must not be confused with exact formal certificates. Wall-clock budgets
can change stochastic outputs; committed gate lists are replayable.

The archival delivery is independent of this research.

The two-cut probe preserved both 14-gate witnesses without improvement.
The broader experiment completed 30 targets; 8 upper bounds improved,
including 5 of 7 snapshot-offered targets. None met its prior numerical
lower bound. Both direct 10-gate probes completed exclusions; both 11-gate
probes timed out. These exclusions remain native numerical results.
Run `python3 verify_results.py` for separate scalar replay of constructive
witnesses, independent of the bit-parallel synthesis implementation.
