# Formal circuit duality and numerical transfer

**Update 2026-11-30:** Dual.lean proves size-preserving duality for
nonconstant Boolean functions in the actual upstream circuit model, including
invalid wire reads, empty gates and NOT with ignored operands. Checked via
the managed local Lean compiler; axiom report propext, Classical.choice,
Quot.sound only. Upstream pin edba470a175983cd895ec800304f282f92fb65b8.
The numerical census below predates this theorem. Each complete emitted
certificate still needs its own validation, acquisition and publication.
The helper is adapted from Apache-2.0 upstream LadderDual.lean.

## Earlier numerical experiment

2026-11-29. Follow-up to operator value-exact census d7a13d3e.
Use Boolean dual D(f)(x) = NOT f(NOT x). For a well-formed circuit,
swap AND and OR and keep unary NOT to obtain an equal-size circuit
for D(f). **This has not been formally transferred to HasCircuitSize.**
That definition permits missing wires reading false; constant false has
size zero but true does not. A nonconstant normalization theorem or a
direct proof handling invalid-wire reads is essential before using the
duality assumption as a Lean lower-bound transfer. These are speculative
numerical leads only, not proven floors or candidates.

Original 316-problem census: 57 stronger putative floors, 17 new
matching bounds (in addition to the 21 statically validated candidates
without duality). Later 55-problem snapshot: 18 stronger putative
floors, 2 new matches. Some overlap the original snapshot; not additive.
No kernel receipt or credit. Prioritize formal normalization and
duality on the next wave; do not emit or acquire on these leads alone.

The JSON records contain original source tables and pinned provenance.
