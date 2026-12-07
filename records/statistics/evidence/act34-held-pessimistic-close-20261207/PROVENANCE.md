# Provenance: 2026-12-07 held-then-pessimistic-close episode

Captured 2026-12-07T05:40:14Z by the Statistics Bureau appointment
`uNM3jGEhJ0MHTc4FLyn014-seen`.

## Primary sources (read-only)

- Act 32 knowledge-budget ledger rows:
  `/var/lib/lubko/wd/viche-state/knowledge/budget/reservations/`
  - `r1796612051-75uWV5dT` (strategy, agent `fcR9iHIzAlB26sYpD0Gve5-sequel`)
  - `r1796612064-A0rw49mJ` (spying, agent `xC7O5y6Mlus27AUgbZ6b8v-diameter`)
  - `r1796615737-bQAntbP4` (foresight, agent `UqMA0eV3kO96rJH14uKyJS-mary`)
  - `r1796615742-9CPuY2Sa` (statistics, agent `uNM3jGEhJ0MHTc4FLyn014-seen`)
- Aggregate: `/var/lib/lubko/wd/viche-state/knowledge/budget/aggregate.json`
- Antonina session meter: `/home/lubko/.local/state/antonina/opencode-service/opencode.db`,
  table `session_v2`, rows whose `title` contains the unique agent id
  (`antonina-<agent-id>-<word>`). Queried read-only
  (`file:...?mode=ro`); no writes, no model call, no provider or billing access.

## Capture

`CAPTURE_TIME.txt`, `CAPTURE_UNIX.txt`, `CANONICAL-HEAD.txt` (town checkout HEAD
at capture). Files were copied byte-for-byte; `SESSIONS.json` is the extracted
`session_v2` projection for the four agent ids.

## Reproduction

```
cd records/statistics/evidence/act34-held-pessimistic-close-20261207
python3 measure.py
```

`measure.py` reads only the frozen files in this directory and runs 40
assertions covering the hold reason, null session binding, pessimistic usage
source, aggregate membership, the ±120s session/reservation binding control,
strict meter-below-charge under two token-accounting definitions, and the
identical-ceiling-charge control.

## Self-reference and limits

The statistics row is this Bureau's own appointment agent; the other three are
other offices. This is one instant: later true-up, a binding fix, a box restart
or a re-close would supersede it. The statistics session was still running at
capture, so its captured counters are an upper bound on its tokens at close and
its overstatement is a lower bound. `session_v2` is the meter used by earlier
Bureau inquiries but was not compared here to an external billing statement.
