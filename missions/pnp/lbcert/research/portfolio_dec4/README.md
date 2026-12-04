# Portfolio research, 2026-12-04 UTC

Research observations only. No Lean check, proof receipt, lease, or submission is claimed here.

## Clique slice
L-meta-115511, offerable in the 00:13 UTC desk snapshot, asks for at most 100 gates. The exact 15-input target equals threshold >=8 on the 15 input bits plus a Boolean four-clique flag. There are 135 accepted weight-7 assignments and every weight >=8 assignment is accepted. The prior accepted reference L-meta-115510 is a 145-live-gate witness (within its 150-gate limit), replayed over all 32768 rows. Two distinct new 132-gate monotone circuits are in factor-best.json and care-best.json. 9372 trials in the 180-second factoring run; best clique-only flag sizes vary. The median selection comparator network is from Bert Dobbelaere, https://bertdobbelaere.github.io/median_networks.html, 16 inputs, 46 comparators, 10 layers. The final two central bits must be ORed for Boolean threshold >=8, rather than selecting one central wire. A full-table assertion caught the initial error. Factoring and local care rewrite use exact bitset replay, not sampling; the result is still 32 gates above the requested bound. Deep rewrites did not further improve 132. layer_care.py is exploratory.

## Graph
L-meta-9743 (42 vertices, 104 edges) star124 vs123; L-meta-9755 star19 vs18. 593 rewrite trials, no improvement. SAT experiments at 0,1,2,3 NOT inconclusive. 422 offerable ten-vertex graph upper-bound challenges at 00:12:22 UTC desk snapshot each have star cover exactly one above threshold; see exact cover census. This is not a general circuit lower bound. Literature caution in GRAPH-LITERATURE.md: single-level lower bounds cannot simply be promoted to general monotone bounds.

## Matrix
L-meta-125027, table18489419234, support4090: NOT input forced true on 11,23,29,31,35 and false on 1,5,13,17. The 13- and 14-gate SAT attempts with these constraints hit budget. Prior full support4095 excluded at 13 by exact native search; support4090 unresolved. Do not claim an exact value.

## Algebraic GCT
Prior p23 splitting obstruction is in the weighted_mixed_dec3 delivery. New blowup.py checks a naive scaled local pivot approach: denominators still have poles, so regularity fails; not a proof. More-primes replay p29 and p31 on prior exact rational certificates. p29 has nonzero split directions; p31 excludes all 30 nonzero outlier ratios, but its zero-outlier case has one extra nontrivial direction besides the known b-only direction: (8,29,3,27,1). Native residue shape enumeration agrees at both primes, including all 841 and 961 survivors, respectively. No strengthened spread bound claimed from either prime.

## Operations
Paced index maintenance stopped before converting anything because no fresh healthy controller observation was available. No safety threshold changed.
