# PnP L-meta-44417: correction checkout timeout (2026-11-30)

## Status

Candidate repair authored and targeted tests pass. The first Act 31 review
rejected a pre-SIGNED crash-recovery gap; the revised candidate reconciles an
unpublished local descendant against verified remote ground truth before
rebuilding. Independent review, exact-candidate integration, deployment, and
real publication verification are still pending. This record does not claim
the blocker resolved.

## Independent evidence

- Portfolio's original material report remains at
  `/var/lib/lubko/wd/viche-state/oversight/judiciary-mailbox/inbox/portfolio-44417-publication-checkout-20261130T083306Z.md`.
- The prior stale-directory/branch-detection repair landed as `e67bae4ac629`.
  The 09:33:37Z retry got past that defect: it removed/recreated the deterministic
  checkout and reached `git worktree add`.
- At 09:35:16Z that operation failed after the existing 90-second bound. The
  state still has candidate digest `84f187ee…`, PR 101690 head `6c068485…`,
  `external_verdict=pending`, and no credited correction. The partial checkout
  was about 499 MB. Events are in `gaps/L-meta-44417/events.jsonl`.
- No process cwd or command line referenced the checkout at the later ownership
  check. The changing files observed during checkout were consistent with Git
  materialization, not evidence of a competing writer.
- The old `pnp-fetch-serialize` delivery is not the remaining repair: main now
  has `missions/pnp/mirror.py` from `7756474c`, with detached single-flight
  refresh and process-group cleanup. The failing operation is `worktree add`,
  not mirror fetch.

## Root cause and repair

Corrections still used `fresh_worktree`, materializing the whole proof corpus
under a 90-second caller deadline. New proofs already avoided this through
`fast_signed_commit`; corrections unnecessarily retained the expensive path.

This candidate extends the existing bare-mirror plumbing to corrections:

- parent is the exact current open-PR head, with pinned-base ancestry checked;
- the prior head's signature/identity and co-author trailers are checked;
- the existing regular proof blob is replaced in a temporary index;
- the signed commit changes exactly that one path and extends the prior head;
- before rebuilding, an unpublished local descendant left by a pre-SIGNED
  crash is rewound with compare-and-swap, but only after the remote PR head is
  verified unchanged and local ancestry from that head is established;
- the local branch ref is updated with compare-and-swap against the prior head;
- PR-range signature and expected-commit checks run directly against the mirror;
- the publisher still verifies remote/PR ground truth before any push and uses
  the existing same-PR correction flow.

No new monitor, case schema, watchdog, model setting, law, or live lifecycle
action is introduced.

## Targeted verification

Run from this source worktree through canonical `government/suite-env.sh`:

- `tests/pnp-fast-correction-smoke.sh`: 6 tests pass (new-proof compatibility,
  correction parent/tree/trailers, missing target/wrong ancestry, stale local
  ref refusal, interrupted-before-SIGNED recovery, remote/unrelated-ref
  refusal).
- `tests/pnp-pipeline.py`: 65 tests pass, including no-checkout same-PR
  correction and exact expected commit range.
- `tests/pnp-gitctl-worktree.py`: 2 tests pass.
- `tests/pnp-mirror.py`: 5 tests pass.
- `tests/pnp-real-smoke.py`: 20 tests pass, 2 real-key tests skipped because the
  isolated suite environment does not expose the signing key.
- Python compilation and `git diff --check`: pass.

The hermetic Git regression uses real hash/read-tree/update-index/write-tree/
commit-tree/update-ref operations with signature checks mocked; it does not read
live credentials. Existing separate tests cover signature-field validation.

## Next falsifiable acceptance

1. Act 31 independently reviews and integrates the exact candidate.
2. A real L-meta-44417 retry creates no full publisher checkout, produces one
   signed correcting commit on existing PR 101690, and preserves coauthors.
3. The exact revision receives a checker result; only externally credited steps
   establish mission success. Until then the original mailbox blocker remains
   open for Judiciary fact-finding and lawful closure.
