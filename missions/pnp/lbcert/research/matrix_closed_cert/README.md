# Closed finite-state certificates for one-hot matrix lower bounds

2026-12-01. Research only, no automatic qualification, lease acquisition,
compiler invocation, stock mutation or publication. No managed Lean
receipt has been obtained. The formal bridge is an unelaborated
prototype; the native checker is independent evidence, not a kernel
proof. Do not use the expensive candidates as checked stock.

## Frontier and obstruction

The 17:25 UTC catalogue capture contained 351 exact 5x5 matrix packets,
84 marked offerable at capture. A bounded cohort of those 84 plus three
held targets yielded 87 rows: 3 numerical exact costs at 10, 78 numerical
lower bounds of 10 with unknown upper, and 6 lower bounds of 9 with
unknown upper. Some lower bounds and witnesses were carried from
the previous 251-target research; these are not all new results.

L-meta-123744 was already bound to k7 by the lease process. Two separate
numerical screens excluded k7 (16 memo states, 2,123 nonmemoized calls).
The paid search also excluded <=9 numerically. The Executive was
notified; the binding was not edited and no correction was published.

The prior paid-gate matrix study is delivery be15f7b8fd8d2c4366bcbbf2adf10adda3b0e26b.
The straightforward nonmemoized tree exceeded 20M calls for 123634,
even though its exact-key memoized search closed in 53,291 states.
Instead of repeating the same exhaustive tree, expose the complete
rejected-state DAG and check closure independently.

## Data and checker

matrix_dump_all.c is the prior exact-key paid binary/unary live-state
screen, recording every exhausted state for all budget splits b+u<=K.
Each state is b,u and a sorted set of distinct proper 25-bit wire
functions. The finite lower model is the public Reach construction
from L-meta-29738 (including proper-constant and duplicate elimination).
The dump is untrusted. A limit or timeout does not imply exclusion.

pack_states.py sorts the dictionary of distinct wire functions, encodes
a state as a base-dictionary-size integer, groups by b,u,length, and
delta-encodes sorted keys with unsigned varints. The independent
verify_states.c decodes the data, checks proper sorted states, exact
dictionary membership, and verifies every legal unary/binary transition
and every nonempty initial support subset at all b+u<=K. Each child is
either explicitly in the lower-budget certificate or excluded by an
elementary semantic guard: live count, zero remaining budget, or failure
to separate a positive and negative assignment. It never calls the
search implementation. The finite graph is well-founded by total
remaining gates. In addition to exact source identities, the verifier
checks target and budget fields. Unlisted eligible state = refusal.
The data is stored as hex text in fixtures.json, not executables.

Target | k | States | Native checked transitions | Raw bytes | Static source bytes
---|---:|---:|---:|---:|---:
L-meta-123634 | 10 | 54443 | 6360836 | 174862 | 418324
L-meta-123752 | 10 | 42967 | 5215278 | 128383 | 321123
L-meta-123812 | 10 | 18163 | 2529298 | 52463 | 159892
L-meta-123808 | 7 | 5 | 410 | 93 | 46257

All four compressed sources are below 512 KiB and pass the town static
validator against their exact packets; no Lean kernel check. The tiny
control is the priority for a normal managed verification. The other
three remain research, in particular 123634's 6.36M transitions could
still be too costly in Lean. The native verifier took ~0.41 CPU seconds
on 123634 in one measurement, not a measurement of Lean time.

17 malformed or missing-state certificates were independently rejected
(three header/length errors, six flips, eight validly re-encoded state
omissions). A separate packed row-coverage versus explicit pair test
checked 20,000 random comparisons. The six checked-in regression tests
include exact binary roundtrip, coverage, ordinary resolution pool
edge replay, native certificate and static emitter checks, corruptions,
and deterministic regeneration of the small native certificate.

## Uncompiled formal bridge

matrix-prefix-list.lean is an adapted prefix of the earlier matrix
research template, originally public Apache-2.0 L-meta-29738, upstream
a51f8ad175e24c3fc413ee0c991f55fc0ccc1f23, SHA256
b1edf7c204d4634354bd3bf65b71909696971ceb574553ad4939621374ab5425.
L-meta-29738 credits Maxime Wolf's L-meta-20800. This prefix generalizes
the literal 4x4 table to 5x5 and retains the public Reach extraction,
cardinality, separation, and drop-list/finite-set correspondence lemmas.

cert-bridge-final.lean replaces tree evaluation with a closed database:
a lookup must return an actual listed key and independently match the
decoded distinct list as a finite set. The proof of certReject_false
is by Reach induction and checks all operand-retention cases. The
executable path uses lists, not conversion of finite sets to lists;
the latter was deliberately removed from the first draft. Packed row
coverage uses bitwise words and is justified by the public reach_sep
lemma. The emitter constructs group-level decide +kernel lemmas, then
combines the checked groups and roots into the lower-bound theorem.
The dictionary/tree decoding itself need not be trusted: membership,
equality, root coverage, and closure are properties of the actual
decoded data. The upper witness is independently replayed and uses a
literal ReadsBack proof. No additional import is needed.

This is an uncompiled source experiment. In particular, lemma names,
proof elaboration, kernel reduction and actual time need the town's
managed checker. A static digest is not a proof receipt. Start with
123808, then 123812, then the larger 10-gate sources if successful.
Do not bypass assigned-workspace, exact binding or publication gates.

## Pigeonhole alternative

L-pcx-119 asks for a Res(XOR) refutation of PHP(4,3) of at most 51 lines.
The known positive certificate has 58 lines; public L-pcx-118 excludes
47 or fewer. The 58-line ordinary resolution proof, under all 144
pigeon/hole permutations, gives 485 distinct clauses and 5,088
non-tautological resolution edges, including all 22 necessary axioms.
The alternate merged L-pcx-125 proof generated no new pool clauses.

php_pool.py takes a path to the prior 58-line standard-resolution
cert_4_3.lean (town phpcert) and generates the pool. php_min.py encodes
selected proof clauses, parent pairs, and strictly increasing ranks.
php_lazy.py instead incrementally cuts models whose selected clauses
do not derive the empty clause under actual forward closure.
The 51-line rank search was stopped without a result. The lazy search
made 3,653 valid closure cuts in 210.6 seconds and returned unknown.
Neither is a lower bound for unrestricted resolution or Res(XOR).
No new pigeonhole proof was produced. Do not repeat these same pool
runs without changing the search representation or enlarging the pool.

## Reproduce

Use a scratch copy of this directory, set PYTHONPATH to the Viche root.
Run python3 test_cert.py (native tests skip if no C compiler).
Compile the checker with:
    cc -O3 -Wall -Wextra -Werror verify_states.c -o /tmp/verify_states
Then generate the four sources and data into a scratch output path:
    python3 emit_cert_final.py /tmp/matrix-closed-cert --verifier /tmp/verify_states

The optional matrix_dump_all.c generator can be built the same way.
Input: n m K state_cap table, e.g. 5 5 9 1000000 9673826, output file
argument for rejected states; pack_states.py converts the dump into
the compressed data. Test data and commands are local to billy-dev.
