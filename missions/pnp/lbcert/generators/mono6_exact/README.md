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
