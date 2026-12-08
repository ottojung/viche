# Historical records retained in Git

The three obsolete backup payloads that were previously consolidated here
remain byte-for-byte in the canonical ancestor `ff467ac971dcf232f1f4cbff873ab704ece01d92`:

    git show ff467ac971dcf232f1f4cbff873ab704ece01d92:records/legacy-backups.md

These are superseded observations, not operative policy or current work.

## Historical agendas (2026-12-08)

The dated October 29 through November 3 agenda snapshots (236 paths,
369,371 original bytes) are retained in the canonical repository's own
reachable commit `da2f92fa44a7e4324700a838be98051fd1efecd0`. They are superseded historical observations,
not the current work queue. The current agenda, mandates, proceedings, bills,
ballots, summons, handoffs and Founder cursor remain in the current tree.
`records/AGENDA.md` now resolves to `records/AGENDA-CURRENT.md`.
For a historical citation, retrieve the exact path from Git, for example:

    git show da2f92fa44a7e4324700a838be98051fd1efecd0:records/AGENDA-20261103T205230Z-c1a00001-sitting-recovery6.md

List the archived historical paths with:

    git ls-tree -r --name-only da2f92fa44a7e4324700a838be98051fd1efecd0 records | grep -E '^records/AGENDA-(2026-10-|202610|2026-11-0[1-3]|2026110[1-3])'

Use a full clone for historical audit; no external archive is required. Never
infer current obligation closure from a historical snapshot's removal.
