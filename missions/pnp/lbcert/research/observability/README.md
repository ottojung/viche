# Promise-domain circuit resynthesis
Research-only tools for bipartite one-hot promise circuits. The seed is the
public accepted witness L-meta-20578 (180 gates), for the matrix also used
by L-meta-20579 (170-gate target). All 1024 promised assignments are replayed
independently; source extraction provenance is in the seed JSON.

search.py computes single-gate observability care by toggling the output of
that gate, then searches acyclic signal replacements with explicit live-gate
cost. It permits neutral moves and optionally NOT gates.
activation.py searches covers of the target by intersections of existing OR
signals, accounting for each activated shared ancestor and two gates per
term minus one final OR. SAT encodes the same restricted optimization.

Recorded 2026-11-29:
* 300 seconds ODC: 2711 passes, 2600 neutral rewrites, 4552 candidate probes;
  best 180 gates.
* 180 seconds activation heuristic: 1603 trials, best 180 gates.
* SAT cost <=170: 48383 variables, 223431 clauses; UNKNOWN after 40000
  conflicts (167 seconds), not UNSAT.
* 3960 admissible AND terms from 213 signals, 2242 distinct masks, 411
  target cells. Original cost 180, independently replayed.

Run python3 test.py in this directory for randomized regression controls.
These searches did not produce a smaller witness or a Lean kernel receipt.
They are not a lower bound, a posting generator, or an acquisition policy.
