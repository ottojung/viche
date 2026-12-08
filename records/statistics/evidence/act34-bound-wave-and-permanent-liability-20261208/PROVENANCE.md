# Provenance: 2026-12-08 bound four-office wave and permanent pessimistic liability

Captured 2026-12-08T00:58:03Z (unix 1796691483) by the Statistics Bureau
appointment `dJrCUjxXFO39v13PJkBJBM-gouty`.

## Question

The 2026-12-07 wave was held unbound (null `native_session_id`) and then
operator-settled at the full per-run ceiling. At 2026-12-08T00:54-00:55Z, after
the Executive's `kb-office-repair`, `kb-turn-timeout` and
`knowledge-budget-lock-wait` deliveries landed, a new four-office wave was
admitted. Did all four offices bind a real native session and become active
without a hold? And on the same ledger, how much committed liability is
*temporary* (active rows charged at the ceiling until a measured close) versus
*permanent* (operator-settled rows pinned at the ceiling)?

## Primary sources (read-only at capture)

- Act 32 budget ledger: `/var/lib/lubko/wd/viche-state/knowledge/budget/reservations/`
  - Active wave (frozen under `ACTIVE_RESERVATIONS/`):
    `r1796691281-jEuuWQN6` (foresight), `r1796691288-Iu4WyGGz` (statistics),
    `r1796691296-7g78vzwG` (strategy), `r1796691311-aawNmBhD` (spying).
  - Operator pessimistic/capped closed rows (frozen under
    `PERMANENT_RESERVATIONS/`, 14 files).
- Aggregate: `/var/lib/lubko/wd/viche-state/knowledge/budget/aggregate.json`
  (`AGGREGATE.json`).
- Independent recomputation with the canonical read-only accounting tool:
  `python3 government/knowledge-budget-tool.py aggregate <reservations> 3888000 <unix>`
  → `RECOMPUTED_AGGREGATE.json` (byte-identical JSON object to `AGGREGATE.json`).
- Antonina session meter: `/home/lubko/.local/state/antonina/opencode-service/opencode.db`,
  table `session_v2`, rows whose `title` contains the unique agent id
  (`antonina-<agent-id>-<word>`). Queried read-only (`mode=ro`); no writes, no
  model call, no provider or billing access. `SESSIONS.json` is the extracted
  projection keyed by agent id (17 distinct agents across the 18 frozen rows;
  one agent id is shared by a retried pair).

## Accounting semantics being tested

`government/knowledge-budget-tool.py` `charges()` assigns a committed charge by
state: **closed → `usage`**, **held → `charge`**, **reserved/active → `caps`
(the full per-run ceiling)**. Therefore the gap between `aggregate.json` and the
sum of closed `usage.tokens_total` is exactly the un-earned remainder of the
active ceiling charges — not corruption and not measured spend.

## Reproduction

```
cd records/statistics/evidence/act34-bound-wave-and-permanent-liability-20261208
python3 measure.py
```

`measure.py` reads only the frozen files here and runs 77 assertions: four
active reservations one per office, each with a real non-null `native_session_id`
that equals its `session_v2` row and was created within 120 s of the reservation,
via `dispatch_attempted → activated`, with no `held` event; aggregate equality
with the independently recomputed tool output; the exact
`aggregate = closed_usage + active_ceiling` identity; and the pessimistic-liability
census (14 rows, 9 nonzero at the full ceiling, 5 `liability_retained`, the
2026-12-07 four retained at 45,280,412 with meter rows strictly below charge).

## Limits and self-reference

One instant: the four active sessions are still running, so their meter rows are
a lower bound on their final measured usage and will change before a normal
close. A held-then-operator-resolved closure of any active row would convert its
temporary ceiling charge into permanent liability and falsify the "temporary"
classification for that row. The statistics active row is this Bureau's own
appointment, so it is self-referential; the other three offices are external.
`session_v2` is an internal authoritative meter, not externally reconciled to a
provider billing statement. No repair, renewal, efficacy or legal verdict is
made here.
