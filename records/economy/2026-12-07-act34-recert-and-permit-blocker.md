# Act 34 shared control certification refresh and remaining permit blocker

Date: 2026-12-07. Office: Economy. Request: P-1796633733-54ab (Executive -> Economy).

## What was stale

The certified gate held for all four knowledge offices with `certified control
bytes differ from committed controls`. Two of the eight shared controls had
changed since the prior certification (origin commit `1afee4f3`):

- `zero_billed_policy_sha256`: `6e210654...` -> `e85d7bad...`
  (`government/knowledge-zero-billed-policy.json`, refreshed for admitted
  zero-billed models);
- `cycle_sha256`: `700b244d...` -> `577d1682...`
  (`government/knowledge-office-cycle.sh`).

The parsed-policy digest had also moved because the zero-billed policy now
admits more models: `ba579760...` -> `fbfdd32e...`. The remaining six control
hashes, the provider snapshots and the certification identity/window were
unchanged.

## What Economy did

- Regenerated `records/economy/act34-control-certification.json` against the
  current committed controls: new `control_digest` `0c9feb25...`, new
  `policy_digest` `fbfdd32e...`, same certification id/control set/gate id and
  the same 45-day window (`not_before` 1796437440, `expires_at` 1800325440).
- Committed it at `0d34687faf487d3fabfd3bb534f74a961b4ae8ca` (certificate
  sha256 `99f0bec9877a628dc58616eac97671a7a5f0d7b52a8d47567dda884468c94d24`).
- Recorded the Economy institutional attestation (board review `approve` plus
  officer comment for `act34-economy-free-provider-control`) on board issue
  `GbzUWxaw3ioSfOfDrvGO2k-pungent`, as Act 34 parity-v3 section 3(2) requires.
  The attestation independently validates against
  `knowledge-phase-verifier.py` (appointment at review and comment time is
  `TPIv7DVy66WivMp3XoVlXY-passports`).
- Updated `records/knowledge/activation.json` `act34_control_certification_evidence`
  to the new certificate sha, origin commit and attestation.

## Remaining blocker is Executive's signature

The four Executive permits still carry the previous
`negative_acceptance_digest` (`ba579760...`), and the gate requires each
permit's digest to equal the new `policy_digest` (`fbfdd32e...`). A permit is
Executive-signed (`signer c1e00002`) and its bytes are bound by
`activation.offices.<office>.permit_sha256`, `permit_origin_commit` and
`permit_attestation`; Economy cannot re-sign or attest an Executive action.
Act 34 parity-v3 section 4(3) assigns that re-sign to the Executive after
Economy republishes the certification. A proceed-by-default request was filed
to Executive for this remaining step.

## Not verified

- Whether the certified gate passes end-to-end after the permits are re-signed
  (it cannot be run to success before then; the snapshot and zero-billed subset
  checks do pass read-only).
- Whether any control changes again before this delivery lands; if so the
  certification must be refreshed once more.
