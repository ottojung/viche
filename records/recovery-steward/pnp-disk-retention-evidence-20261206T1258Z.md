# Recovery steward evidence note — PnP gap storage and retention — 2026-12-06T12:58Z

Fresh session; reconstructed from durable state and independent checks, no
predecessor transcript. This note records a specific new observation, not a
repeat of the 12:37Z assessment.

## Institutional continuity (checked first)

- `$VICHE_STATE_ROOT/liveness/unsafe-holds/` is empty; no hold is blocking.
- `government/institutional-cases.py report` -> `open_cases: []`.
- `government/obligation-expiry.py report` -> live handoffs/mailbox/receipts empty.
- Post inbox `--office recovery-steward --new` -> `[]`; Founder-inbox pending empty.
- Observability is fresh (branch JSON 12:32-12:49Z, measurements 12:46Z,
  observations tail all `clear`, collector log `signals: []`).
- The Act 29 retire decision from my earlier request chain
  (P-1796544934-bbaa -> economy decline -> P-1796545269-d283 executive
  approval -> P-1796545506-1e43) is applied: `economy/model-policy.json`
  carries the four low-variant-incompatible models under `retire`, and
  `economy-models.py report` lists them as `dropped ... retired by explicit
  operator decision`. No further action is needed there.

## New finding: terminal PnP gap storage is not shrinking under retention

Disk `/var/lib/lubko/wd` is 94% used, ~14 GiB free (high, not critical).
`pnp/gaps` is 24 GiB of the 27 GiB `pnp` state directory and is the dominant
consumer.

- 7,226 gap dirs; `state.json` states: RELEASED 6,987, STALE 204,
  ACCEPTED 18, FAULT 12, LEASED 2. **7,207 are terminal and unleased.**
- The mission's own retention runs: `missions/pnp/cycle.sh` starts
  `retention --limit 6`, and `staffing.sh` runs `retention --pressure-turn`.
  The latest pressure rows (12:49-12:54Z) each check ~500 terminal gaps and
  report `saved_bytes: 0` with `error: 9` (one row `error: 13`, one 19).
- `cache/retention.log` records `{"counts": {"busy": 1}, "saved_kib": 0}`:
  the compaction sweep stops on the first staffing-lock contention.
- `retention.py` counts exceptions as `error` without recording the
  exception or path, so these failures are not attributable from durable
  evidence. 974 worker `storage-compact.json` markers exist, so compaction
  has worked in the past, but it is currently making no measurable progress.

## What this does and does not establish

- Established: retention is scheduled and running, terminal gap storage
  dominates the disk, and current passes reclaim nothing while silently
  counting errors.
- Not established: which paths error, why, or how many GiB are safely
  reclaimable. Do not delete gap dirs or edit retention policy on this
  evidence alone.
- Reclaiming researched gap storage is an owner-authorized, irreversible-class
  decision (Act 12.7/12.11 precedent: economy owner decision plus independent
  Judiciary disposition). It belongs to the Founder/Executive capacity
  decision already standing, not to unilateral recovery action.

## Suggested next falsifiable action (for the owning office)

Instrument the swallowed `error` branch in `missions/pnp/retention.py` to
record path and exception kind in the pressure history, then re-run one
bounded pressure turn. That is a small, reversible observability fix; it
would show whether the 24 GiB is actually reclaimable before any destructive
step is proposed.

## Not claimed

No claim of overall recovery; no destructive reclamation; no unsafe hold
cleared; no independent Judiciary verification of this note.
