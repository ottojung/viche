# Held matrix L-meta-124462: rectangular cores and zero-slack pruning

Research only, December 1 2026. No managed Lean receipts. This does not
authorize binding, acquisition or publication.

## Exact numerical result

The locally held monotone 6x6 table 14496339471 is bound to k15.
The public merged L_meta_76534 contains an explicit 15-gate witness
(the statement's bound is 17). held-witness.json records its pinned
revision, source hash and independent truth-table replay.

Rectangular restriction, excluding the budget indicated:
- Rows [0,1,2,3], columns [0,1,2,3,4]: actual core 108303,
  canonical 975436, 4x5, excludes <=11, deletes 3 mandatory selectors.
- Rows [0,1,2,3,5], columns [0,1,2,3,4]: actual core 13739791,
  canonical 32334380, 5x5, excludes <=12, deletes 2 mandatory selectors.

Either exclusion, together with the necessary-selector restriction
theorem in the earlier core elimination research, implies full
lower bound 15. Both independent native closure checks succeeded.
This is not a formal proof of the full bound. Three pinned method
obligations were requested; see obligations.json and root.body.
The first two are exact core lower bound and constructive restriction,
the root depends on both. Assigned workspace verification is required.

48 selected rectangular probes across four held targets and 62 more
cheap-screened cores of 124462 found only the two exclusions above
(one repeated). The other held targets did not close. Arbitrary
cell deletion did not improve the selected full core. Do not
interpret limits or timeouts as exclusions.

## New zero-slack read-once partition obstruction

Recall the proper-signal live-set Reach model. Each binary transition
can decrease the number of live distinct signals by at most one.
If the initial set has n signals and budget b = n-1, every step must
drop both distinct operands and introduce a fresh proper signal.
The computation is therefore a binary read-once formula in those
n live signals. Its root partitions the signals into two nonempty
disjoint sets A and B. For each positive row p and negative row q,
let Sep(p,q) be the signals true on p and false on q.

For an AND root both children accept all positive rows. Each
negative row q must be rejected by at least one child. Thus for
each q, either A intersects Sep(p,q) for every positive p, or B
does. For an OR root each positive p must be accepted by at least
one child and both children reject all negative rows. For each p,
either A intersects Sep(p,q) for every negative q, or B does.
No partition satisfying either necessary condition implies no
read-once formula. This is valid even when live signals themselves
are complex and correlated on the promise.

A cheap relaxation unions singleton separator variables for each
fixed q (AND) or p (OR); those variables must belong to the same
child. If both graphs are connected, no partition is possible.
tree_partition.c enumerates component bipartitions to strengthen
this condition. verify_partition.c independently enumerates all
ordinary bipartitions when an exact lookup fails at zero slack;
it does not use the generator's graph algorithm.

Original native certificates vs new:
core | original states | new states | original edges | new edges | original bytes | new bytes
---|---:|---:|---:|---:|---:|---:
975436 | 279010 | 158556 | 45028164 | 27492236 | 1209936 | 695089
32334380 | 502816 | 251881 | 106084884 | 57257856 | 2461608 | 1234708

Both new certificates verified independently. The optimized
search explored 156340 and 248032 states in the top-budget screen.
Some CPU costs increased; this is a certificate-size technique,
not an adopted runtime optimization. The new guard has no Lean
implementation. Both encoded certificates remain oversized for
the established source route.

## Other experiments

pattern.c uses exact positive/negative row-pattern set memo keys,
with a common permutation of live signals. Equal keys imply
identical attainable operations, properness, signal equality,
and separation: duplicate same-label rows cannot be distinguished
by any future gate. Tied ordering need not fully canonicalize.
Small symmetric cores benefited substantially, but on the two
held cores CPU cost rose despite smaller explored-state counts.
Full six-by-six tests hit cap/timeout; not adopted.

zdd_codec.py encodes exact live-set families with a zero-suppressed
decision diagram. Inverse decoding and complete expansion produced
byte-identical certificates. Rare-first dictionary order improved
the 4x5 core to 105641 nodes and a 368056-byte LZMA estimate,
still too large once a permitted numeric encoding and checker are
included. No new decoder or validator bypass was adopted.

## Reproduce

Use writable copy of the directory, PYTHONPATH the Viche root.
rect_screen.py references adjacent matrix_core_elimination and
reconstructs the complete 4x4 orbit map. Compile native executables
by cc -O3 -Wall -Wextra -Werror NAME.c -o NAME.
Run python3 test_evidence.py for short controls; 4 tests passed.
Full historical independent_controls.py passed 1434 comparisons
against an independent forward small-matrix enumeration.
For the large certificate tests compile dump, verify,
dump_partition, verify_partition, then run cert_held.py and
cert_partition.py. The saved JSON records contain the exact
expected SHA256s and independent checker output. Large raw binary
data is intentionally not checked into Git; it is regenerable.
The original native evidence remains under
/home/lubko/pnp-held-matrix-20261201 on billy-dev.

Use normal managed verification and exact assignment binding.
No numerical result is labeled a kernel receipt.
