# Seven-input exact-value research (2026-11-30)

The 04:12 UTC public catalogue capture contained 403 explicitly offerable
seven-input exact-value units with no open PR. All were decreasing.
The pinned public corpus and exact candidate identities are in benchmark.json.

- census7.py: restrict an essential variable, reuse the checked six-/lower-
  input corpus, and independently replay the monotone circuit plus a paid NOT.
- binary.py: use pinned binary gate elimination rules allowing free
  complemented wires, then prove at least one real NOT is required.
- emit7.py: assemble the checked restriction/leaf proof, preserving upstream
  helper proof bodies and supporting alternate namespace layouts.
- improve7.py: try dual synthesis and smaller beams; 219 attempts produced
  one smaller circuit, no newly matching bounds.

305 upper witnesses, 46 matching restriction bounds. 37 binary certificates
and 29 restriction certificates pass the baseline static validator; with
the separately proposed noncomputable-section scope repair, all 46
restriction certificates pass, giving 58 distinct candidates in union.
Only one remained offerable in the 04:35 observation. Do not treat the
historical inventory as live offers.

These are research-only numerical bounds and static certificate candidates.
No kernel compilation, exact receipt, acquisition, publication or credit.
The checker must be authorized through existing governance; do not expand
its family scope or activate promotion from this research. Preserve all
existing lease and publisher fences.

Reproduce with the public mirror and independent catalogue capture:
python3 census7.py MIRROR CATALOG RESULTS --seconds 1.5
python3 binary.py RESULTS OUTPUT_DIRECTORY
python3 emit7.py MIRROR RESULTS OUTPUT_DIRECTORY
python3 improve7.py RESULTS IMPROVED --wall 240

Run these commands from the research directory with the Town root on
PYTHONPATH (or run the scripts by path from the root). The benchmark embeds
matching-bound rows and exact source blob identities for replay, not a
claim that every candidate typechecks. The separate validator delivery
e64f1eaa is required to reproduce the 46 restriction static passes.
