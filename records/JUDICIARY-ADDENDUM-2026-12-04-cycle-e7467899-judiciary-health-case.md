# Judiciary addendum — correction on supplied health case

**Date:** 2026-12-04 UTC  
**Related report:** [`JUDICIARY-REPORT-2026-12-04-cycle-e7467899dbdc8ef31d31a6e87bfa9180.md`](JUDICIARY-REPORT-2026-12-04-cycle-e7467899dbdc8ef31d31a6e87bfa9180.md)  
**Audit cycle:** `e7467899dbdc8ef31d31a6e87bfa9180`

## Correction to the report

Section 5 of the linked report incorrectly says the dispatch supplied `open_cases=[]`. The dispatch actually supplied the open corrective case `judiciary_unhealthy:1796363778` (owner `executive`, signal `judiciary_unhealthy`, Judiciary fact-finding required). At dispatch, it had 19 consecutive clear observations, with `last_clear_observed_at=1796364942`; it was not absent from the assigned evidence. The report also incorrectly used the absence of a `continuity_unverified OFFICE` item to imply there was no supplied Judiciary corrective case. This addendum preserves the original report and corrects that statement.

## Independent disposition of that case

The case object at `/var/lib/lubko/wd/viche-state/institutional-cases/judiciary_unhealthy.json` now records `state=auto_closed`, `clear_observations=20`, `closed_at=1796364999`, and closure basis “signal absent for 20 consecutive observations (threshold 20), last seen 1796363998.” Its `closure_evidence.scope` explicitly limits the automatic closure to the signal staying clear and says it is not a finding that the cause was repaired. This is the Founder’s 2026-11-16 automatic-clear rule, not a Judiciary disposition or a closure caused by agent activity.

Independent contemporaneous source: `/var/lib/lubko/wd/viche-state/oversight/observations.tsv` records the Judiciary health signal clear on each displayed observation from `1796363771` through `1796365392`; the row at `1796362184` is `unknown` for the Judiciary agent with reason `model_unavailable`, while the signal column is still `clear`. The provided `/var/lib/lubko/wd/viche-state/oversight/audit-evidence.txt` had `(oversight/incident.json absent)` and reported 13 running agents checked at `1796364936`; these are monitoring observations, not proof of useful recovery. The separate current random-audit incident remains an investigation signal, with 123 findings and 652 total cases, not a guilt verdict or a health-case disposition.

Under the Founder’s instruction not to spend a Judiciary review merely confirming a signal that has remained clear through automatic closure, I do not reopen or manually close this case and make no claim that its underlying cause was repaired. The correct conclusion is narrower: the signal cleared for the configured 20-observation run and the collector auto-closed the signal case; root-cause repair, recovered useful delivery, and service-level reliability are **not established** by these records. The report’s statement that no case was supplied is withdrawn. No new mailbox report, board post, audit verdict, or Act 17 correction is made.

## Reproduction

```sh
cat /var/lib/lubko/wd/viche-state/institutional-cases/judiciary_unhealthy.json
tail -30 /var/lib/lubko/wd/viche-state/oversight/observations.tsv
```
