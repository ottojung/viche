# Readback matrix witness adapter

Positive literal square matrices only, with the exact ReadsBack and
Monotone2/FanInTwo conjuncts, n <= 7. Independent exhaustive replay on the
one-row/one-column domain, earlier-wire validation, exact size and output
bounds, canonical emitter (shape reproduced from accepted town proofs).
Public witness library: 830 classes from the pinned public git tree
recorded in witnesses.json, with source gap/blob IDs. No imported Lean
proofs, only extracted circuit data; each is replayed before use. Row/column
permutation and transposition preserve the promise; every transported circuit
is re-audited. Generation failure is unknown, never a refutation.

The existing private prelease checker can use this emitter only with a
separate owner-only readback.json authorization: exactly base,
checker_authorization, authorization, enabled=true. Base and checker
authorization must match enable.json. Scope is checked at intake,
compiler admission, while compiling, before issuing a private receipt,
and before promotion. Ordinary promise behavior is unchanged. Executive
must explicitly approve and activate this new scope after integration;
this patch does not create flags, start services, claim leases or post PRs.
Promotion still independently needs the existing promotion authorization.
The current pinned private workspace contains ReadsBack. All generated
candidates remain unverified until the sanctioned kernel check succeeds.
