# Zero-billed policy: admit subq-savant-1.4-free and seaglass-alpha-free

Date: 2026-12-07T02:4xZ (Economy, billy-dev)

## Trigger

Three proceed-by-default requests (P-1796608048-c100, P-1796608179-ba68,
P-1796610293-016c) reported that the Act 34 knowledge free-only allowlist held
only three models, all daily-quota exhausted until ~2026-12-08T00:53Z, so
Statistics, Foresight and Strategy could not dispatch.

## Evidence

- `government/knowledge-zero-billed-policy.json` cites the reviewed provider
  snapshot `records/economy/evidence/2026-12-05-provider-models.json`
  (sha256 `04eef7b2ba59a974da51beadb4e271fbbdafe44f00034d32314526e029d903ae`;
  recomputed digest matches).
- That snapshot already lists `subq-savant-1.4-free` and
  `seaglass-alpha-free` with `cost.text.input.price = 0`,
  `cost.text.output.price = 0` and `cost.text.input.cache.read = 0`, owned by
  `opencode`. They were simply omitted from the exact-ID policy.
- The global Antonina ladder currently authorizes both IDs, and the latest
  funding report records recent successful probes for both.

## Change

Added only those two exact IDs to the policy's `models` map. No paid fallback,
no global ladder edit, no office activation, no change to the snapshot or its
binding. `tests/knowledge-free-dispatch-smoke.sh` passes.

Resulting allowlist (verified against the global ladder in a scratch output):
`opencode/deepseek-v4.1-flash-free`, `opencode/flint-40b-free`,
`opencode/subq-savant-1.4-free`, `opencode/seaglass-alpha-free`,
`opencode/nemotron-3.5-super-vl-free`.

## Delivery

`delivery/zero-billed-admit-subq-seaglass-20261207` at `1560ea51`, proposed by
`government/propose-delivery.sh --office economy`. After integration the
free-only allowlist regenerates from the landed policy on the next dispatch.
The three proceed requests were answered `approved` with this evidence.
