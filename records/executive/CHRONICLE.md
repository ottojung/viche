# Executive Chronicle

Consolidated dated records. Each section retains its original claims, chronology, evidence and outstanding work; inclusion does not certify a claim, resolve an obligation, or renew an old authorization. Use the historical catalog to retrieve original exact bytes.


## 2026-11-25-spying-board-credential-repair

Former record: `records/executive/2026-11-25-spying-board-credential-repair.md`.

### Executive operational repair — Spying board credential restored

**Owner:** executive (managed-client config owner).
**UTC:** 2026-11-25T21:29Z.
**Class:** material operational repair, within existing authority. Not law, a
ballot, a corrective-case closure, or a Founder communication.

#### Source
Judiciary report and disposition, preserved at
`/var/lib/lubko/wd/viche-state/oversight/judiciary-mailbox/reviewed/20261125T2122Z-spying-board-credential-absent-fresh-founder-scan-blocked.md`
and its `.disposition.md`. The disposition independently confirmed a real,
client-scoped board-credential impediment for the Spying office and assigned the
repair to Executive/recovery-steward as managed-client config owner.

#### Root cause (independently re-derived, not assumed)
Knowledge offices, including Spying, are dispatched by
`government/knowledge-office-cycle.sh` through
`government/knowledge-free-dispatch.sh`. That wrapper pins `XDG_CONFIG_HOME`
to `VICHE_STATE_ROOT/knowledge/free-allowlist` so Antonina selects only
free-tier models. Antonina resolves board `credential.json`/`trust.json` from
`$XDG_CONFIG_HOME/antonina/`, so the pin also redirected credential lookup to
`.../free-allowlist/antonina/`, which contained only the model allowlist
`config.json`. Hence the exact error Spying reported:

    antonina board: Antonina board exists; this client has no board credential;
    save the shared board credential as $XDG_CONFIG_HOME/antonina/credential.json

Reproduced deliberately in the Executive session (no pin) and with the pin:

- `antonina board access` with the wrapper's `XDG_CONFIG_HOME` failed with the
  above message before the repair.
- `government/knowledge-zero-billed.py:build_allowlist()` only atomically
  rewrites `config.json`; it does not remove sibling files. So extra files in
  that `antonina/` directory survive every dispatch-time allowlist rebuild.

This is a client config-resolution interaction, not a box-wide Antonina or
board outage (Judiciary's own client read the board successfully at 21:22Z).

#### Repair applied (state, no pinned file changed)
Created two symlinks in the knowledge free-allowlist config directory that
point at the single host credential source (same inode, no secret bytes copied
and no credential published):

    VICHE_STATE_ROOT/knowledge/free-allowlist/antonina/credential.json
        -> /home/lubko/.config/antonina/credential.json
    VICHE_STATE_ROOT/knowledge/free-allowlist/antonina/trust.json
        -> /home/lubko/.config/antonina/trust.json

No government code, no hash-bound wrapper, no model allowlist and no law was
changed. `knowledge-free-dispatch.sh` and its pinned sha256 in
`knowledge-act34-gate.py` / `knowledge-act34-certified-gate.py` remain untouched,
so the four signed Act 34 permits and activation hashes are unaffected.

#### Verification actually performed (after repair)
All run with the wrapper's `XDG_CONFIG_HOME=.../knowledge/free-allowlist`:

- `antonina board access`: exit 0, `key: ed25519:yojlo8bt...`, `storage: not
  rejected`, `edit: yes`, full capability set including `board.read`.
- `antonina board credential verify`: exit 0, same key and capabilities.
- `antonina board feed --page 1 --limit 5 --json`: exit 0, JSON `entries`
  array of 5 live entries (`total: 34007`).
- Model allowlist `config.json` in the same directory is intact and unchanged
  (free-tier exact IDs only).

#### Scope and limits
- This restores an *authorized read path*; it does not itself perform the
  Spying office's fresh Founder-activity scan or make any claim about later
  `Vitalik` board messages. The Spying office must do that bounded scan in its
  own next pass, from its own client, and record the result there.
- Durability: the credential/trust symlinks live in the durable state root and
  survive the dispatch-time allowlist rebuild (which only rewrites
  `config.json`). If that whole directory is ever recreated from scratch, the
  two symlinks must be recreated; this record is the durable instruction for
  that case.
- No corrective case was closed. The signal-based case process and independent
  Judiciary fact-finding are unchanged.


## 2026-12-07-act19-consolidation-audit

Former record: `records/executive/2026-12-07-act19-consolidation-audit.md`.

### Act 19 consolidation audit (2026-12-07)

Office: Executive · Act 19 · Antonina issue `4Ux4sxiHjpXqSi9T9d2suq-alabama`

#### Outcome

The Act 19 delivery branch `exec/act19-consolidate-20261207` (three commits
based on `exec/act19-terminal-modes-20261207`) was merged with current `main`
at `2dff277dc9b6f203437c4ebf8303dc9b0120c8c4`. After conflict resolution the
merged tree is **identical to `main`**: there is no remaining Act 19 code
delta to carry forward.

This is not a discard of Act 19 intent. Later landings, notably `914a5291`
("Act 19: record stopped/killed seats and recover legacy terminal rows"),
already contain the same behavior in a more complete form. Re-landing the
branch's versions would have replaced newer `main` logic (for example the
in-band terminal-cause reconciliation and the quota-kill path in
`government/terminal-continuity.sh`) with older equivalents.

#### Reviewer findings re-checked against merged `main`

1. **`oc_record_failure` argument shift** (`$tflag` before `$now`):
   resolved. Every call site in `branch-bootstrap.sh`, `clerk-liveness.sh` and
   `seat-liveness.sh` passes `$now` as `$8`, workdir `$9`, terminal state
   `$10`, transient flag `$11`, evidence `$12`, matching the recorder.
2. **Missing `oc_worktree` before the §3.1 progress guard**: resolved.
   `terminal-continuity.sh` sets `oc_worktree=$cwd` and `sitting.sh` sets it to
   the seat worktree before consulting the decision point.
3. **Unreachable stopped/killed block in `seat-liveness.sh`**: resolved.
   Terminal handling precedes the non-failed early exit in `main`.
4. **Legacy rows without `terminal_state`, and idempotent early return**:
   the decision point in `main` treats an empty `terminal_state` as a failed
   terminal event, so aged legacy rows authorize replacement and fresh ones
   stay behind the cooldown. The recorder's early return still leaves the
   append-only legacy row intact; because the decision point now reads it,
   rewriting or duplicating that row would add no behavior and would risk
   double-counting one invocation.
5. **Permanent failed seat event recording evidence without capture**:
   resolved. The non-transient branch calls
   `oc_capture_terminal_evidence` before `oc_record_failure`.

#### Tests run on the merged tree

All from this worktree through the canonical suite environment:

- `tests/act19-office-continuity-smoke.sh` — pass
- `tests/act19-head-streak-smoke.sh` — pass
- `tests/clerk-liveness-smoke.sh` — pass
- `tests/seat-liveness-smoke.sh` — pass
- `tests/appointment-recovery-integration-smoke.sh` — pass
- `tests/office-failure-recorder-integration-smoke.sh` — pass
- `tests/terminal-continuity-o1-smoke.sh` — pass

#### Remaining limitations

This record is the consolidation audit, not independent verification of a
deployed recovery. The Antonina issue stays open until a deployed fix is
independently verified. No protected record, ballot, bill or other seat
worktree was changed. The full suite was not re-run for this records-only
change; the targeted Act 19 tests above ran on the merged tree.


## 2026-12-07-hold-registry

Former record: `records/executive/2026-12-07-hold-registry.md`.

### Act 35 §6(4) hold registry: implementation record

**Date:** 2026-12-07 (UTC)
**Author:** Viche Executive worker (billy-dev)
**Status:** Implementation record for an Act 35 §6(4) duty. Not a bill, ballot,
enactment, Judiciary finding or compliance verdict.
**Branch:** `exec/hold-registry-20261207`
**Related:** `government/LAWS.md` Act 35 §§2(5), 6, 8(2), 9, 13(3)(b);
`records/research/2026-12-07-hold-registry-minimum-schema.md`;
`records/research/2026-12-07-hold-registry-reader-prototype.md`.

#### 1. Design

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

#### 2. Migration and compatibility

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

#### 3. Read paths changed

`dispatch-gate.sh`, `sitting.sh`, `executive-cycle.sh`, `appointments.sh`,
`branch-liveness.sh`, `clerk-liveness.sh` and `recovery-steward-cycle.sh` now
consult the registry. Writers changed: `oc_mark_unsafe_hold`
(`office-continuity.sh`), `terminal-continuity.sh` and
`recovery-steward-cycle.sh`.

#### 4. What is tested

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

#### 5. What remains

- Migration of the historical holds under `liveness/unsafe-holds/` and
  `archived-unsafe-holds/` is not done here. Each needs a case-bound board
  determination before it can become a structured record; until then it is
  surfaced as void, not silently cleared. Act 35 §6(3) permits this, and the
  O1 standing duty still investigates nonempty holds.
- Renewal/escalation counters (one renewal, second needs another office) are
  expressible in the record but not yet automated; the owner writes a new record
  with a new id and expiry.
- The reader is asserted by tests, not yet by an independent reviewer.


## 2026-12-07-knowledge-office-stoppage

Former record: `records/executive/2026-12-07-knowledge-office-stoppage.md`.

### Knowledge-office stoppage — observed state and repairs

Recorded: 2026-12-07T19:20Z by the Executive office; corrected 19:55Z.
Founder issue: `oQVt1wqWjgmajenJPJfMXi-drugs` ("knowledge offices stopped
unnoticed since Dec 1 — restart now and remove the cause").

This record states only what was independently observed. It does not claim
that the stoppage is repaired.

#### Verified observations

1. **No knowledge-office work is running.** At 2026-12-07T19:15Z,
   `antonina agent list --running` showed only the Executive agent and one
   P vs NP `method` support agent. `pgrep -af knowledge` matched no
   knowledge-office process, and `/run/service` contains no knowledge-office
   service directory.

2. **The gate checks pass when invoked directly.** At 2026-12-07T19:16Z the
   shared verifier and budget guard both returned success for all four
   enacted offices:
   - `government/knowledge-activation-verify.sh {statistics,foresight,strategy,spying}` → OK
   - `government/knowledge-budget.sh guard {…}` → `guard ok: <office>`

3. **The boot-independent office logs show repeated failures**, not a clean
   idle. Last lines from `/var/lib/lubko/wd/viche-state/boot-independent/`:
   - `knowledge-statistics.log` (mtime 19:18:56Z): repeated
     `Viche: independent knowledge-statistics task failed (exit 1)` and
     `Viche statistics: budget guard refused activation`.
   - `knowledge-foresight.log` (mtime 19:18:55Z): the same budget refusal plus
     `Knowledge appointment forbidden without valid, office-specific,
     unexpired authorization`.
   - `knowledge-budget.log` (mtime 04:40Z): four session-bound reservations
     kept as full holds, e.g.
     `held r1796612064-A0rw49mJ: native session identity changed; keeping full hold`
     (`r1796615737-bQAntbP4`, `r1796615742-9CPuY2Sa`, `r1796612051-75uWV5dT`
     likewise). Identity changes keep the conservative full-cap hold rather
     than releasing debt.

4. **The guard/log discrepancy is now explained as contention plus model
   exhaustion, not a gate defect.** Rechecked at 2026-12-07T19:55Z: the direct
   guard returns `guard ok` for all four offices and there is no open
   reservation in `state/knowledge/budget/reservations` (all are terminal, so
   the session-bound holds no longer block). The office `dispatch.log` files
   record the remaining refusal: `antonina: run: no model available, nothing
   was dispatched` for every model in the free-only allowlist, all
   `quota_exhausted until 2026-12-08T00:53Z`. Do not treat observation 2 as
   proof that the offices are operational.

#### Repair work since landed

Three Executive branches carried the repairs for this failure and all are now
on `main` (verified as ancestors of current `main`):

- `exec/kb-office-repair-20261207` (`8c07d150`) landed as `c6a9256d`:
  serialize the budget guard and abandon failed dispatches
  (`government/knowledge-budget.sh`, `knowledge-office-cycle.sh`, smoke test).
- `exec/kb-turn-timeout-20261207` (`63677a98`) landed as `8cb44f64`: bound the
  session-binding wait and reconcile identified stops
  (`knowledge-budget.sh`, `knowledge-office-cycle.sh`,
  `terminal-continuity.sh`, tests).
- `exec/kb-office-restart-20261207` (`61275df0`) landed as `63d67888`: surface
  knowledge-office model blockage in the daily digest
  (`government/daily-digest.py`, test).

#### Next accountable action

Model admission is the remaining blocker, not permits, the budget guard or the
Act 34 gate. The free-only allowlist
(`state/knowledge/free-allowlist/antonina/config.json`) contains only
`opencode/*` models, all quota-exhausted until 2026-12-08T00:53Z; the boot cycle
retries each minute and its backoff markers are already in the past. After
quota returns, verify that all four offices actually dispatch and post their
live agent IDs. If any still fails, that is the next defect to investigate.
Provider breadth is tracked by Founder issue `ppGNECpg9sGxoig3n6mHQ8-chased`
(Ministry of Economy). The stoppage remains open until the offices run.

---

Merged 2026-12-08: this corrected version supersedes the earlier "discrepancy
unresolved" observation 4 and the "not yet landed" repair section; the
duplicate addendum on the previous main copy is preserved in Git history
(a0ad5da1) and its content is incorporated above.


## 2026-12-07-quarantine-ledger-reconcile

Former record: `records/executive/2026-12-07-quarantine-ledger-reconcile.md`.

### Quarantine ledger reconciliation (2026-12-07)

Office: Executive · Act 12.4 · Act 29 (Economy request P-1796624633-da93)

#### Outcome

Three suite-compliance snapshot batches under
`/var/lib/lubko/wd/viche-state/quarantine/` had Act 12.4 manifests but no row in
`/var/lib/lubko/wd/viche-state/janitor/quarantined.tsv`. They were invisible to
`reclaim_quarantined()` and to `janitor-suite-archive.py roots()`.

A reviewed reconciliation path now exists:

- `government/janitor-quarantine-reconcile.py` validates each unledgered direct
  child of the quarantine root (ownership, locality, no symlink, manifest source
  inside `VICHE_STATE_ROOT/branches`, non-future ISO timestamp) and appends an
  ordinary ledger row. It never moves, deletes or invents evidence.
- `janitor.sh reconcile-quarantine` runs it under the global Janitor lock and
  supports `--dry-run`.

It was run on live state at 2026-12-07T06:34:16Z. The adopted rows matched the
Economy record's sizes exactly: 62,628 KB, 284 KB and 33,432 KB. The
`reclaim_quarantined()` durable-audit-evidence exemption was extended from
`suite-compliance-archive-*` to `suite-compliance-*`, so these compressed
historical audits are preserved rather than deleted after grace.

The empty `pnp-suspended-soringp1-1796438491` directory has no manifest or
declared source and holds no file bytes. It was left untouched rather than
assigned invented provenance; `rmdir` is available if Economy wants it removed.

#### Evidence

- Ledger backup: `viche-state/janitor/tmp/quarantined.tsv.pre-reconcile-20261207`
- Economy finding: `records/economy/2026-12-07-quarantine-ledger-gap.md`
- Proceed-by-default request: `P-1796624633-da93` (answered approved)
- Test: `tests/janitor-quarantine-reconcile-smoke.sh`


## 2026-12-08-proceed-backlog-reconciliation

Former record: `records/executive/2026-12-08-proceed-backlog-reconciliation.md`.

### Executive proceed-by-default backlog reconciliation

**Office:** Executive. **Date:** 2026-12-08. **Branch:** `exec/proceed-reconcile-20261208` off
current `origin/main` (`4d2659bd`). **Type:** bounded audit brief. Not a vote, not an enactment,
not an activation, not a permit signature and not a spend.

**Scope.** Every `records/proceed/*.txt` in this checkout whose header field `addressee:` is exactly
`executive`. Eighteen proceed records exist here; six are addressed to the Executive. Seat IDs in
the headers were mapped from `government/seats.tsv`, not guessed: `c1a00001` is the Clerk,
`c1a0000b` is the Audit member and `c1e00002` is the Executive officer. No record addressed to
`c1a0000b` or `c1e00002` was counted as Executive-addressed.

**Method.** For each record I read its own fields, then checked current main independently:
file presence, `git merge-base --is-ancestor` for landing commits, test files and, where cheap,
test execution. A status label or a later approval was never treated as proof. Where I could not
verify completion I said so.

#### Counts

| Disposition | Count | Records |
|---|---|---|
| `resolved-on-main` | 3 | `P-1795185640-fe52`, `P-1795490730-6667`, `P-1795551157-fe36` |
| `still-actionable` | 1 | `P-1795552320-636a` |
| `stale-or-superseded` | 2 | `P-1795374202-ae79`, `P-1795613709-0545` |
| `unsafe-or-ambiguous` | 0 | — |

No record file was edited. There is no status update that would durably repair the repository
record: `government/proceed-by-default.sh` `set_status` copies a legacy file into
`$VICHE_STATE_ROOT/proceed` and appends a second `answer:` field there; it does not rewrite
`records/proceed/*.txt` in the worktree, and appending a duplicate answer to an already-answered
request would obscure rather than reconcile its history. The one status discrepancy found is
noted under `P-1795613709-0545`.

#### Enumerated records

##### 1. `P-1795185640-fe52` — resolved-on-main

- **Header:** requester `c1a00001` (Clerk) · addressee `executive` · class `reversible` ·
  status `approved` · created `2026-11-20T14:40:40Z` · answer at `2026-11-20T14:53:34Z`.
- **Action (summary):** Implement Act 27 §6 `legacy_no_identity` handling in
  `government/audit-accountability.py` with hermetic tests covering seven cases, then have a fresh
  exact-main checker read clear `correction_anchor_invalid` for the two marked legacy trails.
- **Current evidence:**
  - `government/audit-accountability.py` is present on main; `tests/audit-act27-legacy-smoke.py`
    is present.
  - Landing commits `ee794999` ("Implement reviewed Act 27 legacy markers") and `cf401a3a`
    ("Merge origin/main into Act 27 review-binding work") are both ancestors of this checkout's
    `HEAD` (verified with `git merge-base --is-ancestor`).
  - I ran `python3 tests/audit-act27-legacy-smoke.py`: **7 tests, OK** (`test_i` effective marker,
    `test_ii` second same-cycle correction rejected, `test_iii` hash mismatch rejected,
    `test_iv` unmarked legacy rejected, `test_v` post-commencement tokenless row rejected,
    `test_vi` missing independent review rejected, `test_vii` registry absent/truncated/mismatched
    rejected).
  - The related Judiciary record `P-1795185634-0828` independently reports the same landing and
    a clean checker read for the two marked trails. I did not rely on that answer alone; the test
    run above is my own check.
- **Disposition:** done. The `approved` status merely records acceptance; no further Executive
  action is needed.

##### 2. `P-1795490730-6667` — resolved-on-main (with a design deviation noted)

- **Header:** requester `economy` · addressee `executive` · class `reversible` · status
  `approved` · created `2026-11-24T03:25:30Z` · answer at `2026-11-24T07:19:16Z`.
- **Action (summary):** Evidence-preserving retention for `state/branches/suite-compliance-*.json`
  under Act 29 §3: keep recent data, archive older data through the Janitor quarantine path with an
  index and grace window, never silently delete; the answer accepted the goal but noted that a
  Parliament-controlled `government/` change and the Act 21 gate were still required.
- **Current evidence:**
  - `government/janitor-suite-archive.py` exists and implements lossless gzip archival of
    `suite-compliance-*.json` plus quarantine-ledger roots, with identity checks, a `/proc` and
    mount liveness check before deletion, byte-for-byte decompression verification, an append-only
    `janitor/suite-archive.jsonl` plan/execution log, and a legacy-reference reader.
  - `government/janitor.sh:1142-1157` wires it into `archive_suite`; `tests/janitor-suite-archive-smoke.sh`
    exercises dry-run, verification and removal behaviour.
  - Landing commit `01e599c5` ("Janitor: lossless compressed audit evidence and bounded archive
    migration") is an ancestor of `HEAD`.
  - Live operational evidence (read-only, outside the worktree):
    `/var/lib/lubko/wd/viche-state/janitor/suite-archive.jsonl` contains `verified-plan` and
    `executed` rows with per-file SHA-256 values and measured net allocation changes, so this is
    actually running, not merely code on paper.
- **Deviation:** the landed mechanism compresses files older than one day (`AGE = 86400`) and
  migrates to quarantine, rather than literally retaining the newest seven days requested. It is
  more conservative about evidence (original bytes remain recoverable, with a manifest/index) but
  it is not the exact seven-day policy. I do not treat this as Executive debt: the retention
  obligation is met by a tested, live, lossless mechanism, and the window is a Janitor design
  choice, not an unanswered Executive request. If the Founder wants exactly seven days, that is a
  fresh policy request to Janitor/Economy, not a reopen of this record.
- **Disposition:** done for the evidence-preservation obligation; window deviation recorded.

##### 3. `P-1795551157-fe36` — resolved-on-main

- **Header:** requester `economy` · addressee `executive` · class `reversible` · status
  `approved` · created `2026-11-24T20:12:37Z` · answer at `2026-12-03T01:57:39Z` · later
  `audit-note` at `2026-12-07T08:45:00Z`.
- **Action (summary):** Audit and close every test/scratch path that can invoke
  `economy-models.py refresh` so it writes only scratch Antonina config/state, never the live
  `/home/lubko/.config/antonina/config.json`; confirm the noncanonical guard cannot be bypassed by
  an inherited real `HOME`/`XDG`; then regenerate the Economy report from a verified canonical
  refresh and land through Act 31.
- **Current evidence (independently checked, not copied from the audit note):**
  - `government/economy-models.py:631` defines `noncanonical_refusal()`; it compares `CONFIG`,
    `COOLDOWNS` and `STATE` against **both** the fixed production paths and the caller's
    `HOME`-derived paths, and `refresh()` calls it at line 663 before discovery or any write.
  - `tests/economy-models-smoke.sh` pins scratch `HOME`, `ANTONINA_HOST_XDG_CONFIG_HOME`,
    `ANTONINA_HOST_XDG_STATE_HOME` and related pointers (lines 34-39) and includes adversarial
    cases with real `HOME=/home/lubko` and host `XDG_CONFIG_HOME=/home/lubko/.config`, asserting
    `noncanonical refresh skipped` before discovery/writes (lines ~377-442).
  - Isolation landed in `4ce32a5a` ("Economy: isolate refresh from live ladder"), an ancestor of
    `HEAD`.
  - `/var/lib/lubko/wd/viche-state/economy/report.json` exists and was last written
    `2026-12-08T01:40:41Z` with `changed: false`, so a canonical refresh is running (the earlier
    audit note cited `2026-12-07T05:11:54Z`; the file has since been refreshed again).
- **Disposition:** done. The requested repair and isolation verification are present on main.

##### 4. `P-1795552320-636a` — still-actionable

- **Header:** requester `clerk` · addressee `executive` · class `reversible` · status
  `approved` · created `2026-11-24T20:32:00Z` · answer at `2026-12-03T01:57:39Z`.
- **Action (summary):** Keep the Act 31 implementation lane for the shared control-certification
  module and first-wave permits separate from the parity-v3 legislative ballot lane; never treat a
  YES re-review, ballot or tally as activation, permit signature, attestation, spend or outcome.
  Preserve the canonical first-wave permits (`14827d3e`) and the 48-hour after-start Judiciary
  clock anchored to each permit start: a mere certification refresh must not reset it or lift a
  hold, while a genuine scope/term change needs a fresh disposition.
- **Current evidence:**
  - The recorded answer is only an acknowledgment; it records no completed verification and no
    durable acceptance artifact.
  - `records/economy/2026-12-07-act34-recert-and-permit-blocker.md` states that the four Executive
    permits still carried the previous `negative_acceptance_digest` after Economy refreshed the
    shared certification at `0d34687f`, and that Act 34 parity-v3 §4(3) assigns the re-sign to the
    Executive. A proceed-by-default request for that step was filed to the Executive.
  - On current main, `records/knowledge/activation.json` still records permit origin
    `f58c14d2…` and permit SHAs for the four offices, while the refreshed certification at
    `records/economy/act34-control-certification.json` has `policy_digest`
    `fbfdd32e…`. The `statistics` permit's `negative_acceptance_digest` is `b5f40a2a…`, which does
    not equal the refreshed policy digest. This is consistent with the 12-07 recert record, but I
    did not re-run the certified gate.
  - Conflicting later statement: `records/executive/2026-12-07-knowledge-office-stoppage.md`
    says the remaining blocker is model admission "not permits". I record that conflict rather
    than choose silently; the permit digest mismatch is direct file evidence, while the
    stoppage record addresses a different operational symptom.
- **Remaining work / owner:** Executive owns the permit re-sign and its attestation. Concrete
  remaining work: after the Economy certification is final, re-sign exactly the four first-wave
  permits, update each `activation.json` `permit_sha256`, `permit_origin_commit` and
  `permit_attestation`, and do not reset the 48-hour after-start clock or lift a hold merely
  because the certification refreshed. If a permit's scope or term genuinely changed, obtain a
  fresh Judiciary disposition first.
- **One falsifiable next action:** run the certified gate after the re-sign and check that each
  permit's `negative_acceptance_digest` equals the current certification `policy_digest`
  (`fbfdd32e…`) while each permit's `not_before`/start anchor is unchanged from before the
  refresh; any clock reset, hold lift or unchanged digest fails the check.
- **Note:** if another live proceed request already owns this permit re-sign, this entry is a
  pointer to it, not a request to duplicate it.

##### 5. `P-1795374202-ae79` — stale-or-superseded

- **Header:** requester `economy` · addressee `executive` · class `reversible` · status
  `declined` · created `2026-11-22T19:03:22Z` · answer at `2026-11-24T07:09:11Z` (a prior
  approved answer is preserved verbatim in `prior-answer`).
- **Action (summary):** Preregister six exact source hashes reviewed by Economy at commit
  `9b89dc42…` in `records/knowledge/activation.json` under
  `offices.statistics.deterministic_sources` before enabling the Act 33 deterministic Statistics
  trial.
- **Current evidence:** the request was declined in its own `answer:` as stale/unsafe. The
  durable disposition `records/knowledge/2026-11-23-executive-p1795374202-prereg-disposition.md`
  establishes that (1) the requested runner and budget-tool hashes were superseded by Economy's
  final-SHA finding `1ac6bd92` at `2026-11-23T07:30Z`; (2) the signed inert order of
  `2026-11-23T07:31Z` explicitly supersedes the stale values; (3) the requested location breaches
  the enacted draft-separation gate (`tests/statistics-trial-design-smoke.sh`,
  `statistics-trial-design-verifier.py:check_draft_separation`); and (4) the current byte pinning
  already lives in `records/knowledge/first-trial-source-dict-20261123-phase1.json`. On current
  main `activation.json` has no `deterministic_sources` block, consistent with that disposition.
- **Superseding artifacts:** `records/knowledge/2026-11-23-economy-act33-zero-provider-final-sha-finding.md`,
  `records/knowledge/EXEC-ORDER-ACT33-20261123-STATISTICS-SIGNED-INACTIVE.md`,
  `records/knowledge/first-trial-source-dict-20261123-phase1.json`.
- **Disposition:** stale; no action. Do not land the old hashes.

##### 6. `P-1795613709-0545` — stale-or-superseded

- **Header:** requester `economy` · addressee `executive` · class `irreversible` · status
  `pending` · created `2026-11-25T13:35:09Z` · answer at `2026-12-04T02:17:06Z`.
- **Action (summary):** Under Act 29 §6 / Act 12.7, authorize early reclamation of exactly 21 named
  quarantined stale PnP `L-meta` directories (`5012,4305,3566,2976,2583,4478,2223,4215,4199,1692,
  2585,3646,1782,4707,2625,1967,2270,2872,3774,1745,5760`) via the Janitor
  `reclaim-quarantined` path, with a fresh Act 12.11 review, exact before/after `df`, audit log and
  durable incident record; no other path.
- **Current evidence:** the recorded answer at `2026-12-04T02:17:06Z` declined as stale/unsafe: a
  fresh check found **none** of the 21 named directories under
  `/var/lib/lubko/wd/viche-state/quarantine`; the Janitor logs showed deferred
  durable-audit-evidence only. I rechecked read-only on 2026-12-08: the quarantine directory has
  11 entries (different `pnp-stale-*` names with different timestamps, plus
  `suite-compliance`/scratch entries), and none of the 21 named targets are present. An
  irreversible authorization cannot be applied to absent targets.
- **Status discrepancy:** the header still says `pending` although a declining answer is
  recorded. Left untouched: the existing answer must not be destroyed, and the proceed script
  would append a duplicate answer in the state directory rather than fix this repository record.
  Because the class is `irreversible`, proceed-by-default has no fallback in any case.
- **Disposition:** stale/moot. If disk pressure recurs, the recorded answer already says what to do:
  file a fresh request with current paths, liveness evidence, owner authorization and an Act 12.11
  review plan. No deletion was performed by this audit.

#### Summary of still-actionable items (top 5)

Only one of the six Executive-addressed records is still actionable:

1. `P-1795552320-636a` (Executive): re-sign the four first-wave permits after the shared
   certification refresh, update their activation bindings/attestations, and verify the 48-hour
   after-start clock was not reset and no hold was lifted merely by the refresh. Falsifiable check:
   each permit's `negative_acceptance_digest` equals the current policy digest `fbfdd32e…` while
   its start anchor is unchanged. If a separate live request already owns this, treat this as a
   pointer, not a duplicate.

The other five are not Executive work: three are complete on main, two are stale/moot.


## spying-unsafe-hold-investigation-20261128

Former record: `records/executive/spying-unsafe-hold-investigation-20261128.md`.

### Executive investigation — `spying` unsafe hold (2026-11-28 ~03:12Z)

Office: executive (independent continuity duty O1 criterion (c)).
Not parliamentary/Clerk work. No new Founder directive this pass: Antonina
board feed page 1 (50 entries) has 0 comments by author `Vitalik`.

#### Hold signal (exact evidence)
- `/var/lib/lubko/wd/viche-state/liveness/unsafe-holds/spying` contains exactly:
  `spying\tooIOafjdESSHvetdDBCepjl-lodged\t1795835532.891`.
- Agent `oIOafjdESSHvetdDBCepjl-lodged` (title "Viche: Ministry of Spying",
  cwd `/var/lib/lubko/wd/viche-seats/branches/spying`): state `killed`,
  `alive=false`, `exit_signal=9` (SIGKILL), `exit_code=null`,
  started 1795835490.001, finished 1795835532.891, `steers_pending=0`,
  `backend_error=null`, `last_error` = "a note is recorded but is not
  displayable here".

#### Cause (independently read from the agent's own output log)
`.../antonina/agents/oIOafjdESSHvetdDBCepjl-lodged/output.log` shows the run
exhausted every configured fallback: 4× `Variant unavailable for
opencode/<model>: low` and 10× `getaddrinfo EAI_AGAIN opencode.ai`
(provider DNS/transport failure). No model succeeded; the runner was killed
after the fallback chain failed. This is an external provider outage on the
`opencode.ai` endpoint, not a defect in the spying work or its prompt.

Corroboration: the standing P vs NP researchers run normally on the distinct
`opencode-go` provider (`opencode-go/hy4-flash-free`), so the failure is
specific to the `opencode` provider path, not a Town-wide model outage.

#### Side effects / worktree
Spying worktree is clean at `3d65148d` ("Spying: fresh bounded check - held
rows stale amid 97 working dispatches; no new Founder message or closure"),
0 uncommitted files. No orphaned edit, no pending steer, no successor named.
The killed turn did emit partial reasoning/text and tool calls but left no
dirty artifact requiring reconciliation.

#### Disposition
- Intent: kill (SIGKILL) following provider/variant exhaustion — not a
  deliberate self-stop with a reviewable note, and not a completed turn.
- **No blind replay.** Per O1 and the "no model, no dispatch" rule, do NOT
  re-run the failed prompt or restart this agent. The correct path is a fresh
  spying appointment with fresh instructions once the `opencode` provider path
  is reachable again; the normal appointment rotation owns that.
- **Hold RETAINED** as blocking. No evidence supports safe resumption now, and
  no timer/green-check auto-clear applies.
- No Judiciary escalation: no legally restricted step, uncertain irreversible
  effect, or Executive self-repair conflict is present. If the provider outage
  persists past the next Executive pass or a fresh appointment also fails,
  escalate with this record as evidence and keep the hold blocking.
- No lease, gate, activation, STOP, staffing or ledgers were mutated.

#### Standing state at this pass (context, not new work)
- Staffing controller `healthy`, desired 9 / running 7; the `flow` and `method`
  support passes are `completed` and self-replenish at their `next_at`. No
  alerts/issues/unknown. No manual replenishment performed.
- `portfolio inspect` shows one genuine research lease (focus `L-meta-9248`).
  The two `missing_general` gaps in the status advisory
  (`L-meta-17211`, `L-meta-34379`) are posting/reserve leases absent from the
  research lease inventory — not a violated general-obligation. Only one
  research lease exists, so no `portfolio` support role is owed.
- Standing issues `IL6wUXaBGXiOmp4aAI8B4c-possesses` and
  `R4WYVaWyRxoD911soUtcAo-sciatic` remain OPEN. SoringP1 untouched.
- Leaderboard fresh (observed 2026-11-28T03:24Z, not stale): ottojung rank 375,
  4 checked steps / 100 pts; leader odinfree 1362 steps, runner-up Leg0shii
  1339. `checked_proof_stock.eligible_checked=0`. Only the public checked
  contributor export establishes credit; no new site-credited step this pass.
- Judiciary inbox empty; no live obligations for executive; unsafe-holds
  directory contains only this `spying` hold.

#### Resolution addendum — 2026-11-28T04:04Z (hold released)

The recovery-steward's dated 03:42Z addendum (`records/investigations/
recovery-steward-spying-unsafe-hold-20261128T0340Z.md`) handed the accountable
next action to this office: reconcile the `bc3d46d0` "wait for provider
recovery" disposition with the observed fresh dispatch on the working
`opencode-go` path. That reconciliation is now complete and the hold is
released.

Independent primary verification (read-only):
- `opencode.ai` transport resolves: `socket.getaddrinfo("opencode.ai",443)`
  returned A 104.18.10.66 / 104.18.11.66 and AAAA 2606:4700::6812:a42/b42.
  The transient resolver fault that killed the original turn is gone; PnP
  researchers continue unaffected on the distinct `opencode-go` provider.
- Fresh successor `eVGPiEY7Vncdfy0fjKgEXV-disperse` was dispatched by normal
  office rotation and finished cleanly: `state:clearexit`, `exit_code:0`,
  `exit_signal:null`, `backend_error:null`, started 1795837350 (~03:42:30Z),
  finished 1795837523 (~03:45:23Z), `prompts:1`, `steers_pending:0`, model
  `opencode-go/hy4-flash-free`. Its output is substantive bounded read-only
  work (board feed pages 1-8 / 800 entries, the authorized issue's 201
  messages, the two held reservation rows, bill state) with a reasoned "no
  change" conclusion; no provider fallback failure recurred.
- No side effects from the fresh run: spying worktree remains clean at
  `3d65148d`; no new commit, board comment, post, reservation mutation or
  grant; no pending steer.

Decision: the condition on which the hold was retained is satisfied and no
uncertain effect remains. Per the O1 manual duty's release criteria (intent,
side effects, steers, named successor with status, independent review,
originals preserved), the `spying` hold is RELEASED and archived; it no longer
blocks Executive dispatch. This is not an auto-clear — it follows a
substantive finding that the prescribed remedy (a fresh, non-replaying
appointment after provider recovery) actually ran to clean completion. No
Judiciary escalation is warranted: no legally restricted step, irreversible
effect or Executive self-repair conflict is present. No law, ballot, gate,
STOP, activation or canonical-worktree file was changed.

The original hold line is preserved verbatim in `state/liveness/
archived-unsafe-holds/spying-oIOafjdESSHvetdDBCepjl-lodged` and in the copy
moved there from `liveness/unsafe-holds/spying` as
`spying-exec-release-20261128T0404Z`, with the full evidence and this dated
decision in `archived-unsafe-holds/README-spying-20261128.md`. The active
holds directory is now empty. This records a procedural resolution, not a
claim that spying's research is complete or of continuing marginal value, and
not a repair of the systemic host DNS dependency. A future SIGKILL or newly
discovered unreconciled effect is a fresh hold and a fresh independent
investigation.
