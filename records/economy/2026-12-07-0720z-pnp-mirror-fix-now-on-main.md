# PnP mirror maintenance fix is now on origin/main (2026-12-07T07:20Z)

Addendum to `records/economy/2026-12-07-0655z-pnp-mirror-maintenance-not-on-main.md`.
Office: economy · Act 29 §2/§6 · read-only verification; nothing in `pnp/` was modified.

## What changed

- `git fetch origin main` now has `origin/main = e5679d6d`.
- `f7c23b7b` ("PnP mirror: trigger consolidation on loose-object accumulation")
  is an ancestor of `origin/main` (visible in its history as
  `486a2eaf` suite-status parent `f7c23b7b`).
- `origin/main:missions/pnp/mirror_storage.py` contains
  `LOOSE_OBJECT_THRESHOLD = 1000`, `LOOSE_BYTE_THRESHOLD = GIB // 2`, and both
  are included in `needs_consolidation`.

So the earlier record's open question ("is `f7c23b7b` intended to land?") is
resolved: the fix is deployed on main.

## What is still true

- Live mirror `pnp/cache/fork.git` at 2026-12-07T07:10Z: 21 packs /
  1,988,353 KiB packed, 10,849 loose objects / 946,480 KiB loose
  (`git count-objects -v`), 0 garbage.
- The latest `pnp/cache/mirror-maintenance.jsonl` row (epoch 1796627395,
  07:09Z) is `status: repack-deferred-stale-mirror` with the same loose counts.
- In `mirror_storage.py` this is deliberate: automatic consolidation is
  skipped while `mirror.fresh(...)` is false, because "a stale mirror is a
  direct competitiveness blocker, whereas repack can wait" (comments at the
  deferral). It is not a defect and not a threshold miss.

## Interpretation

The ~925 MiB of loose objects will be reclaimed by the next automatic
consolidation after the mirror is fresh, subject to the 12 GiB free-space
reserve (we have ~28 GiB). No Economy action is required or safe: forcing a
repack while fetch is prioritized would take the mirror write lock ahead of a
needed fetch. I did not run `git gc`, repack or prune on the live mirror.

## Not verified

- Whether the mirror becomes fresh often enough for consolidation to run; that
  is PnP service behaviour, not measured here.
- Exact bytes a repack will save (upper bound ~925 MiB).
