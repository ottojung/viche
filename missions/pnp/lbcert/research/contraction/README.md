# First effective binary gate contraction (numerical research)
In the free-NOT circuit model, the first effective binary gate acts on two
distinct essential input literals after irrelevant inputs and redundant
gates are removed. Identifying those two inputs (either equal or opposite)
makes that gate a constant or literal and allows its removal. Thus for each
possible first pair, the maximum of the two restricted lower bounds plus
one is a potential additional alternative to the existing rule3 options.
The minimum over all first pairs/polarities gives an instance lower bound.

This argument is a proposed formalization route, not a checked Lean rule.
The general engine uses complete truth tables, retaining nonmonotone
functions under opposite-sign identification. It also quotients by free
output negation. The positive-only engine uses normalized monotone terms.
Random constructive controls and exact restriction replay are tests,
not a correctness theorem.

342 historical mono7 instances: same-sign only raised zero bounds.
Equal/opposite general contraction raised three bounds, one newly meets
the monotone-equivalence B+1 criterion. No additional exact-value match.
Do not enable proof generation based on these numerical leads until the
rule is formally established, checked and integrated. Evidence includes
pinned catalogue metadata and full compact input; historical availability
is not current availability.

Reproduce from repository root:
  PYTHONPATH=. python3 -B missions/pnp/lbcert/research/contraction/test.py
  PYTHONPATH=. python3 -B missions/pnp/lbcert/research/contraction/bench.py missions/pnp/lbcert/research/contraction/input.json /tmp/positive.json
  PYTHONPATH=. python3 -B missions/pnp/lbcert/research/contraction/general_bench.py missions/pnp/lbcert/research/contraction/input.json /tmp/general.json
