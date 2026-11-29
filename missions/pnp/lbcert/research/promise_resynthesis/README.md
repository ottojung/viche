# Promise-domain circuit resynthesis research (2026-11-29 UTC)

Offline experiments on the accepted 32x32 matrix control L-meta-20578,
180 gates, not the new L-meta-20579 target of 170 gates. Replaying the
accepted circuit gives the exact required output across all 1024 one-hot
input pairs. Search never submits or acquires leases.

search.py: topological semantic deduplication and don't-care replacement
of a gate by an existing signal or two-input AND/OR. Cost includes the
union of retained ancestors. Every improvement is independently evaluated.
Historical 180-gate control: 70158 pair probes, one round, no improvement.

cover.py: extract 31 rectangles, 411 covered cells, 250 memberships from
control; enumerate maximal rectangles, randomly remove and repair part
of a cover, pair disjoint rectangles via mixed clauses, synthesize shared
ORs, and replay each improvement. A 180-second run evaluated 2565 trials
from 1910 candidates. Best remained 180 gates, 250 memberships.
A separate weighted MaxSAT cover trial with 18108 candidate rectangles and
411 hard clauses timed out after 240 seconds without a result.

These are negative search results, not a proof of optimality.
Run test_search.py directly. Reproduce using search.py or cover.py with
the local upstream mirror, a revision containing L-meta-20578, and a
temporary output path; search.py also takes the numeric ID 20578.
No production matcher is enabled. Future work should prioritize changes
in representation or stronger structural bounds, not repeated random
restarts of this same neighborhood.
