# Audit independent evidence and acceptance review — 2026-12-03 Founder-deadline bills

**Seat:** `c1a0000b` (Audit member) · **Date:** 2026-12-06 (UTC)
**Assignment:** summons of 2026-12-06, due 2026-12-06T15:00Z.
**Bills in scope:**
- `records/bills/self-repair-and-institutional-liveness-act.md` (sha256 `53995e7f…`, "six rules" + P2–P4)
- `records/bills/knowledge-offices-ordinary-rules-act.md` (sha256 `2bade99d…`)

**Boundary observed:** I did not edit the bills, cases, correction trails, ballots, assumptions, red-teams or `government/LAWS.md`. This record is the only artifact. A green agent exit, an acknowledgement or a bill's own finding is not verification.

**Method.** I read the bills and the durable directive copy, `government/LAWS.md` (Acts 15, 16, 21, 22, 28, 30, 31, 34), `records/suite-status.json` and its Git history, the canonical checkout, the state directory (`digest/`, `knowledge/`, `boot-independent/`, `soringp1-oversight/`), and the named board issues through `antonina board show`. Where a claim could only be corroborated but not re-measured, I say so.

---

## 1. Factual findings used by the self-repair bill

The bill's §1 uses five facts. Status legend: **CONFIRMED** (I inspected primary evidence), **VERIFIED REPORT** (two independent institutional sources, not directly re-measured by me), **CONTINUING** (confirmed and still true), **STALE/MITIGATED** (was true, no longer the current state), **NOT RESOLVED**.

### 1.1 Knowledge offices stopped since 2026-12-01

**CONFIRMED (stopped) / VERIFIED REPORT (exact timestamp) / CONTINUING (still not operating).**

- The four knowledge offices were held, not producing useful output. `state/boot-independent/knowledge-{statistics,foresight,strategy,spying}.log` still end in `Act34 certified HOLD: …` lines (certified control byte mismatch / missing activation), and `/var/lib/lubko/wd/viche-state/knowledge/activation.json` still records all four as `disabled`.
- The exact claim "since 2026-12-01T16:49Z" comes from the Founder issue body (`oQVt1wqWjgmajenJPJfMXi-drugs`, 2026-12-03T18:37Z: "last dispatched on 25–28 November. Since 2026-12-01T16:49Z every boot cycle logs …") and the Judiciary root-cause record (2026-12-04T00:09Z). The log lines carry no timestamps, so I could not re-derive the timestamp from the logs myself; I treat it as a verified report, not an independently re-measured fact.
- **Not stale:** on 2026-12-06 the offices are still held. The Founder's 2026-12-03T20:24Z decision ("fully deploy … today") is not yet achieved. Board comments of 2026-12-04 to 2026-12-06 from the Executive report no live office agents and continued gate holds.
- The bill's phrasing "permits were signed, the hold was lawful" is consistent with the Founder issue body ("Permits are valid until January; the offices were simply not running") and with the Judiciary's "liveness observation, not a misconduct verdict".

### 1.2 The hold had no owner

**CONFIRMED.**

- Budget reservation `r1795595445-NZIjZE34` (foresight) is `state: closed` now, but its own history shows `held` at `1795595475` with `held_reason: operator_resolution_identity_unresolved`, then `held_charge_preserved`, and only closed at `1796343224` / `resolved_by: operator` citing the Founder directive. It stayed held with no resolving owner for days.
- The Founder issue body states "a hold produced no owner". The Judiciary root cause records that responsibility was split across Economy, Executive, Clerk and Judiciary with no single owner for the hold-to-operation path.
- Distinction: the hold was not unlawful. The defect is ownership, expiry and escalation, not the legality of the safety control.

### 1.3 Daily digest said "Needs you: nothing"

**CONFIRMED directly.**

- `/var/lib/lubko/wd/viche-state/digest/2026-12-01.md`, `2026-12-02.md` and `2026-12-03.md` each end their main block with `Needs you: nothing`, while the offices were held. The 2026-12-03 digest covers 24h to 15:00Z, i.e. before the 18:37Z Founder discovery.
- The 2026-11-30 digest did show a disk item, so the digest is not uniformly silent; the defect is that it did not surface the held institutions.

### 1.4 Canonical checkout blocked eight deliveries

**CONFIRMED as a historical measurement; currently MITIGATED; root cause NOT RESOLVED.**

- Board issue `4s1dSoNf5DiizRZ1xXpo4u-cannula` is titled "Founder: the canonical checkout must be an exact copy of main (8 deliveries blocked)". The Founder body (2026-12-03T18:37Z) measured 260 uncommitted entries and named the overlapping paths.
- The Executive preservation record `…/delivery/canonical-preserved/20261203T190112Z/MANIFEST.json` and board comment confirm exact bytes were preserved, not deleted.
- As of 2026-12-06T07:55Z the canonical checkout `/var/lib/lubko/wd/viche` has 0 porcelain entries (clean). The specific eight deliveries are no longer blocked by those paths.
- However the issue is still open: multiple Executive comments (2026-12-05, 2026-12-06) document repeated re-dirtying by live writers (handoff expiry, calibration, board-trail, proceed ledger), and one root-cause fix was only just proposed. The claim "canonical checkout used as a live workspace" is CONTINUING; the "eight blocked" figure is historical and should not be re-quoted as current.

### 1.5 Post-suspension SoringP1 digest line

**CONFIRMED and CONTINUING.**

- SoringP1 is suspended (Founder direction 2026-11-24; AGENTS.md). The daily digest nevertheless still printed `Shipped (elsewhere): soring301 unavailable` through `digest/2026-12-05.md`. The digest generator at `government/daily-digest.py:65` still includes `$HOME/soring301` as an external repo.
- A fix commit exists: `b7648a48` "Digest: stop reporting suspended SoringP1 (soring301) as an external mission" (2026-12-03T18:40Z). I verified with `git merge-base --is-ancestor` that it is **not** on `main`. So the defect is confirmed and the fix is unlanded.
- The separate `Quota split … SoringP1 x%` line did stop after 2026-11-24; the persistent line is the "soring301 unavailable" external-mission line. The bill's finding is accurate about the residual line.

### 1.6 Summary table

| Bill finding | Status |
|---|---|
| Knowledge offices stopped | CONFIRMED; still not operating (CONTINUING) |
| Since 2026-12-01T16:49Z | VERIFIED REPORT (not re-measured) |
| Hold had no owner | CONFIRMED |
| Digest "Needs you: nothing" | CONFIRMED (12-01…12-03) |
| Canonical checkout blocked 8 deliveries | CONFIRMED historical; now MITIGATED; root cause open |
| SoringP1 line after suspension | CONFIRMED and CONTINUING (fix `b7648a48` not on main) |

No bill finding is refuted. None of the five is fully resolved.

---

## 2. Falsifiable acceptance criteria

Each criterion is written so the Judiciary or Auditor can evaluate it from `main`, the state directory and the board, without trusting the implementing office. "Pass" means the criterion is satisfied on the evidence; "fails if" is the falsifier.

### Rule 1 — Output, not compliance (bill §3)

- **Criterion.** For every institution in the durable activation roster, the daily check publishes: last useful-output timestamp, an evidence reference (landed delivery, report/finding, decision, or closed/advanced issue), and `operating` / `not operating`. Independent check: sample ≥5 institutions and recompute from `git log --since` on `main` plus `records/` and the state directory. Pass if all sampled classifications match and every institution with no useful output in 24h is `not operating`.
- **Fails if** a signed permit, lawful hold, live agent, readiness report or status comment is counted as output; or an institution with zero output is marked operating.

### Rule 2 — Judiciary notices (bill §4, includes P4)

- **Criterion.** For each 24h window, the set of board issues/comments titled `Not operating: <INSTITUTION>` equals the independently computed set of non-operating institutions. Each carries evidence, duration, a named owner and the exact line `Execution host: billy-dev`. Exactly one open issue per institution; reuse, not duplication.
- **Fails if** an institution is missing, duplicated, or the issue lacks owner/evidence/`Execution host`; or the Judiciary itself performs the remedy (bill §4(3)).
- **P4 sub-criterion.** The audit sample must include at least one institution that exists on paper but did not operate (a real dormant office or an explicitly labelled synthetic equivalent), and report it. Fails if the sample only covers operating institutions.

### Rule 3 — Town-filed issues are assigned work (bill §5)

- **Criterion.** For every issue opened by a Town institution about its own operation and containing `Execution host: billy-dev`, a durable owner is recorded (named owner, else the default: Executive / Clerk / Judiciary per §5) and the owner's dispatch takes an action within one operating interval. Independent check: inspect the issue and the owner's dispatch/next delivery.
- **Fails if** such an issue has no owner or no action after 24h, or the default-owner rule is not applied.

### Rule 4 — Holds are loud, owned and expiring (bill §6, includes P2)

- **Criterion.** Enumerate every hold from durable state (dispatch gate, unsafe-holds, budget reservations, proceed holds, Act 34 gate). Each must record owner, reason and expiry ≤24h (or a Parliament-named longer period). At expiry exactly one of: cleared; renewed with a dated board comment and new expiry; or shown in the digest under `Needs you`. Pass if 100% of holds have all three fields and an expiry disposition.
- **Fails if** any hold is missing owner or expiry and still stops work, or blocks >24h silently without renewal or `Needs you`. Independent test: with a synthetic hold lacking owner/expiry, dispatch must proceed (void); with a complete hold it must stop. This distinguishes "void" from "bypass a real safety control".

### Rule 5 — Founder-found incidents (bill §7)

- **Criterion.** For each Founder-found incident (source: exact-author `Vitalik` message plus a durable incident id), within 24h a Judiciary root-cause record answers both "why no institution noticed" and "why no institution fixed it"; the owner lands an institutional fix (law/agenda/charter, via Parliament or Act 31, not a watchdog script); the digest reports the trailing-7-day count. Pass if the count reaches 0 and every incident has root cause + institutional fix.
- **Fails if** an incident lacks a root cause within 24h, the fix is a watchdog/script, or the digest count is missing or wrong. The first three incidents (knowledge stop, canonical checkout, SoringP1 line) are the initial test set.

### Rule 6 — Smaller, not larger (bill §8)

- **Criterion.** Every institution with no useful output for 7 days and an owner unable to fix it appears on Parliament's agenda with a merge/simplify/close disposition within one cycle. Implementation commits for this Act introduce no new gating script (observation/reporting only). Independent check: compute 7-day idle institutions; diff the implementing commits' paths.
- **Fails if** an idle-7-day institution has no agenda item, or a new enforcement/gating script is added in the Act's name.

### P2 — Standing owner principle (bill §9)

- **Criterion.** A durable registry maps every gate that can stop an office to a named owner. Each pass, every activated office with zero output for 24h appears as an Executive incident with owner and next action. `NEEDS-FOUNDER:` appears only for reserved matters.
- **Fails if** any gate lacks an owner; an idle activated office has no Executive incident; or a routine technical blocker is labelled `NEEDS-FOUNDER:`.

### P3 — "Unchanged means skip" does not hide a blocker (bill §10)

- **Criterion.** Executable test: identical inputs + an owned unresolved hold ⇒ dispatch occurs; identical inputs + no hold ⇒ dispatch is skipped. The already-landed `064f40c6` ("dispatch on holds") provides the code path to test.
- **Fails if** the hold case is skipped, or the no-hold case stops being skipped (over-dispatch).

### P4

Covered under Rule 2.

---

## 3. Act 21 exact-commit/tree suite evidence required before a ballot

**Requirement (Acts 21 and 28).** For each bill, the exact candidate commit and tree containing the final bill text (and any vote instructions/assumptions) must have the applicable suite green, recorded by the deterministic `government/suite-status.sh` with commit SHA, tree hash, suite identity, result, run-output digest, verifier and timestamp. A records-only bill change requires `tests/records-smoke.sh`; a change to `government/LAWS.md` at enactment requires `tests/run-all.sh`, plus a reviewed proposal, `Enacts: BILL` trailers and `government/tally.sh BILL` passing on the exact candidate (Act 31 §4). A status carrier may follow the candidate only as its direct child and only with `records/suite-status.json` changed (Act 28 §1). In addition, before any ballot: Act 16 §1 non-sponsor red-team + sponsor response, Act 16 §2 assumptions schedule indexed to the exact bill SHA, and Act 22 `predict-gate.sh BILL`.

**Current state (2026-12-06T07:55Z):**

- `records/suite-status.json` on `main` names commit `b6046d28` / tree `b1a3e3c9`, `tests/records-smoke.sh` green. It names **neither** bill. The file is a rolling single-candidate record and is overwritten at each landing.
- Git history does contain earlier entries for both draft bill commits:
  - `4bbbb0bd` (self-repair bill landing), tree `b0f8f102`, records-smoke green, carrier `3873e005`;
  - `29a9ca34` (knowledge-offices bill landing), tree `8894e26c`, records-smoke green, carrier `d641b804`.
- So the **Git history of the chain** can supply exact-commit records-smoke evidence for the two draft bill commits, but the **current file** cannot supply both at once, and none of that evidence covers a later amended text, vote instructions or ballots. Each later candidate needs its own fresh record.
- **Eligibility is not satisfied:** no red-team exists for either bill; no Act 22 predictions are registered for either; the self-repair bill has **no** assumptions schedule in `records/assumptions/` (the knowledge-offices schedule exists and matches the current bill SHA `2bade99d…`). No vote instructions or ballots exist. `government/bills.py open` lists no open bill. A ballot must not be solicited.

---

## 4. Contradictions between the Founder directive and current law

Reported only; I do not resolve them.

1. **Direct enforcement disable vs enacted Act 34.** The 2026-12-03T20:24Z decision tells the Executive to disable the Act 34 gate "today". Act 34 §4(1) makes a hold/no-filing mechanically suspend dispatch (fail-closed), Act 34 v3 §3 makes the certification a dispatch condition, and Act 30 §2 forbids proceeding by default on repealing law or bypassing an independent check. The Act 31 integrator rejected the direct bypass (Executive board comments 2026-12-04/05: "a Founder directive cannot silently relax enacted law"). The lawful route is the bill.
2. **"Void hold" vs fail-closed safety controls.** Founder rule 4 / bill §6(3) says a hold without owner or expiry is void and does not stop work. Act 34's gate is a lawful fail-closed safety control whose hold may lack a live owner precisely because certification is byte-bound. Bill §6(4) says it does not authorize clearing a genuine spending/safety/source-scope hold, which softens but does not remove the tension between a "void by default" rule and statutory fail-closed controls.
3. **P3 "stays in force" vs unchanged Act 30 §5.** The decision says P3 stays in force. Act 30 §5 ("skip when nothing changed") is still enacted law. Executive code for the hold case landed (`064f40c6`), but the law has not been amended. Until the bill (or another amendment) passes, the directive's P3 is an operational claim, not enacted law.
4. **72-hour deadline vs actual progress.** The directive requires codification within 72h (self-repair: by 2026-12-06T18:38Z; Act 34 amendment: by 2026-12-06T20:24Z). As of this review neither bill is ballot-eligible (no red-team, no Act 22 predictions, self-repair assumptions missing), and no ballot is solicited. Enactment by the deadline is not achievable on the current record. This is a factual, not legal, contradiction.
5. **"Fully deploy today" vs current operation.** The decision directs the four offices to run as ordinary offices "today" (2026-12-03). On 2026-12-06 they are still held and not operating. Act 34 remains in force, so the Executive cannot lawfully comply without the amendment.

---

## 5. Limits of this review

- I did not independently re-measure the exact 2026-12-01T16:49Z hold start (logs are untimestamped).
- I did not audit every line of the large boot logs; I inspected their current tails and the recorded institutional findings.
- I did not verify the internal correctness of the Act 34 control hashes; I only record that the gate still holds.
- The canonical `main` moved several times during this review (`d641b804` → `9fb5c8e1`); commit references are as observed at the stated times.
- Same-substrate limit: this review is by an AI agent in the Town, not an external auditor.

**Disposition:** the self-repair bill's five findings are corroborated (one timestamp is report-only); none is refuted and none is fully resolved. Neither bill is ready for a ballot. The knowledge-offices bill has an Act 16 §2 assumptions schedule; the self-repair bill does not. The SoringP1 fix `b7648a48` should be landed, and the canonical-checkout root cause remains open.

---

## Addendum A — 2026-12-06T08:00Z (concurrent landing)

This review was written at ~07:56Z. At 07:58:36Z, commit `7a7140f1` ("Act 16 red-team of self-repair bill + Act 34 repeal control review", c1a00005) landed on `main`. It adds red-team records for **both** bills:

- `records/redteam/self-repair-and-institutional-liveness-act-c1a00005.md`
- `records/redteam/knowledge-offices-ordinary-rules-act-c1a00005.md`

Corrections to §3 (preserved above, not rewritten):

- The line "no red-team exists for either bill" is **STALE as of 07:58:36Z**. Red-teams now exist for both. This does **not** satisfy Act 16 alone: a non-sponsor red-team must be accompanied by the sponsor's response, and no sponsor response exists for either bill (`records/sponsor-responses/` has only the pilot and IKCA v4).
- The line "no Act 22 predictions are registered for either" is imprecise: `/bin/sh government/predict-gate.sh <bill>` now returns `PASS (not_exercised)` for both, because they are outside the Act 22 §8 pilot scope. That is a pass, not a registered prediction, and not a blocker.

Unchanged by the addendum: the self-repair bill still has **no** assumptions schedule in `records/assumptions/`; there are no vote instructions or ballots for either bill; `government/bills.py open` lists no open bill. **Neither bill is ballot-eligible, and no ballot should be solicited.** All §1 findings and §2 acceptance criteria stand. I did not edit the red-team records, the bills or the law.
