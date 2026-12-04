# Snapshot index retention

OpenCode stores a Git index per historical snapshot, including the complete
unmaterialized Lean library. Under disk pressure, a native sparse index (or
v4 path compression) reduces duplicate metadata without removing snapshots,
working files, commits, blobs, or trees. This is not Git object pruning.

`python3 -m missions.pnp.snapshot_index --limit 5` is a read-only proposal;
`--apply` performs verified atomic index replacements. Only an exact bound
terminal research worktree, inactive under the staffing and gap locks, may
be compacted. Indexes younger than 15 minutes or outside 1–24 MiB are skipped.
All expanded staged paths, flags, stat metadata, and resolve-undo entries
must match before and after; sparse tree references must be available in the
original snapshot database and reachable from the pinned assignment HEAD.
Changes, locks, unusual paths, and uncertain ownership fail closed.

The mission cycle launches an independently locked bounded pressure turn
below the existing 12 GiB light-build reserve. It does not lower reserves,
block the allocator, or change active assignments. Successful pressure-turn
replacements are journaled in cache/snapshot-index-history.jsonl. Git can
read and expand the native representation without a custom restore tool.

Regression: `python3 tests/pnp-snapshot-index.py`.
