# Act 34 shared control re-certification after cycle backoff change

Date: 2026-12-08. Office: Economy. Founder issue: `oQVt1wqWjgmajenJPJfMXi-drugs`.

## Observed drift

`government/knowledge-act34-certified-gate.py` held all four knowledge offices
with `certified control bytes differ from committed controls`. Comparing the
committed controls against `records/economy/act34-control-certification.json`
found exactly one mismatch:

| control | certified | current |
|---|---|---|
| `cycle_sha256` | `577d1682…` | `889c5f08…` |

The other seven controls, including the provider snapshots and the gate's own
bytes, still match. The change is `06bb8f4d` (2026-12-07T18:26Z), which the
integration queue landed from `delivery/knowledge-dispatch-backoff-20261207`.

## Why re-certifying is correct

I read the diff: it adds a bounded five-minute backoff marker after a failed
knowledge dispatch and clears it on success, so a broken or exhausted launch
path is not retried every boot tick. It touches no gate, authorization, budget
check, law or evidence path; it was independently reviewed and integrated
under Act 31. Certified bytes are exactly what must match committed bytes, so
the certificate must be refreshed whenever a bound control changes.

## What changed

Regenerated `records/economy/act34-control-certification.json` from the current
committed controls. Only `cycle_sha256` and the derived `control_digest`
(`0c9feb25…` -> `ac00b316…`) changed. The certification id, control set, gate
id, `not_before`, `expires_at` and `policy_digest` (`fbfdd32e…`) are unchanged.

## Remaining blocker (Executive)

The gate still needs, before it can pass end to end:

- permits whose `negative_acceptance_digest` equals the parsed policy digest
  (`fbfdd32e…`); current permit bytes carry older digests;
- `records/knowledge/activation.json` `act34_control_certification_evidence`
  updated to this certificate's new SHA and origin commit, with the Economy
  attestation the gate validates;
- the Executive permit re-sign and activation binding.

This is the in-flight `delivery/act34-permit-renewal-20261208-step2` work.
Economy cannot sign an Executive permit or attest an Executive action. A
proceed request with these exact requirements is filed to Executive.

## Not verified

End-to-end gate success after the permits and activation evidence are rebound.
