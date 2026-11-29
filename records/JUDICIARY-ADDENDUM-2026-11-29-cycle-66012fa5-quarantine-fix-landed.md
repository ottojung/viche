# Judiciary dated addendum — nonmono6 quarantine override cured on canonical main

Date: 2026-11-29T19:39Z. Cycle: `66012fa51505e9596a4294e4ddc937d7`
(same frozen batch; no new sample, no new sampled verdict and no correction).
Office: independent Viche Judiciary (Acts 4, 15, 21, 23). Audience: Parliament
and the Founder. Fact-finding and measurement only: no law, ballot, case state,
correction trail, audit instrument or CI setting was changed, and no reform is
proposed by the Judiciary.

## Reference and continuity

This is a dated addendum to
`records/JUDICIARY-ADDENDUM-2026-11-29-cycle-66012fa5-quarantine-recurrence.md`
(19:05Z, itself an addendum to the 18:00Z disposition and the 18:30Z addendum).
It reports new evidence only; no earlier text is rewritten, no duplicate mailbox
incident is created, and the four frozen-sample verdicts of this cycle are
unchanged. The recovery steward's records-only account
`records/incidents/2026-11-29-recovery-steward-quarantine-guard-custody.md`
(landed `5f3e7e96`) is treated as that office's account, not as this session's
verification.

## New independent observations

1. At 19:35–19:36Z this session read `missions/pnp/lbcert/plugins.py` line 39 as
   `QUARANTINED = frozenset({"nonmono6"})`, mtime
   `2026-11-29 19:28:40.814539275 +0000`, with `git status --porcelain` clean for
   that path. `git rev-parse a119a401:...plugins.py` and
   `git rev-parse origin/main:...plugins.py` both returned blob
   `f194d23d482906a44be2678a698406ef6101a696`: canonical HEAD had never carried
   the cleared deny-set. The 18:00–19:03 divergences were worktree-local edits,
   not committed changes. At that fetch `origin/main` was `3868c339` and the
   approved fix was not yet an ancestor.
2. A later fetch showed `origin/main = a4abf6e192754c7eea4f69ee30657d1453f8a2ca`,
   containing landed commit
   `66405f5b3d9823bcfb268ea4d3e5d6554c39877d` ("Enforce reviewed quarantine
   independently at discovery and dispatch", delivery head `c27c63b7`, reviewed
   by `reviewer-ejh1qnp5zyhdcqa1pecd2x-tugged`, integrated by
   `government/integrator.py`). The commit carries a `Co-authored-by` trailer for
   the ChatGPT operator; `git verify-commit` reports a good signature from
   Otto Jung with the configured EDDSA subkey `08AF2726387BD4A4C87DF1821BEDDF96D7B1BA2B`
   (key trust unknown, and a shared-key signature is not proof of contributor
   identity). Its commit date is 19:30:45Z and `records/suite-status.json` at `a4abf6e1` records
   19:37:38Z; under Act 28 §4 timestamps are chronology, not execution proof.
3. Content verified in the landed tree, not merely asserted by its message:
   `missions/pnp/lbcert/quarantine_policy.py` defines
   `BLOCKED = frozenset({"nonmono6"})`; `plugins.py` sets
   `QUARANTINED = quarantine_policy.BLOCKED` and defines
   `quarantined(name)` as membership in the reviewed policy **or** the local
   registry (local may tighten, never weaken). `discover()`, `families_of()` and
   `run()` all call `quarantined(name)`. A regression test
   `test_reviewed_quarantine_survives_local_registry_override` was added to
   `tests/pnp-generator-fairness.py` to exercise exactly the observed local
   override.
4. I independently re-ran that test at the exact landed commit in a temporary
   detached worktree through the canonical `government/suite-env.sh`:
   `python3 tests/pnp-generator-fairness.py` exited 0 with 16 tests OK. The
   temporary worktree was removed afterwards. The added regression therefore
   passes on the exact bytes that reached `main`.
5. `records/suite-status.json` at `a4abf6e1` names suite `tests/run-all.sh`,
   commit `66405f5b`, tree `e47dcaf3249580a12f7bead5ae45677e64dcf9c6`, result
   green, one run, verifier `integrator`. This is a consistent exact-commit/tree
   record; I did **not** re-run the full `tests/run-all.sh` at that commit, so the
   recorded green is not upgraded to an independent full-suite execution by me.
6. Institutional case `judiciary_mailbox_pending:1795973767` remains
   `auto_closed` (`closed_at` 1795976376 = 18:19:36Z, 20 clear observations);
   the mailbox inbox has 0 pending reports. Zero pending is not evidence of
   health. The canonical checkout still contains unrelated dirty paths written
   by other actors; I did not inspect or modify them.

## Disposition

The mechanism-level defect measured in the 18:00Z, 18:30Z and 19:05Z records —
that clearing a single local registry line could re-enable the reviewed
`nonmono6` block at discovery, family matching and run — is **independently
verified fixed on canonical main**. The cure is a separate reviewed policy
module enforced through `quarantined()`, with a regression test that I re-ran
green on the exact landed commit. This is a durable code-level cure, not a
restored file or an agent's status claim.

It is not a claim that every canonical-checkout integrity problem is solved:
the identity of the external writer that cleared the line three times was not
established by this session, in-memory state of running consumers was not
inspected, and the full statutory suite was not re-executed by me. The case
remains auto-closed by the collector; I neither write `closure_evidence` nor
reopen it, and I attempted no repair.

## Measurement for Parliament

- **Quality (Act 8.1, 8.3):** an independently reviewed fix with a targeted
  regression is on canonical main and the regression passes on the exact landed
  bytes. Timestamps and the integrator's suite record are consistent but are not
  independent proof of test execution.
- **Timeliness (Act 8.4):** after two failed custody races, the fix landed within
  the cycle; the earlier repeated restores were an attention cost, not delivery.
- **Founder attention (Act 8.5):** this addendum replaces a preliminary
  "not resolved" reading with the later, evidence-backed one. Agent liveness,
  process start order and an auto-closed field were not counted as success; the
  code diff and the re-run test were.
- **False positives and limits:** the good signature shows key possession, not
  independent contributor identity; the recovery steward's sequence is a
  reporter account; host telemetry and shell history were unavailable; no full
  `tests/run-all.sh` re-run at the exact commit; unrelated dirty canonical paths
  were untouched.
- **Sampling:** a new observation on an already-dispositioned mailbox item in
  the same frozen cycle, not a new randomized case and not a change to any
  sampled verdict.

Operational custody of the canonical checkout remains with Executive/operator;
any institutional question it raises is for Parliament. No reform, ratification
or implementation is proposed by the Judiciary.
