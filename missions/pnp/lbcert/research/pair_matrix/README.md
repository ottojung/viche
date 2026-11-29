# Two-output complementary matrix research

Both outputs of a single AND/OR circuit are constrained on all one-row,
one-column promised assignments. This is not the sum of two independent
minimum circuit problems. All results are computational research, not
Lean receipts or publication instructions.

* census.py extracts strictly shaped statements from accepted public
  mirror files, rejects Cyrillic sources, and independently audits
  literal witnesses. It records source blob hashes. Row and column
  permutations, transpose and output exchange preserve the pair task.
  The captured mirror revision 327e92035b279bc343a2e6b8e5869dec7380a854
  contains 38 recognized distinct classes, 4 negative bounds, 30
  audited literal witnesses. No direct match for mask 862.
* heuristic.py jointly covers the outputs using mixed selectors and
  shares OR subexpressions, with DNF/CNF choices. On 862, 16328 trials
  (120s, seed 4074) found a fully replayed 16-gate witness.
* sat.py is a bounded synthesis encoding. The 2x2 control produced
  a valid pair; at 15 gates for 862, 400000 conflicts yielded UNKNOWN
  (203.511s). The optional live restriction is witness-search only.
* seed.py and mutate.cpp use nearby checked witness classes as seeds
  for stochastic circuit mutation. For the 15-gate case (180s, seed
  168), 106740000 evaluations / 8895 restarts achieved Hamming loss
  2, not zero. No witness at that bound.
* project.py enumerates 3x3 projections and checks the input-level
  hypotheses for charging deleted row/column inputs via directed
  cell implications, inspired by accepted L_clb_160. The core search
  returned a mixture of witnesses and UNKNOWN results. The stored
  results are not a formal lower-bound proof and cannot establish
  the desired 16-gate floor. The ghost-accounting transfer and
  exact core exclusions would require kernel-checked proofs.

The live target L-clb-168 asks to rule out 15 gates. A 16-gate upper
bound and the three inconclusive searches do not settle that claim.
No automatic acquisition, kernel invocation, or publisher integration.

    python3 test.py
    python3 census.py MIRROR /tmp/census.json
    python3 heuristic.py --mask 862 --seconds 120 --output /tmp/witness.json
    python3 sat.py --mask 862 --gates 15 --live --budget 400000
    python3 project.py --mask 862 --budget 20000 --output /tmp/project.json
    c++ -O3 -std=c++17 mutate.cpp -o /tmp/pair-mutate
    python3 seed.py /tmp/census.json --mask 862 --gates 15 >/tmp/seeds
    /tmp/pair-mutate 862 15 180 168 </tmp/seeds >/tmp/mutation.json

For any successful mutation, replay with sat.replay before further use.
The Guix toolchain on billy-dev additionally required its Linux headers
include path for the C++ compile; no installation was required.
