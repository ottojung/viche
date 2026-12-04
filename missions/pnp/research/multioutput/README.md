# Multi-output and small-instance synthesis, 2026-12-01

Research-only experiments. No Lean receipts, production routing, desk claims, or
publication. The numeric gate convention is 0 AND, 1 OR, 2 NOT; matrix-only
codes 3 and 4 are paid false and true. Cover experiments use the two constant
inputs provided by their specification, and the saved witnesses do not need
extra implicit gates. Independent scalar replay checks the exact domain.

## Vertex-cover/parity outputs

For an edge (a,b), on the vertex-cover domain, XOR(a,b) is NOT(AND(a,b)).
The cover and two parity outputs can therefore share conjunctions.
`cover_parity.py` uses biclique cover selection, common conjunction
construction, and a beam search for the additional outputs.
`exact_cover_parity.py` solves a restricted joint set-cover/conjunction-DAG
SAT model. Its UNSAT result excludes only that architecture.
`joint_rewrite.py` and `joint_sat.py` exploit multi-output observability
care; the latter resynthesizes two/three cuts via exact Boolean relations
and CEGIS, retaining only independently replayed constructions.

L-meta-42690 and L-meta-42696: 16 gates each versus the requested 15.
228,548 randomized constructions, 151,038 local rewrite trials and 815
joint SAT trials across those two targets. Both restricted biclique
encodings were UNSAT at 15; that is not a lower bound on arbitrary circuits.
No 15-gate witness was found.

## Degree-two elimination

L-meta-18723: enumerate simple C4-free graphs on 5, 6 and 7 vertices with
distinguished vertex 0 of degree two, neighbors 1 and 2, and an edge
disjoint from this triple. Symmetry is only permutation of the neighbors
and remaining vertices. 7/35/155 representatives, accounting for
16/266/4374 labelled cases respectively. Compare a binary lower bound of
the original DNF with min(upper of zero restriction + 3, upper of one
restriction + 4). Existing small-function census and residual6 recurrence
give 174 resolved classes and 23 gaps, no counterexample.

For the unresolved classes, screen the original table at one gate below
the threshold. `screen128_exact.c` adapts the town's residual6 binary screen
to 128-bit tables, checks full support, uses exact-key memoization, and
allows free complementation (a relaxation of counted NOT). 14 exhaustive
negative results, 9 timeouts. Total 188/197 representatives, corresponding
to 4344/4656 labelled cases, have supporting numerical inequalities;
nine remain unresolved. No assertion of a formal theorem.

## Small one-hot matrices

`small_matrix_gap.py` covers all 512 three-by-three Boolean matrices
in 26 row/column permutation and transpose classes. Free constants
relax the SAT lower-bound search and are paid if emitted in a witness.
Monotone upper minus general lower is at most one in all classes
(17 zero, 9 one); monotone complement overhead at most two. These
comparisons concern this finite domain only, not larger dimensions.
Independent witness replay and symmetry coverage are checked.

## Perfect matching

`matching_synth.py` uses min-positive/max-negative boundary rows for
monotone synthesis (21 and 106 rows), full-row CEGIS for general circuits,
and first-pair symmetry. Baselines: 14 gates for K3,3 (budget 12),
34 for K6 (budget 30). The 9-input 12-gate monotone and general attempts
timed out. All witnesses checked on every assignment. Symmetry/no-dead-gate
assumptions constrain the constructive search, not a formal exclusion.

## Reproduction

From the repository root, export PYTHONPATH to that root, copy this
directory to a writable scratch directory, then run from the copy:

    python3 test_multioutput.py
    python3 cover_parity.py 200266944 0 4 5 15 parity-42690.json --seconds 420
    python3 exact_cover_parity.py 200266944 0 4 5 15 exact-42690.json --seconds 60
    python3 joint_rewrite.py --help
    python3 joint_sat.py --help
    python3 matching_synth.py 9 12 matching9-mono.json --mono --seconds 420
    python3 small_matrix_gap.py matrix3-census.json --seconds 420
    python3 degree_two.py 7 degree-7.json --seconds 240
    cc -O3 screen128_exact.c -o screen128_exact
    python3 refine_degree.py

The scripts require Python, PySAT and a C compiler; experiments also use
the town's existing research modules. Wall-clock budgets are machine
dependent, so attempt counts and unknown outcomes may differ. JSON files
record this run, not promises of reproducible timeouts. The tests compare
all saved witnesses and small screen decisions against an independent
forward enumeration (actual count is computed by the test loop).

## Follow-up runs

L-meta-42694: 27,283 randomized constructions, best 16 against 15;
restricted exact biclique model UNSAT at 15. Additional two cover/parity
instances (42699 and 42701) produced 17-gate witnesses against 16.
K6 monotone and general 30-gate searches both timed out, with 106 and
43 rows respectively. No new publication candidate was produced.
