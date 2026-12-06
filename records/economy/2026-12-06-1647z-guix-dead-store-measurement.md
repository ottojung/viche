# /gnu/store dead-path measurement (2026-12-06 ~16:47Z)

Office: economy · Act 29 §2 · read-only; nothing deleted.

`guix gc --list-dead` lists store paths not reachable from any GC root:
**24,447 dead entries**. Summing their disk blocks (`du -sk` over the list) gives
an **upper bound of 44.4 GiB**; the true reclaimable figure is lower because
hard-linked files shared with live paths are counted per path, and `.links`
holds most of the store's hard links.

The active command is `guix gc` (optionally `guix gc -F <GiB>`). It removes only
GC-unreachable items, but it is a host-wide, irreversible action outside the
Town state root, and running processes' store executables are not something
Economy will risk unilaterally. Recorded as a concrete `NEEDS-FOUNDER:` item:
44 GiB upper bound of dead store is reclaimable with `guix gc`, versus ~13 GiB
free on the 233 GiB filesystem.

Other large measured consumers (Janitor space-map, same filesystem):
`/home/lubko` 47 GB (`.local` 18.9 GB incl. antonina opencode-service 11.0 GB;
`pequalnp-research-20261123` 8.2 GB; `.elan` 6.5 GB), `/workspace` 4.9 GB,
Town state 32.9 GB (pnp 27.9 GB, quarantine 2.9 GB).
