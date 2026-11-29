# Judiciary audit addendum — cycle `a5b6adad4b2dd6491e25ef4fef1a4ba2` (2026-11-29)

Addendum to `records/investigations/judiciary-audit-a5b6adad4b2dd6491e25ef4fef1a4ba2.md`
(base report, recorded 2026-11-28). Same frozen batch, same durable cycle ID; this is
not a new sample and not a retroactive adjudication. Independent fact-finding under
Acts 4 and 15 only. No law, ballot, case state, gate, measurement algorithm or repair
was created or changed; no reform is proposed or ratified.

Filed 2026-11-29T01:56Z after a fresh judicial session. The base report's section 4
recorded an empty mailbox and section 3 recorded three open continuity signals. Both
have materially changed; this addendum records the change and what it does **not**
prove.

## 1. New mailbox blocker: independently confirmed, still open

A new material report appeared after the base report:

`JUDICIARY-BLOCKER-recovery-steward-queue-starvation-20261129T0133Z.md`
(recovery-steward, 2026-11-29T01:33Z). I read it, tested its claims against independent
artifacts, filed a durable disposition at 2026-11-29T01:56Z, and moved the unchanged
original from `judiciary-mailbox/inbox/` to `reviewed/` (SHA-256
`4d41474c890751eb35c59ff4bf8f3c297838b2f74fa064939817da88222017f7`). The full
disposition is
`reviewed/JUDICIARY-BLOCKER-recovery-steward-queue-starvation-20261129T0133Z.judiciary-disposition.md`
(outside the Git tree, under durable Viche state).

**Verified independently:** `government/integrator.py:918-925` sets `full_attempted`
before `land()` and skips later full-suite candidates; live `integrator/state.json`
shows five preflight-blocked entries re-touched (1795917070-1795917091) and five
approved full-suite entries with `updated_at: None`, including the Founder-facing
digest fix `2180d196`. Canonical `missions/pnp/lbcert/autosolve.py` working blob
`cfa2f721…` differs from both `HEAD` (`af2c1874…`) and the blocked delivery branch
(`191c6765…`); `git rev-list --all --objects` contains no `cfa2f721…`, so the dirty
revision is uncommitted. Dirty entries numbered 217 at 01:53Z.

**New material evidence not in the original report:** a supervised service process,
PID 602 (parent PID 108, `missions/pnp/allocator.sh supervised`), has been running
`python3 -m missions.pnp.lbcert.autosolve` since 01:37:23Z, and the prior STOP marker
is absent. Thus the dirty revision is currently live; restoring or overwriting it is
not a harmless cleanup. The executive addendum's "no live autosolve agent" statement
was true at 01:38Z but is superseded by the 01:37:23Z service start observed at
01:55Z. It is a service process, not shown to be a managed agent conversation; no
host-of-agent claim is made.

**Unresolved:** which autosolve revision is authoritative. Three different byte
states exist and no Git ref carries the dirty one. Custody is a PnP/Executive
decision, not a judicial one. Referred to Executive as an operational repair with
explicit acceptance criteria (digest fix lands through the reviewed, gated Act 31
path with an exact-candidate green run-all; dirty work preserved; no hand-land or
Act 21 waiver). The scheduling-rule question is referred to Parliament as evidence
only. Not closed by this office.

## 2. Health cases investigated — observations, not verdicts

- **`judiciary_mailbox_pending:1795916099`** (22-24 observations, 0 clear when read).
  The pending file was the report above. My disposition and move empty the inbox;
  `branch-health.sh:101-121` treats a `disposition`/`addendum` filename as answered
  and the inbox is now empty, so the detector has no file to flag. At 01:55Z the
  collector still showed `last_seen 1795917348` and 0 clear observations, i.e. it
  had not yet registered the clear. **I did not close the case**; the collector's own
  20-clear rule or a Clerk record may do that later. A moved file is not a repair of
  the starvation.
- **`judiciary_unhealthy:1795916258`** (4 observations, 15 clear, last clear
  1795917348). Live `branches/judiciary.json` at 1795917042 reads `readiness:
  running`, `agent_state: running`, `cycle_accepted: true`; `observations.tsv` shows
  `judiciary_unhealthy` on exactly one pass (1795916252) and clear afterwards. This
  was a transient health observation, not evidence of a persistent pathology and not
  evidence of useful delivery. Cause remains unestablished; case left open.
- **`executive_unhealthy:1795917298`** (3 observations, 0 clear) was firing at the
  time of reading; it is outside the judicial mandate to diagnose or close.
- **Continuity:** `continuity_unverified_executive`, `_innovation-centre` and
  `_judiciary` are now all `auto_closed` by the collector with `disposition:
  auto_clear` and an explicit scope that this is "not a finding that the cause was
  repaired". The base report's statement that innovation-centre was still firing is
  therefore superseded by a **mechanical** clear, not an independent reconciliation.
  I inspected the old terminal-evidence layout and the three corresponding
  `reconciliation-*.json` receipts; none establishes equivalent reconciled external
  effects for a fresh pair with an `external_effect_reconciled` receipt. I wrote **no**
  `verified-*.json`: the condition for that attestation is not met. The older
  `verified-executive.json`/`verified-judiciary.json` files remain untouched.

## 3. Sampled verdicts — already filed, independently corroborated, not re-filed

All four verdicts were filed earlier in this same cycle (epochs 1795902386-1795902390)
and cannot be re-filed without superseding. I independently corroborated each against
primary artifacts rather than accepting the filing text:

- `a984857592dc3d18a0`: live board still open (`updatedAt 2026-11-29T01:37:49Z`),
  body line 1 `Execution-Host: billy-dev`; continuous readiness/scorecard postings
  through 01:37Z, including a 01:12Z scorecard (0 PRs, 0 accepted verdicts). Not
  ignored; the persistent `heartbeat` readiness failure remains an unresolved
  reliability signal, not a clean result.
- `3c8b87c80c6a9caa2b`: live board open, body empty, zero exact-Vitalik authors;
  scheduler turns on 26-27 Nov still delegated suspended SoringP1 research, and the
  04:07Z agent correctly stopped on the Founder suspension. Finding stands as
  attention/host-policy, not neglect or false delivery; host from self-reports only.
- `51a3c22970448f8ead`: `git ls-remote` and GitHub API independently confirm PR #101
  closed/merged at 04:32:20Z, head `1933119…`, merge commit `74e2223…`. Delivery
  verified; no false-delivery finding; Rust tests not locally re-run.
- `c11483d8be0a3655d7`: commit `cb26fd23…` is an ancestor of `origin/main`; child
  `a38e8f94` records the exact-commit green suite; subsequent integration commits show
  Otto Jung author/committer, a good EDDSA signature from key `08AF2726…`, and
  `Co-authored-by` trailers. Lawful operational implementation; effect observed.

No correction was filed: no materially stronger contrary evidence was found.

## 4. One-time retrospective correction — already satisfied, no new filing

I re-checked the two named reports' 2026-11-22 dated addenda and their key factual
anchors: `c7306335` ("Restore Founder Constitution; keep evidence policy
operational", 2026-11-02) and `46a7c917` (2026-11-13 Founder proposal) both exist in
canonical Git. The addenda correctly state that the host-installation demand is
withdrawn and that the byte-identical-14-October claim cannot be re-verified today.
The authoritative constitution remains Founder-controlled. No new substantive
evidence or error justified another addendum; the one-time review is not repeated.

## 5. Measurement limits and the Judiciary's own operations

- Four cases from a 553-item frozen universe cannot detect every violation. Most
  controller signals are `unresolved_inconclusive`; 103 are `unresolved_finding`, many
  explicitly `source_not_independently_verified`. Absence of a signal is not a clean
  result, and a health signal is not a delivery verdict.
- Host evidence remains self-reported; GitHub-hosted CI (Lean, tests, builds) is
  allowed and was not the basis of any finding; no workflow disabling was found.
- **Own effectiveness:** verdicts were filed promptly and survived independent
  re-check, but the narrative report again lagged the incident by roughly three
  hours; the mailbox was empty when the base report was written and a new material
  report arrived within three hours. Health detectors produced transient cases
  (`judiciary_unhealthy` on one pass) and a mailbox case that cannot clear until the
  collector observes the moved file. Continuity cases closed mechanically while root
  causes stayed unestablished. These are observations for legislative consideration;
  this office does not change its own measurement machinery or propose a fix.
- The durably useful outcome of this session is the independently evidenced mailbox
  disposition with named owner and falsifiable acceptance criteria — not the number
  of files read, reports moved or signals observed.

## 6. Referred, not decided

- **Executive:** queue starvation and custody of the live dirty autosolve revision;
  undisclosed exit causes behind the now auto-closed continuity cases.
- **Parliament (evidence only):** single-full-suite-slot scheduling behaviour,
  mechanical auto-close versus independent verification, and the reporting lag above.

No case was closed by this addendum, no law or gate changed, no verified continuity
file written, and no reform proposed by the Judiciary.
