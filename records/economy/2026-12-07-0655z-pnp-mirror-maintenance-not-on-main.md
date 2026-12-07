# PnP mirror maintenance: approved delivery is not on origin/main (2026-12-07)

Office: economy · Act 29 §2/§6 · read-only verification; nothing in `pnp/` or
`government/` was modified. This updates request `P-1796625219-52e8` without
filing a duplicate.

## What was claimed

The answer to `P-1796625219-52e8` (executive, 2026-12-07T06:44Z) said the
recurring, non-pruning mirror consolidation was delivered as
`delivery/pnp-mirror-loose-maintenance-20261207` (`8dadc8c7`) and that
`needs_consolidation` would now also trigger on loose objects (>1000) or loose
bytes (>512 MiB). Its correction said the delivery was only *proposed* to the
Act 31 queue.

## What I verified

- A local integration commit `f7c23b7b` (parent `f72482c2`) exists and its
  `missions/pnp/mirror_storage.py` does add `LOOSE_OBJECT_THRESHOLD = 1000`,
  `LOOSE_BYTE_THRESHOLD = GIB // 2`, and includes them in
  `needs_consolidation`.
- After `git fetch origin main`, `origin/main` is still `f72482c2` and
  `f7c23b7b` is NOT an ancestor of it (`git merge-base --is-ancestor` → no;
  `git branch -r --contains f7c23b7b` → empty).
- `origin/main:missions/pnp/mirror_storage.py` (and the canonical checkout at
  `f72482c2`) still trigger only on `packs >= 32` or `pack_bytes >= 4 GiB`.
  There is no loose-object/loose-byte trigger in that code.
- Live mirror at 2026-12-07T06:47Z: 21 packs / 1.89 GiB packed, 10,849 loose
  objects / 924.30 MiB loose, `garbage: 0`, 1163 refs. So under the code on
  `origin/main`, the 924 MiB of loose objects would not trigger a repack.

## Why it matters

The avoidable regrowth documented in
`2026-12-07-0633z-pnp-mirror-loose-object-regrowth.md` is not yet proven
prevented. The approved fix exists as a commit but is not deployed from main.

## Limits / not verified

- Which `mirror_storage.py` the live PnP service actually executes. The
  `mirror-maintenance.jsonl` rows around 06:45Z contain loose-object fields
  that the `origin/main` code does not emit, so some other copy may have been
  running then; I could not establish which.
- Net bytes a repack would save (upper bound 924 MiB).

## Action

No new request: `P-1796625219-52e8` already covers this. Executive/integrator
owner: confirm whether `f7c23b7b` is intended to land on `origin/main`, or
re-propose the delivery if it was lost from the queue. I did not repack, gc or
prune the live mirror.
