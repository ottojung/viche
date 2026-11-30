# Matrix core witness reuse (offline)
 
For 5x5 and 6x6 one-hot row/column matrices, canonicalize the entire
matrix and all single row, single column, and paired row/column deletions.
A matched core maps the remaining selector wires. Embed the source circuit
into the target input list, then look for the target truth table among
the existing wires or through up to two additional AND/OR/NOT gates.
Cost is measured by the live dependency cone; compact and independently
replay every returned circuit. The first-gate semantic representative
heuristic can miss a useful overlap, so failure is not a lower bound.
 
Reproduction: pass a JSON library with base and entries (problem, solution,
gap); the separately reviewed readback witness collection is one source.
No dependency on a not-yet-landed module or live mutable candidate files.
In the 830-witness snapshot, indexing 33,988 entries took 2.72 seconds.
60 deterministic held-out 6x6 cases plus two current targets: existing
heuristic solved 61/62, transfer solved 10/62, no additional solutions.
The saved results record each independently replayed transfer and baseline
size. The unresolved 5x5 8-gate target L-meta-70172 had 1,613 potential
seeds; searching the top 80 did not close it. Do not promote this method
into the hot generation route without a held-out improvement.
 
live_sat.py is a separate direct gate-selector encoding with live-gate
connectivity constraints. Run with an outer process timeout; it has a
bounded conflict budget. It is positive-witness research only: padding,
missing inputs and constant gate conventions mean a failure or solver
UNSAT must not be interpreted as a Lean lower bound.
