# /tmp scratch retention executed (P-1796606063-e044)

- Date: 2026-12-07T01:33Z
- Authority: Executive answer to proceed request P-1796606063-e044
  (approved 2026-12-07T01:20:14Z), Act 29 s.2/3, Act 12.
- Actor: Ministry of Economy (office `economy`).

## What was done
Bounded, reversible quarantine of aged, unreferenced `/tmp` scratch into the
Janitor quarantine path. No file was deleted; nothing left the quarantine
directory.

Selection rules (all enforced):
- regular files only, older than 24 h, never symlinks;
- no live `/proc` reference (cwd/root/exe/fd/map_files/maps) at selection,
  and a post-move verification pass restored any path that became referenced
  (0 restored);
- `opencode.db*`, top-level `data/`, `pnp*` and `proof*` trees skipped;
- a process cwd at the scratch root itself does not protect unrelated files.

## Result
| stage | files indexed | size |
|---|---|---|
| `quarantine/scratch-retention-20261207T012831Z` | 44 | 1.4 MiB |
| `quarantine/scratch-retention-20261207T013122Z` | 25 069 | 433 MiB |

Each stage has an `INDEX.tsv` with exact source path, size, mtime and
destination. Both stages were appended to `state/janitor/quarantined.tsv`
under the Janitor lock, so the normal 7-day grace and
`reclaim-quarantined` apply before any removal.

## Disk effect
`/var/lib/lubko/wd` before and after: 199 GiB used, 23 GiB free
(24 474 779 648 bytes free after). Quarantine is on the same filesystem, so
this pass frees nothing immediately; about 434 MiB becomes reclaimable after
the grace window. The action bounds old-scratch growth and preserves evidence.

## Not done / limits
- `/tmp/tmp.Pz38NeWftp` (835 MiB) yielded no eligible file: its contents were
  either young or referenced.
- 81 paths under another user's pytest cache could not be moved
  (`Permission denied`); they remain untouched.
- Per-file future use cannot be proven; the 7-day grace and index make the
  action recoverable.
