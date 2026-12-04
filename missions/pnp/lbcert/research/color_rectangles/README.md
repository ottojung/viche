# Conflict coloring and invariant rectangle covers (2026-12-01)

Research only. Never treat failed heuristics, bounded SAT queries, or
symmetry-restricted exclusions as a general lower-bound certificate.

A zero cell is a graph vertex. Distinct zero cells conflict if either
cross cell is one. An independent set is contained in its zero rectangle
(row set times column set), and conversely. A k-coloring gives a cover by
at most k rectangles; a cover gives a coloring by assigning each cell to
one containing rectangle. This makes partial coloring a useful witness
search. The PartialCol-inspired ejection heuristic and TabuCol mode
in color.c are independently implemented; no external code copied.
The seed ordering currently favors earlier seed rectangles when more
than k remain; this is a heuristic limitation, not a proof assumption.

The inputs are the exact public desk incidence matrices for L-meta-9348
(21x21, k=14) and L-meta-10025 (25x30, k=15). Seed for 9348 is the
15-rectangle construction from accepted L-meta-9351, already preserved
by rect14/seed-9351.json. Seed for 10025 is the public 18-rectangle
construction from accepted L-meta-10027, upstream pin
2ba503c336f9d31f064709fd8ffde2687b314ee6 (Apache-2.0). Every seed and
near cover is independently audited on exact input bits by test.py.

## Results

* 9348: 480-second partial coloring (seed 921) reached 14 sound
  rectangles missing exactly cells 207 and 274; replay with snapshots
  reproduced it. The stored 9348-near.json is not a complete witness.
  Exact one-, two- and three-rectangle repairs: all 14+91+364 fail.
  Four replacement: 7 excluded, 53 unknown; five: 26 unknown.
  The separate random multi-replacement walk did 50140 iterations,
  still two missing. No general impossibility claim.
* 9348 invariant under simultaneous translation by 3 (order 7):
  25235 maximal rectangles, 3514 distinct projected moving orbits,
  48 cell orbits, zero fixed rectangles. Exhaustive pair query excludes
  a 14-cover invariant under this automorphism.
* 10025: partial coloring (seed 1127, 480s, 18 seed rectangles)
  reached 44 unassigned cells, no witness.
* 10025 invariant under y-translation (order 5): 360905 maximal
  rectangles, 71705 distinct moving projections and 30 fixed ones.
  All fixed orbits together cover only 20 of 120 cell orbits. Each
  moving orbit covers at most 50 of the other 100. Thus 0 or 1 moving
  orbit is impossible; 2 must each cover 50 and be disjoint on these
  100 cells. All 20 such projections checked, no pair. For 3 moving
  orbits, sort by descending cardinality. Necessary bounds for largest
  a and second b: 3|a| >= 120, |a|+2|b| >=120, and residual size
  <= |b|. Search every admissible triple with these bounds.
  Full enumeration: 287477385 pairs, 4441365 viable, 25076021810
  third-mask checks; none. Independent quotient: verify x translation,
  both scalings and shear on the matrix and induced cell orbit map;
  19870 possible largest projections reduce to 75 representatives.
  1347520 eligible pairs, 30055 viable, 170851957 third-mask checks,
  none. Both enumerations completed. The initial Python search timed
  out; the cardinality-ordered C implementation finished.
  This excludes the invariant 15-cover only.

## Reproduce

Run from a writable copy of this directory; repair.py imports the
adjacent rect14/search.py (PySAT).
    python3 test.py
    cc -O3 -Wall -Wextra -Werror color.c -o color
    python3 symmetry.py 9348.json order7.json --seconds 180
    python3 repair.py 9348-near.json repair.json --seconds 240
    python3 make_catalog.py
    python3 affine_exact.py
    python3 orbit_quotient.py
    cc -O3 -march=native -Wall -Wextra -Werror triple.c -o triple
    cc -O3 -march=native -Wall -Wextra -Werror triple_quotient.c -o triple_quotient
    ./triple 135 <triple-input.txt
    cat triple-input.txt triple-first.txt | ./triple_quotient 130

A timeout reports timeout, never none. Time caps checked at outer
iterations; a final iteration can run past the requested limit.
