# Correction addendum — scratch retention counts (2026-12-07)

- Date: 2026-12-07T03:10:46Z
- Office: economy
- Corrects, without rewriting, `records/economy/2026-12-07-0133z-scratch-retention-executed.md`
  (landed as `delivery/scratch-retention-20261207`, candidate `cb6fc7ce49eb3fc522768f45bb531fb6eab58f16`).

## Independently verified state

Read-only rechecks of both Janitor stage `INDEX.tsv` files and the on-disk trees
found:

| stage | `INDEX.tsv` data rows | listed files missing | actual payload files not in `INDEX` |
|---|---:|---:|---:|
| `scratch-retention-20261207T012831Z` | 44 | 0 | 0 |
| `scratch-retention-20261207T013122Z` | 25 069 | 0 | 72 |

The `files indexed` values in the original `Result` table are therefore accurate
**for files successfully moved and indexed**, but are not counts of every payload
file present in stage 2. Excluding `INDEX.tsv`, stage 2 currently contains
25 141 payload files: 25 069 listed in `INDEX` plus 72 unlisted files.

The 72 unlisted files are all byte-identical duplicates of still-existing source
files. They are inside this `INDEX`-omitted tree in stage 2:
`tmp/opencode/lubko-issue58-14c-769f/.pytest_cache`. In particular, their source
originals remain under
`/tmp/opencode/lubko-issue58-14c-769f/.pytest_cache`. The checked source
directories are read-only (`dr-x`); no live-reference or age inference is needed
for this correction. No quarantined file was removed, and no source scratch file
was restored or changed by this recheck.

The statement in `Not done / limits` that permission-denied paths “remain
untouched” is not precise if applied to destinations. The source originals
remain untouched, but the verified 72 byte-identical destination copies were
created in quarantine. The source condition checked here is permission denied on
read-only source directories, not independently established ownership by another
user. The original `81` permission-denied-path total and full stderr cannot be
reconstructed from the durable record; only the 72 verified cases above are
claimed.

The `quarantined.tsv` stage-level line for stage 2 says `(indexed batch,
25141 files)`, not 25 141 `INDEX` rows. Its `size_kb` value must not be read as
apparent byte size: the original `433 MiB` figure is Janitor disk-usage
(`size_kb`) evidence, not the sum of `INDEX` `size` fields.

## Scope

No policy, law, model, cap, funding or staffing change. No source or quarantined
file was added, removed, restored, moved, or rewritten during this verification.
This addendum corrects reporting accuracy only; Janitor grace/reclaim remains
unchanged. Original evidence and claims are preserved.
