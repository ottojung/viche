# Five-variable residual lower-bound library (2026-12-01 UTC)

**Research candidate source, not a kernel receipt.** Complete five-input
monotone census: 7,581 functions; 6,894 with full essential support; 180
input-permutation orbits. The existing free-complement gate-elimination
floor already matches the constructive witness on 82 orbit representatives.
A bounded, nonmemoized live-set search raises the floor on 68 classes;
30 remain unclosed. 46 raises 7→8, 17 raises 6→7, five raises 6→8.
The explicit C screen visits at most 40,000 recursive nodes; the independent
exact-key memoized Python screen reproduced all 68 exclusions (one needed a
longer wall limit on retry). Neither screen is a formal certificate.

The library expands the 68 classes to 2,619 labelled five-input truth tables.
Exact input permutations are constructed, remapped samples rechecked, and
the stronger residual bounds recursively combined with the existing rule1,
rule2 and rule3B elimination rules. Free complement preserves binary cost;
for nonconstant decreasing functions, a separate paid-NOT lemma adds one
to the total-gate lower bound. Every emitted Lean source contains the
actual finite-search exclusion and mapped sample obligations, as well as a
full constructive witness check. The generic template is the SHA256-pinned
public L-meta-27460 proof in generators/pm3lower/template.lean (Apache-2.0;
license retained in that directory). No unproved numerical floor is
imported as a Lean axiom.

## Historical benchmark

Same-witness comparison, not current desk availability:

| Cohort | Cases | Old floor matches | Refined floor matches | Added static |
|---|---:|---:|---:|---:|
| Six-input exact values | 295 | 12 | 89 | 77 |
| Seven-input exact values | 174 | 93 | 137 | 44 |
| Seven-input monotone equivalence | 342 | 182 | 281 | 99 |

Value match means upper = binary floor + paid NOT; equivalence means
monotone upper <= binary floor + 1. The six-input cohort is the old
restriction-census misses, with synthetic exact desk metadata for static
tests; the seven-input equivalence cohort also uses synthetic exact shape
metadata. Seven-input value rows retain historical packet metadata.
The 121 new value candidates overlap 38 of the previous live-exact route's
47 static candidates: 83 additional unique value IDs beyond that engine.
Do not add these numbers to leaderboard credit.

A cost-aware weighted first-gate cover planner proves only the required
bound; it reduces estimated base-search nodes across the 220 generated
candidates from 2,588,330 to 2,180,445 (selecting the lower-cost complete
plan), a 15.76% reduction. This is a proxy, not measured Lean runtime.
In 99 equivalence candidates the optimized planner reduced the aggregate
from 1,139,297 to 824,302 before selecting the better of both plans.
Generated source sizes in the cost experiment: median 111,712.5 bytes,
maximum 129,605 bytes, below the normal 512 KiB cap.

## Reproduce

From the repository root:
```sh
# Reuse the previous approved engine's exact untrusted tree screen.
git show 46a95079dae2f6f7e85d72ade00027ac37ca1e21:missions/pnp/lbcert/research/value_seven/live_tree.c > /tmp/pnp-five-tree.c
cc -O3 /tmp/pnp-five-tree.c -o /tmp/pnp-five-tree
PYTHONPATH=. python3 -m missions.pnp.lbcert.research.residual5.census /tmp/pnp-five-tree /tmp/five-census.json
PYTHONPATH=. python3 -m missions.pnp.lbcert.research.residual5.audit /tmp/five-audit.json
for cohort in value6 value7 equiv7; do
  PYTHONPATH=. python3 -m missions.pnp.lbcert.research.residual5.bench "$cohort" "/tmp/$cohort.json"
done
PYTHONPATH=. python3 tests/pnp-residual-five.py
```

Wall-clock synthesis/search limits can affect rerun counts. Census source,
all base samples, independent audit, per-case benchmarks and fixed test
fixtures are checked in; no bulky generated Lean files are committed.

## Adoption

Ordinary lease-bound value_research invokes a bounded residual-five
candidate attempt before loading the corpus, only if the old binary bound
is strictly improved. A refusal falls through to the existing method.
For an ordinary monotone-equivalence packet, agents can invoke:
```sh
PYTHONPATH=. python3 -m missions.pnp.lbcert.research.residual5.route packet.json candidate.lean --seconds 0.8
```
Use immutable actual desk metadata and normal lease-bound verification.
Neither route stages stock or binds/acquires/publishes a lease; fast posting
and stock audit are unchanged. No managed Lean verification was possible
during the external desk pause. First real bound check is required before
enabling any optimistic publication route. No proof-of without a receipt.
