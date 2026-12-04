# 2026-11-30 late frontier

Research-only results; numerical equality is not kernel verification.

Pinned upstream: fdf89fda32384f4ea5e7b7bed416f9ae5e8d4acb.
The 20:16:08 UTC catalogue contained 92 available seven-input cases.
The .6s original portfolio matched 24 bounds; the expanded portfolio
matched 39 (12 additional interval, 2 decomposition, 1 extension).
All 39 had independent literal witness replay and static source validation.
25 were independently reproduced and admitted through exact_target.stage;
24 remained available at the 20:26:29 catalogue. The desk independently
checks live availability, rivalry and grants the lease. No credit claimed.

Run from the repository root:
  PYTHONPATH=. python3 missions/pnp/lbcert/research/value_interval/stock.py --out /tmp/value-stock --limit 40 --seconds 180
Use --stage only to admit source through the existing canonical audit.
The budget is a soft search-loop bound, not a hard wall deadline; indexing
and staging can run beyond it. No compilation, acquisition, or publication.
A later read-only smoke run searched 12 unstaged cases, generated 0.
Retain the report and do not repeatedly search the same frozen snapshot.

The two-gate bound uses min(L0,L1)+2 for a dependent input whose two
restrictions are nonconstant (upstream PermInputs.gate_elim_at). The
fanout bound requires all dependent restrictions nonconstant and no
pair with three equal cofactors (ReadersExport.fanout_step). For each
input it takes min over (3,3),(4,2),(2,4) of max(L0+a,L1+b), then the
min over eligible inputs. These are numerical leads; no claim of a
new production proof route. On the 92 rows, 14 stronger floors and six
additional matching upper bounds; all six derive their matching floor
from the two-gate rule. Two experimental files passed static validation:
L-meta-96769 k12 512616 bytes, L-meta-102368 k11 464000 bytes.
The other four were rejected (three size limit, one namespace).
No two-gate source is admitted to stock or marked kernel-checked.

Reproducibility: on billy-dev /home/lubko/pnp-late-frontier-20261130
contains input.json, results.json, fanout.json, twoemit.py and candidates.
The 20:22:12 orbit scan found 72 unique available orbits, zero matching
accepted orbits from 66 recognized upstream seven-input sources.
Five sources had unsupported shapes. The CLI's shadowed argument
was corrected; the synthetic permutation transport controls pass.
