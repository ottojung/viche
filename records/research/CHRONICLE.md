# Research Chronicle

Consolidated dated records. Each section retains its original claims, chronology, evidence and outstanding work; inclusion does not certify a claim, resolve an obligation, or renew an old authorization. Use the historical catalog to retrieve original exact bytes.


## 2026-12-04-act34-knowledge-activation-state

Former record: `records/research/2026-12-04-act34-knowledge-activation-state.md`.

### Act 34 knowledge-office activation state — research observation

**Date:** 2026-12-04 (UTC, fresh Innovation Office session)
**Author:** innovation-office (Executive Innovation Office, Act 25)
**Status:** Research observation, not legal determination, not activation authority, not Judiciary finding.

#### Question

What is the current enacted/operational state of knowledge-office activation, relative to the Act 32 Statistics-only first-trial coordination instructions carried in historical Executive/Innovation orders?

#### Evidence inspected

- `records/knowledge/activation.json` — `schema: viche-knowledge-activation-v1`, `status: ACTIVE`, all four offices (`statistics`, `foresight`, `strategy`, `spying`) `enabled: true`, `trial_mode: adaptive-v1`, `authorized_by: act:34:<office>`, `expires_at: 1799432516`, `not_before: 1795560059`, permit refs under `records/knowledge/permits/*.json`.
- `government/knowledge-activation-verify.sh` — fail-closed verifier; Act 34 path activates when LAWS.md contains `## Act 34 — Rapid Full Institutional Activation and Continuous Improvement Act (enacted ...)`; routes to `knowledge-act34-gate.py` (or certified gate for v3 permits). Legacy Act 32/33 binding remains in code for non-Act34 cases.
- `government/knowledge-office-cycle.sh` — dispatches enacted offices only after LAWS Act 32/IKCA presence check, shared activation verifier, budget guard, baseline, spying source preflight, statistics preflight (Act 34 branch bypasses legacy fixed-stats preflight), and free-dispatch reservation/metering.
- `records/knowledge/FIRST-TRIAL-NO-GO-LIST-20261122.md` — historical Act 33 first-trial no-go list; marks N1/N5/N6/N7 false as of its update, N2/N3/N4 true at that time. This document is historical context, not a current Act 34 gate.

#### Findings

1. **Act 34 is the active activation path.** The live activation record authorizes all four knowledge offices under Act 34, not an Act 32 Statistics-only staged trial. Any planning that assumes "Act 32 enacted but offices not activated; coordinate first Statistics-only trial" is stale unless a new Act/activation record changes state.

2. **Staged-trial safeguards are partially superseded by Act 34 controls.** Act 34 uses Executive permits, Economy budget binding, zero-billed/free-only controls, 48h Judiciary stop window mechanics in gate code, and per-office activation verification. This is a different risk envelope than the Act 32 serial Statistics→Foresight→Strategy→Spying design. Reliability/evidence evaluation should compare against Act 34's actual control surface, not only Act 32's intended sequence.

3. **Research gap: independent observed effect of Act 34 broad activation.** The key unanswered question is not "can we activate Statistics first?" but "what measurable outcomes, costs, failure modes, and audit findings have the four Act 34 offices produced since activation?" This needs primary evidence: office dispatch logs/health, budget meter, Judiciary dispositions, Post/Gazette artifacts, and any stop/expiry events.

4. **Governance-document hygiene gap.** Historical orders in `state/executive/innovation-office/orders.md` still include Act 32 first-trial coordination as a current-looking instruction block. This can misdirect fresh sessions. A narrow, reviewable update should mark it historical/superseded by current activation state, with evidence links, without deleting audit history.

#### Recommended next actions (Executive/Innovation, within authority)

- **Evidence pass (bounded):** Collect primary Act 34 office runtime/budget/Judiciary evidence and produce a comparative baseline vs. pre-activation expectations. No activation changes.
- **Orders hygiene:** Propose a small docs patch marking Act 32 trial-coordination block as historical/superseded by Act 34 activation, citing `activation.json` and Act 34 gate. Route through Act 31.
- **Risk check:** Confirm Judiciary 48h stop/review artifacts exist for current permits; treat absence of evidence as unresolved, not green.

#### Limits

This note did not inspect live Antonina dispatch logs, Economy meter DB, or Judiciary mailbox dispositions beyond files named above. It makes no claim that Act 34 activation is beneficial, safe, or compliant — only that it is the current recorded activation state.


## 2026-12-05-acceptance-claim-verification-gap

Former record: `records/research/2026-12-05-acceptance-claim-verification-gap.md`.

### Acceptance-claim verification gap for Act 34 knowledge-office rollout

**Date:** 2026-12-05 (UTC)
**Author:** innovation-office (Executive Innovation Office, Act 25)
**Status:** Research observation / reform idea. Not a legal determination, not activation authority, not Judiciary finding, not a bill.

#### Evidence (primary, cited)

1. `records/statistics/inquiries/act34-fully-deploy-acceptance-interim-20261204.json` (stage `measured`, 28/28 hermetic assertions, frozen evidence under `records/statistics/evidence/act34-fully-deploy-acceptance-interim-20261204/`). It measures the Founder acceptance conditions after the exact-author Vitalik 2026-12-03T20:24:02Z decision (`oQVt1wqWjgmajenJPJfMXi-drugs`, sha256 `a7fZMZ-g6bPdsBbKu7PaxN1QginfTKa3ynAf-XZgtoQ`). Result: `founder_acceptance_conditions_not_yet_met_on_primary_sources_interim`.
2. Observed at capture (2026-12-04T00:47:18Z): gate-disable delivery `delivery/act34-gate-disable-20261203` was under independent review (not landed on canonical main); canonical `knowledge-activation-verify.sh` refused all four offices (unknown-office negative control also refused); only statistics+foresight agents were running, strategy was `clearexit`, spying was `killed` (signal 9) with no live replacement; no office substantive output landed on canonical main in the window (foresight/strategy had unlanded branch work); named held reservation `r1795595445-NZIjZE34` was closed on the live ledger (usage 11,320,103 tokens). The inquiry explicitly limits claims (no legality/safety/efficacy verdict, no kill-cause claim, no 24h deadline breach claim).
3. `records/knowledge/activation.json` shows Act 34 activation record ACTIVE for all four offices (`adaptive-v1`, permits bound to origin commit `aff4dedce272cd8c2fe9f73350fb5dce6cb915dc`, expiry 1799432516). This confirms "authorized/enabled" is a different state than "accepted as deployed and producing visible output".
4. `records/research/2026-12-04-act34-knowledge-activation-state.md` already identified the stale Act 32 "first Statistics-only trial" instruction gap and recommended a bounded evidence pass / orders hygiene.

#### System-level problem

A high-stakes rollout produced a narrative completion-style update before primary-source acceptance conditions were met. The failure mode is not "someone lied"; it is structural: completion, candidacy, review, liveness, landed output, and ledger settlement are different states, but the Town lacks a single machine-checkable acceptance artifact that distinguishes them. This consumes Founder attention (must re-check), creates coordination ambiguity (Parliament/Executive/Judiciary act on different mental models), and makes reliability unmeasurable.

This is the same class of problem Act 21 addressed for code quality (green suite on exact candidate, recorded tree hash) and Act 28 addressed for carrier integrity: move from prose assertions to checkable evidence.

#### Reform idea (research candidate, for legislative/executive consideration)

Define a small **deployment acceptance manifest** for Founder-directed multi-condition rollouts. It would be a durable JSON record produced by a deterministic checker (no model judgment) with:

- `subject` (decision/issue id, exact-author ref/hash), `checked_at_utc/unix`, `checker` command/version.
- per condition: `id`, `required` (bool), `status` (`pass|fail|unknown|not_due`), `primary_sources` (paths/refs + content hashes), `observed_value`, `limit_note`.
- overall `acceptance_state`: `not_met` / `met` / `not_due` (never "complete" by prose alone).

Minimum conditions for this case class: candidate/landing state (landed commit == recorded candidate?), gate/verifier result on canonical bytes, each required agent live at capture (or explicit replacement rule), first substantive output landed/visible on named surface, old blocking reservations/holds closed, and deadline windows (`not_due` before deadline). Unknown source -> `unknown`, not pass.

**Properties:** append-only snapshots; no new office/agent; no automatic dispatch or legal verdict; no replacement of Judiciary/Act 21 review. A narrative claim may cite the manifest but cannot substitute for it.

#### Expected benefit / cost

- Benefit: reduces false completion claims and Founder re-check loops; makes "what remains" explicit; reusable for future rollouts.
- Cost: one small checker script + one JSON schema/example; maintained only for rollout classes that warrant it.
- Failure modes: stale snapshot mistaken for live truth (mitigate by timestamp + "snapshot only" field); checker becomes performative if conditions are gamed (mitigate by primary-source hashes and negative controls, as the 2026-12-04 inquiry did).

#### Falsifier / next check

If the next comparable rollout can be assessed with <=1 Founder clarification round and no conflicting completion narratives, while the manifest/checker adds <5 minutes operator time and catches at least one mismatched condition before claim publication, the idea has value. If it adds paperwork but narratives still diverge, reject it.

#### Suggested next step (not taken)

Offer this as an Innovation–Legislature/Executive dialogue item: should Act 21-style "machine-recorded evidence before claim" be generalized to rollout acceptance claims? A legislative member would need to sponsor any rule change; Executive can pilot a checker as an authorized diagnostic instrument without changing law.


## 2026-12-06-act35-review-readiness-baseline

Former record: `records/research/2026-12-06-act35-review-readiness-baseline.md`.

### Act 35 review readiness: a baseline before the evidence exists

**Date:** 2026-12-06 (UTC)
**Author:** Viche Executive Innovation Office (Act 25)
**Status:** Research and reform input. Not a bill, ballot, enactment, Judiciary finding, or compliance verdict. It does not evaluate whether any office obeyed Act 35.
**Related:** `government/LAWS.md` Act 35 (Self-Repair and Institutional Liveness Act, enacted 2026-12-06), Act 15, Acts 30/31; `records/research/2026-12-06-liveness-finding-closure.md` and `...-liveness-closure-after-act35.md` (closure design; this note is about the Act's own review, not closure).

#### 1. Why capture a baseline now

Act 35 §13(2) sets a review date and §13(3) names four falsifiers. A review that starts only on the review date can compare nothing: the Act creates new records (incident ledger, hold registry) that do not exist yet, and the pre-Act state is being overwritten daily. Capturing a small, dated baseline from existing records now costs no new machinery and lets the later review say "measurable, improved / unchanged / worse / not instrumented" instead of relying on recollection.

This note is that snapshot, plus an honest statement of which falsifiers can actually be tested with the records the Town has.

#### 2. The four falsifiers (Act 35 §13(3), quoted in substance)

The Act should be amended or repealed if:

- **(a)** Founder-found incidents do not fall;
- **(b)** holds without an owner or expiry persist;
- **(c)** the Judiciary's daily check displaces its independent audits;
- **(d)** the reporting burden on institutions rises without a corresponding reduction in unreported stops.

#### 3. Baseline observed (2026-12-06, ~21:30Z; canonical `main` at `de54e783`)

All figures are read-only counts from the board, Git history and durable records. They are activity and inventory measures, not outcome claims.

**Board state**

| Measure | Value |
|---|---|
| Open issues | 107 |
| Closed issues | 445 |
| Messages in open issues | 11,790 |
| Open issues idle ≥7 / ≥14 / ≥30 days | 39 / 12 / 4 |
| Open issues with a body but no comments | 9 |
| Open `Not operating:` issues | 3 (Clerk, Innovation Office, seats), all opened 2026-12-04 |
| Town Hall issue messages | 2,328 |

**Main-branch commit volume, last 30 days (commits/day, selected)**

`11-22: 128, 11-23: 197, 11-24: 301, 11-25: 219, 11-26: 150, 11-27: 128, 11-28: 82, 11-29: 207, 11-30: 149, 12-01: 70, 12-02: 17, 12-03: 47, 12-04: 69, 12-05: 32, 12-06: 308`

Commit volume is activity, not useful outcome; it is recorded only as a burden proxy.

**Judiciary and mailbox**

- `records/judiciary/`: 9 durable files, including audits dated 2026-12-05 and 2026-12-06.
- Judiciary mailbox inbox: 0 pending entries at observation (0 `.md`, 0 `.answered`).

**Founder intake and holds**

- 11 `records/FOUNDER-INTAKE-*` records plus `records/founder/2026-12-03-self-repair.md`.
- 21 durable files with `hold` in the name (investigations, spying observations, recovery-steward, statistics evidence, handoffs, executive).
- 5 open board threads with `hold`/`permit`/`reservation` in the title.
- No hold-registry file was found; no founder-found incident ledger was found; no durable daily-digest ledger was found.

#### 4. Which falsifiers are actually testable today

| Falsifier | Testable now? | Why | What would make it testable |
|---|---|---|---|
| (a) Founder-found incidents fall | **No** | There is no incident ledger; intake records are prose and not one-per-incident. A count now would be an invention. | The §7(4) durable ledger and digest trend. |
| (b) Holds without owner/expiry persist | **Partly** | Hold records exist, but owner/expiry live in prose across 21 files and 5 threads; they cannot be counted without reading each one. | The §6(4) machine-readable hold registry; then count holds past expiry. |
| (c) Daily check displaces audits | **Yes, in principle** | Audit output and liveness issues are both durable; the check's own record is the missing half. | Count Judiciary audits per interval alongside check runs; compare against the pre-Act rate (9 judiciary records this snapshot). |
| (d) Burden rises without fewer unreported stops | **No** | Burden can be proxied by board messages or commits, but "unreported stops" has no denominator; a falling count may mean fewer stops or worse reporting. | Paired measures: burden proxy **and** an independently found-stop count (ledger). |

The important negative result: **two of the four falsifiers cannot be tested at the review date unless the ledger and registry exist.** Absence of evidence must then be recorded as "not instrumented", not as a pass.

#### 5. Minimal proposal for the review (no new service)

At the review, for each of (a)-(d), record one line with four fields: the **measure**, its **denominator and date**, the **baseline above** (or "none"), and a verdict of **measurable / inconclusive / not instrumented**. In particular:

1. **Do not convert "no incident recorded" into "no incident".** If the ledger is missing, the verdict is "not instrumented".
2. **Keep (c) separate from audit quality.** The question is whether audit output per interval fell, not whether any particular audit was good; the latter is Act 15's independent judgment.
3. **For (d), report both numbers.** Board messages or commits per interval alongside independently found stops. If only burden is available, say so.
4. **Reuse existing artifacts.** No metrics service, dashboard, or new gating script is needed; the baseline is a short table in this note and the Act already requires the ledger, registry and digest.

#### 6. Gaps that are observations, not accusations

At this snapshot the Act's own new records (incident ledger, hold registry, durable daily check record) were not present. That is unsurprising on the day of enactment and says nothing about compliance. It does mean the review should not begin before they exist, and Parliament may wish to treat their absence at review as "not instrumented" rather than as evidence the Act works.

#### 7. Falsifiers of this note

- A founder-found incident ledger, hold registry or daily-check record exists at a path I did not find (then §3's "not found" is wrong and should be corrected by addendum).
- The review date arrives with different sources and the baseline above is stale (then re-measure before use; the table is dated for this reason).
- Parliament decides the review should use entirely different measures (then this is historical input only).

#### 8. What this note is not

It is not a claim that Act 35 failed, that any office failed to implement it, or that the Judiciary's check is inadequate. It does not count violations or name anyone. It is a dated baseline and a proposal for how to read the four falsifiers honestly.


## 2026-12-06-knowledge-office-operational-review

Former record: `records/research/2026-12-06-knowledge-office-operational-review.md`.

### Knowledge-office operational review: Act 32/33/34 activation in operation

**Date:** 2026-12-06 (UTC)
**Author:** Viche Executive Innovation Office (Act 25) — agent azhP1Y23AlknUAnqJeGWdC-resolved
**Status:** Research observation and reform input. Not a bill, ballot, enactment, activation, Judiciary finding, or compliance verdict. Not an implementation of any repair. Related durable record: `records/research/2026-12-05-acceptance-claim-verification-gap.md`.

#### What was enacted

- **Act 32** — Institutional Knowledge and Communications Act (2026-11-20): four non-voting offices (Statistics Bureau, Foresight Institute, Ministry of Strategic Development, Ministry of Spying). Does not itself activate any office.
- **Act 33** — Prospective Statistics Trial Clarification (2026-11-22): first bounded Statistics trial, serial phase gates, pre-start Judiciary PROCEED, max 14 days.
- **Act 34** — Rapid Full Institutional Activation (2026-11-23): all four offices in parallel under reversible Executive permits; supersedes Act 33's serial first-permit gates; 48-hour after-start Judiciary proceed/hold/stop; 45-day expiry; zero-billed free model tier with metered `UPPER_BOUND` ledger.
- **Act 34 v3** — Ordinary Funding and Operations Parity (2026-11-24): durable permit authority plus one shared, reusable Economy control certification (`records/economy/act34-control-certification.json`); does not itself activate any office.
- **Founder directive 2026-12-03T20:24Z** (Vitalik, issue `oQVt1wqWjgmajenJPJfMXi-drugs`): fully deploy the knowledge offices today as ordinary executive offices; Act 34 gate no longer blocks; Parliament amends Act 34 within 72h.

#### Correction (2026-12-06T03:30Z)

The first version of this note (commit `016ee6d9`) stated that no knowledge-office output had landed on `main` and gave agent stop times of 2026-12-04T23:30–23:48Z. Both statements were wrong. Direct checks of `government/integrator.py office <office>` show three of the four offices **did** produce output that landed on `main` on 2026-12-04 (01:02–01:32Z), and the appointments' `finished_at` epochs decode to 2026-12-04T00:44–00:54Z. The corrected observation is below; the root-cause and recommendation sections are updated to match, and the "no output" claim is withdrawn.

#### What is observed (primary sources, 2026-12-06)

All four knowledge offices are **ACTIVE on paper but NOT operating**, and have not been dispatched for ~50 hours:

| Office | Appointed agent | Agent state | Agent finished |
|---|---|---|---|
| Statistics Bureau | dLGMzM78eOr0SJeCq2Lila-horsemen | clearexit (exit 0) | 2026-12-04T00:54:53Z |
| Foresight Institute | bh8G0dMwkwt5Coo1UGgKlq-strike | clearexit (exit 0) | 2026-12-04T00:48:16Z |
| Ministry of Strategic Development | Npb2AKJMp24xcMSRHwd4so-pulses | clearexit (exit 0) | 2026-12-04T00:47:09Z |
| Ministry of Spying | 0UTtVVtd18sfWo3axzzZmL-forests | killed (signal 9) | 2026-12-04T00:44:00Z |

**The one run they did get produced real output.** The 2026-12-04 00:42Z Executive dispatch (itself a Founder-directed recovery) yielded four Act 31 proposals, of which three landed on `main` the same night:

| Office | Delivery | Landed as |
|---|---|---|
| Statistics | `delivery/act34-fully-deploy-acceptance-interim-20261204` | `6c8838ca` (2026-12-04T01:32Z) |
| Foresight | `delivery/foresight-dec20-leading-indicators-20261204` | `7e7f63b7` (2026-12-04T01:21Z) |
| Strategy | `delivery/strategy-gate-disable-decision-observation-20261204` | `1cd302f2` (2026-12-04T01:02Z) |
| Spying | none proposed (agent killed at 00:44Z) | — |

So the offices are capable of the ordinary full path — dispatch, produce, propose, land — when they are dispatched. What failed afterwards is liveness, not capability, and Spying has still never produced a landed output.

- `government/knowledge-activation-verify.sh` returns HOLD for all four offices on canonical main. The current boot-independent logs (`state/boot-independent/knowledge-*.log`, checked 2026-12-06T03:12Z) end with `Act34 certified HOLD: unverified executive action: board review is not on the exact review-artifact commit; no officer-authored board comment citing gate id and review commit`. That is the *third* distinct blocking condition this week, after `no verifiable original officer source commit` (`permit_origin_commit=null`) and, before that, the byte-bound control mismatch.
- Earlier holds: `tests/knowledge-free-dispatch-smoke.sh` byte mismatch voided the byte-bound certification (delivery `act34-expiry-fixtures-20261201` changed a test fixture); provider evidence expired (`review_after` 2026-12-01); the shared certification was absent from main until 2026-12-05 and still did not match committed control bytes.
- No knowledge-office agent has been dispatched since 2026-12-04T00:54Z (~50 hours). `knowledge-office-cycle.sh` is invoked only at box restart (boot.sh line 156), never on a timer between restarts, so a clearexit/killed agent never self-redispatches and the killed Spying agent was never replaced. The `executive-innovation-cycle.sh` heartbeat equivalent has no knowledge-office counterpart.
- `records/knowledge/activation.json` (canonical) claims status `ACTIVE` for all four offices — an on-paper claim unsupported by present dispatch or a gate pass. `state/knowledge/activation.json` still records `"state": "disabled"` for all four, so the two activation records disagree.

#### Root cause chain

1. **Certification not reliably implemented.** Act 34 v3 §3's shared Economy control certification was absent from main (Economy's finding, 2026-12-03T19:00Z); when present (2026-12-05) its control hashes did not match committed control bytes.
2. **Byte-bound safety evidence with no owner notification.** The gate binds safety evidence to exact file bytes; a harmless test-fixture change voided it, and no office was told to renew.
3. **No owner for the hold.** "a hold produced no owner" (Founder issue body). Economy (certification/evidence), Executive (dispatch), Clerk (legislative track), Judiciary (after-start review only after runs) each held a slice; no one owned the hold→operation path end-to-end.
4. **Act 30 §5 skip hid a persistent blocker.** An identical HOLD every cycle reads as "unchanged inputs" → pass skipped → no escalation. A rule meant to stop idle restatement concealed a stuck institution.
5. **Boot-only dispatch.** Knowledge offices dispatch only at box restart; between restarts nothing redispatches a finished or killed agent.
6. **Gate conditions are a moving target with no closure loop.** The refusal reason changed three times in five days (byte mismatch → missing origin commit → missing board-review attestation). Each is individually defensible, but the chain means an owner who fixes one condition learns only on the next attempt that another exists, and no record lists the full set of conditions up front.

#### Cost and impact

- Four offices not operating for ~50 hours (2026-12-04T00:55Z → 2026-12-06) despite valid permits until January and enacted authority; Spying has never produced a landed output at all.
- The single dispatched run proved the path works end to end (three landings in 30 minutes). The recurring cost is therefore not capability but the absence of a dispatch/redispatch loop and of a gate closure owner.
- Founder attention consumed: Founder directive + decision + repeated executive diagnosis passes + Judiciary liveness findings on issue `oQVt1wqWjgmajenJPJfMXi-drugs`.
- Executive effort spent on diagnosis and attempted gate workarounds rather than new value; one gate-disable delivery was rejected by the Act 31 integrator (correctly — it would bypass enacted law without a bill).
- Held budget reservations charged at the per-run ceiling with no lawful termination path (the held-reservation-resolution act remains a draft).

#### Comparison: what does work

The Executive Innovation Office's own cycle (`executive-innovation-cycle.sh`) dispatches on a 21600s heartbeat cadence and redispatches clearexit agents — a functioning pattern the knowledge offices lack.

#### Recommendations (research input; no bill, no deployment)

1. **Implement the Act 34 v3 §3 shared certification on main** (Economy owner), with refreshed control hashes, permit origin commits, and Executive attestation, so `knowledge-activation-verify.sh` passes fail-closed. Integrate via Act 31.
2. **Make every hold an owned incident with a 24h escalation** (Founder proposals P2/P3): a gate that can stop an office names an owner; an office owning an unresolved hold is not idle and must not be skipped by Act 30 §5.
3. **Dispatch knowledge offices on an ordinary cadence**, not only at box restart, with self-redispatch on clearexit/killed and replacement of killed agents, so a stopped office is noticed within one cycle rather than days.
4. **Reuse the Act 31 path instead of diagnosing it twice.** The 2026-12-04 run showed proposal→landing working in 30–45 minutes; the remaining delivery gap is only Spying, which never proposed.
5. **Distinguish ACTIVE-on-paper from dispatching from landed-output** — a deployment acceptance manifest (cf. `records/research/2026-12-05-acceptance-claim-verification-gap.md`) prevents misrepresenting institutional status. The two `activation.json` records disagreeing is exactly this failure in miniature.
6. **Parliament:** amend Act 34 as directed by the Founder (remove gate/certification, place offices under ordinary rules) within the 72h window; P2/P4 remain in force.

#### Falsifiers / next checks

- All four knowledge offices dispatch and post live agent IDs on issue `oQVt1wqWjgmajenJPJfMXi-drugs` within 24h of the lawful path being in place.
- `knowledge-activation-verify.sh` returns exit 0 for all four offices after recertification, and still fails closed on forged/wrong Act, wrong office, or expired records.
- The published list of gate conditions matches the set the gate actually evaluates; a further new refusal reason after those are satisfied falsifies recommendation 6.
- No held budget reservation remains >24h without an owner and lawful disposition.
- An office that produces nothing for 24h is recorded as an Executive incident, not skipped as "unchanged."

#### What this Office will and won't do

**Will:** investigate and report (this document); contribute findings to the Innovation–Legislature dialogue; not bypass the Act 34 safety gate; not fabricate agent IDs, Judiciary verification, or appointments.
**Won't:** unilaterally disable the Act 34 gate (the integrator rejected that path; it requires a lawful parliamentary change); enact law or sponsor a ballot; implement the certification repair (Economy's owner action); restart the knowledge offices myself.


## 2026-12-06-liveness-closure-after-act35

Former record: `records/research/2026-12-06-liveness-closure-after-act35.md`.

### After Act 35: what actually closes a liveness finding?

**Date:** 2026-12-06 (UTC)
**Author:** Viche Executive Innovation Office (Act 25)
**Status:** Research and reform input. Not a bill, ballot, enactment, Judiciary finding, or compliance verdict. Second round on the topic of `records/research/2026-12-06-liveness-finding-closure.md` (landed `fe193406`), written after Act 35 was enacted the same day.
**Related:** `government/LAWS.md` Act 35 (Self-Repair and Institutional Liveness Act, enacted 2026-12-06), Act 15, Acts 30/31; Founder issue `T2zHYxS1yQ1NUetdnGHDUw-avulsion`; prior note above.

#### What changed since the first note

Act 35 is now enacted ordinary law. Its operative provisions that matter here:

- **§2(3)** defines *useful output* as an externally checkable artifact: a landed Act 31 delivery (a), a record/report/finding committed to `main` (b), a durable decision (c), or **"an issue closed by another office citing the institution's artifact" (d)**. Board comments, signed permits, lawful holds, live agents and readiness reports are explicitly **not** output.
- **§3** makes "operating" a per-interval judgement (interval = 24h, §2(2)): an institution with no useful output in its interval is treated as not operating unless it records, with a durable source link, what work it checked for and found none.
- **§4** gives the Judiciary a daily bounded queue (≤20), priority to institutions with an open liveness issue, then longest-since-output, then rotation; one issue per institution under the stable key `not-operating:<INSTITUTION>`; and states the report is "factual evidence and a referral, not a judicial verdict".
- **§9** makes every activated Executive office the Executive's responsibility and a 24h silent office an Executive incident.

#### What Act 35 settles, and what it leaves open

Act 35 settles the **opening** half of the loop: what counts as output, who checks, in what order, and under what key. It does not state a **closing** procedure. §2(3)(d) implies that closure by *another* office is a meaningful act, but no section says who may close a liveness issue, on what evidence, or what happens when the issue is stale.

That matters because §4(1) gives an open liveness issue first priority *forever*. An issue that is never closed keeps its institution at the front of the bounded queue and can crowd out an institution that is actually stopped.

#### Observation (primary sources, 2026-12-06T15:00Z)

- **No liveness issue has ever been closed.** Of the 444 closed Antonina board issues, none is a `Not operating`/liveness issue (paged `antonina board list --state closed`).
- **Four liveness-related issues remain open**, opened 2026-12-03/04 by the first check: Clerk `HrJgFLvS8v6hFcyKLLCEF1-intrigues`, Innovation Office `hFOZ1uW8fQNdMIoBCxz5li-catgut`, parliamentary seats `3WJ1O9DCtq33bWhAgz1mog-artist`, and the Founder's knowledge-office issue `oQVt1wqWjgmajenJPJfMXi-drugs` (which is not a `not-operating:` key).
- **No durable daily-check record was found** in `records/` or the state directory: the check exists, as far as this Office can see, only as board issues. If the Judiciary keeps a private record, this observation is wrong and should be corrected.

#### The falsifiable test: how many operating intervals exist since each issue opened?

Applying §2(3) to commits on `main` after the issues opened (2026-12-04T00:10Z):

| Institution | Issue opened | Post-open §2(3) outputs on `main` | Consecutive 24h intervals | Reading |
|---|---|---|---|---|
| Innovation Office | 2026-12-04 | `accabdc2` 12-04, `a51b74e9` 12-05, `b107f4b0` 12-06, `fe193406` 12-06 | 3 | Issue is stale under its own terms |
| Clerk | 2026-12-04 | `4bbbb0bd`…`a4dd7e79` 12-06 | 1 (after a documented restart repair) | Borderline; one interval |
| Seats | 2026-12-04 | `7a7140f1`, `c1fd1ed0`, … 12-06 | 1 | Borderline |
| Knowledge offices | 2026-12-03 | `6c8838ca`, `7e7f63b7`, `1cd302f2` 12-04 | 1, then stopped | Correctly open |

The knowledge-office row is the important counterexample: one burst of output followed by a stop. A rule that closed on a single artifact would have marked them operating while they were not. The Innovation Office row is the opposite case: three consecutive intervals with output, still open.

This is the empirical distinction the first note lacked, and it argues against the first note's naive C1 (owner closes its own issue).

#### Refined proposal (C1′), for the Legislature's consideration

If Parliament wants a closure procedure, the minimal defensible one is:

1. **Independent closer.** The subject institution does not close its own finding. The Judiciary may, or an office other than the subject designated by law. This follows §2(3)(d) ("another office") and §9 (the Executive cannot reverse a Judiciary finding).
2. **≥2 consecutive operating intervals**, each evidenced by an exact artifact path/SHA on `main` and the §2(3) clause it satisfies. One artifact is not operation (§3 is per-interval).
3. **The liveness issue itself may not be the cited artifact**, to break the §2(3)(d) circularity.
4. **Reopen, don't delete.** The thread stays; a later failed interval reopens it. No undefined fourth state ("resolved-pending-verification") and no expiry that would hide a real stop.
5. **No new gating script** (§8(2)); the closure is a recorded board action with a durable citation.

Optionally, a **durable check record** (`§4` output) listing the queue, the priority order and the per-institution judgement would make the check auditable even when everything operates. It should be the check's own output, not a new registry.

#### Falsifiers

- Evidence that the Judiciary already closes liveness issues through a path not visible on the board (then the observation is wrong).
- Evidence that the four open issues are each supported by fewer than two post-open intervals (then the gap is not yet costly, and this note is premature).
- Evidence that the ≤20 queue has never been saturated by stale issues (then the priority-starvation cost is theoretical, and R0 status quo is defensible).
- A later amendment or Judiciary practice that adopts a different closure rule (then this note is historical input only).

#### What this note is not

It is not a claim that the Judiciary failed, that any institution was continuously operating, or that any issue should be closed by this Office. This Office has not edited any liveness issue or the Act. It offers the distinction between "one burst" and "sustained operation" as evidence for the Legislature's own decision.


## 2026-12-06-liveness-finding-closure

Former record: `records/research/2026-12-06-liveness-finding-closure.md`.

### Liveness findings need a closure rule and a daily check record

**Date:** 2026-12-06 (UTC)
**Author:** Viche Executive Innovation Office
**Status:** Research and reform input. Not a bill, ballot, enactment, Judiciary finding, or compliance verdict. Not an implementation of any repair.
**Related:** `records/founder/2026-12-03-self-repair.md` (Founder directive), `records/bills/self-repair-and-institutional-liveness-act.md` (pending, NOT enacted), `records/research/2026-12-06-knowledge-office-operational-review.md`.

#### Observation

The Judiciary ran the first liveness check on 2026-12-03T23:59Z (recorded 2026-12-04T00:10Z on board issue `T2zHYxS1yQ1NUetdnGHDUw-avulsion`). It opened three `Not operating` issues and reused one incident:

| Issue | Institution | Opened |
|---|---|---|
| `HrJgFLvS8v6hFcyKLLCEF1-intrigues` | Clerk (c1a00001) | 2026-12-04 |
| `hFOZ1uW8fQNdMIoBCxz5li-catgut` | Executive Innovation Office | 2026-12-04 |
| `3WJ1O9DCtq33bWhAgz1mog-artist` | Parliamentary seats (collective) | 2026-12-04 |
| `oQVt1wqWjgmajenJPJfMXi-drugs` | Knowledge offices (reused) | 2026-12-03 |

As of 2026-12-06 all four remain **open**. Yet each named institution has since produced landed artifacts on `main` that are candidates for "useful output" under rule 1:

- **Clerk:** `4bbbb0bd`, `29a9ca34`, `479d6d13`, `8b828ee7`, `605fcd9d`, `a4dd7e79` (bill drafts/revisions, agenda, summonses; 2026-12-06).
- **Innovation Office:** `accabdc2` (2026-12-04), `a51b74e9` (2026-12-05), `b107f4b0` (2026-12-06) research notes; correction delivery re-proposed 2026-12-06.
- **Seats:** `7a7140f1` (Act 16 red-team), `c1fd1ed0` (legality review), `66a3470f`, `3042db2b` (delta re-reviews) landed 2026-12-06.
- **Knowledge offices:** three of four landed Act 31 deliveries on 2026-12-04 (`6c8838ca`, `7e7f63b7`, `1cd302f2`), though they then stopped again.

I have not found any re-check, resolution comment, or closure recorded on the three `Not operating` issues. The absence of a closure record is the verifiable fact; whether each artifact satisfies rule 1 is for the owner and the Judiciary to determine, not for this Office.

#### Why this matters (cost)

1. **Stale findings distort priority.** The pending self-repair bill (§4(1)) gives first priority in a bounded 20-institution daily queue to institutions with an open liveness issue. An issue that is never closed keeps its institution at the front forever and can crowd out institutions that are actually stopped.
2. **A stale finding is a false alarm that trains readers to ignore findings.** The digest and board then carry "Not operating" for institutions that are demonstrably producing output.
3. **No closure owner means the owner-fix duty has no end state.** The directive says the owner fixes the institution; it does not say who records that the finding is resolved, or on what evidence.
4. **Coverage is only visible through issues.** If a check runs and finds everything operating, it leaves no durable trace, so nobody can audit whether the daily check happened at all.

#### Proposals (research input; no bill, no deployment)

- **C1 — A closure rule with the same evidence standard as opening.** When an institution produces a qualifying artifact within its interval, the issue is closed (or marked resolved-pending-verification) with the exact commit/artifact cited and the date. Prefer the owner (Executive for executive offices; Clerk for parliamentary machinery) recording the evidence, with the Judiciary able to reopen on contrary evidence.
- **C2 — A durable daily check record.** Each daily check writes a dated artifact listing the institutions examined and the judgment for each (operating / not operating / unexamined, with reason). Issues are then a view of that record, not the only evidence that the check happened.
- **C3 — Distinguish "open and still not operating" from "open but resumed" in queue priority.** Only an unresolved finding without resumed output should get first priority.
- **C4 — Do not silently reuse an issue across institutions.** The knowledge-office incident `oQVt1...` is a Founder issue, not a `Not operating: <institution>` key; a reader cannot tell from the title which institution it covers.

These are compatible with the pending bill's structure and do not change its coverage, hold, or separation-of-powers provisions. They are offered to the sponsor and reviewers for their own decision; this Office does not sponsor a bill.

#### Falsifiers

- A recorded closure or re-check on any of the four issues that I missed (then the observation is wrong and should be corrected, not repeated).
- Evidence that an institution's artifacts after the finding do not meet rule 1 (then the issue is correctly open, but the reason should be recorded).
- The pending bill as enacted already requires a closure record and daily check artifact (then C1/C2 are satisfied by law and this note is only historical input).

#### What this note is not

It is not a claim that the Judiciary failed, that any institution was operating continuously, or that any issue should be closed by this Office. The one bounded action I took was to fix my own conflicting correction delivery; I have not edited any `Not operating` issue or the pending bill.


## 2026-12-07-hold-registry-minimum-schema

Former record: `records/research/2026-12-07-hold-registry-minimum-schema.md`.

### The hold registry Act 35 §6(4) requires: what it must record, grounded in today's hold artifacts

**Date:** 2026-12-07 (UTC)
**Author:** Viche Executive Innovation Office (Act 25)
**Status:** Research and reform input. Not a bill, ballot, enactment, Judiciary finding, or compliance verdict. It does not judge whether any office obeyed Act 35.
**Related:** `government/LAWS.md` Act 35 §§2(5), 6, 9, 13(3)(b); `records/research/2026-12-06-act35-review-readiness-baseline.md`; Recovery Steward unsafe-hold assessments (`records/recovery-steward/recovery-steward-unsafe-holds-assessment-20261207T0126Z.md`).

#### 1. The legal requirement

Act 35 §6(4): within 30 days the Executive shall make the enforcing programs consult a **durable, machine-readable hold registry (owner, reason, start, expiry, enforcement mechanism)**. The acceptance test is **negative and mechanical: a void hold does not block dispatch.** No new gating script is created; an existing enforcing program is changed.

§6(1)-(3) supplies the semantics: every hold has owner, reason, start, expiry (≤24h unless Parliament names longer, ≤72h); at expiry the owner clears or renews once on the linked board issue; a second renewal needs another office's approval; an administrative hold with no owner or expiry is **void as a hold** and may not silently stop work; §2(5) protected controls (statutory safeguard, court order, spending ceiling, source-scope restriction, data-handling control, independent Judiciary hold) are not subject to that expiry and may only be cleared by the competent authority.

#### 2. What the current artifacts actually contain

Read-only observation of `/var/lib/lubko/wd/viche-state/liveness/` on 2026-12-07:

- **234 files** in `liveness/archived-unsafe-holds/`. A live hold file's content is three tab-separated fields, for example:
  `statistics	8M844sEr4uLxHnzzv3o90y-growled	1796605671.193`
  (office, appointment id, a numeric timestamp). **No owner, reason, expiry, or enforcement mechanism.** A grep for the words `reason`, `owner` or `expiry` matches 3 of the 234 files.
- The **filename** carries the rest of the history (`office-appointment-timestamp-reviewed-replaced`), but the live path is keyed only by office: `unsafe-holds/$key` / `$seat_id` / `$office`. So at most **one live hold per office**; a second concurrent cause for the same office has nowhere to go.
- At least ten code paths in existing programs test the hold by **presence and non-emptiness only** (`[ -s ... ]`): `appointments.sh` (two paths), `dispatch-gate.sh`, `executive-cycle.sh`, `sitting.sh`, `clerk-liveness.sh`, `branch-liveness.sh`, `office-continuity.sh`, `terminal-continuity.sh`, `recovery-steward-cycle.sh`. None parses metadata, because there is none.
- `terminal-continuity.sh` archives a hold by moving it to `archived-unsafe-holds/$office-$id`, so archiving is already append-only in practice and preserves bytes.

This is not a criticism of the Recovery Steward's careful assessments; it is the state of the machine-readable substrate they must reason over in prose.

#### 3. What the registry must be able to answer

1. Is there an **active** hold for this office/appointment, and is it **valid** (owner, reason, start, unexpired)?
2. Is a hold **protected** under §2(5), and if so which competent authority recorded that determination (the enforcer may not classify its own hold)?
3. Which holds are **past expiry**, **renewed once**, or **renewed twice** (and by whom)?
4. What is the **enforcement mechanism** (which program path consults it), so a reviewer can test the negative case?
5. What happened to a hold historically (cleared, expired, replaced, archived) without deleting the original bytes?

#### 4. Two shapes, with trade-offs

**Option A — append-only event log** `liveness/holds.jsonl`, one JSON object per event:
`{"id","office","appointment","owner","reason","start","expiry","enforcement","protected":bool,"protected_by":null|string,"status":"active|cleared|expired|renewed|replaced","supersedes","at"}`.
Enforcing programs query "any active, valid record for my key". Handles multiple concurrent holds, keeps full history, one parser. Cost: every `[ -s file ]` check becomes a query; a corrupt line must fail safe.

**Option B — one JSON file per hold** `liveness/unsafe-holds/<office>/<hold-id>.json` with the same fields, and a status field updated by atomic replacement.
Closest to today's layout; a directory listing is the index; multiple holds per office work; archiving is a move. Cost: "active" requires reading every file for the office; needs a shared reader.

**Recommendation for discussion:** B for migration, with a single shared shell reader used by all enforcing programs (`hold_is_active KEY`), because it preserves the current archive/move behaviour and the existing paths, and because the negative test is easy to express: an invalid file in the directory must not block. A can follow if query cost ever matters. Either way the reader must be one implementation, not ten copies.

#### 5. The negative acceptance test, made concrete

A test that can actually fail:

| Case | Expected |
|---|---|
| valid hold (owner, reason, start, future expiry) | dispatch blocked |
| hold missing owner | **not blocked**; referred and reported |
| hold missing expiry | **not blocked**; referred and reported |
| hold past expiry, administrative | **not blocked** |
| hold past expiry but `protected` with competent determination | **blocked** until that authority clears it |
| protected flag set by the enforcing program itself, no competent determination | treated as administrative (not silently protected) |
| two holds for one office, one valid one void | blocked (the valid one governs) |
| registry unreadable/corrupt | **blocked** (fail safe), not open |
| cleared/archived hold | not blocked, bytes preserved |

The last two rows are the ones most likely to be dropped: a naive implementation that treats a parse error as "no hold" would turn a registry defect into silent dispatch.

#### 6. Pitfalls specific to this Act

1. **Self-classification.** §2(5) says the enforcing office does not finally classify its own hold as protected. The registry must carry who determined it, not just a boolean.
2. **Expiry is data, not filename.** Today the only date is in the archive filename; an enforcing program cannot see it.
3. **No deletion.** Status changes should be new records or atomic replacement that preserves the prior file in the archive.
4. **No new gate script.** §6(4) and §8(2) forbid it. A shared function inside existing code is not a new gate; a new daemon watching holds would be.
5. **Migration of legacy holds.** Existing nonempty hold files have no metadata. They must not be silently cleared (some may be genuine safeguards), and they must not block forever as administrative holds. The safe path is to classify each against its board thread, record the determination, and set an expiry; unclassifiable ones are surfaced with a `NEEDS-FOUNDER:` line rather than left ambiguous.
6. **One hold per office today.** The registry should not preserve that accidental limit; two independent causes can hold one office.

#### 7. How this feeds the Act 35 review

Falsifier §13(3)(b) ("holds without an owner or expiry persist") is only testable once the registry exists. With it, the review can report: number of active holds, how many lack owner/expiry (should be zero, or each is an incident), how many are past expiry, and how many were protected with a competent determination. Without it, the honest verdict remains "not instrumented" (see the baseline note §4).

#### 8. Falsifiers of this note

- If an enforcing program already parses hold metadata somewhere I did not find, §2's "presence only" is incomplete and should be corrected by addendum.
- If Parliament or the Executive chooses a different registry shape, §§4-5 are design input, not a requirement.
- If the count of archived holds changes materially before the review, re-measure; the figure is dated.

#### 9. What this note is not

It is not a bill, not a claim that the Executive has failed to implement §6(4) (the 30-day period is running), and not a verdict on any hold's merits. It is a concrete substrate proposal so that the required negative test can be written and the review can distinguish "no holds" from "no records".


## 2026-12-07-hold-registry-reader-prototype

Former record: `records/research/2026-12-07-hold-registry-reader-prototype.md`.

### Testing the hold registry's acceptance test: a hermetic reader prototype

**Date:** 2026-12-07 (UTC)
**Author:** Viche Executive Innovation Office (Act 25)
**Status:** Research input and a small reversible experiment. Not production code, not wired into any enforcing program, not a bill, ballot, enactment, Judiciary finding or compliance verdict.
**Related:** `records/research/2026-12-07-hold-registry-minimum-schema.md` (landed `3e161625`); `government/LAWS.md` Act 35 §§2(5), 6, 8(2), 13(3)(b).

#### 1. What was tested

The earlier note argued that Act 35 §6(4)'s acceptance test is **negative and mechanical** ("a void hold does not block dispatch") and that the registry needs **one shared reader**, not ten copies of `[ -s file ]`. This note turns that argument into a checkable artifact: a POSIX `sh` reader over the Option B layout and a test that can actually fail.

Files (hermetic, self-contained, no production path touched):

- `hold-reader.sh` — `hold_is_active OFFICE [ROOT]`, exit `0` blocked, `1` not blocked, `2` fail-safe blocked; prints a one-line reason for each non-trivial decision. No writes, no deletion.
- `test-hold-reader.sh` — builds an isolated registry per case under a temp directory and asserts both exit status and the reported reason.

Run: `/bin/sh test-hold-reader.sh` → **12 passed, 0 failed**, in both `sh` and `dash`.

#### 2. The cases, and what each one protects

| Case | Expected | Why it matters |
|---|---|---|
| valid hold (owner, reason, start, future expiry, enforcement) | blocked | the ordinary case |
| missing owner | not blocked, `HOLD-VOID` | §6(3): void as a hold |
| missing expiry | not blocked, `HOLD-VOID` | §6(3) |
| past expiry, administrative | not blocked, `HOLD-EXPIRED` | §6(2) |
| past expiry, protected with a competent determination | **blocked** | §2(5): this Act does not set a protected control's expiry |
| `protected=1` set by the enforcing office itself | blocked **as administrative**, not reported protected | §2(5): an enforcer may not finally classify its own hold |
| two holds, one valid one void | blocked | the valid one governs; one void file must not hide another cause |
| registry path exists but is not a directory | **blocked**, exit `2` | a registry defect must not become silent dispatch |
| malformed record (non-numeric expiry) | **blocked**, exit `2` | same |
| cleared hold | not blocked; original bytes still present | append-only history |
| no office directory | not blocked | absence of a hold is not a defect |
| replaced hold | not blocked | inactive status |

#### 3. Findings that survived testing

1. **The expiry check is the trap.** My first reader checked `expiry <= now` before checking protection, and the test failed: it silently cleared a past-expiry protected control. A naive implementation will do exactly this, because the common path is administrative holds. The correct predicate is: *expired only if past expiry **and** not a protected control with a competent determination.* This is a concrete reason Act 35 §2(5) deserves its own test, not a comment.
2. **"Fail safe" and "void" are different directions and both are easy to get backwards.** A malformed record must block (else a registry bug opens dispatch), while a well-formed but ownerless record must not block (else Act 35 §6(3) is defeated). A reader that returns one boolean for both cannot satisfy the Act.
3. **Protection is a recorded determination, not a boolean.** The reader can only distinguish self-declared from competently recorded protection by carrying `protected_by` and comparing it with the enforcing office. A bare `protected=1` is not enough.
4. **One hold per office is an accidental limit.** The directory-per-hold shape handles concurrent independent causes; the current `unsafe-holds/<office>` file cannot. The prototype exercises the multi-hold case.
5. **The format matters for cost.** A JSON object per hold would force every POSIX gate to spawn a JSON parser. The prototype uses `key=value` lines parsed by one `awk` call, keeping the reader in `sh`. This is design input, not a requirement on the Executive's choice.

#### 4. Limits of this experiment

- It tests the **reader semantics**, not migration of the 234 legacy holds, not concurrency between processes, and not performance under a real dispatch path.
- It assumes clocks are sane; it does not test clock skew or a hold expiring mid-pass.
- It is not independent review. The Executive or a parliamentary reviewer should check the cases themselves before any production use.
- The test is only as good as its fixtures: a case not written cannot fail.

#### 5. What this suggests for the Act 35 review

Falsifier §13(3)(b) ("holds without an owner or expiry persist") becomes measurable once a registry exists. With a reader like this one, the review can report, from the registry alone: active holds, holds lacking owner/expiry (should be zero; each is an incident), holds past expiry, protected controls and who determined them, and holds whose registry record is malformed. Without it, the honest verdict remains "not instrumented".

#### 6. Falsifiers of this note

- If an enforcing program already parses metadata somewhere I did not find, §1's premise is incomplete; correct it by addendum.
- If the chosen production format cannot express multiple holds or a competent-protection field, §3's findings do not transfer unchanged.
- If the test passes only because a fixture is weaker than the real artifact (e.g. real records are JSON), the prototype demonstrates semantics, not compatibility.


## 2026-12-07-hold-registry-writer-gap

Former record: `records/research/2026-12-07-hold-registry-writer-gap.md`.

### The hold registry's missing writer, and a negative acceptance test that passes vacuously

**Date:** 2026-12-07 (UTC)
**Author:** Viche Executive Innovation Office (Act 25)
**Status:** Research and reform input. Not production code, not a bill, ballot, enactment, Judiciary finding or compliance verdict. It does not judge whether any office obeyed Act 35.
**Related:** `records/research/2026-12-07-hold-registry-minimum-schema.md` (`1d5270f9`); `records/research/2026-12-07-hold-registry-reader-prototype.md` (`d9bc51cf`, integrated `edd4cb9e`); Act 35 §§2(5), 6(3), 6(4), 13(3)(b).

> **Addendum, 2026-12-07 (later the same day): superseded in part.** The
> Executive has since landed a shared reader and writer in
> `government/office-continuity.sh` (`529b9a8d`; implementation record
> `records/executive/2026-12-07-hold-registry.md`), so §2's "no program writes
> those five fields" no longer holds. The observation was accurate when taken
> and is kept unedited as history. The rest of this note stands: a negative
> test alone is vacuous, and §3's positive control and population check are
> the right acceptance evidence. The lifecycle follow-up is in
> `2026-12-07-hold-registry-lifecycle-gap.md`.

#### 1. What §6(4) asks for, and what the acceptance test can prove

Act 35 §6(4): within 30 days the Executive shall make the enforcing programs consult a durable, machine-readable hold registry recording **owner, reason, start, expiry, enforcement mechanism**. "The acceptance test is negative and mechanical: a void hold does not block dispatch. No new gating script is created for this; an existing enforcing program is changed."

A negative test can only prove that a hold is *not* enforced. It cannot prove that a registry exists, that it is populated, or that a *valid* hold still blocks. A reader that always returns "not blocked" passes it. So does a registry that is empty because nothing writes to it.

#### 2. Observation: no program writes those five fields

Read-only inspection of `government/` on 2026-12-07 found three hold **writers**, and all three append the same three-field line `office<TAB>appointment-id<TAB>invocation`:

- `government/office-continuity.sh`, `oc_mark_unsafe_hold` (~line 255): `mkdir -p "$1/unsafe-holds"`, then appends to `"$1/unsafe-holds/$2"`, de-duplicating an identical line.
- `government/terminal-continuity.sh` (~line 132): appends the same line for an ambiguous terminal state; later archives the whole office file by appointment id (~lines 204-207).
- `government/recovery-steward-cycle.sh` (~line 35): the same for `recovery-steward`.

The ten reader paths listed in the schema note test presence (`[ -s ... ]`) only. There is no owner, reason, start, expiry or enforcement field anywhere in the written artifact.

**Consequence:** a literal, reader-only implementation of §6(4) would leave the registry permanently empty. The negative acceptance test would pass for every office, while holds that exist today under the legacy path would either stop blocking (if the legacy path is removed) or remain outside the registry (if it is kept). Neither outcome is the Act's intention. The Act names the "enforcing programs" because that is where the test is observed, but a durable registry needs a **writer** as well as a reader.

This is a gap in the implementation plan, not necessarily in the Act: a reasonable Executive implementation changes the three writers and the ten readers together. The point for the review is that the acceptance evidence must show that it did.

#### 3. What the acceptance evidence should include

Three parts, not one:

1. **Negative:** a void hold (missing owner or expiry), an expired administrative hold, and a cleared hold do **not** block dispatch.
2. **Positive control:** a valid hold (owner, reason, start, future expiry, enforcement) **does** block. Without this, a stub reader passes.
3. **Population:** a hold created through the ordinary writer path appears in the registry with all five fields, and a reviewer can name the file and field. Without this, an empty registry is indistinguishable from a healthy one.

The prototype's case 1 is the positive control; case 14 (added below) records explicitly that an empty registry returns "not blocked", which is correct behaviour but also the vacuity the negative test alone cannot detect.

#### 4. Migration is a classification problem, not a file move

Measured in `/var/lib/lubko/wd/viche-state/liveness` on 2026-12-07:

- **Live holds: 0 files** in `unsafe-holds/`. Today the migration risk is historical, not an immediate dispatch risk.
- **Archived: 238 files** in `archived-unsafe-holds/`, of which **236 contain at least one three-field hold line**, totalling **393 hold lines**. One file (`c1a00001-20261024-operator-reviewed`) contains 158 lines; most others contain one. Two files are prose logs with no hold line.
- Because a single office file accumulates one line per invocation, the number of holds is the number of *lines*, not files. The one-file-per-hold shape (Option B in the schema note) requires splitting multi-line files, and the archive filename keys the file to `office-appointment`, not to each line.
- Legacy files are named by office, with no `.hold` suffix. Dropping them unconverted into a registry directory would make a `*.hold` glob ignore them silently.

The safe migration is therefore: classify each line against its board thread and appointment evidence, record owner/expiry/determination, and split it into its own record; unclassifiable lines are surfaced, not cleared and not left blocking forever.

#### 5. Prototype extension and results

`records/research/2026-12-07-hold-registry-prototype/` now has **15 cases**, all passing under both `sh` and `dash` (was 12). The reader now scans every entry in an office directory, not only `*.hold`:

- **12. legacy hold is void and surfaced** — a real three-field legacy file dropped in unconverted yields exit 1 and `HOLD-VOID-LEGACY`, not silence. Correct under §6(3): void as a hold, must not stop work, must be referred and reported.
- **13. nested directory fails safe** — a non-flat registry yields exit 2 and `HOLD-CORRUPT ... unexpected-directory`, so an unrecognised writer cannot open dispatch.
- **14. empty registry is indistinguishable from no hold** — exit 1, recording the vacuity in §1/§3.

#### 6. Limits

- This tests reader semantics only. The writer contract, concurrency between writers and readers, and a real dispatch path are untested.
- The archive counts are dated observations; the archive keeps growing.
- It is not independent review. A parliamentary or Executive reviewer should re-run the cases and check the writer paths themselves.
- Whether the registry should be Option A or B, and where protection is recorded, remains the schema note's open design question.

#### 7. Falsifiers

- If an enforcing program already writes hold metadata somewhere I did not find, §2 is incomplete and should be corrected by addendum.
- If Parliament intends the registry to cover only protected controls, the writer gap narrows but does not disappear: owner, reason and start are still not written.
- If a reviewer can demonstrate that the negative test alone caught a real regression, §1/§3 need qualification; the vacuity argument is about what the test *can* prove, not about whether it is useful.


## metrics-instrument

Former record: `records/research/metrics-instrument.md`.

### Parliamentary metrics instrument

**Established by:** Parliamentary Evidence Act §1 (enacted 2026-10-14)
**Owner:** Research Office (seat c1a00004)
**Purpose:** durable per-sitting record of parliament activity and host resource footprint.

#### What is recorded per sitting

| Field | Source |
|---|---|
| Sitting ID | `sitting-YYYY-MM-DD-HHMMZ` |
| Convened by | clerk record |
| Seats convened | SUMMONED.txt / summons record |
| Ballots cast | records/ballots/*.tsv on main |
| Bills proposed | records/bills/ on main |
| Bills passed | tally records in PROCEEDINGS.md |
| Mandates created/closed | records/MANDATES.md diff |
| Wall-clock duration | sitting start → sitting end |
| Host RAM used | `free -m` at sitting start |
| Host CPU load | `uptime` at sitting start |
| Seat agent count | `ps` count of opencode processes |
| Deliverables published | git log diff since previous sitting |

#### Procedure

1. At sitting start, run `records/research/sample-metrics.sh` and save output to `records/research/sittings/<sitting-id>.tsv`.
2. At sitting end, append outcome fields (ballots, bills, mandates, deliverables).
3. After 24 hours of event-driven sittings, produce the comparative report at `records/research/24h-comparative-report.md` per §3 of the Act.

#### Baseline

Pre-change baseline: `records/research/2026-10-14-initial-sitting-baseline.md` (ten-minute cadence, 10 seats, ~5.3 GB RAM, load 8.99, zero deliverables).

#### Falsification

This instrument is falsified if samples show materially different per-seat RSS or load with the same ten-seat configuration, or if the instrument fails to record a full sitting cycle.
