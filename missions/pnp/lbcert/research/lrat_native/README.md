# Native LRAT certificate research (2026-11-29 UTC)

This directory is deliberately offline and not a production generator. It
requires no temporary Python module outside the repository. CaDiCaL emits
LRAT; the translator accepts only ordered RUP hints, traces dependencies of
the empty clause, renumbers used keys densely, and replays the result using
an independent Python port of the checkW token state. Unsupported RAT steps
are rejected. The solver is not a trusted proof checker. The optional
conflict-cone minimizer also replays its output. The 64 MiB limit applies to
solver proof output; the solver timeout does not include translation time.

Encoding derived from the town's lratlower/lratgen.py, with clause group
order corrected against upstream revision
e3eadcccee9fa39ecd34c4810461cd597aa36a94:
Checker d0b10c183b5f980fa67d88e1f48fd48c4a8198d0,
LinkN ddea982d0c14d4183789f35d8c583bc51bc53383,
LinkN2 9a273de3c59200c5ee3c00306b01f15a95217986,
PromiseN 7237f09e845151563bad5dc2f5b16d71a043ad0a,
PromiseGen 81f865259175fbbcaa2688aad990416e85ae1a6d.
No exact Lean encoding equality or kernel receipt is yet established.

Run test_native.py directly; the native test skips if the pinned CaDiCaL
binary is unavailable. benchmark.py takes n m mask bound output.json and
--seconds (solver timeout). Do not commit bulky generated certificates.

## Historical measurements

All rows, plain CaDiCaL, independent Python replay:

| n,m | mask | bound | clauses | tokens | raw LRAT bytes | wall seconds |
|---|---:|---:|---:|---:|---:|---:|
| 2,2 | 6 | 1 | 121 | 336 | - | <1 |
| 4,4 | 14303 | 4 | 4735 | 45837 | 170158 | 1.43 |
| 4,4 | 14303 | 6 | 9055 | 1407967 | 6338574 | 33.10 |
| 4,4 | 366 | 6 | 9025 | 1502739 | 5833576 | 51.08 |

The six-gate examples are much too large for a 512 KiB Lean source.
Even LZMA-compressed 16-bit token streams were 831304 and 835736 bytes
before text encoding. Default non-plain solving increased the 14303
certificate to 1559382 tokens. A shuffled run increased it to 2276967.
Backward per-conflict trimming preserved identical token counts on the
14303 four- and six-gate controls, increasing wall time. Two random 12-row
subsets were SAT; one 14-row subset was UNSAT but had 1815042 tokens.
These are negative optimization results, not mathematical lower-bound
receipts.

emit.py requires exact desk statement and explicit permission for Defs,
Checker and PromiseN imports, checks target identity and independently
replays before emitting at most 512 KiB of static Lean source. The tiny
control passes the town's offline candidate format validator. This does NOT
mean it elaborates or passes the kernel. Do not auto-route or claim credit.
Use the managed checker only with a real bound lease; if oversized, examine
authorized branch reductions rather than evade source limits.

Next experiments: reuse proof trees/clauses across related truth tables;
specialized structural or bounded-gate enumeration rather than generic SAT;
branch-specific certificates using upstream PromiseNSplit where the desk
allows the reduction. No assumption of present offerability.
