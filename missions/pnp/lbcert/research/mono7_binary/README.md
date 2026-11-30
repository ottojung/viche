# Binary lower bounds for monotone equivalence (research only)

If a monotone witness uses M gates and a checked lower bound B counts binary
gates even when NOT gates are free, then M <= B+1 proves monotone equivalence.
A general circuit with no NOT is already monotone; a circuit containing NOT
has at least B+1 total gates. This handles instances, not a general theorem
that negation never helps. The emitter uses existing gate-elimination rules
adapted from merged L-meta-27460 and an explicit finite witness replay.

Run from repository root:
  PYTHONPATH=. python3 missions/pnp/lbcert/research/mono7_binary/test.py
  PYTHONPATH=. python3 missions/pnp/lbcert/research/mono7_binary/bench.py CATALOG OUT

The 2026-11-30 16:27 UTC catalogue sample has 342 matching offered/uncontested
rows according to catalogue metadata. Factoring plus rewrite generated 159
static candidates; the interval portfolio increased this to 190 (+31).
175 have M=B+1, 15 M=B. Wall time 33.44 seconds. Every candidate passed
independent 128-row replay and the existing static source validator. The
catalogue may lag actual rival PRs; no claim of live availability, kernel
verification, new accepted points, or superiority over monoseven is made.
Evidence includes two witness examples and all candidate identifiers.
The standalone research route is not registered as an automatic generator.
To adopt it, use an acquired lease, validate the proof with the normal
checker/publisher, compare against the independent monoseven route, and
review the combined routing before deployment.
