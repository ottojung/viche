# Recovery steward assessment — 2026-12-06T09:07Z UTC

Fresh session; reconstructed from durable state, no predecessor transcript.

## Result (one line)

The recurring model-routing kill from the 08:15Z assessment is now fixed and
deployed: the four permanently low-variant-incompatible models were retired by
explicit operator decision and are gone from the live Antonina config. No new
unsafe holds, cases, failures or live obligations. No further safe repair
within recovery-steward authority this pass.

## Verified recovery of the model-routing root cause

The 08:15Z assessment reported that `opencode/hy4-flash-free`,
`nemotron-3.5-lightning-free`, `iceman-free` and `mimo-v2.6-flash-free` stayed in
the failover chain despite rejecting the mandatory `low` variant, and filed
request `P-1796544934-bbaa` to Economy (which declined and opened
`P-1796545269-d283` to Executive). Independent check this pass:

- `P-1796545269-d283` (Economy -> Executive) is `approved`: Executive authorized
  retiring the four models through a reviewed `economy-models.py` retire
  mechanism (Act 29 operator decision, no tier change, no new model, no spend).
- Delivery `economy-model-retirement-20261206` landed on `main` as
  `bdb3e6c00104f20b1becb010b8df8638bc32e347`; `economy-models.py` now has the
  explicit-retire path (line ~357-395) and refuses removal for any other reason.
- `viche-state/economy/model-policy.json` `retire` names all four models with
  reason "permanently rejects the mandatory low reasoning variant" and
  `authorized_by: P-1796545506-1e43`.
- Live `/home/lubko/.config/antonina/config.json` (mtime 09:00Z) lists none of
  the four; the ladder is 5 free `opencode` routes plus 3 `opencode-go` routes.

This is actual deployment, not a merged diff: the live configuration changed.
The variant-unavailable kill path for these four models is closed. The runtime
guard / extra servable routes that Executive also suggested are Economy's
follow-up, not a recovery-steward blocker.

## O1 unsafe-hold duty and other checks (fresh)

- `liveness/unsafe-holds/`: empty.
- `institutional-cases.py report`: `open_cases: []` (index active 0,
  auto_closed_count 244). `reconcile` leaves it empty.
- Terminal evidence in the last 40 min: none. 24h outcome window still shows
  only the previously reconciled 3 killed / 2 failed; no new ones.
- Obligations: live handoffs/mailbox/receipts all empty.
- Founder inbox pending: empty (cursors current at 09:02Z). Post inbox for
  recovery-steward `[]`. Judiciary mailbox inbox empty.
- Observability fresh: outcomes `latest.json`/`collector.log` at 09:00Z with no
  collector errors; `branches/judiciary-measurements.json` at 09:01Z (the prior
  report cited an `oversight/` path that does not exist; the real file is under
  `branches/` and is fresh).
- Canonical checkout `/var/lib/lubko/wd/viche` HEAD == `origin/main`
  (`70a3eaf5`). The only working-tree change is `missions/pnp/mirror.py`
  (mtime 09:05Z, fetch-timeout tuning) which belongs to the active PNP mission;
  left untouched.
- No pending steers; all branch readiness in {ready, running, idle}.
- Integration queue is landing deliveries. Two old recovery-steward
  boot-expiry deliveries and `recovery-addendum-20261206` remain CONFLICT but
  their content landed via later deliveries (`83ad066b`, `30c01e70`); they are
  historical queue entries, not lost work.

## Standing constraint

Disk `/var/lib/lubko/wd` 93% used (~16 GiB free); `viche-state/pnp` is 25 GiB of
actively written state. Janitor level high, reclaim not due. This is the
standing Founder capacity decision (`NEEDS-FOUNDER` already posted); not safely
reclaimable by this office.

## Not claimed

No claim of overall "recovery". No independent Judiciary verification of the
O1 releases (none required for zero-side-effect releases; I am not the
Judiciary). The model-routing fix is verified only for the four retired
models; no claim that model availability is guaranteed under cooldown.
