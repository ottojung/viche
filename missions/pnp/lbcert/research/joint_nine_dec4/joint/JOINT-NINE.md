# Nine-gate complement cone exclusion, numerical research
Target L-clb-212, F=1981, G=65535 XOR F, total<=15. Prior
joint_cones_dec4/JOINT-REDUCTION.md gives the normalization,
boundary-eligibility lemma and <=8 exclusion.

Nine-gate G support239: 2534879 states,455223 terminal records.
Support255:716125 states,132486 records. Union493353 distinct
banks,98402 mixed sets,16773 symmetry classes,7831 maximal.
Every maximal bank fails F residual budget6. Independent C
residual_audit.c has no partition guard and independently
excludes all7831 (2297 nodes,14661 hits,13111 starts).
joint_stream.c plus residual_library.c repeats the native
enumeration exactly and calls the independent checker for
every terminal bank modulo S3; both supports complete.
Raw terminal emission SHA256 in bank-digests.txt; rerun
live_banks 239 9 15000000 and live_banks 255 9 15000000.
The compact nine-case-results.json stores all maximal sets
and both search counters. No Lean receipt.

Remaining G>=10,F>=10. Let s shared gates, a,b exclusive gates.
All shared gates can precede both exclusive blocks, with no
cross edges. A last shared gate must feed both exclusive
cones. It cannot directly feed either output: an AND parent
contains that output's positive set and an OR parent is
contained in it, so it is constant on one whole side relevant
to the opposite output. By boundary constant substitution a
minimal DAG cannot have that edge into the opposite cone.
Hence a,b>=2 when s>0. The floors and total<=15 give a,b<=5,
so 16 exclusive-count cases suffice. phase_sat.py models
optional shared prefix and fixed exclusive blocks.
All142 exhaustive small controls agree,42 SAT.
All16 real cases reached budget (1460075 conflicts).
Ten-gate streaming attempt bounded, no exclusion unless a
COMPLETE result is recorded. No proof submitted.
