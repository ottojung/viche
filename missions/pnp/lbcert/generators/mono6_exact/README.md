# Exact-size transport to monotone equivalence

The pinned accepted exact-size leaves in index.json establish the lower bound.
The generator independently re-extracts the accepted theorem and the literal
AND/OR witness, checks the actual input permutation and all 64 truth rows,
and transports the lower bound. The compact relabelling helper is extracted
from an accepted source at the same pin. No search result alone is a proof.

Benchmark on 67 six-input monotone-equivalence packets: binary threshold
route 0, direct exact-size transport 10. The matcher selected 12, with two
honest refusals. The production runner generated and statically validated all
10 in 10.46 seconds total. Largest source 514169 bytes. Kernel checking and
publication remain subject to the usual acquired-packet pipeline.

Duality extension (2026-11-30): use the verified general Dual.lean
size-preservation lemma, then exact permutation transport. Re-extract the
accepted leaf at its pinned blob, dualize the AND/OR witness, and replay all
64 inputs. The combined historical managed-runner test produced 12
static candidates (10 direct, 2 dual), with two honest refusals.
The two new dual candidates are L-meta-86651 and L-meta-89874; both
subsequently became contested. No new submission or kernel check is claimed.
