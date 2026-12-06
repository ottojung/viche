# Explicit operator model retirement

- Office: economy (Act 29)
- Authorization: Executive request `P-1796545506-1e43` (2026-12-06T08:25Z),
  following economy escalation `P-1796545269-d283` and recovery-steward request
  `P-1796544934-bbaa`.
- Change: `government/economy-models.py` + `tests/economy-models-smoke.sh`.

## Problem

Four configured free models permanently reject the mandatory low reasoning
variant (`opencode/hy4-flash-free`, `opencode/nemotron-3.5-lightning-free`,
`opencode/iceman-free`, `opencode/mimo-v2.6-flash-free`). They remain in the
global Antonina ladder because Act 29 makes configured authorization durable and
`economy-models.py` refused every revocation. When the servable free models are
cooling, Antonina can dispatch one of these, receive `provider.no-route`
("Variant unavailable ...: low"), and end the dispatch instead of continuing,
killing the agent.

`model-policy.json`'s temporary `exclude` entries cannot fix this: exclusion
deprioritizes a model but never removes it from the ladder.

## Design

`model-policy.json` may now carry an explicit `retire` list:

```json
{"retire": [{"model": "provider/model", "reason": "...", "authorized_by": "P-..."}]}
```

- An entry is honored only with a non-empty `model`, `reason` and
  `authorized_by`; a malformed or unauthenticated entry is ignored.
- A retired configured model is removed from the planned ladder and recorded in
  the report's `dropped` list as `retired by explicit operator decision: ...`.
- A retired model is also never re-added from catalogue discovery and is not
  probed.
- `apply_order()` still refuses any removal not named in `retire`; the existing
  "plan would leave Antonina with no models" refusal remains.
- No tier, threshold, probe, cooldown or health rule changes.

## Evidence

`tests/economy-models-smoke.sh` (green, isolated suite env) now also covers:
retirement removes only the named model and is reported; an entry without a
recorded authorization is ignored; retiring every configured model is refused
and the live config is left byte-identical.

## Follow-up

The live `model-policy.json` retirement entries are the operator decision for
the four models; the next `refresh` after this lands applies them. Until then
the old code ignores the field.
