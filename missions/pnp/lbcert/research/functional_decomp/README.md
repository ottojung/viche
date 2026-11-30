# Functional decomposition of seven-input monotone circuits (2026-11-30)

Research-only alternative to the existing interval/factoring synthesis. Partition
inputs into compressed S, free R, and at most one shared input C. For each fixed
C, classify assignments to S by their residual functions on R. Two comparable
classes permit one bit h(S,C), with f=G(h,R,C). Require both h and G monotone,
recursively synthesize them and substitute shared expression DAGs. For three
or four residual classes, try a disjoint two-bit quotient with monotone codes
and complete any unused code with a compatible observed residual. These searches
are incomplete constructive methods, not optimality proofs.

Reproduce from repository root (Python path includes repository):
```
export PYTHONPATH=.
d=missions/pnp/lbcert/research/functional_decomp
python3 -m unittest discover -s "$d" -p 'test_*.py'
python3 "$d/bench.py" "$d/equivalence-input.json" /tmp/one.json
python3 "$d/two_bench.py" /tmp/one.json /tmp/two.json
python3 "$d/bench.py" "$d/value-input.json" /tmp/value-one.json
python3 "$d/two_bench.py" /tmp/value-one.json /tmp/value-two.json
```

Recorded historical cohorts, not fresh desk offers:

| cohort | n | baseline exact B | one-bit exact B | combined exact B | unique improved | baseline <=B+1 | combined <=B+1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| monotone equivalence |342|43|58|62|39|189|206|
| increasing exact value |240|52|67|71|29|168|180|

B is the existing free-complement binary gate elimination bound. Baseline
includes factoring, interval synthesis and ordinary rewrite. The one-bit pass
had 11 and 7 deadline misses respectively; the two-bit pass considers cases
remaining above B. Runtime was 175.31+116.54 seconds and 73.09+87.41 seconds.
Wall-clock limits and shared caches mean reruns can differ. Each proposed
witness was independently replayed on all rows, including tests of
decomposition identities and antitone output. The 19 additional value matches
were emitted via value_seven/binary.py on main a699dd44; value-static.json
records digest and byte length from static validation, not kernel checks.
These 19 are separate from the 19 additional equivalence-cohort exact matches.

The value input is the 240 historical packets from value_interval/fresh-sample.json
(07:33 UTC capture), with id copied from gid. Equivalence input contains the
342 historical monotone-equivalence tables and binary floors used in earlier
research. Recorded outputs include improved witnesses for independent replay.
No acquisition, publication, or automatic routing changes. A smaller witness
alone is not an accepted proof. Adopt only as a bounded optional fallback after
review and real kernel/desk evidence.

Follow-up against the actual newly landed fast portfolio (.6 seconds):
46/240 binary-floor matches at baseline, plus 21 one-bit and 4 two-bit
matches with .45 seconds per fallback attempt (71/240). This run reused
solver caches across packets, unlike individual posting workers; production
yield may be lower. The follow-up delivery attempts a bounded .9-second
extra search only on baseline misses, never binds a numerical-only result,
and retains the existing emitter, validator, lease and publisher checks.

Seeded sample with fresh solver objects per packet (module caches still shared): 60 rows, 11 baseline matches, 8 added, 67.61s total.
