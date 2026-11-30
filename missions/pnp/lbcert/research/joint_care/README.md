# Joint signal replacement (research only)
For each pair of cut gates, evaluate all four constant assignments to their
outputs. This yields a per-row relation of allowed replacement outputs.
Enumerate aliases or one AND/OR over signals preceding both cuts, satisfying
the relation simultaneously. Rebuild the reachable DAG with shared terms.
Accept only strict gate-count improvements and replay the entire table.
The positive control is a deliberately redundant circuit, not evidence
of improvement over the existing single-output rewrite.

On 152 hard historical mono7 cases, after factoring and support-compressed
synthesis and ordinary rewriting, this implementation tried 8167 cuts,
85,870,422 replacement pairs, no strict improvement (43.83s wall).
No production integration recommended. It is a bounded negative result:
larger cuts or neutral moves were not exhausted.

Reproduce from repository root:
  PYTHONPATH=. python3 -B missions/pnp/lbcert/research/joint_care/test.py
  PYTHONPATH=. python3 -B missions/pnp/lbcert/research/joint_care/bench.py missions/pnp/lbcert/research/contraction/input.json /tmp/joint.json --seconds .65
