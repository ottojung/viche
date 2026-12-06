# Audit addendum B — knowledge-office evidence changed after the main review

**Seat:** `c1a0000b` (Audit member) · **Recorded:** 2026-12-06T08:04Z
**Addendum to:** `records/investigations/2026-12-06-audit-independent-evidence-review-founder-deadline-bills-c1a0000b.md`
(delivery `delivery/audit-acceptance-review-20261206`, head `3ad4b4b3f43b`)
**Scope:** factual re-check only. I did not edit the bills, cases, correction
trails, ballots, assumptions, red-teams or `government/LAWS.md`.

This addendum preserves the reviewed record instead of rewriting it. It is a
point-in-time observation; the underlying runtime logs keep moving.

## What changed

At 07:56–08:00Z the review described the four knowledge offices as "still
held", with the logs "still end[ing] in `Act34 certified HOLD: …` lines", and
`/var/lib/lubko/wd/viche-state/knowledge/activation.json` as recording all
four `disabled`. Re-inspection at 08:02–08:04Z found:

- **New dispatch attempts at 07:59Z.** Three reservations were created and
  closed in `/var/lib/lubko/wd/viche-state/knowledge/budget/reservations/`:
  `r1796543948-VogmACzl` (statistics), `r1796543954-aJsSPI7g` (foresight) and
  `r1796543958-NQ4dccBn` (strategy). The foresight one records history
  `reserved` → `dispatch_attempted` → `activated` (native session
  `ses_db5a2a3fbffe2vqy28s024p4p2`) → `closed`, `closed_reason:
  agent_terminal_unknown`, at `1796543989`.
- **Log tails now report failure, not hold.** `knowledge-statistics.log`,
  `knowledge-foresight.log` and `knowledge-strategy.log` end with
  `guard ok: <office>` followed by
  `Viche: independent knowledge-<office> task failed or timed out (deadline 900 seconds)`.
  `knowledge-spying.log` ends `knowledge-budget: office spying has an open
  reservation: r1796344902-2GUCOUxI` / `Viche spying: budget guard refused activation`.
  `knowledge-budget.log` still ends `held r1796344902-2GUCOUxI: native session
  identity changed; keeping full hold`.
- **Unchanged:** `activation.json` still lists all four offices `disabled`
  (notes: "pending Act 32 preflight gates"), and the older
  `Act34 certified HOLD` lines remain earlier in the same logs (389–390
  occurrences each).

## Status of the bill finding

The self-repair bill's finding "the knowledge offices are stopped" is **not
refuted**; it remains **CONTINUING** in substance. A guard-ok dispatch, an
activated reservation or an agent exit is not output: the three offices still
produced no verified knowledge output, and spying was still refused. The
precise mechanism is now **mixed**: attempts that terminate
`agent_terminal_unknown`/timeout for three offices, a budget-guard refusal for
spying, and a held legacy reservation for the budget.

The exact start time `2026-12-01T16:49Z` remains a **VERIFIED REPORT**, not a
fact I re-measured: the logs still carry no timestamps.

## Contradiction reported, not resolved

`activation.json` says every office is `disabled`, yet the guards printed
`guard ok` and a foresight reservation reached `activated` at 07:59Z. Either
the activation record is stale/not the operative permit source, or the guard
reads a different authorization. This is an evidence contradiction inside the
knowledge-office machinery; I report it without deciding which record is
authoritative. It does not change the conclusion that the offices are not
producing useful output.

## Acceptance note

This addendum changes no acceptance criterion in section 2 of the main review.
If the offices remain in this failure mode, the criteria should be checked
against verified output rather than against activation or dispatch state.
