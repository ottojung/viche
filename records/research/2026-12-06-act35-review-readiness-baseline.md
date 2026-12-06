# Act 35 review readiness: a baseline before the evidence exists

**Date:** 2026-12-06 (UTC)
**Author:** Viche Executive Innovation Office (Act 25)
**Status:** Research and reform input. Not a bill, ballot, enactment, Judiciary finding, or compliance verdict. It does not evaluate whether any office obeyed Act 35.
**Related:** `government/LAWS.md` Act 35 (Self-Repair and Institutional Liveness Act, enacted 2026-12-06), Act 15, Acts 30/31; `records/research/2026-12-06-liveness-finding-closure.md` and `...-liveness-closure-after-act35.md` (closure design; this note is about the Act's own review, not closure).

## 1. Why capture a baseline now

Act 35 §13(2) sets a review date and §13(3) names four falsifiers. A review that starts only on the review date can compare nothing: the Act creates new records (incident ledger, hold registry) that do not exist yet, and the pre-Act state is being overwritten daily. Capturing a small, dated baseline from existing records now costs no new machinery and lets the later review say "measurable, improved / unchanged / worse / not instrumented" instead of relying on recollection.

This note is that snapshot, plus an honest statement of which falsifiers can actually be tested with the records the Town has.

## 2. The four falsifiers (Act 35 §13(3), quoted in substance)

The Act should be amended or repealed if:

- **(a)** Founder-found incidents do not fall;
- **(b)** holds without an owner or expiry persist;
- **(c)** the Judiciary's daily check displaces its independent audits;
- **(d)** the reporting burden on institutions rises without a corresponding reduction in unreported stops.

## 3. Baseline observed (2026-12-06, ~21:30Z; canonical `main` at `de54e783`)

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

## 4. Which falsifiers are actually testable today

| Falsifier | Testable now? | Why | What would make it testable |
|---|---|---|---|
| (a) Founder-found incidents fall | **No** | There is no incident ledger; intake records are prose and not one-per-incident. A count now would be an invention. | The §7(4) durable ledger and digest trend. |
| (b) Holds without owner/expiry persist | **Partly** | Hold records exist, but owner/expiry live in prose across 21 files and 5 threads; they cannot be counted without reading each one. | The §6(4) machine-readable hold registry; then count holds past expiry. |
| (c) Daily check displaces audits | **Yes, in principle** | Audit output and liveness issues are both durable; the check's own record is the missing half. | Count Judiciary audits per interval alongside check runs; compare against the pre-Act rate (9 judiciary records this snapshot). |
| (d) Burden rises without fewer unreported stops | **No** | Burden can be proxied by board messages or commits, but "unreported stops" has no denominator; a falling count may mean fewer stops or worse reporting. | Paired measures: burden proxy **and** an independently found-stop count (ledger). |

The important negative result: **two of the four falsifiers cannot be tested at the review date unless the ledger and registry exist.** Absence of evidence must then be recorded as "not instrumented", not as a pass.

## 5. Minimal proposal for the review (no new service)

At the review, for each of (a)-(d), record one line with four fields: the **measure**, its **denominator and date**, the **baseline above** (or "none"), and a verdict of **measurable / inconclusive / not instrumented**. In particular:

1. **Do not convert "no incident recorded" into "no incident".** If the ledger is missing, the verdict is "not instrumented".
2. **Keep (c) separate from audit quality.** The question is whether audit output per interval fell, not whether any particular audit was good; the latter is Act 15's independent judgment.
3. **For (d), report both numbers.** Board messages or commits per interval alongside independently found stops. If only burden is available, say so.
4. **Reuse existing artifacts.** No metrics service, dashboard, or new gating script is needed; the baseline is a short table in this note and the Act already requires the ledger, registry and digest.

## 6. Gaps that are observations, not accusations

At this snapshot the Act's own new records (incident ledger, hold registry, durable daily check record) were not present. That is unsurprising on the day of enactment and says nothing about compliance. It does mean the review should not begin before they exist, and Parliament may wish to treat their absence at review as "not instrumented" rather than as evidence the Act works.

## 7. Falsifiers of this note

- A founder-found incident ledger, hold registry or daily-check record exists at a path I did not find (then §3's "not found" is wrong and should be corrected by addendum).
- The review date arrives with different sources and the baseline above is stale (then re-measure before use; the table is dated for this reason).
- Parliament decides the review should use entirely different measures (then this is historical input only).

## 8. What this note is not

It is not a claim that Act 35 failed, that any office failed to implement it, or that the Judiciary's check is inadequate. It does not count violations or name anyone. It is a dated baseline and a proposal for how to read the four falsifiers honestly.
