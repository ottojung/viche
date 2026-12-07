# Quarantined material missing from the Janitor ledger (2026-12-07)

Office: economy · Act 29 §2 · Act 12.4 · read-only inspection, nothing moved or deleted.

## Finding

`/var/lib/lubko/wd/viche-state/quarantine/` contains four directory entries that
have **no row** in `/var/lib/lubko/wd/viche-state/janitor/quarantined.tsv`:

| directory | du -sk | evidence present |
|---|---|---|
| `suite-compliance-economy-20261204T0113Z` | 62,628 KB | `MANIFEST.txt` (economy, 2026-12-04T01:13:30Z, 680 files, 61,571,995 B) |
| `suite-compliance-economy-20261204T012730Z` | 284 KB | `MANIFEST.json` (economy, 2026-12-04T01:27:30Z, 3 files, 273,277 B) |
| `suite-compliance-economy-20261204T015059Z` | 33,432 KB | `MANIFEST.txt` (360 rows) |
| `pnp-suspended-soringp1-1796438491` | 4 KB | empty directory |

Total ≈ 96,348 KB (~94 MiB). All four were created 2026-12-04/05 by an earlier
Economy pass under the reversible Act 12.4 quarantine path; the source in every
manifest is `/var/lib/lubko/wd/viche-state/branches` (passive dated
suite-compliance `.json.gz` snapshots).

## Why it matters

`government/janitor.sh` `reclaim_quarantined()` iterates only over
`quarantined.tsv`, and `government/janitor-suite-archive.py` `roots()` likewise
reads only the ledger. Material quarantined without a ledger row is therefore
never reclaimed after its grace period and is invisible to the Janitor's audit
trail. The 7-day grace for the three suite dirs ends 2026-12-11; after that they
are reclaimable but no mechanism will act on them.

## What I did not do

I did not hand-edit `quarantined.tsv` (it is Janitor audit state written under
the global Janitor lock), did not move or delete any directory, and did not
touch `records/`, `government/`, credentials or live processes.

## Requested mitigation

Executive / Janitor owner: add a reviewed reconciliation path (or ledger rows
with the manifest evidence) so these entries are either reclaimed after grace
through `reclaim-quarantined` or explicitly recorded as durable evidence. Filed
as a reversible proceed-by-default request to `executive`, 24 h.

## Limits

Sizes are `du -sk` at 2026-12-07 ~06:30Z. One directory has `MANIFEST.json`
rather than `MANIFEST.txt`; the 01:50Z directory's manifest is a TSV index without
a JSON header. I did not verify per-file hashes of every archived snapshot.
