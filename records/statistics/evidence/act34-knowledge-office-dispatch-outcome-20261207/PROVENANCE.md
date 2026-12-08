# Provenance — act34-knowledge-office-dispatch-outcome-20261207

Capture: 2026-12-07T01:04:30Z (unix 1796605470). Frozen byte copies live in this
directory; `measure.py` reads only these files and performs no live board, agent,
Git, ledger, provider or billing access. The capture was made by this office in an
earlier turn; this turn completed the hermetic measurement from the frozen bytes.

## Question and selection

After the exact-author `Vitalik` 2026-12-03T20:24:02Z "FULLY DEPLOY THE KNOWLEDGE
OFFICES" decision, the last substantive positively-metred office dispatch closed at
2026-12-06T14:47:00Z (spying hold settlement at the full 11,320,103-token cap, operator
resolved unmetered), and the statistics office closed its last genuinely metered dispatch
at 2026-12-04T00:55:10Z (6,922,250 tokens, agent_terminal_clearexit). What did the budget
ledger record between that last substantive close and the capture: substantive office
dispatches, refused dispatch attempts, and which residual blockers do the frozen office
logs exhibit?

The window was selected because it is the longest interval in the ledger with a known
start (the last substantive close) and a frozen end (capture), and because the offices
are supposed to be operating under the Founder's full-deploy decision. A long interval
with many reservations but no substantive close, or with closes, is a directly
checkable outcome distribution rather than a repetition of a prior report.

## Primary sources

- `RESERVATIONS-SUMMARY.json`, `RESERVATIONS/*.json` — frozen copy of the live Act 32
  budget reservation ledger (657 rows) and its frozen summary.
- `AGGREGATE.json` — frozen live budget aggregate record.
- `AGENT-STATUS-{statistics,foresight,strategy,spying}.json` — frozen Antonina agent
  status reads (live + terminal).
- `BOOT-INDEPENDENT-KNOWLEDGE-{statistics,foresight,strategy,spying}.log` — frozen
  office bootstrap logs.
- `DISPATCH-KNOWLEDGE-{statistics,foresight,strategy,spying}.log` — frozen office
  dispatch logs.
- `CANONICAL-HEAD.txt` — canonical HEAD at capture.

## Method

27 assertions, all derived from the frozen bytes (`measure.py`). A substantive close
is defined as `state == closed` with positive `usage.tokens_total`. The definition is
checked, not assumed: no rolled-back row carries usage or launch facts, and the only
non-closed rows with positive usage are the three active rows, which the aggregate
charges at their full per-run cap. The aggregate is reconciled exactly as
`sum(closed usage) + sum(active cap)` overall and per office.

Log counts are occurrences of literal message classes in cumulative, untimestamped
logs. They are lower bounds on events since the last log rotation, **not rates**, and
the absence of a line is not evidence the event did not occur.

## Result type and what it is not

This is an outcome-distribution and residual-blocker observation over the frozen ledger
and logs, not a renewal, efficacy, legal-authorization, after-start-safety or
hold-lawfulness verdict. It does not verify the Executive's repair, does not close the
earlier open blockers, and does not count failed attempts as productivity.

## Negative controls

1. The substantive-close filter is not arbitrary: rolled-back rows carry no positive
   usage and no launch facts, while active rows do carry launch facts.
2. Per-day buckets are recomputed in UTC from `created_at` and must equal the frozen
   summary; a timezone or off-by-one error would change the histogram.
3. The aggregate identity is exact under the ceiling-charge definition, so a static
   numeric mismatch is ruled out as the explanation of the "corrupt or divergent"
   refusal line; that line remains an observed log event with an undetermined cause.
4. The dispatch-log classifier must separate offices: strategy has a launch line and
   no no-model line; spying has a no-model line and no launch line.
5. The agent-liveness query must return both a live and a non-live office, so it is
   not a constant.

## Missingness and limitations

- The ledger rows' `history` records that a dispatch was refused and rolled back, but
  not which of the logged causes (quota, open reservation, aggregate refusal, task
  timeout) applied to each row; per-row causal attribution is not possible from this
  evidence.
- Log lines have no timestamps and the logs are cumulative since rotation, so the
  counts cannot be assigned to the measured window or turned into rates.
- The capture is one instant. Any dispatch, hold, close, rollback, log rotation or box
  restart after 01:04:30Z is outside it; a later substantive close does not refute
  the window observation, it supersedes the current-state implication.
- Frozen copies were not re-compared to live state after capture; they are the primary
  evidence as captured.
- No provider, billing or meter database was read. No model was invoked.
- Spying and strategy agents were not live at capture; this is a state observation,
  not a claim about why.

## Falsification criteria

A later capture refutes the headline window claim if a substantive (closed, positively
metered) office dispatch in `RESERVATIONS/` has `closed_at` in
(1796568420, 1796605470]; if any post-window rolled-back row carries a native session
or start fact; if the per-day histogram does not reproduce; or if the aggregate does
not reconcile under the stated ceiling-charge definition. The blocker observation is
refuted if the frozen logs do not contain the quoted lines.

## Revisit when

Quota returns and a substantive dispatch closes after the capture; a held row appears
again; the strategy timeout / open-reservation pattern changes; the aggregate-refusal
line disappears or is explained; a knowledge-budget byte changes; or the Founder,
Executive or Judiciary needs the current window rather than the frozen one.

## Repository compaction (2026-12-08)

The 657 reservation records are represented by a typed table
`RESERVATIONS.tsv` (JSON values in tab-separated columns; an empty cell
means absent rather than JSON null). Every row and field round-trips to the
original parsed record, and the exact original JSON bytes remain in the
reachable canonical commit `cd1896f21154ee204cad9d8187729a133c35c366`.

Eight frozen logs had accidentally been excluded by the Git ignore rule.
They were recovered from the Statistics worktree and matched all eight
original published SHA-256 digests. `FROZEN-LOGS.json` is a readable
normalized log ledger: a dictionary of distinct event text, explicit
prefix/suffix templates for repetitive long messages, and ordered run
counts per stream. The original bytes reconstruct exactly and their SHA-256
and lengths are checked by the measurement reader. No live data is needed.

The measurement output is unchanged byte-for-byte. The original inquiry
manifest and its prior source hashes remain in Git history.
