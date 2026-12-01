# Exact local circuit resynthesis on finite promises

Research only, not an engine activation, proof submission, or formal lower
bound. The public desk paused issuance throughout the experiment. No claim
requests, checker runs, or publication bypasses were made by this research.

## Method

* signed_care.py: single-cut exact care masks, signed one/two-gate
  replacements, semantic deduplication, neutral walks with occasional +1
  moves. Count the union of retained dependency cones, not formula size.
* sat_window.py: exact SAT synthesis inside a private cone, with divisors
  already reachable outside that cone. Incremental counterexample-guided
  constraints over the promise. Reject nonimprovements and replay all cells.
* joint_window.py: two incomparable cut gates, four forced evaluations
  giving the allowed Boolean relation row by row. Synthesize two selected
  outputs sharing at most six new gates. This can express changes that are
  invalid at either cut alone. An optional monotone-only mode excludes NOT.
* block_matrix.py: independent row/column block construction with grouped
  row signatures and incremental common-subexpression elimination. The
  large circuit's dead-gate cleanup is iterative and topological.
* large_alias.py: exhaustive bounded scan of one cut at a time for a
  cheaper existing signal or its complement on the exact care set.
* crown.py: 55-gate monotone grid construction on the 16 by 16 crown,
  followed by the monotone joint search.

Local SAT UNSAT excludes only the tested number of gates, cut, and
available divisors. Timeout and unknown do not exclude anything. A witness
is a finite computational observation, not a Lean receipt.

## Reproduction

Python 3 with python-sat (Cadical195). All scripts are standalone research
tools, not integrated into the posting or production generation path.

    python3 test_windows.py

The tests include 315 small matrix constructions, explicit SAT controls,
a joint-cut reduction control, the crown grid, and independent scalar
replay of every saved witness on every promised input.

Public mirror revision:
c319869d443675489f77480010572ae1b30bafea

Source L-meta-20579 blob:
4aa34c122204d8401cdfac085958218a09ce340d (170 gates).
Source L-meta-114360 blob:
6d6d5e2252be5d0c4316d035989fd0883bd1f796 (1472 gates).

    python3 signed_care.py MIRROR REV 20579 /tmp/signed.json --seconds 600 --seed 47
    python3 sat_window.py MIRROR REV 20579 /tmp/sat.json --seconds 780
    python3 joint_window.py MIRROR REV 20579 /tmp/joint.json --seconds 420 --seed 47
    python3 block_matrix.py CATALOGUE L-meta-20583 /tmp/block.json --seconds 180
    python3 large_alias.py MIRROR REV 114360 /tmp/alias.json --seconds 120
    python3 crown.py

## Findings

| Research | Observed cost | Search effort |
|---|---:|---|
| 32x32 signed care | 170 | 3066 cuts, 1087 accepted moves, 0 strict reductions |
| 32x32 single SAT | 170 | 246 windows: 195 UNSAT, 39 unknown, 12 timeout |
| 32x32 joint SAT | 170 | 385 windows: 303 UNSAT, 81 unknown, 1 timeout |
| 128x128 block construction | 2611 | 43 configurations; worse than checked 1472 |
| 128x128 alias scan | 1472 | 1472 cuts, 0 reductions |
| 16x16 crown, monotone joint SAT | 55 | 178 windows: 2 timeout, 44 unknown, 132 unsat |

The 128x128 matrix has GF(2) rank 126, density approximately 0.396;
the 32x32 matrix has rank 31, density approximately 0.401. These facts
do not rule out Boolean decomposition. The 170-gate witness contains
nested filtering rather than a simple rectangle union, which explains why
a simple biclique-cover extractor is inadequate. Neither generic local
resynthesis nor the independent block baseline closes the tested targets.
Prioritize changes to the global construction or deeper structural
factorization rather than replaying these identical search settings.
