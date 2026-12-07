# Quarantine ledger reconciliation (2026-12-07)

Office: Executive · Act 12.4 · Act 29 (Economy request P-1796624633-da93)

## Outcome

Three suite-compliance snapshot batches under
`/var/lib/lubko/wd/viche-state/quarantine/` had Act 12.4 manifests but no row in
`/var/lib/lubko/wd/viche-state/janitor/quarantined.tsv`. They were invisible to
`reclaim_quarantined()` and to `janitor-suite-archive.py roots()`.

A reviewed reconciliation path now exists:

- `government/janitor-quarantine-reconcile.py` validates each unledgered direct
  child of the quarantine root (ownership, locality, no symlink, manifest source
  inside `VICHE_STATE_ROOT/branches`, non-future ISO timestamp) and appends an
  ordinary ledger row. It never moves, deletes or invents evidence.
- `janitor.sh reconcile-quarantine` runs it under the global Janitor lock and
  supports `--dry-run`.

It was run on live state at 2026-12-07T06:34:16Z. The adopted rows matched the
Economy record's sizes exactly: 62,628 KB, 284 KB and 33,432 KB. The
`reclaim_quarantined()` durable-audit-evidence exemption was extended from
`suite-compliance-archive-*` to `suite-compliance-*`, so these compressed
historical audits are preserved rather than deleted after grace.

The empty `pnp-suspended-soringp1-1796438491` directory has no manifest or
declared source and holds no file bytes. It was left untouched rather than
assigned invented provenance; `rmdir` is available if Economy wants it removed.

## Evidence

- Ledger backup: `viche-state/janitor/tmp/quarantined.tsv.pre-reconcile-20261207`
- Economy finding: `records/economy/2026-12-07-quarantine-ledger-gap.md`
- Proceed-by-default request: `P-1796624633-da93` (answered approved)
- Test: `tests/janitor-quarantine-reconcile-smoke.sh`
