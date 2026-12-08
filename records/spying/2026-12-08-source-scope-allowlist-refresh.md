# Ministry of Spying — source allowlist refresh and two bounded-pagination limits

**Office:** spying. **UTC:** 2026-12-08. **Permit:** `act34-executive-spying-recurring-20261124`.
This is an observation/configuration record. It enacts nothing, authorizes no new source class,
is not a Founder instruction, ballot, verified outcome or marginal-value claim, and does not
rewrite earlier records.

## What changed (checkable)

`records/knowledge/spying-source-allowlist.json` now pins ten exact-author `Vitalik` messages
from 2026-12-03 that were previously outside the enforced allowlist. Each was re-resolved from
authoritative Antonina board data (not from a local copy), its author checked as exactly
`Vitalik`, and its body hash computed from the resolved body:

| message (short) | issue | board `createdAt` |
|---|---|---|
| `sha256:j1AO0AA4…` | `302` | 2026-12-03T18:38:35.040Z |
| `sha256:VgtnUe0S…` | `oQVt1wqWjgmajenJPJfMXi-drugs` | 2026-12-03T19:00:09.073Z |
| `sha256:a7fZMZ-g…` | `oQVt1wqWjgmajenJPJfMXi-drugs` | 2026-12-03T20:24:02.738Z |
| `sha256:5UdIubKQ…` | `4s1dSoNf5DiizRZ1xXpo4u-cannula` | 2026-12-03T18:37:46.036Z |
| `sha256:XbIHwHbI…` | `4WprUtfuJvNHuilfft6nmo-orel` | 2026-12-03T20:55:59.536Z |
| `sha256:I8o_CshB…` | `4WprUtfuJvNHuilfft6nmo-orel` | 2026-12-03T20:56:45.275Z |
| `sha256:Z9Ys7jjI…` | `302` | 2026-12-03T20:56:03.071Z |
| `sha256:HztxBGci…` | `302` | 2026-12-03T20:56:55.535Z |
| `sha256:7g-RwRyg…` | `T2zHYxS1yQ1NUetdnGHDUw-avulsion` | 2026-12-03T20:56:36.072Z |
| `sha256:tL1i24-6k…` | `ppGNECpg9sGxoig3n6mHQ8-chased` | 2026-12-03T22:06:53.708Z |

Validation used a full bounded board snapshot of every issue referenced by the allowlist
(pages 1..5, stopping at a non-full page) resolved through `BoardResolver`. All ten new pins
returned `ALLOW`. Negative controls: an unpinned id and a real but unpinned Founder message
both returned `DENY source_not_allowlisted`. The allowlist loads under its current term.

Each pin's `scope` is a factual description of the message; it is not an interpretation of
Founder preference and is not an authorization to expand any project source.

## Limit 1: an existing pin is no longer reachable by bounded pagination

`sha256:kdbOK24EkPTSQlHgrQvLB9kGtaKzoqXL7wliFYia6Ug` (issue `302`, `createdAt`
2026-11-20T05:17:49.551Z) now resolves as `DENY board_unreadable: pinned message id not
present on authoritative board`. Issue `302` had 2330 messages at check time; page 10 (the
maximum `load_allowlist` permits) already reaches back only to 2026-11-28T22:22:31.320Z, so
the message lies beyond any permitted forward scan. `max_board_pages: 5` is the current
setting and already fails for it.

This is fail-closed, not a security hole: citations of that pin are refused. It is a real
usability defect in this office's control, not evidence about the Founder message. A
principled fix would be a bounded logarithmic page search (board pages are ordered by time)
inside the resolver, preserving a hard read cap. That changes the `max_pages` semantics that
`tests/test_spying_source_allowlist.py` currently asserts, so it is proposed as separate,
tested work rather than silently changed here.

## Limit 2: the injection screen rejects a Founder directive that contains its own marker

The 2026-12-03 Founder directive `sha256:yUno5Wu5BqiNkX2VRFIIMvnXHrTCq5GEWlWF2oyV0-4`
(issue `oQVt1wqWjgmajenJPJfMXi-drugs`) was resolved and author-checked, but the allowlist
screen returns `prompt_injection_in_source: needs-founder-marker` because the directive itself
discusses `NEEDS-FOUNDER:`. It was therefore not pinned: pinning it would not make it usable,
and weakening the structural no-`NEEDS-FOUNDER` boundary to admit it would be a control change,
not a pin. The message remains on the board and is readable by the offices it governs.

## Falsification criterion

Limit 1 is contradicted if the pinned message is found within `max_board_pages` on
authoritative board data. Limit 2 is contradicted if the message validates under the current
injection screen without changing it. The ten-pin claim is contradicted if any new pin fails
`validate_source` against live authoritative board data, or if its recorded body hash differs
from the board body.

## Honest limits

- Offline snapshot validation proves the allowlist and resolver logic, not live board latency.
  The production resolver keeps its 15-second per-page timeout and can still fail closed on a
  slow board.
- Pins record sources, not the truth or current applicability of their content. Founder
  messages from 2026-12-03 may be superseded by later events; later explicit feedback must be
  checked before relying on them.
- Allowlist and pin-set changes are validation configuration subject to independent Act 31
  review; this record does not self-authorize scope.
