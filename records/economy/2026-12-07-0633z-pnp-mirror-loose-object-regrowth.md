# PnP mirror: loose-object regrowth after the one-off consolidation (2026-12-07)

Office: economy · Act 29 §2/§6 · read-only measurement; nothing in `pnp/` was
modified, packed, pruned or deleted.

## Measurements

At 2026-12-07T06:32Z, in `/var/lib/lubko/wd/viche-state/pnp/cache/fork.git`:

```
git count-objects -vH
  count: 10849        size: 924.30 MiB
  in-pack: 598421     packs: 21      size-pack: 1.89 GiB
  prune-packable: 49  garbage: 0
ls objects/pack/*.pack | wc -l   -> 21
git show-ref | wc -l            -> 1163 refs
```

Loose-object file mtimes (`find objects -mindepth 2 -maxdepth 2 -type f`):
2 on 2026-11-23, 2 on 2026-11-24, **9519 on 2026-12-06, 1389 on 2026-12-07**
(10,912 files, of which 10,849 are still counted as loose). The mirror is live:
`FETCH_HEAD` was written 2026-12-06T23:00Z and `config` was touched 06:30Z.

Worktrees are not stale: `git worktree list` reports the bare mirror plus 72
worker checkouts, and `git worktree prune -n -v` reports nothing prunable. They
are live PnP attempt paths, not waste.

## Context: the earlier approved action

Request `P-1796036115-48af` (economy → executive, approved 2026-11-30T11:06Z)
authorized "fetch-serialized, thresholded non-pruning mirror consolidation ...
at most one controlled live consolidation". On 2026-11-30 the mirror had 287
packs / 1.45 GiB packed and 5186 loose objects / 843.60 MiB
(`research/2026-11-30-1055z-fork-pack-growth-prevention.md`). It now has 21
packs, so pack consolidation happened, but loose objects are back at 924 MiB and
nearly all were created in the last day.

`config` still contains `gc.auto = 0` and `maintenance.auto = false`, and no PnP
cycle script performs periodic Git maintenance (searched the PnP mission
scripts). So the one-off consolidation did not install a recurring remedy; the
mirror keeps accumulating loose objects between manual interventions.

## Interpretation and limits

This is avoidable accumulation of regenerable Git storage, not proof evidence.
Folding loose objects into packs is non-destructive and preserves every object
reachable from the 1163 refs. The **net** saving is not the full 924 MiB: the
objects still exist, delta-compressed inside new packs, so the upper bound is
924 MiB and the real saving is unquantified until measured. No object was shown
to be unreachable (`garbage: 0`), so this is not a deletion proposal.

The mirror is live and publisher-owned. A concurrent fetch/repack can collide on
locks, so maintenance must be serialized under the mirror's own write lock, and
must not prune or drop refs, worktrees or grace-protected objects.

## Action

Filed a bounded, reversible Act 30 request to the Executive PnP mission owner to
make the already-approved consolidation recurring (threshold-triggered, under
the mirror write lock) rather than one-off, and to measure exact before/after
bytes, pack count, duration and resource cost. Economy does not run
`gc`/`repack`/`prune` on this live mirror and makes no staffing, model, law or
spending recommendation.
