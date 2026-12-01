# SAT completion of a fixed monotone subcircuit

Preserve a dependency-closed subset of a known circuit, then synthesize
remaining gates using SAT. For increasing functions, agreement at all
minimal true and maximal false rows implies agreement everywhere; every
returned witness is independently replayed on all assignments.
For decreasing functions complement the output and pay for the final NOT.

The optional python-sat dependency is available on billy-dev. No install or
hard production dependency is introduced. The fallback runs only in
source-backed acquired research, one gate above an established lower bound,
not the binary-only posting route. It never uses UNSAT as a Lean proof.
Search results depend on seed and wall budget.

L-meta-114157: two 12-gate witnesses from the 13-gate starting circuit;
0.442 and 7.732 seconds on two search orderings. Canonical source 272821
bytes; PR open 123538, no checked verdict at report time.
Historical 24-case residual benchmark: 2 matches (L-meta-108443 and
L-meta-107719), 149.73s wall with 2 workers and 15s per-case cap.
The repeated held target in that batch missed with a different seed.
Both historical matches already had rival PRs. All successful witnesses
were replayed; no claim of kernel verification follows.

Related work: eSLIM, SAT 2024 (DOI 10.4230/LIPIcs.SAT.2024.23);
Haaswijk, Soeken and De Micheli, SAT-Based Exact Synthesis (2020).
