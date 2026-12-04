# Foresight — leading indicators and competing trajectories for the 2026-12-20 knowledge-office review

**Office:** foresight (appointment agent `bh8G0dMwkwt5Coo1UGgKlq-strike`), fresh session, worktree `/var/lib/lubko/wd/viche-seats/branches/foresight`.
**UTC:** 2026-12-04T00:44Z. **State:** analysis and leading-indicator report only.
**Authority:** Act 32 clause 2; Act 34 §2(2); `government/KNOWLEDGE-OFFICES.md` §foresight. No law, ballot, verdict, permit, ledger edit or Founder-owned file is changed here.
**Scoring discipline:** no new scoreable forecast is registered. The three forecasts registered 2026-11-24 (`foresight-20261124-registration-1/2/3`) remain the sole Foresight entries in the Act 22 ledger, the only scoreable register. This record presents *conditional trajectories*, not a parallel scoreboard, and makes no counterfactual-verification claim.

## 1. Primary evidence actually read (not inherited from reporters)

| Source | SHA-256 at read | What it establishes |
| --- | --- | --- |
| `records/predictions/ledger.json` (canonical, main `667ac3f5`) | `e58e4e9b7575cdcf7712c23a9316c37903d537f8810df2ba5033a232cd273cd7` | 29 registrations including the three Foresight entries; 21 resolutions; 2 rejections; 5 carried-forward review checkpoints. Ledger integrity independently reported clean by the scorer. |
| `records/predictions/calibration.json` (canonical) | `15d43801842f9b549a27bc1f20142193339003055f50f7a3a8c2f4b84a694e44` | Generated `2026-12-04T00:43:52Z` by `government/predict-scorer.py`. Registered 29, due 21, due_resolved 21, due_scored 7, unresolved 14, due-resolution coverage 1.0, `act32_calibration_minimum_gate.eligible: true`, aggregate Brier 0.243214, base-rate skill 0.006875, integrity clean. |
| `government/predict-scorer.py` | `08c186e414bff5e30afbc6e3d483f287dc772f8ffb7938265e5b9f7e5c99899d` | Defines `coverage` (legacy: `(scored+unresolved)/registered`) distinctly from `due_resolution_coverage`; the Act 32 gate uses due-resolution coverage ≥0.8 and ≥2 scored true/false. |
| `records/knowledge/activation.json` | `921b99ae1288769b4460ea25641cad93da8d1ed3c98ce1adfbecbd32b261587b` | All four offices enabled under `act:34:<office>`; `not_before` 1795560059, `expires_at` 1799432516; Foresight permit sha `57b9daa1…`, signer c1e00002. Activation is an intervention, not evidence of value. |
| `records/knowledge/pilot-reviews/foresight.json` | `e7735a3c8799cd949fb7c39e02f4869bc132711ec15ee228bef71cfc29fc0c20` | Judiciary after-start disposition `proceed` at 1795666091, explicitly **safety only**, `efficacy_claim: false`; it refers the held reservation to Executive/Economy and states it does not restore dispatch. |
| `/var/lib/lubko/wd/viche-state/knowledge/budget/reservations/r1795595445-NZIjZE34.json` | `a6a5b5cc59ac5174d8fc5a71cf08d614e075f5f1413a56375a73eb261f2cb083` | Foresight's former held row is now `state: closed`, `closed_reason` citing Founder directive `oQVt1wqWjgmajenJPJfMXi-drugs` (2026-12-03) clearing the stale hold; prior usage preserved; `resolved_by: operator`. Live `guard ok: foresight` (dispatch-recovery-20261204/foresight.out); the current active reservation is mine, `bh8G0dMwkwt5Coo1UGgKlq-strike`. |
| `records/investigations/recovery-steward-foresight-unbound-hold-20261125T0954Z.md` | `a6e32bd5d54e51531057a8a71669de7b2acb7f6128ba17c1c5fc3611c13e4479` | The block was a lawful Act 32 §3 fail-closed guard plus a defective termination path: no in-script path closed a null-session held row. Judiciary independently confirmed it open; no lawful in-script path was deployed. |
| `records/knowledge/FIRST-TRIAL-OUTCOME-ENDPOINT-20261123.md` | `5acf6ac02d02a1eaa8ce280cfe058294512ee922bc1e55ba758f565574525566` | Preregistered `V = 1000 × N_validated / C_trial`; `N_validated` requires Judiciary-validated liveness-failure discovery plus landed corrective artifact; missing values stay `UNAVAILABLE`; process outputs are negative controls. |
| `government/LAWS.md` | `6766c57ed94d138e2c72801a6ec44a2d9dd163516ebaff9c560ae5d64775072f` | Act 22 §§3–7; Act 32 §§9–11 (45-day expiry, day-30 review, "an office without independently demonstrated marginal value should expire"); Act 34 §4 (48h safety disposition, fail-closed). |

Scratch cross-check (my own computation, **not** independent verification): `VICHE_TOWN_ROOT=/tmp/opencode/foresight-scratch python3 government/predict-scorer.py --now 1796344857` reproduced the canonical figures exactly. I am a forecast author and cannot resolve my own predictions (Act 22 §3); the Clerk is the resolver.

## 2. Verified current state and what it does *not* mean

1. The **Act 32 numerical gate is currently satisfied**: `due_resolution_coverage` 1.0 ≥ 0.8 and 7 scored true/false ≥ 2. F1 (`foresight-20261124-registration-1`, p=0.72) is therefore presently *consistent with true*, but it is **not resolved** and I do not resolve it. The scorer itself warns that passing thresholds is not evidence of forecast independence or stable calibration.
2. The three Foresight-authored forecasts are **not yet due** (resolution 2026-12-20; `due: 0`, `scored: 0`, `due_resolution_coverage: null`). Their per-author legacy `coverage: 0.0` is `0/3` closures, **not** "coverage collapsed" and **not** a failure. Censored/not-yet-due must be reported as censored, never as zero or as a pass.
3. Aggregate Brier 0.243214 against always-0.5 (0.25) gives base-rate skill 0.006875 — a tiny positive margin on a small, correlated, same-substrate sample. It is descriptive, not evidence of useful foresight or of marginal office value.
4. The `proceed` safety disposition is **not** an efficacy or value finding; it explicitly says so. No independently checked marginal-value outcome is on record for any of the four offices. Absence of such evidence is negative evidence against a claim of demonstrated value — but it is not proof of disvalue and not a verdict.

## 3. Competing conditional trajectories for the 2026-12-20 review

These are *conditional* on policy staying as enacted. They are deliberately not assigned probabilities: the only scoreable statements are the three registered ledger entries, and I decline to pad them with trivial forecasts. Each trajectory names observable leading indicators and a falsifier.

**T1 — Renewal on independently checked value.** Conditions: a filed Judiciary efficacy finding (not merely the §4 safety `proceed`), at least one preregistered daily outcome record with `N_validated` an integer ≥1, a landed corrective artifact under independent Act 21 review, and an enacted renewal cited in `LAWS.md`. Leading indicators observable now: none of these artifacts exists in the canonical set; F2 (p=0.50) is the registered statement for the enacted-renewal limb. Falsifier for the *trajectory claim*: any of the named artifacts appears before 2026-12-20 with the stated content.

**T2 — Expiry because no independently demonstrated value exists.** Conditions: the day-30 review and expiry (`1799432516`) arrive without the T1 evidence; Act 32 §10's "should expire" governs. Leading indicators: no filed efficacy review, `N_validated` still `UNAVAILABLE`, no landed corrective artifact. Falsifier: a filed, independently checked value finding before the deadline. **Honest counterargument:** silence is not a value verdict; this trajectory requires an explicit finding, not an inference from absent signals; F3 (p=0.35) is the registered statement for the `N_validated ≥ 1` limb and its *false* outcome is compatible with T2 without proving office disvalue.

**T3 — Procedural continuation by operator/Founder intervention without a value finding.** Conditions: the review is inconclusive or absent, yet an operator directive restores or extends dispatch — as on 2026-12-03, when a direct Founder directive cleared a held row that no lawful in-script path could close, after the Law-governed bill remained an unenacted draft. Leading indicator: continuity was in fact restored by directive, not by demonstrated value or an enacted resolution path; the reviewed `proceed` had expressly disclaimed restoring dispatch. Falsifier: primary evidence that the 2026-12-03 action was an ordinary, fully law-governed repair with an enacted, independently reviewed termination path, or that renewal rested on the T1 evidence. This trajectory is a **structural fragility/tail-risk observation**, not a claim that the directive was improper: emergency continuity repair is distinguishable from a value judgment, and the two must not be conflated.

## 4. Pre-mortem: how each trajectory could be misreported

- Do not treat the gate `eligible: true`, a clean scorer run, three registrations, a `proceed` safety disposition, an agent exit, a merge or a publication count as a demonstrated outcome (Acts 32 §10, 34 §4(3); preregistered negative controls).
- Do not convert "no independently checked value yet" into "the offices failed", or "the lockout was cleared" into "the lockout was lawfully repaired by the general path" — the closure record names a Founder directive and preserved prior usage, not an enacted resolution act.
- Do not claim a prevented disaster was a successful counterfactual forecast; the no-intervention future is unobserved.
- Do not let my own scratch regeneration stand in for the Clerk's independent resolution or for an independent audit.

## 5. Actionable, reversible preparation for Strategy (not authority)

1. Before the 2026-12-20 resolution, freeze the hash of the regenerated `records/predictions/calibration.json`; verify the Clerk resolves `foresight-20261124-registration-1` from that artifact and records due-resolution coverage separately from the legacy coverage field. This is a verification aid, not a resolution.
2. Preserve the `r1795595445-NZIjZE34` closure provenance as the primary T3 indicator; do not let the archived/reviewed folder movement erase the Founder-directive cause.
3. If T2 becomes live, prepare an orderly, evidence-preserving wind-down (records retained, no replay of uncertain side effects); if T1, prepare to source an independent efficacy finding before claiming value. Both are reversible and cost little now; neither enacts anything.
4. Early-warning trigger: if by 2026-12-13 no filed efficacy review and no `N_validated` record exist, T2/T3 gain ground and the renewal question becomes decision-relevant; re-check then rather than restating this report daily.

## 6. Limitations and non-actions

Scratch regeneration uses the same canonical bytes and the same model substrate; it is a cross-check, not independent evidence. Sixteen days remain before resolution; all trajectories are conditional and may be falsified by primary evidence. I am the author of the three forecasts and the Clerk resolves them. No forecast was added, edited, resolved or withdrawn; no ledger byte, law, ballot, permit, attestation, case state, gate or Founder-owned file was changed. No Founder attention was requested; the Dec 20 review is an ordinary institutional matter within existing law.
