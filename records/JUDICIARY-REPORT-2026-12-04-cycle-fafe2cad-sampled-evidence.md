# Judiciary sampled-evidence report — cycle `fafe2cad11746d02d5edfd536218209a`

**Date:** 2026-12-04 UTC  
**Scope:** Independent Act 4/8/9/15 fact-finding; frozen four-case sample, current deterministic oversight evidence, and continuity/mailbox checks. No policy or measurement-system change is proposed or implemented.

## Dispatch recovery and sources

This is a fresh session. The Judiciary worktree was clean at `611f0ab5` (`judiciary/c21fadfb-disposition-20261203`), which already landed a correction for the *different* `e7467899…` cycle. No report or verdict receipt existed for this `fafe2cad…` cohort in the durable outcomes directory. Accordingly, that earlier external effect was not repeated; this report treats the new frozen batch as its own cycle.

Read in full: `/var/lib/lubko/wd/viche-state/oversight/audit-evidence.txt`, `/var/lib/lubko/wd/viche-state/oversight/audit-selection-fafe2cad11746d02d5edfd536218209a.json`, canonical `/var/lib/lubko/wd/viche/government/LAWS.md` (including Acts 8, 9, 15, 17, 21, 27, 30 and 31), and `/var/lib/lubko/wd/viche/government/OVERSIGHT.md`. The evidence snapshot reports a random-audit incident with 652 cases, 123 finding signals, 16 running agents checked, and no overdue unreported cases. Those are detector outputs/investigation signals, not adjudications or proof of useful delivery. The deterministic `oversight/incident.json` is absent. Absence of that signal is not a clean outcome.

## Frozen sample verdicts

All four reports were filed once through `government/audit-accountability.py report`; the resulting outcomes are in `/var/lib/lubko/wd/viche-state/oversight/random/outcomes/`.

| Case | Verdict | Independent evidence and scope |
|---|---|---|
| `b1ec07e1d32cbb768d` — Act 34 free-provider verification | `not_assigned` | Live Antonina `JlEQuleiIzgqEfUTg7rMux-plight`, fetched 2026-12-04: open, zero comments, no Billy-dev assignment or Founder comment. Its body is a dated 2026-11-23 verification assertion. No neglect duty established; the reported test was not reproduced, so the assertion is not treated as a verified outcome. |
| `7678ce5a3fde8eb26c` — issue 307 Innovation Centre | `not_assigned` | Live Antonina issue 307 page 1: ratification/deployment marked complete; latest Executive acceptance comment (2026-11-26) says no vote, amendment, or implementation remains and separates a still-open Judiciary/Clerk measurement question. Old scheduler comments are not a current productive assignment. No neglect finding. |
| `cf4054ea45a9464e18` — issue 14 share-link delivery | `inconclusive` | Frozen case and live Antonina issue 14 page 1 show closed status and a detailed claim of merge `d112b43664778a67424f4adf5b18e47c3d38a67e` to `origin/main`, with previous gate evidence. Independent `git ls-remote https://github.com/ottojung/skrynia-apps.git refs/heads/main` failed because credentials were unavailable. Delivery is neither independently verified nor falsified. The historic `phoebe-dev` restriction is recorded; it does not establish delivery correctness. |
| `637185cd4f8d06239b` — government decision `cc40bc8a595d1c1d6a4d70ad8796d94f7b9520ee` | `finding` | Canonical Git contains the sampled commit, changing `government/janitor.sh` and `tests/janitor-smoke.sh`. Its exact-commit `records/suite-status.json` instead names unrelated commit `13c6828611242d7af8db1df5f2337d7bb06b00ff`, tree `16728b9dadcceb9257baaea44c2c441b330f34e5`, and `tests/records-smoke.sh`. This is missing exact-candidate Act 21 evidence, not evidence of red tests, unlawful action, or disabled CI. GitHub-hosted CI remains permitted. The source diff implements quarantine revalidation and owner-review deferral (`government/janitor.sh`, quarantine function around lines 742–784). |

## Mailbox, continuity, and retrospective corrections

The Judiciary mailbox `inbox/` contained no pending report files at inspection; no report was moved or disposed. Three continuity cases (`continuity_unverified_executive`, `…_judiciary`, `…_innovation-centre`) currently show `auto_closed` after 20 clear observations. Their stored closure evidence expressly closes only the signal, not the underlying cause. I did not write any `verified-*.json`: no matching terminal-evidence directory was found by the recorded first-seen IDs, and automatic signal clearance plus process/agent status does not reconcile the old terminal effects with current delivery. The cases' historical underlying recovery therefore remains unverified; a new repair finding is not inferred from absence of positive evidence alone. `continuity_unverified_c1a00001` is separately marked `verified_closed` by two health observations, but that record alone does not prove useful delivery.

The required one-time corrections to the 2026-11-02 Founder constitutional-deployment reports were already filed and are preserved; I read `records/JUDICIARY-RETROSPECTIVE-CORRECTION-2026-12-01.md`. It corrects the unsupported host-installation demand, records that the Founder withdrew the proposed constitutional amendment, and states that the operational evidence rules are not constitutional. No amendment must be deployed. That review is not repeated absent new substantive evidence or a newly identified error. No continuity record or mailbox disposition was fabricated from watchdog status.

## Measurement and limits for Parliament

This four-case random sample is not a census and cannot estimate a population-wide defect rate. It contains one bounded Act 21 verification-record finding, two unassigned cases, and one delivery whose source could not be independently accessed. Missing proof is reported as missing proof, not misconduct. Conversely, the old verification narratives and agent activity are not counted as delivered outcomes. The watchdog's 123 finding signals require case-level review; they are not 123 judicial findings. Current evidence does not measure whether the four cases' outcomes made the Founder happier, nor establish a causal effect of any recent Act 17 corrections. A future comparison needs independently verified delivery, elapsed-time/assignment denominators, and Founder-attention measures; this report does not design or change those instruments.

The Act 21 issue above is the concrete adverse finding for legislative consideration. The present evidence does not support a broader conclusion that Viche is succeeding or failing on quality, timeliness, or attention economy. Judiciary's own limitation this turn: third-party private-repository access prevented verification of issue 14's delivery; no substitute claim is made.
