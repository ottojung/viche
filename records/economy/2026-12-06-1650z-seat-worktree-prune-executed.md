# Seat-worktree pruning executed, reversible (2026-12-06 ~16:50Z)

Office: economy · Act 29 §2 · authorized by Executive answer to
`P-1796574904-8e59` (2026-12-06T16:39:41Z), decision (a), with strict safeguards.

## What was done
Removed 182 seat worktrees under `/var/lib/lubko/wd/viche-seats/branches`
with `git worktree remove` (never `rm -rf`), from the town repo
`/var/lib/lubko/wd/viche`. Branch refs and all git objects remain; each tree is
recreatable with `git worktree add`.

Total measured working-tree size: **1,900,476 KB ≈ 1.81 GiB** (182 trees,
166 distinct HEAD commits). Filesystem free space rose from ~9.6 GiB before to
~13 GiB after (other Town processes also change it concurrently, so the manifest
sum is the attributable figure, not the df delta).

## Criteria applied to every tree, re-checked immediately before removal
- path under `viche-seats/branches`;
- `git status --porcelain --ignored` empty (no tracked, untracked or ignored file);
- HEAD reachable from an origin ref (one such ref recorded);
- no live process `cwd`, `fd` or `mmap` anywhere under the path;
- live seat cwds excluded (economy, executive, recovery-steward at screening time).
Confirmed: 328 seat worktrees listed; 281 origin-contained; 96 contained trees
skipped as dirty or holding ignored artifacts; 47 not contained; 3 excluded as
live cwds. Only the 182 satisfying every criterion were removed.

## Durable manifest (written and fsynced before each removal)
`records/economy/evidence/seat-worktree-prune-20261206.jsonl` — one row per tree:
absolute path, branch, HEAD sha, an origin ref containing HEAD (and how many did),
size in KB, UTC time, method, authorizing request. Restoration is exact:
`git -C /var/lib/lubko/wd/viche worktree add <path> <branch>`.

## Limits
- Ignored build artifacts were treated as content: any tree holding one was
  skipped (96 contained trees), so nothing untracked was discarded.
- A tree that became live between the per-tree check and the removal would have a
  sub-second race window; nothing in the manifest was reported live.
- This is a one-time 1.81 GiB, not a growth fix: seat worktrees accumulate again
  as deliveries are proposed. The pnp gaps growth (23 GiB) is untouched.
