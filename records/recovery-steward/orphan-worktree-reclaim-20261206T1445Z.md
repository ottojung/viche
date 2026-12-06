# Orphaned terminal PnP worktree reclamation — 2026-12-06

## Finding (independent, measured)
Under `$VICHE_STATE_ROOT/pnp/gaps` there are **1196 worktrees whose `.git`
gitfile points at a `fork.git/worktrees/pathN` admin directory that no longer
exists**. Every `git -C <path>` command fails with
`fatal: not a git repository`, so `retention.compact()` can never classify,
sparsify or reclaim them. They total **~21 GiB** (`du -sk` sum), all in
terminal gaps (`retention.terminal(state.load(gap))` true for 1196/1196).

`missions/pnp/postcheck.py` states the doctrine: *"Lost registration:
exact-content orphan reclamation is Janitor's job."* No code implemented it.

## Content safety measurement
For a 41-worktree sample, hashing every file and checking it against
`fork.git`: 315 MiB total, **2 MiB not present in the object store**
(`RESEARCH_NOTES.md`, status notes, `*.lean` proofs, `EXHAUSTION.md`), 312 MiB
reproducible. Unique content is small but genuinely non-reproducible and must
be preserved.

## Fix (delivered)
`missions/pnp/retention.py`:
- `orphan_common(path)` recognises an orphan (gitfile target missing, common
  object store present) and returns the shared object store.
- `reclaim_orphans(dry_run, limit, seconds)` runs under the same
  `staff.staffing_lock()` + `gap_lock()` as launch, only on terminal gaps,
  and only when `idle()` and `extra_clear()` clear the path.
- `_orphan_entries()` hashes all files; unique blobs are stored with
  `hash-object -w` before anything is removed.
- `_pin_orphan()` writes every file into a tree committed under
  `refs/viche/orphan-archive/<sha256(path)>`, then verifies the tree's blob set
  equals the file set. **Nothing can be lost to gc**: tracked and unique
  content are both reachable from the ref.
- Only after pinning and a second liveness check is the worktree removed; a
  `storage-orphan.json` marker records the ref, commit, file count and size.
- CLI: `--reclaim-orphans [--dry-run] [--seconds N]`.
- Regression tests in `tests/pnp-retention.py` (orphan detection; end-to-end
  reclaim proving both a tracked and a unique file remain recoverable).

## Verified evidence
- `tests/pnp-retention.py`: 8 tests OK (suite-env).
- Real dry run (`--reclaim-orphans --dry-run --limit 10`):
  `{"counts": {"in_use": 1, "reclaimed": 9}, "saved_kib": 144192}` (~141 MiB
  for 9, ~15.6 MiB each → ~18 GiB over 1196).
- A destructive run was refused (`busy`) because the staffing controller held
  the launch lock; the non-blocking lock is deliberate and prevents competing
  with launches. Actual reclamation proceeds on future passes when the lock
  is free.

## Not claimed
No worktree was removed in this pass. Disk remains 95% used; the standing
capacity constraint is unchanged until the reclamation runs.
