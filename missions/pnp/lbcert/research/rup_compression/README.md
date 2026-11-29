# Bounded RUP compression research (2026-11-29)

Goal: find a PHP(5,4) RUP refutation of at most 12 learned clauses.
Historical control: L-meta-9250, 20 clauses (bound 24), upstream
open-goat/pequalnp-proofs revision cb864db5b2901252cf4ea0978f0a683cc60c04c3,
lean/PEqualNP/Outside/L_meta_9250.lean. Seed data and proof shape derived
from that Apache-2.0 source. L-meta-9246 was released by the normal fast lane;
this work is offline research, not a lease or submission.

* replay.py: independent set-based UP checker, strengthening and deletion.
  120-second run: 228 attempts, shortest 20.
* sat.py: existential bounded-width search with acyclic rank justifications;
  every SAT proof is replayed independently.
  PHP(3,2), width 3: one step UNSAT, two steps SAT and replayed.
  PHP(5,4), 12 steps, width 3, first seed clause pinned: 20,004
  conflicts, UNKNOWN (33,747 variables, 357,859 clauses).
  Known 20-clause memberships pinned: UNKNOWN at 10,000 conflicts.
  Full known proof and propagation trace pinned: SAT, zero decisions/conflicts,
  60,559 variables and 864,592 clauses, 6.584 solver seconds.
  PHP(4,3), five steps: UNKNOWN at 10,000 conflicts.
* emit.py: strict positive statement matcher, verified data to explicit
  Lean UPForces lemmas. Historical control 160,822 bytes; passes static
  validator, refuses bound 12. No Lean kernel receipt.
* test.py: three independent replay/emitter/SAT regression tests passed.

Run python3 test.py with python-sat (Cadical195) and town validator available.
See sat.py --help for bounded search. JSON files record solver outputs.
UNKNOWN is not UNSAT; even UNSAT under width or seed restrictions would not
prove the unrestricted lower bound. No automatic routing or PR publication.
Next: smaller incremental encodings, symmetry reduction, partial trace
hints, and compact verified certificate checker. A separate C heuristic
prototype was compiled but execution was denied by the remote interface;
it is intentionally excluded from this delivery.
