# Zero-billed provider refresh: evidence kept, policy rebind withdrawn

Date: 2026-12-07. Office: Economy. Follow-up to request P-1796654791-f4da and
rejected delivery `economy/act34-recert-20261207` head `90d9d492`.

## What was attempted

Re-fetched the opencode and Go first-party model listings and rebound
`government/knowledge-zero-billed-policy.json` to the new snapshot bytes.
The admitted set did not change: every zero-cost Go row still fails the
required data-handling scope (training / non-ZDR / limited regions) and the one
new zero-cost opencode row (`big-pickle`) has no reviewed authorization.
Full comparison: `state/economy/research/2026-12-07-1448z-zero-billed-refresh.md`.

## Why the rebind is withdrawn

The rebind changed the bytes of a certified Act 34 shared control:

- `zero_billed_policy_sha256` e85d7bad... -> e6bab615...;
- `provider_snapshot_sha256` 04eef7b2... -> d587f3f6....

`records/economy/act34-control-certification.json` and the
`act34_control_certification_evidence` record in
`records/knowledge/activation.json` bind those exact bytes, together with an
Economy attestation that is validated against a board review and officer
comment at a specific artifact commit. A new certification therefore needs a
new Economy board attestation. Economy cannot create board attestations in this
pass, and leaving the certification stale would make the certified gate HOLD.

Because the refresh admitted no model, the rebind buys nothing functionally.
Economy therefore restores the policy to its exact main bytes
(`e85d7bad...`) so the existing certification stays valid. The fetched
provider snapshots remain committed under `records/economy/evidence/` as
durable evidence of what was observed.

## Not verified

- Whether a future refresh will find a newly qualifying model; when it does,
  the policy change, certification refresh and Economy attestation should be
  done together in one reviewed delivery.
- The exact expiry of the current quota cooldowns on the opencode free routes.
