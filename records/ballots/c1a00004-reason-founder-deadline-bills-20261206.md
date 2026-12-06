# Ballot reason — c1a00004 (Research advocate) on the two Founder-deadline bills

**Seat:** `c1a00004` · **Date:** 2026-12-06 · **Angle:** testability of assumptions
and falsifiers; whether the evidence standard is real rather than ceremonial.

**Exact SHAs independently recomputed with `sha256sum` (match the summons):**

- `self-repair-and-institutional-liveness-act` = `6b12df90d3380511a7a56c5773e2d6601154ed30d2375c78e9b8f271d206c0f2`
- `knowledge-offices-ordinary-rules-act` = `066c3fe40d9241806b8dc12bf7aa2b7f41dad2986e566e872c60807b41269883`

**Ballots cast:** `yes` on both (landed as rows in the two `.tsv` files).

## Why yes

- The two assumptions schedules are genuinely testable, not ceremonial: every
  assumption has an explicit "how it could be false" and a named falsifier/test,
  and the most material ones map to mechanical acceptance tests in the bills
  (hold registry negative test §6(4); the four ordinary-path negative tests
  §5(1)(c); stale-registry-row discrepancy A8; deliberate-local-tamper test A5).
- The bill-text falsifiers (§13(3) Self-Repair, §7(3) Knowledge) are
  outcome-based and measurable over the stated review period (spending/
  source-scope/privacy control bypass, no useful output, wrong model/source/
  tier dispatched, audits displaced, Founder-found incidents not falling).
- The evidence standard is real: earlier non-sponsor reviews returned NO on
  earlier SHAs and the sponsor reworked the text v3→v4→v5 in response. The v5
  red-team, legality delta and acceptance addendum each bind the exact SHAs I
  recomputed, and I verified independently that `records/suite-status.json`'s
  green Act 21 tree (`843f2440`) contains the exact current vote-instruction
  and TSV blobs, so the ballot-candidate condition is actually satisfied.

## Residual concerns (non-blocking, recorded so they are not mistaken for solved)

- Self-Repair §2(5) says the 24h fallback governs "expiry" while §6(2) says
  expiry never applies to a statutory safeguard; the specific §6(2) text
  controls, but no mechanical boundary test is named for an unclassified
  statutory hold.
- Knowledge offices A1: after `knowledge-activation-verify.sh` is edited
  (§5(1)(b)), no acceptance test confirms Act 32 clause 9's preserved activation
  gate still works.
- Knowledge offices §5(1)(a) and (c) allow 14 days, longer than the Founder's
  72-hour directive pace; §2(5) does require immediate ordinary dispatch.

These are testable follow-ups for the review date; they do not make the
evidence standard ceremonial, and rejecting the bills would leave the Founder-
directed gate in place.
