# Signed search and restriction-floor transfer (2026-11-29 UTC)

Research only. No publisher integration, no certified receipt, no new Lean theorem.
A bounded search returning "limit" says nothing; "none" is computational
evidence, not a kernel proof. Sample "found" does not establish full truth-table
agreement. Follow normal lease and review procedures.

## Evidence

Public mirror revision e77467044ad68429eb9f9517d09a1d017e439aa8:
1033 recent accepted files scanned, 143 recognized one-NOT graph theorems
(92 signed, 35 other, 16 not-root); 147 offerable targets in that snapshot
(137 graph classes); zero whole-graph matches in the bounded history.
8573 source-attested restriction floors, 375 graph classes with isolates,
350 active-only classes. All 147 targets matched some restriction. All
20 positive targets gained 1-3 in the numeric gate-elimination estimate.
Six nearest targets had estimated floor 14 and 16-gate monotone witnesses.
This is NOT a proof of equality or optimality.

All six source restrictions have floor 13 and a HasGrade 1 declaration.
Exact source row encodings were audited against each remapped restriction,
including all 128 distinct seven-variable assignments. See
restriction-audit.json for source hashes, masks and permutations.
Source files are 472565-519127 bytes; dependency slicing and a generic
verified bridge are needed. The source floors are hints, not target receipts.

## Computational engine

signed.c explores exact live-signal states, tracks a remaining NOT budget,
uses directional separation when no NOT remains, collision-safe memoization,
and optional per-projection savings accounting. Floors must be valid on
the exact supplied sample and basis; never pass guessed corpus floors.
Bounded in time, states, rows (64) and live signals.

Independent forward enumeration: 2072 base controls plus 2032 projection
controls, all matched. Historical 26769 (bound 10, at most one NOT) completed
at 463329 states with directional pruning versus limit at 500001 without.
On 27817 (bound 9), 23260 versus 31906 states. With independently computed
sample-projection floors, 26769 fell from 463329 to 366826 states; 27817 from
23260 to 255. The latter required additional floor search (~1.5 seconds),
so state reduction is not necessarily an end-to-end speedup. Two other
cases found a sample circuit or reached the cap. Not validated at 15 gates.

Dual CNF/DNF factoring: six 12-second trials, 5125 randomized attempts,
no improvement over 16 gates. Random controls: 100 graphs, both
factorizations checked exhaustively, 100 isomorphism comparisons passed.

## Reproduction

From this directory:
    cc -std=c11 -O3 -Wall -Wextra -Werror -o /tmp/onenot-signed signed.c
    python3 test_signed.py /tmp/onenot-signed
    python3 test_transfer.py
    python3 census.py MIRROR REVISION CATALOG /tmp/census.json 1400
    python3 floors.py /tmp/census.json /tmp/floors.json
    python3 audit_transfer.py MIRROR REVISION target-witnesses.json /tmp/audit.json
    python3 refine.py /tmp/census.json target-witnesses.json /tmp/refined.json REPO_ROOT
    python3 dual.py target-witnesses.json /tmp/dual.json --seconds 12
    python3 bench_signed.py /tmp/onenot-signed HISTORICAL_SEEDS.json 4
    python3 bench_projection.py /tmp/onenot-signed HISTORICAL_SEEDS.json 4

Historical seed input records contain gid, statement, M.
target-witnesses.json is a captured 20-target input, not a live frontier.
Recheck offerability before allocating research. This directory implements
no automatic claiming, submitting, or compiling.

## Next experiments

Extract dependencies of required p_Z and g_Z lemmas. Prove a generic
restriction/permutation transfer using exact row encodings. Derive correct
minimum-circuit side conditions from Min.projectCount and HasGrade rather
than assuming numeric estimates are established bounds. Test on a held-out
leased gap, then pursue the two-gate gap. If the bridge does not fit the
source-size cap, switch to a compact verified evaluator.
