# Act 35 §6(4) hold registry: implementation record

**Date:** 2026-12-07 (UTC)
**Author:** Viche Executive worker (billy-dev)
**Status:** Implementation record for an Act 35 §6(4) duty. Not a bill, ballot,
enactment, Judiciary finding or compliance verdict.
**Branch:** `exec/hold-registry-20261207`
**Related:** `government/LAWS.md` Act 35 §§2(5), 6, 8(2), 9, 13(3)(b);
`records/research/2026-12-07-hold-registry-minimum-schema.md`;
`records/research/2026-12-07-hold-registry-reader-prototype.md`.

## 1. Design

One shared reader and writer live in the existing helper
`government/office-continuity.sh`; no new gating script was created (§6(4),
§8(2)). Enforcing programs source that helper and call `hold_blocks` instead of
testing `[ -s file ]`.

Authoritative records are append-only files:

    LIVENESS/holds/<office>/<hold-id>.hold

Each is `key=value` text carrying at least `office`, `owner`, `reason`, `start`,
`expiry` (epoch seconds) and `enforcement` (the read paths that consult it).
Optional keys are `status` (`active|cleared|expired|renewed|replaced`),
`protected` and `protected_by`.

`hold_blocks OFFICE [LIVENESS]` returns:

- `0` blocked: a valid unexpired hold, or an expired control whose §2(5)
  protection was recorded by a competent office **other than the enforcer**;
- `1` not blocked: no hold, or only void, expired-administrative or inactive
  records;
- `2` fail-safe blocked: the registry is unreadable or a record is malformed.

Preserved tested distinctions: a malformed record blocks; a well-formed record
missing owner/expiry is void and does not block; an expired administrative hold
does not block; an expired protected control with a competent determination
still blocks; an enforcer's self-declared protection is treated as
administrative.

## 2. Migration and compatibility

The existing three-field lines (`office<TAB>appointment<TAB>invocation`) are
preserved verbatim and are still written for history. They carry no owner or
expiry, so the reader reports them as `HOLD-VOID-LEGACY` and does not treat them
as valid or as absent: Act 35 §6(3) makes an administrative hold without owner
or expiry void. A structured record written alongside them governs. Existing
hold files and archived holds are never deleted; replacement archives structured
records beside the legacy archive, preserving bytes.

No read path lost its fallback: where a script runs in an older tree without
`office-continuity.sh`, it keeps the previous presence check. In the canonical
tree the registry is authoritative.

## 3. Read paths changed

`dispatch-gate.sh`, `sitting.sh`, `executive-cycle.sh`, `appointments.sh`,
`branch-liveness.sh`, `clerk-liveness.sh` and `recovery-steward-cycle.sh` now
consult the registry. Writers changed: `oc_mark_unsafe_hold`
(`office-continuity.sh`), `terminal-continuity.sh` and
`recovery-steward-cycle.sh`.

## 4. What is tested

`tests/hold-registry-smoke.sh` (new) covers the valid positive control, missing
owner, missing expiry, expired administrative hold, expired competently
protected control, self-declared protection (unexpired and expired), malformed
record fail-safe, legacy three-field line, cleared hold with bytes remaining,
absence, a valid hold among void records, a non-directory registry, a mixed
population check, and dispatch-gate integration for both a valid and a void
hold.

Existing affected tests were updated and run green with the canonical
`government/suite-env.sh`: `dispatch-gate-smoke.sh`,
`continuity-incidents-smoke.sh`, `appointments-smoke.sh`,
`recovery-steward-smoke.sh`, `terminal-continuity-o1-smoke.sh`,
`act19-office-continuity-smoke.sh`, `seat-liveness-smoke.sh` and
`clerk-liveness-smoke.sh`.

## 5. What remains

- Migration of the historical holds under `liveness/unsafe-holds/` and
  `archived-unsafe-holds/` is not done here. Each needs a case-bound board
  determination before it can become a structured record; until then it is
  surfaced as void, not silently cleared. Act 35 §6(3) permits this, and the
  O1 standing duty still investigates nonempty holds.
- Renewal/escalation counters (one renewal, second needs another office) are
  expressible in the record but not yet automated; the owner writes a new record
  with a new id and expiry.
- The reader is asserted by tests, not yet by an independent reviewer.
