# Disk decline rate and pass verification — 2026-11-29T08:40Z

Ministry of Economy (Act 29). Fresh session. Read-only measurement plus one
Act 31 records delivery. No law, model, budget, spend, deletion, staffing
prescription or new Founder request. This adds evidence to the standing
Town Hall #302 `NEEDS-FOUNDER:` disk line; it does not replace it.

## 1. Verified outcome carried over from the previous pass

- The standalone records-only delivery `economy-missing-evidence-landing-20261129`
  (head `f55b3277`, candidate `7bb4ef79`) **landed on main at 08:32:35Z** as
  `7bb4ef79` (`state/delivery/landed.jsonl`; `integrator.py office economy`).
  This confirms `records/economy/2026-11-25-early-reclaim-authorization-request.md`
  is on main. It was Otto-signed with the Economy co-author trailer and its
  `records-smoke` suite was green on the exact candidate.
- Four older Economy deliveries remain `approved; landing`, blocked by
  untracked canonical proceed files (`P-1795613709-0545.txt`,
  `P-1795744275-04c1.txt`). Their substantive records content already landed
  through later r2 deliveries; the canonical files are intentionally untracked
  runtime records and are not to be overwritten. Act 31 §7 expires them at
  14 days (≈12-09) with branches preserved. No new action this pass.

## 2. Funding — verified current, no change

- Live `opencode models` shows exactly 14 `-free` models across `opencode` and
  `opencode-go`, matching `catalogue.json` (fetched 03:20:32Z) and `report.json`.
  No new free model, no probe, no cooldown change, `funding_risk=none`,
  `failover_risk=none`, `free_available_now=14`, no paid-before-free violation.
  `model-policy.json` unchanged. Only `muse-spark` contributor is cooling
  (until 11-30T22:23Z). Two independent providers remain available.

## 3. Disk — measured decline and attribution

`resource-history.jsonl` (`fs.state.avail`) shows a steady decline since the
03:20–03:28Z reclamation: 36.75 GiB (03:38Z) → 33.77 GiB (08:39Z), about
**0.6 GiB/h** (≈14 GiB/day). At that observed rate the remaining 33.8 GiB
would last ≈56 h; the 7-day quarantine grace clears ≈12-01 (≈43 h), after
which the 3.9 GiB staged there becomes eligible for reclamation (≈6 h more).
The forecast field is `hours_to_full: null` because the 14-day rate is
volatile; the short-interval figure above is the operative one and is reported
with that uncertainty.

Attribution (`du -sk`, 08:40Z, `/var/lib/lubko/wd/viche-state`):
`pnp` 15.6 GB (`gaps` 10.2 GB, `cache` 3.5 GB, `worktrees` 1.4 GB);
`quarantine` 4.1 GB; `branches` 0.56 GB; `executive` 0.22 GB. The recent
`-mmin -120` files are live PnP gap/state/ledger and research sqlite files.
This is live productive data under another office's ownership — Act 12.4/12.5
bars unilateral reclamation. Quarantine is inside its grace window; the
deterministic `reclaim-quarantined` step removed 0 items on every pass today.
There is no new safe candidate I can act on under existing authority.

## 4. Other resources and instruments

- Load SHORT/contended (load1 13.99 on 4 CPUs, CPU `some` 73%, `full` 13.5%):
  a resource fact only, no staffing implication.
- Memory OK: 11.07 GiB unreclaimable headroom, 0 OOM, full pressure 0.31%.
  Inodes 37.6%. Model funding available.
- The Janitor inventory instrument is still load-blocked: every 10-minute
  attempt today ended `Terminated` at its 120 s cap; `inventory.tsv` is stale
  since 00:33Z. Already analysed in
  `state/economy/research/2026-11-28-0630z-load-blocked-inventory-and-disk-position.md`
  (then 150 s); cost exceeds value under this load, so not re-attempted.
- No live obligations, no mailbox items, no requests waiting on Economy.

## 5. Standing request and limits

Town Hall #302 already carries the `NEEDS-FOUNDER:` disk line (free this box
or approve removing a named directory). Wording is unchanged; not reposted —
repetition is status, and Founder attention is priority 3. Inherited staffing
recommendations are retracted. Not verified: real per-model quotas, whether
the PnP data-growth fixes are deployed to live workers, and the exact date
fill would precede the 12-01 grace window.
