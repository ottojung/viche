# Support-compressed monotone value synthesis

Constructive upper bounds only. For monotone f, split x into cofactors a,b
and d=b & ~a. Then f=a OR (x AND g) for d <= g <= b; dually f=b AND
(x OR h) for a <= h <= ~d. Use extremal monotone completions and optional
small indexed care-interval library. Compress essential support before
memoization; rank by distinct reachable gates, not tree size.

Fresh 240-row seeded sample (1914 increasing rows, catalogue 07:33:23 UTC):
factoring and local rewrite match 34 recorded binary floors; the new
method adds 17 (51 total), improving 43 witnesses. Closure-only and
interpolation tie on all 205 comparable rows. Prefer closure-only.
Historical 116 increasing: 56 baseline, six additional closure matches,
seven interpolation matches. Historical 403 decreasing: preliminary
scan version improves 21, four numerical matches, 88 deadlines.
All 24 additional increasing matches pass independent census7.audit
and static validation using reviewed emitter tree 038c1838.
No Lean check, publication, or credit is asserted.

Exact permutation test: 1920 unate offered/no-PR catalogue rows,
1920 distinct classes, no directly usable V_meta>=90000 accepted files
in captured mirror revision. This only covers the observed family.

Run from this directory:
    python3 -B test.py
    python3 -B capture.py CATALOG.json sample.json
    python3 -B paired.py fresh-sample.json /tmp/paired-fresh.json --seconds 2
    python3 -B orbits.py CATALOG.json MIRROR.git /tmp/orbits.json
    python3 -B emit_matches.py EMITTER_ROOT HISTORICAL.json HISTORICAL_PAIRED.json fresh-sample.json /tmp/paired-fresh.json /tmp/static-results.json

Historical increasing input is value_seven/increasing-benchmark.json
at emitter tree 038c1838. Complete experiment logs are retained in
/home/lubko/viche-value-interval-20261130; digests in results.json.
Wall deadlines and shared load can change counts.

For an already acquired exact value lease, use the normal reviewed
value route. If the existing upper does not meet the binary floor, try
Solver(width=2, interpolation=False, max_splits=5).witness(7, table, seconds=2)
then existing rewrite and independent replay. The evidence index is not
a queue of claims. Refresh availability and verify exact packet binding.
A constructive witness alone is not an exact-value proof. Measure cold
invocation and leased yield before enabling any automatic fallback.
