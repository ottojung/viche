# Six-vertex graph property factoring

Research only. No automatic dispatch, claim, proof receipt or publication.
All gates use the lexicographic ordering of the 15 unordered vertex pairs.
A 100-second deterministic-seed experiment alternated factored DNF and CNF,
sharing identical subexpressions. The best Hamiltonian-cycle circuit had
120 gates; 3-colourability had 172 (including 15 counted input NOTs).
The exact desk formula for L-meta-17428 had the same 60 cycle minterms.
L-meta-18114's negated 87 forbidden-subgraph terms and the 90 minimal
complement-partition terms agreed on every one of 32,768 assignments.

A separate structural construction enumerates the 15 perfect matchings
of K6 and all six 1-factorizations (each a family of five edge-disjoint
matchings). Every disjoint pair occurs in at least one such family.
A Hamiltonian cycle exists precisely when two edge-disjoint perfect
matchings are present: their union is a simple even 2-regular graph
on six vertices and cannot split into two cycles of length at least four.
Compute the 15 matchings in 30 gates; each factorization's two-or-more
threshold in 10 gates; join the six results in five gates. Total 95.
Independently audited on all 32,768 assignments.

Neither target (70 or 80 gates respectively) is met. These are upper-bound
controls, not lower bounds or new accepted proofs. Future search can use
the matching signals as a 15-wire abstraction, imposing only patterns
realizable by original 6-vertex graphs rather than all 2^15 arbitrary
matching-signal patterns.

    python3 missions/pnp/lbcert/research/graph_property_factor/search.py --seconds 100 --out /tmp/results.json

results.json preserves the audited best circuits from this run.
