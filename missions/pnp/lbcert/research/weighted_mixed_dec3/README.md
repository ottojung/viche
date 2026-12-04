# Weighted mixed-root isolation, Dec 3

No kernel receipt or leaderboard credit from these experiments.
All reductions below are restricted mathematical research.

* gct/MIXED-112-UNBOUNDED.md: eliminates the three-term (1,1,2)
  root-order stratum without an integer exponent bound. Raw p17
  screen 157386 projective cases, normalized 159817 cases, 49
  survivors all shape-audited. Primitive support normalization
  forces a nonzero outlier. Exact rank6 local pivot elimination
  has weighted initial forms of weights4,5,6,6 with only the zero
  common residue among4913. Independent NumPy univariate-series
  replay checks the coefficient identities and unit denominators.
  Finite rational valuation argument, no complete p-adic field
  needed. This is NOT the unrestricted L-gct-236 statement.
* gct/MIXED-223-SPLIT.md: excludes both nonzero outlier residues
  in four-term mixed223 p23 branch. Exact Q(b) local rank9 pivot
  system, two leading forms, and split-root constraints; all22
  ratios tested,67 weighted candidates each, only zero splits.
  Independent initial symbolic Q(b) exploration used SymPy; the
  archived ratpoly/split223 implementation reproduces exact
  rational function identities with only the standard library.
* gct/MIXED-223-ZERO-RATIO.md: remaining rank8 singular branch,
  304175 directions,161 weighted survivors, only zero and b-only
  split. Forces third-arm exponent differences divisible by23²,
  improving conservative three-prime bound to1426713 (factor23).
  A two-scale branch remains, and no unrestricted proof is claimed.
  Prior mixed223 modular screen and shape census are in the
  mixed113_rup_dec3 research delivery; raw/normalized p23 counts
  independently checked earlier. All three weighted derivations
  have been registered in durable town knowledge.
* matrix: L-meta-125027, table18489419234, accepted monotone sibling
  V_meta_124563__k15 replayed, upper15. At13,56 possible supports
  reduced to4 by182 square trials, then2 by76 rectangular trials;
  full support4095 exact one-NOT search excluded (409926 nodes).
  Support4090 timed out (100s and300s), no lower14 conclusion.
  New forced reversal-side partition guard agrees on150 small
  controls and full root control; no node-count improvement.
  It is research-only, not a production change. Reuse
  one_not_dec3/paid36-fast.c as baseline for controls.
* bphp: prior session's binary pigeonhole constructive search
  completed: 8152 elimination trials best159;2209 randomized
  DRUP trials best195. Public L-pcx-137 156-line proof independently
  parsed/replayed. Symmetry palette1681 nodes,54950 edges;
  acyclic subset965 nodes4225 edges;240s solver budget no
  improvement. No progress on the 127-line threshold.
  Public proof source is Apache-2.0 upstream; only decoded ordinary
  resolution witness and provenance retained.

## Independent saved-certificate replay (Dec 4)

Run `python3 gct/verify_saved.py` from this directory. The script is
read-only and standard-library only. It reproduces the 4913 p17
directions, all 22 nonzero p23 outlier ratios, and the 304175
zero-ratio direction census (161 weighted survivors, exactly the
recorded two split survivors). The finite checks are distinct from
formalizing the valuation arguments.

The previous integration candidate ended during tests/janitor-smoke.sh.
An isolated traced run on main 30fa0233 passed; the original fixture
failure was not reproduced. No production safety gate is changed.
