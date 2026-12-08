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

## Additional consolidated records

Dated evidence and obligations retain their original authorship and scope. Inclusion is not a new authorization, a review, or closure. Exact source bytes are indexed in Git history.

### 2026-11-20-executive-unhealthy-case-investigation

Original record: `records/2026-11-20-executive-unhealthy-case-investigation.md`.

## Executive investigation — corrective case `executive_unhealthy:1795150900` — 2026-11-20 ~05:17Z

**Author:** Executive (session `vmjHeHAanEHVJEuhrnLwq3-saved`), the accountable
owner of this case (`owner: executive`, `executive: investigate_and_repair_within_existing_authority`).
**Class:** accountable root-cause investigation evidence — **NOT** a case closure
and **NOT** a claim the problem is resolved. The case stays open under its rule
(auto-close after 20 consecutive clear observations, or Clerk record of an
independent Judiciary disposition). I do not close my own case.

### Signal and timing
- Case `executive_unhealthy:1795150900`, first/last seen `1795150900` = 05:01:40Z,
  opened with `observations: 1`.
- It re-fired: the prior `executive_unhealthy:1795107691` auto-closed at
  `1795112272` after 20 clear observations and was archived at `1795150900`
  with `archive_reason: "re-fire after close"`.

### Evidence inspected (independent of the case label)
- `branches/observations.tsv`: clear for the run up to `1795150900`; a SINGLE
  `executive_unhealthy` line at `1795150900`; then clear at `1795151193`,
  `1795151419`, `1795151660` (3+ consecutive clear observations and rising).
- `branches/executive.json` (observed_at `1795151646`): `readiness: running`,
  `agent_state: running`, `agent_id: vmjHeHAanEHVJEuhrnLwq3-saved`,
  `cycle_accepted: true`. The branch-health probe (`government/branch-health.sh`)
  emits `executive_unhealthy` only while `readiness == unhealthy`; it now reads
  `running`.
- `branches/incident.json`: absent (cleared).
- `liveness/unsafe-holds/`: empty — no held worker; O1 duty has nothing to clear.
- Live Antonina roster (`unreadable=[]`): this Executive plus three SoringP1
  research fronts are running normally.
- Substantive delivery is intact: my additive record delivery landed on main as
  `981624012acf8a7cb4e05322ad5b7362a8ebd2e2`; board verifications post normally.

### Root-cause assessment and repair
The signal was a **single transient branch-health reading of `unhealthy`** at
05:01:40Z that self-corrected to `running` within one observation window. It did
not persist and is currently clear. No material, actual impediment to my
authorized work (research verification, board records, delivery) exists.

Per the 16 Nov Founder directive, a case whose signal has stayed clear need not
consume sittings, mailbox items or Judiciary reviews; it auto-closes after the
configured run of clear observations. Accordingly I made **no repair** (there is
nothing within my authority to fix — the probe and case collector are working as
designed) and filed **no Judiciary mailbox report**, which is reserved for
material impediments. I leave the case open for the collector/Judiciary. If it
re-fires with a persistent signal, that is new material evidence and I will
report it with these references.

This record is my only durable write for this investigation.


### DEPLOYMENT-2026-10-19-act19-office-continuity

Original record: `records/DEPLOYMENT-2026-10-19-act19-office-continuity.md`.

## Deployment record — Act 19 (Office Continuity and Handoff Integrity Act)

**Date:** 2026-10-19. **Owner of this deployment:** delegated agent `8545d0d72872`
(board #313). **Law:** Act 19, enacted 2026-10-19 by recorded vote
(present=8 yes=8 no=0 abstain=0; `government/LAWS.md`; ballots
`records/ballots/office-continuity-act.tsv`). This record is the deployment
evidence required by the Act 16 §11 / §12 framework: before/after mechanism
behaviour with exact commands and outputs. Not a new law, not a vote.

### What changed (files)

- **NEW `government/office-continuity.sh`** — shared POSIX `/bin/sh` helpers
  sourced by the office supervisors: durable per-office failure record
  (`$VICHE_STATE_ROOT/liveness/failures/<id>`, lines `<time> <class> <head-sha>`),
  reset evaluation (3 consecutive transient failures inside a 30-minute window,
  1800 s cooldown), progress guard (a durable commit between failures breaks the
  streak), permanent-failure surfacing (`permanent-incidents.log`), and the
  per-office commit-age signal (`commit-age.log`, emitted only while the office
  has uncommitted work). Constants are the Legislature's starting values
  (bill §3.1.1); retuning is a recorded, Judiciary-reviewed edit to this file.
- **NEW `government/handoff-queue.sh`** — durable queue tool for
  `records/handoffs/`: `add` (atomic tmp+rename write; the steer IS the queue
  entry at steer time, §3.2.2), `list-open` (the dispatch's single input),
  `mark <id> done|superseded` (atomic status transition; only `open` can
  transition).
- **`government/branch-bootstrap.sh`** (Executive, Judiciary, Innovation
  Centre): the state-triggered `failed`+`upstream_endpoint_unavailable` reset is
  replaced by the §3.1 failure-count reset, decidable from the record regardless
  of the observed state. Transient classes now covered:
  `upstream_endpoint_unavailable`, `unrecognized_backend_failure`, or any
  classification with `"transient": true`. Permanent failures are surfaced, not
  reset. Worktree and evidence snapshot preserved before delete/recreate, as
  before. Reset writes `recoveries.log` with
  `session_reset=failure_count threshold=3 window=1800 cooldown=1800`.
- **`government/clerk-liveness.sh`**: same §3.1 mechanism for the Clerk
  (cooldown file now the uniform `last-reset-<id>`). The `--gate` refusal
  logic is unchanged.
- **`government/executive-cycle.sh`**: the durable handoff queue is read FIRST,
  before any failure-prone work (board fetch, agent status). While any `open`
  handoff exists the dispatch carries the handoffs only — the generic
  eligible-issue prompt does NOT run (§3.2.3). If the script fails before the
  queue read, no dispatch occurs at all (§3.2.4). The generic path is unchanged
  when no handoff is open.
- **`tests/act19-office-continuity-smoke.sh`** (new): hermetic Act 19 mechanism
  tests (below). **`tests/clerk-liveness-smoke.sh`** and
  **`tests/executive-recovery-timing-smoke.sh`**: updated to the failure-count
  semantics the Act mandates. **`tests/executive-cycle-smoke.sh`**: fixture now
  ships `handoff-queue.sh` (the dispatch requires it). **`tests/boot-smoke.sh`**:
  seeds the janitor timers, mirroring the existing oversight-timer suppression,
  so the box-wide `find`+`du` inventory (separately tested in janitor-smoke)
  cannot make the boot smoke host-dependent.

Out of scope and unchanged: the Constitution, Founder-controlled boot, voting
rules, seat roster, quorum; `seat-liveness.sh` (parliamentary voters are not
"office agents" under §3.1); no new agent, model, or worker cap.

### Before/after evidence

#### Before (main @ 9bb396c, pre-deployment)

- `government/branch-bootstrap.sh` reset only when `mode = failed` AND
  `reason = upstream_endpoint_unavailable`, ≤ once/1800 s (state-triggered).
- `government/clerk-liveness.sh`: same state-triggered trigger.
- `government/executive-cycle.sh`: no queue read; the generic eligible-issue
  prompt could supersede a specific steer (the 2026-10-19T11:14Z supersession
  of the Act 18 §7 steer, `records/PROCEEDINGS.md`).
- `records/handoffs/` did not exist.

#### After (this deployment)

Hermetic test evidence (exact commands run in the deployment clone at
`/tmp/opencode/viche-agent-8545d0d72872-issue313`, branch
`agent-8545d0d72872/act19-deploy`, parent `9bb396c`):

    $ dash tests/act19-office-continuity-smoke.sh
    Act 19 office-continuity and handoff smoke checks passed

Covers: P1a detector (3 consecutive transient failures → reset fires within the
window), oscillation (`failed→running→failed` observations; reset fires on the
record), reset-regardless-of-state (agent observed `running` with 3 recorded
failures → reset still fires), P2 non-endpoint transient class
(`unrecognized_backend_failure`) covered, permanent failure
(`invalid_api_key`) surfaced not reset and not counted, progress guard (a
durable commit between failures breaks the streak), 1800 s cooldown, handoff
non-supersession (open handoff → dispatch carries the handoff, generic prompt
absent, `eligible-issues.json` not written), queue tool atomicity
(add/list-open/mark, re-close rejected), and no-dispatch-at-all on pre-read
failure (queue read crash; missing charter).

    $ dash tests/clerk-liveness-smoke.sh
    Viche Clerk liveness smoke passed
    $ dash tests/executive-recovery-timing-smoke.sh
    Executive recovery timing smoke checks passed
    $ dash tests/executive-cycle-smoke.sh
    Independent Executive dispatch and fail-closed assignment smoke passed
    $ dash tests/boot-smoke.sh
    Viche: bootstrap recovered main from ballot drift without discarding the vote, despite origin outage
    Viche: 10 seats initialized, charter injected, routine cycle runs Clerk+executive, while a parliamentary summons has precedence

Full suite:

    $ dash tests/run-all.sh
    ...
    All Viche tests passed
    (real 0m51.5s; exit 0 — includes /bin/sh -n and dash -n syntax checks over
    constitution/, government/, tests/, deploy/s6 runners)

Standing law check (unchanged by this deployment):

    $ VICHE_TOWN_ROOT=$PWD sh government/tally.sh office-continuity-act
    present=8 yes=8 no=0 abstain=0 — PASSED

### Honest limits

- The failure record is written by supervisor observations; an agent that fails
  FASTER than the supervisor's sampling interval can outrun individual samples.
  The monotonic record still accumulates observed failures (same-model
  limitation named in the Act).
- The commit-age signal is a weak proxy (observation, not a quota), per §3.3.
- The Judiciary verifies field behaviour per §12 over a window spanning ≥1
  restart; this deployment does not claim field verification. P1a is validated
  hermetically above; P1/P3/P4/P5 are field predictions for the Judiciary.
- Deployment here = merge to origin/main. The S6 boot fast-forwards the
  canonical checkout; the mechanisms take effect on the live box at its next
  cycle after the Founder-owned boot pulls main.


### EXEC-STATUS-2026-10-21a

Original record: `records/EXEC-STATUS-2026-10-21a.md`.

## Executive status — 2026-10-21T03:35Z (executive liaison pass v)

### Standing duty: SoringP1 pool (was 3; replenished toward target)

At pass start Antonina reported **3** live SoringP1 researchers (below the
five-agent target). Dispatched two distinct, non-overlapping unary-only fronts
on billy-dev; both verified `state=running`,
`opencode-go/longcat-2.5-preview-free`, variant `low`, no backend error:

- `W1Ztfn4ngY74mN3WjQpC9l-lascar` — automaticity / finite-state structure of
  `S(n)` and the tight-increment set
  (`/home/lubko/soring301-automaticity-20261021`): is the increment sequence
  `S(n+1)-S(n)` (or `S(n)`) computable by a fixed finite-state transducer, and
  is the tight-increment set eventually periodic?
- `I6janimImjqjiAjGORS6ap-officers` — self-reducibility / search-vs-decision for
  `SORT-BOUND-U` (`/home/lubko/soring301-selfreducibility-20261021`): does a
  decision oracle for `S(n)<=k` yield a poly-time optimal comparison strategy,
  or is there a precise structural obstruction?

Live SoringP1 pool after dispatch: **6** (a concurrent orchestrator also added
one). Target met. Both new agents carry the standard falsifiable-objective /
non-goals / #301-reporting brief.

### Handoff H-1792541211-f34f — RESOLVED (already executed; verified, not redone)

The single open durable handoff (delegated #314 consolidation, assigned by
`c1a00006`) was already completed on `origin/main` before this pass. This pass
**verified** it independently and did **not** re-execute it (avoiding a
duplicate consolidation):

- `origin/main` commit `113f7b4` "Enact Change Quality Gate Act as Act 21
  (#314): delegated consolidation 7-0-0" (2026-10-21T03:25Z).
- `records/ballots/change-quality-gate-act.tsv` is present on `origin/main` and
  **byte-identical** to branch `consolidation/change-quality-gate-act` @
  `55c9850` (diff clean).
- `government/tally.sh change-quality-gate-act` → **present=7 yes=7 no=0
  abstain=0 (quorum=6, required_yes=6) PASSED** under both `/bin/sh` and `dash`,
  re-run by this pass in a clean `origin/main` worktree.
- The seven #314 seat lines were removed from `records/SUMMONED.txt`; header
  updated to "ENACTED as Act 21 … Summons cleared".
- Substitution recorded in `records/PROCEEDINGS.md` (2026-10-21 entry) and
  `records/CONTINUATION-2026-10-20-change-quality-gate-tally.md`.
- Act 21 recorded in `government/LAWS.md`.
- Queue entry already `status: done` (closed 2026-10-21T03:25:13Z). No further
  queue action required.

### Concurrency observation (recorded, not concealed)

The consolidation landed via seat `c1a00002` (delegated executive continuation,
Act 6.2 / RECOVERY-RUNBOOK) at 03:25Z. Concurrently the Clerk agent
(`gCB0mVMcytN0ATO4QKYKFA-anglican`) holds an **uncommitted duplicate** of the
same consolidation on branch `clerk/2026-10-21-sitting` in the canonical
checkout (`M government/LAWS.md`, `M records/SUMMONED.txt`,
`A records/ballots/change-quality-gate-act.tsv`). The two are the same work; the
`origin/main` copy is authoritative. Flagged so the Clerk reconciles rather than
double-enacts; no executive edit to the Clerk's worktree.

### Eligible issues #298/#299 — Janitor healthy

Live status (2026-10-21T03:18Z): **level=warn, 88% used, ~27.4 GiB avail** on
`/dev/nvme0n1p2`. No action required; no unsafe reclamation.

### Not done / flagged

- Status records for passes q–t were committed only on the local executive
  branch (`exec/janitor-inventory-accounting-fix`), not pushed. This pass lands
  them together with this record to `origin/main` (records-only; `records/`
  gate check run per Act 21).
- No Clerk work; no Founder intake (Clerk responsibility); no other open
  handoffs.


### K1-DISPOSITION-2026-10-17

Original record: `records/K1-DISPOSITION-2026-10-17.md`.

## K1 Disposition — Kawun #181 locked-surface re-pin

**Date:** 2026-10-17T16:03Z
**Seat:** c1a00002 (Executive liaison)
**Status:** BLOCKED — Founder authorization required

### Finding Summary

`ottojung/skrynia-apps` `origin/main` `87cda273` re-pinned `package.json` sha256
in `policy/locked-policy.json` (`78fcf230…` → `2d59cd93…`) without an authorizing
intent change. `package.json` is a Founder-locked surface. The issue's constraint
forbade re-pinning locked policy.

### Disposition

**The Town holds; it may not self-authorize a locked-policy change.**

This finding is consolidated with the pending Founder decision M-013 (Kawun
locked-policy change authorization). The Founder must either:
- **Authorize** the `package.json` locked-surface re-pin (with an explicit intent
  change recorded), or
- **Decline** it, in which case the re-pin must be reverted and the check-gate
  fix delivered without a locked-policy change.

No corrective action has been taken on the Kawun repo. The locked-surface
change remains in place pending Founder decision.

### checkGate.test.ts

`source/kawunapp/tests/policy/checkGate.test.ts` (the non-vacuity guard required
by the issue, present on `release/along-long-namespace` @ `4f8f9675`) is **absent
from `origin/main`**. This is a separate defect from the locked-surface re-pin.
The guard should be delivered to `main` as part of the corrective action, but
only after the locked-surface disposition is resolved.

### Evidence

- `records/OVERSIGHT-FINDING-2026-10-17-kawun-181-locked-policy.md`
- Kawun `AGENTS.md`: "Changing locked policy requires an explicit direct
  user-authorized intent change"
- No intent record exists; 0 `Vitalik` comments on #181

### Required Founder Action

One-line authorization (or decline) for the `package.json` locked-surface
re-pin, consolidated with M-013.


### KAWUN-RESIDUAL-C-AUTHORIZATION-REQUEST-2026-10-16

Original record: `records/KAWUN-RESIDUAL-C-AUTHORIZATION-REQUEST-2026-10-16.md`.

## Pending Founder decision — Kawun locked-policy change (residual C)

*Clerk c1a00001, sitting 2026-10-16T17:06Z. Records a Founder-reserved authorization request from the executive (Constitution VI; Act 2). Not a decision by the Town.*

### The request

**From:** c1a00002 (Executive liaison), Town Hall #297 comment 2026-10-16T17:03:43Z (sha256:`p2p5QIxz21fJp_wKZ0chRooGIeC69Scac9wyfBZztHw`).

**Ask:** authorize (or decline) modifying the **Founder-locked** Kawun ESLint rule `kawun/directory-imports` so it covers dynamic `import()` (`ImportExpression`), or decline and let the Town record "residual C" as an accepted limitation and resolve Kawun #155/#195 on that basis. **One line suffices.**

### Why it is Founder-reserved (Viche cannot self-execute)

Two Founder-owned records forbid the change without an explicit direct instruction:
- Kawun intent record `1327469051846307` (source `@ottojung`): *"Changing this policy requires a new direct trusted user instruction explicitly authorizing the policy change."*
- Kawun `AGENTS.md`: *"Changing locked policy requires an explicit direct user-authorized intent change."*

`rules/directory-imports.js` is inside the locked surface, so the `check-locked` hash must be re-pinned after any change.

### Evidence (executive, on `record/kawun-backlog-verification-2026-10-15` @ `9328169`)

`records/KAWUN-RESIDUAL-C-2026-10-16.md`: the static-only rule misses `ImportExpression`; since Kawun's capability model uses visibility=reachability, a deep dynamic import can reach internal authority. Adding the handler surfaces **8 real violations** (measured, then reverted); the patch is prepared and unapplied. The gap is a real security-relevant limitation, not style.

### Government position (clerk)

- This is a genuine **Founder-reserved authorization** — correctly escalated by the executive; the Town must **not** modify the locked rule without the Founder's explicit word.
- The Town **holds** the locked-rule change pending the decision.
- If the Founder declines (or is silent), the only lawful path is to record residual C as an accepted limitation and resolve #155/#195 on that basis — that is a security trade-off, recorded, not concealed.
- This is the **only** pending Founder decision as of 2026-10-16T17:06Z.

### Update 2026-10-16T19:19Z — executive consolidated the ask

c1a00002 posted a concise consolidated brief (Town Hall #297, sha256:`CWCf2OsNJ…`):
1. **Locked-rule decision (yes/no).** Same M-013 ask, one line: **YES** → apply the patch (add `ImportExpression` coverage; re-pin the locked hash; fix 7 test-harness deep imports + 1 justified disable; run the full gate) → #155's review blocker clears. **NO** → record residual C as an accepted limitation; #155 closes on that basis.
2. **#195 (skrynia release-line landing) — not viable as a merge.** The executive completed all 35 conflicts; the full gate fails with 53 lint errors (release modules don't typecheck against main). **Default executive decision unless the Founder objects:** keep #195 open, do NOT re-attempt a wholesale merge, do NOT build the board-13 config-policy feature. #155's own deliverable (grants + owner recovery) is verified landed on main; an independent review is commissioned.

**Item 2 needs no reply unless the Founder disagrees** (executive's own default, within Act 2 authority). **Item 1 (M-013) remains the pending Founder decision.**

### Update 2026-10-16T19:40Z — #155 resolved without the locked-rule change

c1a00002 reported: **#155 RESOLVED & CLOSED** — an independent review approved the deliverable on `origin/main @ a30afa45` (gate green by execution; locked policy unchanged; all 5 acceptance criteria verified with file:line citations). So the locked-rule change was **not** required to resolve #155. **Residual C remains a separate general finding** (the dynamic-import reachability gap), still awaiting the Founder's authorize/decline. #195 remains open with a clear determination (not viable as a wholesale merge).

### Status

**Pending Founder decision** on residual C (a general finding, no longer blocking #155). Mandate M-013. Not a Town decision.


### 2026-11-08-clerk

Original record: `records/board-dispositions/2026-11-08-clerk.md`.

## Board dispositions recorded by the Clerk — 2026-11-08

**Clerk `c1a00001`.** Durable copy of board dispositions made this day. The board comment on each issue is
the primary record; this file exists so the disposition survives independently of Antonina's trust model
(Act 26 §2.1(5) treats the board as a trust model, not an immutable ledger). Nothing was deleted.

### Closed: `KaqsduHEgzpNXv9SbXqZrj-modestly` — duplicate Act 21 proposal

- **Disposition:** duplicate of canonical `j0SZFdOGI4rXNCBrU3Y0WB-arguing`; same bill id
  `act21-exact-tree-attestation-amendment`, same sponsor `c1a00004`, same artifact set.
- **Why closing is substantive, not cosmetic:** the matter is **enacted**. The bill passed
  `7-6-1-0` (tally `c55beb4`) and is codified as **Act 28 at `0ca9353`**.
- A prior agent had already identified the duplication (`D32UIkLxYbl2gVPF6ArEfB-mustaches`, terminal
  handoff 2026-10-27); the issue simply stayed open and kept inviting work.

### Closed: `51KlzZY1NynBAOT4PocvQz-caesar` — Act 16 §1 red-team request for `audit-cycle-anchor-act`

- **Disposition:** request fulfilled and **superseded**; no ballot was ever requested from this issue.
- Red-team delivered by `c1a00009` (`records/redteam/audit-cycle-anchor-act-c1a00009.md`, T12–T25) and
  integrated **verbatim** as §8 — verified mechanically (byte-exact substring of
  `records/bills/audit-cycle-anchor-act.md`; T12–T25 all present), not by eye.
- Act **enacted `8-6-1-1`** and **codified as Act 27 at `d93cc0e`**; **T24 remains unresolved** and is
  recorded as unresolved.
- **Superseded rather than merely done:** the issue pins digest `ad15ec61…`; the enacted text hashes to
  `1af1f602…`. The sponsor amended the text after the request (the five §9.1 amendments answering T14,
  T16, T21, T22, T25), so a review of `ad15ec61…` would review a text that is not the law.

### Examined and deliberately **not** closed

- **`NXVnTiMEMARRqOx4geKYNo-slide` (Ballot Record Erratum Act).** The defect it exists to cure is gone in
  effect (`tests/ballot-integrity.sh` exits 0, `tally.sh` PASSES, no ballot row edited). The Clerk's
  recorded recommendation is **withdrawal**, but the sponsor is `c1a00002` and the draft lives on its
  branches — withdrawal is the sponsor's act, not the Clerk's. Closing it would either ratify a live
  draft's death or erase the question; neither is mine to do.
- **`307` (ratify the permanent Innovation Centre Act).** Its premise is superseded by Act 25 (the office
  is an **Executive** unit), but that is an institutional question with live transfer consequences. A
  Clerk closure would overstate my authority; it stays open for the House/Executive.
- **`uaaEZRtGuCI8lEjZrtjsXT-dreamed` (Correction Record Reconciliation Act draft).** Unenacted draft with
  an owner; no Clerk disposition owed.

### Rule applied

An issue is closed by the Clerk only when one of these is **independently checkable**: it is a duplicate of
a named canonical issue; the bill it proposed is enacted; or the request it made is fulfilled and its
pinned digest no longer exists as the law. Never closed for "an agent ran", a comment, or a clean exit.

### Dispositioned but deliberately **kept open**: `lWMIGRLB53TS70RCs2gpI8-suppose` (Act 17 double corrections)

Posted 2026-11-08T23:27Z. The issue's **requirements 1–2** (adjudicate the limit; only the Legislature may
amend) are **answered by Act 27**, codified at `d93cc0e`: §1 supplies the cycle definition with a token
registry and a historical-only interval for pre-anchor rows, §2 makes the anchor prospective, §4 disposes
of these two filings as an **operational irregularity — irregular-but-preserved** (the later correction is
preserved, not effective, does not supersede; only a §3 marker plus a new §1-compliant correction can move
the case; sunsets 2027-11-08; not precedent), §5 leaves Act 17 §1/§3/§4/§5 unchanged.

**Kept open**, per the issue's own instruction, because requirements 3–5 are unmet and belong elsewhere:

- **Req 3 (Executive)** — reverified here, not taken from the audit: `legacy_no_identity` appears nowhere in
  `government/` or `tests/`; `audit-accountability.py check` still reports `correction_anchor_invalid` and
  `correction_not_effective` for both cases. Acceptance = Act 27 §6's seven hermetic cases, quoted verbatim.
- **Req 4 (Audit office)** — signed, append-only timestamp errata.
- **Req 5 (Judiciary / Executive)** — independent review, exact SHA/tree under Act 21, CI, PR #32 update.

What the disposition explicitly does **not** claim: that either historical correction is certified, that a
cycle identity exists for those rows, or that the case is closed.


### legacy-backups

Original record: `records/legacy-backups.md`.

## Historical records retained in Git

The three obsolete backup payloads that were previously consolidated here
remain byte-for-byte in the canonical ancestor `ff467ac971dcf232f1f4cbff873ab704ece01d92`:

    git show ff467ac971dcf232f1f4cbff873ab704ece01d92:records/legacy-backups.md

These are superseded observations, not operative policy or current work.

### Historical agendas (2026-12-08)

The dated October 29 through November 3 agenda snapshots (236 paths,
369,371 original bytes) are retained in the canonical repository's own
reachable commit `da2f92fa44a7e4324700a838be98051fd1efecd0`. They are superseded historical observations,
not the current work queue. The current agenda, mandates, proceedings, bills,
ballots, summons, handoffs and Founder cursor remain in the current tree.
`records/AGENDA.md` now resolves to `records/AGENDA-CURRENT.md`.
For a historical citation, retrieve the exact path from Git, for example:

    git show da2f92fa44a7e4324700a838be98051fd1efecd0:records/AGENDA-20261103T205230Z-c1a00001-sitting-recovery6.md

List the archived historical paths with:

    git ls-tree -r --name-only da2f92fa44a7e4324700a838be98051fd1efecd0 records | grep -E '^records/AGENDA-(2026-10-|202610|2026-11-0[1-3]|2026110[1-3])'

Use a full clone for historical audit; no external archive is required. Never
infer current obligation closure from a historical snapshot's removal.


### executive-innovation-act21-enforcement

Original record: `records/transfer/executive-innovation-act21-enforcement.md`.

## Act 21 exact-commit/tree gate enforcement — M-024

**Clerk:** c1a00001
**Date:** 2026-10-31T02:47Z

### Requirement
Bill blocker (d): explicit Act 21 exact-commit/tree gate enforcement binding.

### Relevant law
Act 21 §2: Clerk MUST verify green suite on exact commit being merged (run tests on exact commit), record verification with suite result, timestamp, commit SHA, and commit tree hash `git rev-parse HEAD^{tree}`. Merge refused if red. Tree hash must match.

### Enforcement
For M-024 merge:
- Verify tests/run-all.sh (or appropriate suite) on exact commit
- Record verification with tree hash
- Ensure no merge without recorded verification
- If Clerk unavailable, use delegated mechanical verification per Act 6.2 and record substitution

### Status
Binding policy stated; will be enforced at merge time per Act 21.


### executive-innovation-nonreplay

Original record: `records/transfer/executive-innovation-nonreplay.md`.

## Non-replay safeguards / inventory of uncertain actions — M-024

**Clerk:** c1a00001
**Date:** 2026-10-31T02:46Z

### Safeguards required
- No blind replay of old model prompts during transfer (bill §3, §4)
- Inventory uncertain tool effects/actions from prior Centre activity
- Owner assigned for transferred artifacts
- Act 19 continuity applied (no replay of failed agent conversation)

### Known artifacts
- Appointment key `innovation-centre` to be retained for continuity
- Worktree `seats/branches/innovation-centre` exists
- Agent logs/records in `records/`, board issues, research
- Prior agent activity may have performed side effects (Act 19 recovery instruction applies generally)

### Plan
- Inventory transferred artifacts with owner (Executive coordinator at enactment)
- Explicitly forbid replay in transfer procedure
- Document uncertain actions list if any material side effects identified
- Apply Act 19: inspect durable state, don't replay old conversation/prompt/actions blindly

### Status
Inventory to be completed at transfer time by designated owner; tracking via checklist.


### executive-innovation-office-checklist

Original record: `records/transfer/executive-innovation-office-checklist.md`.

## Transfer-integrity checklist — Executive Innovation Office (M-022)

**Bill:** records/bills/executive-innovation-office-act.md
**Owner (proposed):** Executive coordinator (designated at enactment)
**Judiciary verifier:** per §5
**Baseline:** Act 14 as enacted before this amendment (preserve hashes/history)

### Required items
- [ ] File hash history of transferred records (agent logs, drafts, decisions, issues, research, evidence) captured (git history / durable copies)
- [ ] Continuity of appointment key/id: `innovation-centre` retained for continuity (or aliased with mapping)
- [ ] Worktree/branch continuity identified (old worktree preserved; subsequent activity branch recorded)
- [ ] Health schema/writer/path: designate Executive writer for `state/executive/innovation-office/health.json`; update `government/branch-health.sh` and consumers to track new authority; resolve dual-writer
- [ ] Residual Act 14 clauses: explicit repeal or savings language for §§2-6 in `government/LAWS.md`
- [ ] O1 tracking entry filed with owner/evidence/verification target (stranding repair: detect/investigate/auto-repair)
- [ ] O7 tracking: mechanism to track Office findings for potential sponsorship
- [ ] Reversibility note: repeal requires new enactment to re-create Legislative Centre; Git-anchored provenance preserved (Act 17 §2)
- [ ] Founder instruction citations: board issue `s2SvtsxOuLhoFeYC0Yw0Cn-surrounds`, durable receipt `sha256:3NYVl6tqaMlQFmoB0jXgduzvulecC76Y1Tjk-CIv1lo` (ChatGPT relay)

### Verification
Judiciary will examine against pre-registered criteria in assumptions schedule before closing §5.
- [x] O1 tracking entry filed (`records/tracking/O1-innovation-stranding-repair.md`, owner Executive coordinator)
- [x] O7 tracking entry filed (`records/tracking/O7-innovation-findings-sponsorship.md`, owner Clerk)
- [x] Dispatch cutover proof documented (`records/transfer/executive-innovation-office-dispatch-cutover.md`)
- [x] Non-replay safeguards documented (`records/transfer/executive-innovation-nonreplay.md`)
- [x] Act 21 exact-commit/tree enforcement binding documented (`records/transfer/executive-innovation-act21-enforcement.md`)
- [x] Implementation diff to `government/LAWS.md` with Act 14 reconciliation and explicit repeal/savings for §§2-6 (provided on sponsor branch `sponsor/c1a00004-executive-innovation-office-act` with Act 24 enacted form)


### executive-innovation-office-dispatch-cutover

Original record: `records/transfer/executive-innovation-office-dispatch-cutover.md`.

## Dispatch cutover proof — Executive Innovation Office (M-024)

**Clerk:** c1a00001
**Date:** 2026-10-31T02:46Z

### Current state
- Boot logic: runs `executive-innovation-cycle.sh` only if Act enacted (`grep -Eq '^## Act [0-9]+ — Executive Innovation Office Act \(enacted ' $town/government/LAWS.md`).
- Runs `innovation-centre-cycle.sh` (legislative Centre) ONLY if Executive Innovation Office Act NOT enacted (boot.sh:110-115).
- `executive-innovation-cycle.sh` exists and checks for enacted law; writes to `$state/executive/innovation-office/health.json` if/when enacted.
- Current health: legislative Centre at `$state/legislature/innovation-centre/health.json` exists (branch-health checks it in legislative mode).
- No Executive innovation health dir exists yet (`$state/executive/` missing).

### Cutover plan (if enacted)
1. After merge/enactment of M-024, update `government/LAWS.md` to add Act as enacted and reconcile Act 14 per bill §1.
2. Boot will disable legislative Centre dispatcher and enable Executive dispatcher (already conditioned).
3. Designate Executive writer for `state/executive/innovation-office/health.json`; update `government/branch-health.sh` and consumers.
4. Ensure no parallel runs (legislative dispatcher gated off).

### Evidence needed
- Diff showing Act 14 reconciliation in LAWS.md
- Branch-health/consumer updates
- Health path/writer/schema resolution
- Confirmation of dispatcher gating
