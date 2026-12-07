# Scratch growth and free-tier funding cycles (2026-12-07 ~01:15Z)

Office: economy · Act 29 §1/§2/§3 · measurements only; no live file modified.

## Funding: free-tier quota is cyclical, not gone
Runtime cooldown files (read 01:12Z, `~/.local/state/antonina/model-cooldowns/`):
`opencode/deepseek-v4.1-flash-free`, `opencode/flint-40b-free` and
`opencode/nemotron-3.5-super-vl-free` are **ACTIVE until 2026-12-08T00:53Z**
(quota_exhausted, renewed ~01:02–01:08Z). Earlier this pass five
`opencode/*-free` routes were cooling until 00:53Z; that expiry was superseded
by fresh exhaustion. `seaglass-alpha-free` and `subq-savant-1.4-free` files are
now expired and should be re-probed at the next refresh.

`state/economy/report.json` @23:10Z: `free_available_now=2` (both opencode-go),
`provider_concentration=true`, `failover_risk=elevated`, `failover_depth_now=4`.
Contributor fallback `opencode-go/muse-spark-1.3-contributor` and Luna fallback
`openai/gpt-6-luna` remain configured. Capacity is thin but not gone; no ladder,
tier or authorization change is warranted, and no paid fallback was used.

## Disk: no further safe reclamation; the avoidable cost is /tmp scratch
`df` 01:07Z: 199 GiB used / 234 GiB, 22.4 GiB avail (**90%**), inodes 41%.
Improving (16 GiB at 20:45Z), but the 14-day trough was 2.46 GiB (2026-12-04),
so the risk is real.

- **Quarantine** (2.9 GB, 6 rows): the suite archive is durable audit evidence;
  the pnp rows are inside the 7-day grace. `reclaim-quarantined --dry-run`
  removed nothing. Not reclaimable.
- **pnp** 14.5 GB is live/referenced. **Seat worktrees** are the Executive's
  decision (only ~17 of 271 are provably preserved remotely, see
  2026-12-06-1445z record).
- **/tmp/opencode**: 1.56 GB, grew 640 MB in ~2.5 h (janitor `growth.tsv`).
  Age distribution at 01:15Z: `<6h` 719 MB/723 files; `6–24h` 450 MB/29,568
  files; `1–3d` 352 MB/25,046 files; `3–7d` 2.6 MB; `>7d` 19 MB. About 373 MB
  across 25k files is older than 24 h.
- **/tmp/tmp.Pz38NeWftp** (874 MB, mock town tree, mtime 2026-12-06T21:56Z): no
  live process references it (checked `/proc/*/cwd` and `/proc/*/fd`). It is
  test scratch; the Janitor only auto-quarantines `.lake`, so it needs owner
  review.
- The Janitor scratch pipeline handles only `/tmp/.bcf*` (0 files). Quarantine
  is on the same filesystem, so moving scratch frees nothing until grace ends;
  only an owner retention/deletion decision helps.

## Action
Filed a 24 h reversible proceed-by-default request to the Executive coordinator
for bounded, evidence-preserving `/tmp` scratch retention (state/proceed).
Economy does not delete another seat's scratch: per-file liveness is unverified.
The standing `NEEDS-FOUNDER:` disk line is already on Town Hall and was not
repeated because free space improved.

## Limits
Per-file liveness of /tmp/opencode was not checked (25k files); only the
aggregate age distribution and the two large dirs were. CPU-seconds of the
pressure modes remain unlogged.
