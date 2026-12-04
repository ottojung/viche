# Six-input residual extension (2026-12-01)

Candidate source generation only; no compiler, desk, stock, or submission I/O.
Every numerical base is independently discharged by the existing Lean
finite-search theorem when a source is compiled in a managed context.
The screening results and emitted candidates are not Lean receipts.

A one-gate sensitivity analysis of the existing elimination recurrence
identified 352 six-input cofactor orbits across 88 seven-input near-misses.
190 could increase a target bound by themselves; 180 could potentially
close a target gap by themselves. Screening those 190 found 46 stronger
bounds and 144 witnesses at the previous bound. Only the 32 bases whose
nonmemoized paired-row search finished within 40,000 nodes are enabled;
the 14 more expensive bases remain evidence in screen.json, not enabled.
An independent full-table memoized binary screen reproduced all 32
exclusions. The generator uses exact permutation matching and remaps
each positive/negative sample to the target residual's support.

Relative to the five-input residual generator, 40 historical bounds rose;
37 of those yielded statically validated source (7 exact-value,
30 monotone-equivalence). One of the 37 was previously covered by the
supplementary window search, leaving 36 distinct candidates beyond the
previous supplemental routes. Historical synthetic metadata is used
only for the benchmark. No statement about live availability follows.

## Use
Ordinary lease-bound value research tries this route after residual-five.
The route refuses unsupported packets, missing imports and out-of-range
values. Equivalence or exact-value packets can also be passed explicitly:
```
python3 -m missions.pnp.lbcert.research.residual6.route packet.json out.lean --seconds 1
```
The output must still pass the managed Lean check. The optimistic posting
path and proof-of qualification are unchanged.

## Reproduce the independent screen
```
cc -O3 -Wall -Wextra -Werror missions/pnp/lbcert/research/residual6/binary_screen.c -o /tmp/six-screen
python3 -m missions.pnp.lbcert.research.residual6.audit /tmp/six-screen /tmp/six-audit.json
python3 tests/pnp-residual-six.py
```
