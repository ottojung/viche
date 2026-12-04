# Exact first-two-clause reduction for PHP(5,4) RUP

Research for L-meta-9248 / L-meta-9246. Neither side is established by
this work. The 18-clause construction improves the historical 20-clause
control, not the requested 12-clause threshold.

## Why inclusion-minimal clauses suffice

A tautological learned clause is always satisfied under consistent
assignments and can never cause unit propagation or a first conflict;
remove it. For non-tautological clauses, every RUP consequence contains
an inclusion-minimal RUP subclause (finite literals). Replace a learned
clause by such a subclause. In every subsequent propagation trace, a
strengthened clause either still justifies the same forced literal,
or that literal is absent and all literals of the strengthened clause
have already been falsified, causing an earlier conflict. Existing
propagation steps can be replayed until conflict. Thus strengthening
preserves subsequent RUP derivability. If the strengthened clause is
already in the database, its learned occurrence may be omitted.

This gives a run of no greater length with the first two nonredundant
learned clauses inclusion-minimal. PHP has no unit contradiction with
no learned clauses, and none of the first minimal nontrivial clauses
alone yields a unit contradiction. Hence a refuting run needs at least
three lines. For a 12-line exact-length existential SAT encoding, a
shorter run with this prefix can be padded by repeated nonempty learned
clauses after the first two (RUP repeats are allowed). No artificial
width restriction: every non-tautological clause on 20 variables has
at most 20 literals. The reduction is a mathematical argument to
formalize, not a Lean theorem.

The specialized propagation algorithm exactly matches the PHP input
clauses: each row has at least one positive variable, and each pair of
different pigeons cannot both use one hole. A pigeon may use several
holes in an assignment; no at-most-one constraint within a row is
assumed. For an assumption set (negation of the learned clause), iterate
positive-hole exclusions and last-remaining-hole units until a fixed
point or conflict. For one learned clause, also scan it for falsity
or a single unassigned literal. The generic bitmask scanner and
literal-set Python implementation independently reproduce results.

## Enumeration

Each row of assumptions is a ternary word of length 4 (unassigned,
positive, negative). Sort the five rows to quotient pigeon permutations.
At a prefix already causing conflict, every strict extension is
nonminimal, so only a possible all-zero suffix can survive. At the
first step, a conflict before the final sorted row cannot have such
a suffix. Test inclusion-minimality by removing each assumed literal.
Canonicalize under all 24 hole permutations and row sorting.
The exact counts for PHP(5,4): 403330 visited row-prefix states,
358673 conflicting, 105 minimal row-sorted assumption sets,
11 full symmetry orbits (2 input axiom orbits, 9 nontrivial).
First width distribution: 1 orbit at width2, 5 at width3, 3 at
width4, 2 at width6. Independently reproduced in Python using generic
set-based UP. Controls PHP2/1,3/2,4/3: 1,2,6 total orbits respectively.

For the second step, fix one of nine first representatives. Only
sort rows within equal first-clause row groups, and only apply hole
permutations whose transformed first-clause row multiset is unchanged.
At a conflict prefix, an all-zero suffix is allowed if it respects
the current row group; every other completion is nonminimal.
Exclude only base axioms and the first learned clause itself.
Do NOT exclude second clauses that are already RUP over the original
base; they can still help as learned clauses.
Counts of nontrivial second orbits in first representative order:
78,553,214,553,122,429,1209,2367,2407 (total 7932).
Widths up to 8 occur. Python independently replays every representative,
tests all one-literal deletions, and verifies stabilizer uniqueness.
A separate generic C UP scanner reproduces all enumeration counters
and all emitted representatives byte-for-byte.

prefix_sat.py constrains the existing acyclic-UP SAT encoding by
these exact prefix catalogues, running nine first-clause cases.
Solver time/conflict exhaustion is UNKNOWN. Even a solver UNSAT
result is not a Lean kernel receipt; formal proof needs a verified
prefix reduction and SAT certificate. The catalogue is small enough
for further exact search / verified enumeration development.

Source provenance: replay.py/sat.py/emit.py and seed-9250.json from
the previous Viche rup_compression research directory; accepted
L-meta-9250 public control pinned in its seed. New share.c/replace.c
are constructive heuristic searches only, independently replayed.

## Commutation and follow-up trials

commute.py removes 3495 prefixes whose two clauses are independently
RUP over the original database, and whose swapped symmetry orbit
actually appears in the minimal-prefix catalogue and is retained.
The remaining 4437 prefixes cover the same possible refutation
suffixes up to symmetry and order of the first two learned clauses.
No assumption of minimality of an unlisted swapped pair is made.
The mapping of every removed pair to its retained representative is
in commute.json. This reduces the catalogue by 44.06%.

All nine original width20 SAT cases completed with time/conflict
budget exhaustion; see prefix-sat.json. No UNSAT conclusion. The
third constructive heuristic using the exact prefix catalogue and
wider randomly minimized clauses ran 6883 trials, best18 again.
The known witness is still independently replayed. RUPStrengthen.lean
is a generic uncompiled draft of the clause-cover preservation lemma.
Reduced branch 7: 1116 rather than 2367 prefixes, 408484 rather than
458524 CNF clauses. 325017 conflicts within 40.05s, UNKNOWN. Original
branch had 125009 conflicts over 55.59s. Runtime comparison is
confounded by host load and solver trajectory, not a general speed claim.
