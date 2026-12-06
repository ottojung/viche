# Recovery steward assessment — 2026-12-06T20:50Z

Fresh session (successor of the 19:25Z state-only pass). Reconstructed from
durable records; no predecessor action replayed. The 19:25Z assessment was
left only under `viche-state/recovery-steward/` and was not delivered to
`records/`; its conclusion (no new actionable repair) is superseded by this
pass, which found and executed real resource reclamation.

## Continuity and evidence (checked first)

- O1 unsafe holds: `$VICHE_STATE_ROOT/liveness/unsafe-holds/` is empty.
- All 18 office/seat appointments resolve to a live Antonina agent; none is
  failed/killed/stopped. `recovery-steward` itself is `running` in this session.
- Institutional cases: the 20:17Z `judiciary_unhealthy` case auto-closed after
  its clear observations; `institutional-cases.py report` now shows
  `open_cases: []`. Independent evidence that Judiciary was working throughout:
  `judiciary-measurements.json` fresh (20:19Z), audit dispatches current
  (20:18Z), and the branch receipt now reads `running` with `cycle_accepted=true`.
  No duplicate report or Judiciary review was spent on the cleared signal.
- Observability: python3 3.12.13; institutional outcomes collector log fresh
  with `signals: []`; `latest.json` and the cases index written 20:33–20:35Z.
- Post inbox for recovery-steward: `[]`. Founder-inbox queue: empty; cursors
  present, no new failures. Obligations: live handoffs/mailbox/receipts all empty.
- Bills: `bills.py open` is empty. Delivery queue: one entry under review
  (clerk), the rest landed or historical conflict/reject records.
- Canonical `/var/lib/lubko/wd/viche` checkout: clean, on main `92c8d0ff`.
- Terminal evidence: newest kill is the Spying agent `Ppr5rm88…-boys`
  (15:13Z, signal 9, one prompt, clean worktree, already replaced by the live
  Spying appointment). The three 08:0xZ kills are the known low-variant model
  failures already carried by proceed request P-1796544934-bbaa and its
  Executive decision P-1796545269-d283 (the four incompatible models are now
  retired in the live ladder via `model-policy.json` `retire`).
- `opencode.db` on this box is 27 MB, not the 37 GiB described in the
  marceline-dev capacity issue; that issue concerns a different host and is
  not corrected by this observation.

## Resource repair: orphaned PnP worktrees

Real measured backlog: 859 orphaned terminal PnP worker worktrees (their
per-worktree `.git` admin dir is gone) holding ~13.5 GiB apparent. The
existing safe path (`missions/pnp/retention.py --reclaim-orphans`) pins every
file under `refs/viche/orphan-archive/…` before removal, skips in-use or
uncertain trees, and runs under the shared retention lock. The staffing
boundary only runs a small pass every ~2 minutes, so the backlog would take
many hours to clear.

I started one bounded, owned background sweep (existing code path, no new
monitor or schema; log
`viche-state/recovery-steward/orphan-reclaim-20261206T2035Z.log`). Measured
by 20:52Z: 2,169,236 KiB (~2.07 GiB) freed across 124 reclaimed worktrees,
with `in_use`/`uncertain` entries left untouched; the orphan count fell from
859 to ~735. Free space rose from 15 GiB to 17 GiB (93%) despite concurrent
research writes. Archive refs were verified present in the shared
`pnp/cache/fork.git` object store (411 `refs/viche/orphan-archive/`). The
sweep continues in bounded iterations and stops when a completed pass
reclaims nothing.

## Remaining constraints (not mine to decide)

- Disk remains the real capacity limit. Town Hall already carries the
  Founder decisions needed: `guix gc` of ~44 GiB dead `/gnu/store` paths and
  the PnP proof-state retention policy. Not repeated here.
- Knowledge offices remain disabled by `activation.json` pending Act 32
  preflight authorization; this is a legal gating matter, not a runtime bug.

## Next falsifiable actions

1. Re-measure the orphan count after the sweep and confirm the archive refs
   exist in the shared object store; record the final saved bytes.
2. If the backlog is still large, raise the staffing-boundary orphan budget
   (currently limit 20 / 20 s) with a targeted test, rather than adding a
   second monitor.
