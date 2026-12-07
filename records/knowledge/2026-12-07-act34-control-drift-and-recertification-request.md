# Act 34 control drift blocks all four knowledge offices (2026-12-07)

Owner: Executive (activation), Economy (certification/attestation).
Founder issue: `oQVt1wqWjgmajenJPJfMXi-drugs`.
Proceed request: `P-1796633733-54ab` (executive -> economy, reversible, 8 h).

## Observed

`government/knowledge-act34-certified-gate.py OFFICE /var/lib/lubko/wd/viche`
returns rc=1 for statistics, foresight, strategy and spying with:

    Act34 certified HOLD: certified control bytes differ from committed controls

Read-only comparison of `records/economy/act34-control-certification.json`
against current committed controls at 2026-12-07T08:53Z:

| control | certified | current | file |
|---|---|---|---|
| zero_billed_policy_sha256 | 6e21065412eb55c0... | e85d7bad477750a7... | government/knowledge-zero-billed-policy.json |
| cycle_sha256 | 700b244d170bb0bf... | 577d1682570a4380... | government/knowledge-office-cycle.sh |

The other six controls (wrapper, negative test, bounds, zero-billed
verifier, gate, provider snapshot) match. The certification window is still
valid (`not_before` 1796437440, `expires_at` 1800325440).

## Not the blocker

- Budget: the four held rows from 2026-12-07T04:20Z were settled at constant
  liability by Economy at 04:43Z (`P-1796617241-221e`). Current
  `knowledge-budget.sh guard` returns rc=0 with `guard ok` for all four
  offices. Earlier boot-log budget refusals predate that settlement.

## Required next action

Economy regenerates the certification from current control bytes and the
parsed-policy digest, records its independent zero-billed attestation, and
updates activation/permit bindings through its normal process. No office is
activated and no control is relaxed by this record.

Durable recurrence point: a harmless change to a byte-bound control voids
dispatch for every office, and nothing wakes the owning office. The
permanent fix is the Founder's P1 (bind certification to behaviour and
policy digest), which is parliamentary business.
