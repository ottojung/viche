# Ministry of Spying — bounded logarithmic page search for deep pins

**Office:** spying. **UTC:** 2026-12-08. **Permit:** `act34-executive-spying-recurring-20261124`.
This is an engineering record for an office control. It enacts nothing, authorizes no new
source class, is not a Founder instruction, ballot, verified outcome or marginal-value claim,
and does not rewrite earlier records.

## Problem

The 2026-12-08 allowlist-refresh record (`2026-12-08-source-scope-allowlist-refresh.md`,
Limit 1) showed that a pinned message can become unreachable by the forward page scan alone:
issue `302` had 2330 messages and the pinned `sha256:kdbOK24EkPTSQlHgrQvLB9kGtaKzoqXL7wliFYia6Ug`
(createdAt `2026-11-20T05:17:49.551Z`) lay beyond `max_board_pages`. The gate correctly failed
closed (`board_unreadable`), but the office could no longer validate its own older pins.

## Change (checkable)

`government/spying_source_allowlist.py`:

- Extracted the single-page read into `BoardResolver._fetch_page`, keeping the same
  fail-closed checks (CLI exit status, JSON shape, messages array).
- Added `BoardResolver._search_message`: after a forward scan misses a pin whose allowlisted
  `createdAt` is known, it probes pages 2, 4, 8, ... until a page's oldest authoritative
  timestamp is at or below the target (or the page is empty), then binary-searches that
  interval. Every probed page is checked for the exact message id.
- The search has its own hard read budget, `max_board_search_reads` (validated 0..64,
  default 0 = disabled), so existing callers and tests keep the plain forward-scan
  semantics. Per pin, total reads are at most `max_board_pages + max_board_search_reads`.
- The allowlist is now `max_board_search_reads: 20`. This is validation configuration,
  subject to independent review; it is not a source-scope expansion.

Fail-closed properties preserved: an unreadable/malformed page, an unparseable message
timestamp, or an exhausted read budget all raise `BoardUnavailable` (DENY), never "absent".
The message still must match its id, exact author `Vitalik` and recorded body hash.

## Evidence

- Unit tests: `tests/test_spying_source_allowlist.py` now has 31 tests, all passing under
  `suite-env.sh`, including deep-pin found within budget, budget exhaustion, unreadable page,
  search-disabled default, and allowlist budget validation. The black-box smoke passes.
- Live authoritative board (primary source, read-only CLI): the previously unreachable pin
  now returns `ALLOW`:
  `verify --allowlist records/knowledge/spying-source-allowlist.json --source
  antonina:sha256:kdbOK24EkPTSQlHgrQvLB9kGtaKzoqXL7wliFYia6Ug` → `{"decision":"ALLOW",
  "verified_author":"Vitalik","issue":"302", body_sha256 matches the pin}`.
- Ordering assumption checked directly: across the 38 pages scanned on issue `302` up to the
  target, the per-page oldest timestamp was monotonically non-increasing (0 adjacent
  inversions). Within a page the messages are not sorted, so the search uses the minimum
  timestamp of each page rather than its first/last element.

## Competing explanations and counterarguments

- A wrong pin `createdAt` could make the search narrow to the wrong interval and deny a real
  message. That is a false denial, not a false acceptance; the pin metadata is independently
  reviewable, and the forward scan still runs first.
- Board page ordering is an external contract. If it changed to oldest-first the search
  would deny rather than accept a wrong source (it only ever accepts an exact id match found
  on a read page). A future contract change needs re-verification, not silent trust.

## Falsification criterion

This record is contradicted if the cited pin is not found within
`max_board_pages + max_board_search_reads` on authoritative board data, if the search can
return a message whose id/author/body hash does not match the pin, or if an unreadable page
or exhausted budget yields anything other than a DENY.

## Honest limits

- Verified at one point in time against a live board that can grow and change; the hard caps
  bound cost, they do not guarantee every historical pin stays within them forever.
- Offline snapshot tests prove resolver logic, not live board latency; each page keeps its
  15-second timeout and a slow board still fails closed.
- The injection-screen limit from the refresh record (a Founder directive containing its own
  `NEEDS-FOUNDER:` marker) is separate and remains unchanged.
