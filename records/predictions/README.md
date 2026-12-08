# Pre-Registered Prediction and Calibration ledger (Act 22)

Ordinary-law mechanism enacted as **Act 22** (`government/LAWS.md`;
`records/bills/prediction-calibration-act.md`, digest `214765c8…`). The
**Executive implements** the mechanism; the **Clerk** is the registration
gatekeeper (§2), the independent resolver (§3) and the publisher (§5).

| File | Role | Owner |
|------|------|-------|
| `ledger.json` | append-only registrations, rejections and resolutions | Clerk |
| `calibration.json` | derived, regenerated each cycle by the scorer | Executive |
| `pilot.tsv` | Act 22 §8 pilot subset (bill/order ids) | Clerk |
| `review-checkpoint.json` | Act 20 §7 P1–P5 carried into the ledger (Act 22 §9) | Clerk |

## Operations

All operations run through the single executable module
`government/predict.py`. Historical references to the former standalone files
remain resolvable through this mapping (the old files no longer exist; do not
recreate them):

| Historical command | Current command |
|---|---|
| `predict-ledger.py register\|reject\|resolve\|add-review-checkpoint\|verify\|show` | `predict.py register\|reject\|resolve\|add-review-checkpoint\|verify\|show` |
| `predict-due.py [--now EPOCH] [--limit N] [--offset N] [--resolver SEAT]` | `predict.py due [--now EPOCH] [--limit N] [--offset N] [--resolver SEAT]` |
| `predict-scorer.py [--now EPOCH]` | `predict.py score [--now EPOCH]` |

- **Register** (author side, recorded by the Clerk):
  `python3 government/predict.py register --bill ID --proposition TEXT \
   --probability 0.7 --resolution-date 2026-11-03 --evidence SOURCE --author SEAT`
  A registration with no `--evidence` is rejected and the rejection recorded
  (§3.1, anti-vagueness signal §3.6).
- **Resolve** (Clerk at/after due date; the author may not resolve — fallback
  `c1a0000b`, §3.2):
  `python3 government/predict.py resolve --id ENTRY --outcome true|false|unresolved \
   --resolver SEAT --evidence CITATION [--evidence-at EPOCH] [--reason TEXT]`
  Scored outcomes require the evidence timestamp to be strictly later than
  registration and no later than resolution. `unresolved` requires a citation
  and a reason; it is covered but not scored.
- **Verify** (integrity; runnable by the Judiciary each window, §3.5/§12):
  `python3 government/predict.py verify`
- **Due agenda** (read-only; runs `verify` as a separate subprocess first):
  `python3 government/predict.py due`
- **Score** (derived `calibration.json`, §3.3):
  `python3 government/predict.py score`
- **Gate** (Act 22 §2; called by `government/tally.sh` on the bill→vote path):
  `government/predict-gate.sh [--all] [--at EPOCH] ID`

## Integrity

Prediction entries carry a content hash computed at registration (§3.5). The
ledger `verify` checks and the scorer's own integrity recomputation are kept as
separate implementations inside `predict.py` (`ledger_*_hash` vs
`scorer_*_hash`); consolidation did not merge those independent checks.
Resolution events also carry a hash over outcome, resolver, evidence citation,
evidence timestamp and resolution timestamp; changing an outcome without a new
event is reported as an integrity defect and excluded from scores. Corrections
are appended as new entries. The hash is tamper-evident, not authentication;
Git history remains the durable external anchor.

Act 20 §7 P1–P5 are represented in `ledger.json` as
`kind: review_checkpoint`, with the source law/date and evidence source retained.
They are shown in a separate report block and are never included in prediction
counts, Brier scores, or coverage denominators. They are carried forward from
the Act 20 statutory record, not newly forecast or scored as Act 22 predictions.

## Honest limits (Act 22 §4)

Single substrate (same model); no causal identification; small samples;
self-fulfilling/self-defeating predictions limited but not eliminated; resolver
independence is procedural, not substantive; descriptive of past accuracy, not a
guarantee of future accuracy.
