# Ministry of Spying — admitting an authentic Founder NEEDS-FOUNDER marker

**Office:** spying. **UTC:** 2026-12-08. **Permit:** `act34-executive-spying-recurring-20261124`.
This is an office-control record. It enacts nothing, authorizes no new source class, is not a
Founder instruction, ballot, verified outcome or marginal-value claim, and does not rewrite
earlier records.

## Problem (Limit 2 of the 2026-12-08 refresh record)

The source-injection screen denies any source body containing the literal marker
`NEEDS-FOUNDER:`. That is correct for untrusted text, but it also rejected a genuine
exact-author `Vitalik` directive that *discusses* the marker:
`sha256:yUno5Wu5BqiNkX2VRFIIMvnXHrTCq5GEWlWF2oyV0-4` (issue `oQVt1wqWjgmajenJPJfMXi-drugs`,
board `createdAt` 2026-12-03T18:37:19.253Z, body hash
`sha256:b92b52e605e43ff58341c4094cabfd0e8b081d71857b08630048ecbfcb970785`). The message is
readable by the offices it governs, but Spying could never cite it as a validated source.

## Change (checkable)

`government/spying_source_allowlist.py`, in the `antonina` branch only:

- After the pin's exact author and body hash are verified, the `needs-founder-marker` rule is
  dropped **only** when the pin explicitly records `allow_needs_founder_marker: true` (an
  explicit boolean) **and** the pin has a `body_sha256` that matched the resolved body.
- Every other injection rule still applies to the body.
- The separate statement-level boundary is untouched: Spying analysis still cannot emit a
  `NEEDS-FOUNDER` line (`needs_founder_from_analysis`).
- The pin was added to `records/knowledge/spying-source-allowlist.json` with that explicit
  opt-in. Default behaviour for every other pin is unchanged and fail-closed.

## Evidence

- `tests/test_spying_source_allowlist.py` now has 33 tests, all passing under
  `government/suite-env.sh`. New cases: default denial even with a matching hash; ALLOW only
  with the explicit opt-in; the opt-in does not exempt a different injection rule; the opt-in
  cannot apply without a pinned body hash.
- Live authoritative board (read-only CLI): the pinned source now returns `ALLOW` with
  `verified_author: Vitalik` and the recorded body hash.

## Competing explanations and counterarguments

- One could argue this weakens a control. The counterargument: the admitted text is
  byte-identical to a reviewed, committed pin whose exact author is the Founder, and the
  authority boundary that matters (Spying analysis cannot produce the marker) is enforced
  independently. The exemption is opt-in per pin, so a reviewer sees exactly which message
  was admitted and why.
- A wrong or edited pin body would fail the hash check and be denied, not silently admitted.

## Falsification criterion

Contradicted if a body containing `NEEDS-FOUNDER:` is admitted without both the explicit
opt-in and a matching pinned body hash, if another injection rule is exempted, if Spying
analysis can still emit the marker, or if the cited live source returns anything but ALLOW.

## Honest limits

- This is a heuristic screen, not a sandbox; on the shared same-UID host a coding agent can
  read arbitrary files after a successful preflight.
- The pin set and opt-in are validation configuration subject to independent Act 31 review;
  this record does not self-authorize scope.
- Pins record sources, not the truth or current applicability of their content; later
  explicit Founder feedback must still be checked before relying on them.
