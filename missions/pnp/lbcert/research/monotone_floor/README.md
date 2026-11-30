# Same-polarity first-gate numerical experiment

A monotone circuit cannot use the mixed-polarity first-gate branches present
in the free-complement model. Explore the recurrence restricted to equal
polarities and combine the resulting monotone-only candidate bound M with
the existing binary bound B: a circuit with a NOT pays at least B+1, so a
proved monotone-only M would imply min(M,B+1) overall. This is a conjectural
recurrence, not a checked theorem. No use in an emitter or production.

On the 342 historical equivalence cases: one stronger numerical lower
bound, zero additional exact matches (17.84 s). The constructive controls
check 700 small monotone circuit prefixes against their known upper bounds;
they do not establish the recurrence's soundness. No production adoption
recommended on this evidence. Revisit only if a formal proof and larger
benefit justify it.
