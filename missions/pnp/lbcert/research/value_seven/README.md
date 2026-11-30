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

## Increasing seven-input extension, 05:10 UTC catalogue

The 197 seven-input offerable rows contained 116 increasing and 81 decreasing
functions. The separate factoring/rewrite research generated replay-valid
upper witnesses for all 116 increasing rows. Binary lower-bound rules matched
56 (47 were one gate away and 13 two gates away). Unlike decreasing rows,
increasing rows need no extra paid NOT in the lower bound. The same binary
elimination proof uses the unnegated function and the checked inequality
`(gs.filter isBinary).length <= gs.length`.
All 56 candidates passed the baseline static validator, not Lean compilation.
The fresh 05:17 catalogue had zero still offerable; the benchmark is historical,
not stock ready for publication. Reproduce the static emission from this directory:
`python3 binary.py increasing-benchmark.json OUTPUT_DIRECTORY`
with the town root on PYTHONPATH. Use this family immediately on fresh catalogue
waves after reviewed value binding, and obtain exact managed checker receipts
under existing authority. No lease, checker scope, or production state was mutated.

## Lease-bound adoption
The integrated `missions.pnp.value_research` helper accepts only the exact
immutable acquired packet. For width seven it runs a small factoring/rewrite
portfolio, tries a binary certificate first (no corpus scan), then uses a pinned
upstream restriction certificate when appropriate. It verifies both the
candidate digest and the concrete module/path/statement against the value binder.
No automatic value binding, lease mutation, compiler or PR action is introduced.
Workers retain the normal exact candidate submission path and must not report a
static result as kernel-checked. Width-six behavior is unchanged.

## Fast acquired-value route
The existing posting worker may now try the exact seven-input monotone or
antitone template immediately after ordinary authorized value acquisition.
It runs only the bounded binary certificate route (no full corpus scan).
A complete, replayed and statically validated upper/lower proof is bound
to its exact live lease and queued through the ordinary publisher. Unknown,
unsupported and contested work returns to research without release or
a repeated posting trial. There is no proof-of use and no unheld checker.
The ordinary publisher and upstream kernel remain the authorities.
At 06:24 UTC, 119/259 historical offers yielded static binary candidates
(41.1s search plus 43.75s source generation), not kernel receipts.
