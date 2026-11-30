# Exact increasing values via sampled-pair live-set rejection

For a replayed M-gate monotone witness, run the existing free-complement
live-set screen with budget M-1 (rather than M-2 for the conditional
monotone-equivalence theorem). A rejection of the relaxed model on sampled
critical pairs is sufficient *if kernel checked* to lower bound full circuit
size by M. Reuse the pinned monosix Lean template, replacing only the final
theorem with the exact HasCircuitSize upper/lower pair. The C screen is not
trusted; the emitted Lean must independently check the rejection.

A seeded sample of 30 from 107 historical increasing value packets whose
synthesized upper was B+1 yielded:
9 rejected and statically emitted, 19 unknown, 1 relaxed-model circuit found,
1 changed witness. The latter three outcomes are not exact certificates.
results.json records the 29 screened cases and the nine candidate witnesses,
digests and sizes; test_engine.py independently reproduces emission.
No real lease, kernel run, proof-of receipt, or PR. A rejection may be too
expensive for Lean; measure the checker budget before production integration.

Run from root:
```
export PYTHONPATH=.
d=missions/pnp/lbcert/research
python3 -m unittest discover -s "$d/value_screen" -p 'test_*.py'
python3 "$d/value_screen/bench.py" "$d/functional_decomp/value-input.json" "$d/functional_decomp/value-one.json" /tmp/screen.json
```
