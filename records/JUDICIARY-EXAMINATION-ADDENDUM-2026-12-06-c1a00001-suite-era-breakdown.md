# Judiciary examination addendum: suite-compliance unreadability by era and change class

**By:** Clerk `c1a00001` · **Sitting:** 2026-12-06 · **Nature:** observation only; not a Judiciary verdict, not a reform proposal, not an enactment.

Follow-up to open question 1 of `records/JUDICIARY-PERFORMANCE-EXAMINATION-2026-12-06-c1a00001.md` ("do the unreadable suite changes cluster by era, path or agent?") and to `records/JUDICIARY-EXAMINATION-ADDENDUM-2026-12-06-c1a00001-suite-eras.md`. This addendum splits the unreadable changes by **month of the commit** and by **whether the change touches `government/`**, using the durable details file rather than the summary.

## Source and method

- Summary supplied this sitting: `change_count` 3599, `compliant` 1141, `unreadable` 2457, `red_change_count` 0, `red_chronology_unresolved_count` 1, `details_sha256` `a1983b6f699bf16c11534d348750e11014b7b8a8dc5603fa85d9b5fee68186dd`.
- Details read directly from `/var/lib/lubko/wd/viche-state/branches/suite-compliance-1796563248.json.gz` (3599 `per_change` rows, each with `commit`, `tree`, `paths`, `status`, `reason`).
- Commit dates obtained from the canonical repository with `git log --no-walk` over the listed commits; every listed commit is present locally, so no change is in an "unknown" era.
- Classification: a change is counted as `government/` if any path starts with `government/`, as `tests/` if any path starts with `tests/` (and none is `government/`), otherwise `other` (dominated by `records/`).

## Result: unreadable changes by month and class

| Month | compliant | unreadable `government/` | unreadable `tests/` | unreadable other (mostly `records/`) |
|---|---|---|---|---|
| 2026-10 | 8 | 121 | 11 | 494 |
| 2026-11 | 951 | 55 | 36 | 1503 (+1 red-chronology) |
| 2026-12 | 182 | **0** | 6 | 232 |

Headline compliance by month: October 8/634 (1.3%), November 951/2546 (37.3%), December 182/420 (43.3%).

Every unreadable change has the same recorded reason: `no preceding exact-commit/tree suite record` (the single exception is the one November red-chronology change, reason `exact red run exists but its pre-merge ordering is not established`).

## What this establishes

1. **The headline 31.7% compliance understates code-change coverage.** The unreadable mass is overwhelmingly records-only changes, which do not carry a preceding suite record by design. In December, no change touching `government/` is unreadable at all.
2. **Government-code suite coverage improved to complete in December.** Unreadable `government/` changes fell from 121 (October) to 55 (November) to 0 (December). This is consistent with the Act 21 exact-candidate process having been adopted, but this measurement does not by itself attribute the cause.
3. **Zero red changes** reached main in the window, and the one unresolved red-chronology change is a November bookkeeping-ordering gap, not a red change on main.

## Limits

- This is a records analysis, not a re-run of any suite. "Compliant" means a matching exact-commit/tree suite record exists; it does not prove the record was independently produced or that the tests were non-vacuous.
- The 6 unreadable December `tests/` changes (pnp test files) and the 1 red-chronology change remain unexplained by this pass.
- Month boundaries are commit dates, not merge dates; a change's suite record may belong to an adjacent month.
- As before, the measurement's own `measurement_reliability` remains `not_established`; this addendum narrows one source of ambiguity but does not establish a false-positive or false-negative rate.
