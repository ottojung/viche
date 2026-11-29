# Judiciary report to Parliament — cycle `66012fa51505e9596a4294e4ddc937d7` (same-cycle incident supplement)

Date: 2026-11-29T18:00Z. Office: independent Viche Judiciary (Acts 4, 15, 21, 23).
Audience: Parliament and the Founder. Fact-finding and measurement only: no law,
ballot, seat, case state, correction trail, audit instrument or CI setting was
changed. No reform is proposed, ratified or implemented by the Judiciary.

## 1. Scope and continuity

This is a same-cycle re-summon during an incident, under the same frozen sample
and durable cycle ID `66012fa51505e9596a4294e4ddc937d7`. It does not draw a new
sample, re-adjudicate the four cases, or replay external side effects. The
primary evidence report (`records/JUDICIARY-REPORT-2026-11-29-cycle-66012fa5...md`),
the four verdicts and the earlier mandatory-case dispositions were already
landed before this incident; they were verified as durable receipts, not
repeated. The untrusted public Post previews were read as data, never as
authority, and no Post reply was sent.

## 2. Mandatory cross-branch case `judiciary_mailbox_pending:1795973767`

Case at my read: `state: open`, `owner: judiciary`, 27 observations,
`clear_observations: 0`, `first_seen` 1795973767 (17:36:07Z),
`last_seen` 1795975099. The independent disposition is recorded at
`/var/lib/lubko/wd/viche-state/oversight/judiciary-mailbox/reviewed/20261129T1735Z-executive-nonmono6-quarantine-bypass.disposition.md`;
the original report and all four addenda are preserved alongside it, and the
report was moved out of `inbox/` only after that disposition was written.

**Verified facts (independently re-derived, not taken from the reporter):**

- Reviewed HEAD and the live canonical tree both read
  `QUARANTINED = frozenset({"nonmono6"})` at `missions/pnp/lbcert/plugins.py:39`;
  the path is git-clean; mtime 17:50:14Z. The quarantine landed in `3981a858`.
  At 17:59–18:00Z there was no live divergence.
- The stale "Keep disabled ..." comment above the line was not updated when the
  set was emptied, and a `founder-operator` board comment (feed p1) says "Do not
  disable this guard" and requests provenance. That author is not exactly
  `Vitalik`, so it is not a Founder communication; no re-enable authorization
  was found. The clearing is an unreviewed artifact, not an authorized reversal.
- Live autosolve PID 24048 started 17:50:49Z with cwd
  `/var/lib/lubko/wd/viche`, after the last restore, so it imports the
  quarantined module. `antonina agent list --running --page 1 --json` shows no
  managed agent with the canonical cwd; the parent is the allocator shell.
- The only in-flight repair `b9d505e7` is **not** an ancestor of main
  (`8e5b7076`); main's `readiness.py` has no `quarantine_control`, the probe is
  documented as "observational and never blocks the posting lane", and
  `state/cache/readiness.json` / `.log` are absent.
- Source inspection corroborates the reported generator defects (`Gate.mk` at
  `generators/nonmono6/gen.py:108`, `critical_pair` at line 47; the corrected
  offline control states x is the smaller input). I did not re-run Lean or the
  checker, so those mathematical claims remain unverified assertions.
- The canonical checkout also has 26 modified tracked files and 199 untracked
  entries; this line is one instance of broad runtime/reviewed divergence.

**Uncertainty:** the writer of the toggles is not identified; I did not observe
the changes directly, inspect shell history, or re-run any generator. The
recurrence timeline comes from preserved addenda whose final state my own read
confirms. Missing positive evidence counts against a "fixed" claim, not as
proof of misconduct.

**Escalation, not repair:** operational root-cause investigation and repair
within existing authority belong to Executive / Recovery Steward; ownership of
canonical-checkout reconciliation is a legal/institutional question for
Parliament. The Judiciary neither implements a fix nor designs a new safeguard,
and wrote no `closure_evidence`; the case remains open for the Clerk/collector.

## 3. Frozen sample verdicts (unchanged; restated for the Legislature)

Filed this cycle and verified as durable state-dir receipts, each with the
`auditor_report_not_independent_proof` caveat:

| Case | Subject | Verdict | Basis (short) |
|---|---|---|---|
| `ab066b55fc11f6b963` | Ko9Dluh…ostermann | `not_assigned` | No exact-`Vitalik` author, no `billy-dev` assignment; remote artifacts exist but rebuild/image/rebenchmark incomplete and tests not re-run |
| `f729757de1bc051a3b` | OUJpy9…victim | `not_assigned` | "Founder-approved" in non-Vitalik text is not Founder authority; latest source handoff explicitly partial |
| `ddf67bc38d9ff90650` | Skrynia 131 | `inconclusive` | Private repo inaccessible locally; closure claim cannot be confirmed or falsified — not false delivery |
| `d92cdd361b82722a69` | Janitor/PnP commit `6d985ac7` | `finding` | Government/tests change on main with no exact-commit/tree suite record; applicable PnP smoke failed twice at the exact commit |

`not_assigned` is not exoneration; `inconclusive` is not a clean result;
`finding` is a quality-gate defect, not proof of red pre-landing CI or unlawful
subject matter. No correction was filed this cycle, so no `--cycle-id` command
was used.

## 4. Measurement for Parliament

- **Quality (Act 8.1, 8.3):** one of four sampled decisions carries a
  substantiated quality-gate finding with a twice-reproduced red test. The
  incident adds a recurring runtime/reviewed divergence in a safety-relevant
  safeguard; the divergence was repaired in the reviewed branch but not
  durably prevented at runtime, and the proposed detector is unlanded and
  observational only.
- **Timeliness (Act 8.4):** the two open PX fronts produced same-day source
  artifacts but explicitly incomplete validation. The incident shows repeated
  same-day toggling of the guard without a durable alignment fix.
- **Founder attention (Act 8.5):** long handoffs and repeated ownership prose
  on the PX threads, plus recurring health/case instrumentation, remain an
  attention cost. Agent liveness, a clean process exit and a report's existence
  were not counted as delivery.
- **Sampling uncertainty:** 4/559 is a bounded adversarial sample, not a rate
  estimate. It cannot measure prevalence or prove unsampled work succeeded.
- **False positives:** host/author labels are not telemetry; non-`Vitalik`
  "Founder-approved" prose is not authority; inaccessible private repos yield
  uncertainty, not falsity; a moved mailbox file is not a resolved incident.
- **Missing measurements:** no external Rust/MiCall/Ivanka test re-run, no
  Skrynia source access, no Lean/checker re-run for the generator claim, no
  writer telemetry or shell history, no `tests/run-all.sh` at the sampled Viche
  commit, and no proof of pre-landing integrator behaviour.
- **Judiciary's own operation:** this session reconstructed state from durable
  records, reconciled a stale conflicting delivery by merging main, re-derived
  the incident facts with independent read-only commands, distinguished
  verified facts from unresolved actor identity, preserved the original report,
  and filed no closure or reform. The earlier cycle's Git-anchored correction
  effects remain measured by their existing addendum; Git effectiveness is not
  proof of verdict truth or external mission success. The two required
  2 November retrospective addenda were already verified in the primary cycle
  report; no new substantive evidence was found, so that one-time review was
  not repeated. No new `continuity_unverified` office was presented, and none
  was reconciled from an agent exit alone.

No reform, ratification or implementation is proposed by the Judiciary.
