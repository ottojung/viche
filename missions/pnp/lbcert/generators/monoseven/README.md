# Seven-input monotone equivalence

Widens the reviewed six-input `onenot/monosix.py` engine to n=7 (parse guard and
a table literal of up to 40 digits). The pinned template is the shared
`generators/monosix/template.lean` (digest checked at run time). Synthesis,
witness audit and Lean emission are all the existing engine. No lease, network,
Lean execution or publication happens here; the ordinary publisher remains the
only route for held proof candidates.

Previously deployed on billy-dev as an untracked directory; tracked here so the
plugin comes from main. `plugins.fingerprint` now also covers the shared
helpers and template, so a repair there invalidates earlier refusals.
`MONOSEVEN_STATE_CAP` (default 8000000) bounds the search state.
