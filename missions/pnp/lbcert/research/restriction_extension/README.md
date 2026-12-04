# Restriction extension (2026-11-30)

If a checked six-input exact-size proof has size k, and restricting an
essential seventh input to b yields that function up to permutation,
the existing restriction lemma supplies lower bound k+1. Instead of
synthesizing an unrelated seven-input circuit, lift the checked witness
to the seven inputs, insert one gate (OR for b=false, AND for b=true)
on a wire and redirect any nonempty subset of its consumers to that
gate. Include the output as a consumer. The gate disappears under the
restriction, and a complete truth-table replay establishes the upper.

The source circuit is only a search seed: literal gate count, legal
indices, and every source row must replay; every target row must replay.
The usual proof emitter independently pins the checked leaf blob, maps
inputs, and builds the full exact Lean theorem. Candidate bytes are
validated, not claimed to be kernel checked or published. This route
is bounded and invoked only in lease-bound research after the normal
upper misses a source-backed lower; the fast binary posting route is
unchanged.

## Initial benchmark

Pinned upstream: 7a7d8dc9cba7ae7dd771546f0ebaec91431a8583.
Catalogue updated 2026-11-30T17:59:02.600Z; select literal offerable
seven-input value packets with zero reported PRs, shuffle seed 20261130,
first 400. 3170 source files, 3227 facts, 2652 exact six-input orbits.
342 direct restriction-source cases; 352 extracted source-witness
instances tried. 34 matching exact static certificates; on 17 of these
the existing .6-second fast portfolio upper differed from the bound.
115.2 seconds search and emission, excluding corpus initialization.
Subsequent catalogue observation still listed all 34 as offerable,
but is not a lease reservation. See sample-results.json.

Run from town root with PYTHONPATH=.:
    python3 missions/pnp/lbcert/research/restriction_extension/test.py
    python3 missions/pnp/lbcert/research/restriction_extension/bench.py MIRROR CATALOG OUTPUT --revision 7a7d8dc9cba7ae7dd771546f0ebaec91431a8583 --limit 400

The benchmark is read-only; no acquisition or external posting.
