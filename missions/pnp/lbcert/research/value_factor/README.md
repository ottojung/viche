# Fast constructive search for decreasing exact-value functions

Research-only, 2026-11-30. This code does not acquire a lease, compile Lean,
publish, or attest a lower bound. It is a lightweight portfolio fallback:
algebraic DNF/POS factoring, then exact truth-table-preserving DAG rewrites.
The input is the numeric truth table; the output is a topological AND/OR
circuit with a paid final NOT. Every result is independently replayed.
The formula factoring explores common divisors and the monotone dual.
Local rewrites compare the reachable gate count, not formula size;
an equivalent one- or two-gate subexpression can make multiple older gates
unreachable. These operations are constructive only.

## Benchmark

The compact 403-row fixture comes from the pinned seven-input research
snapshot (source /tmp/viche-value-seven-results-0411.json; SHA-256 and
upstream revision in benchmark-inputs.json). Baseline witnesses and
restriction floors are from that study; binary floors are from its
follow-up. No new lower-bound claim is made here. The captured results
used a 0.1-second per-search wall budget and 32 factor trials:

* Baseline: 305/403 constructive witnesses.
* Factoring: 403/403, including all 98 missing baseline witnesses.
* Combined with the existing witnesses and rewriting: four previously
  solved upper bounds improved, six strict rewrites, 403/403 replay.
* Six additional distinct numerical matches to a recorded restriction
  or binary floor (five of each, four overlap). These are only candidate
  leads: the historical rows may be closed, and source/Lean checking
  remains mandatory.
* 13.39 seconds measured for the combined run (host load and time budgets
  can change the selected circuits; no claim of deterministic timing).

Run from this directory:
    python3 -B test.py
    python3 -B benchmark.py benchmark-inputs.json /tmp/value-factor-result.json

For fresh research, call decreasing(table, n) and rewrite(n, *witness).
Use these as inexpensive first-pass/fallback methods before expensive SAT,
and feed matching candidates to the existing value research emitters only
when the exact template and source-backed lower certificate are available.
Do not replace a smaller existing witness. Do not equate a replayed upper
bound with a kernel receipt. The existing seven-value binary/restriction
emitters, guarded value binder and normal publisher remain the path to
competition credit. This delivery deliberately adds no runtime routing,
checker scope, service, or deployment flag.

Background: the local-improvement idea follows the general approach in
"SAT-Based Circuit Local Improvement" (MFCS 2022,
https://doi.org/10.4230/LIPIcs.MFCS.2022.67); this implementation uses
direct exhaustive truth-table equivalence for very small replacements
rather than a SAT solver. Algebraic factoring and duality are standard
logic synthesis techniques. No third-party implementation copied.

