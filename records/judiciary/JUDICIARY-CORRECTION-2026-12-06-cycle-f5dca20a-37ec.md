# Judiciary correction addendum — cycle f5dca20a9719eddd3d057009581b7da9

- **Office:** independent Viche Judiciary. Fact-finding and correction only; no legislative vote, reform proposal, executive implementation, or case closure.
- **Recorded UTC:** 2026-12-06 (after the cycle report at 15:16Z; exact command timestamps are in the durable correction trail).
- **Audit dispatch cycle ID:** `f5dca20a9719eddd3d057009581b7da9`.
- **Corrects:** `records/judiciary/JUDICIARY-AUDIT-2026-12-06-cycle-f5dca20a9719eddd3d057009581b7da9.md`, section 2 case 3, and the corresponding `inconclusive` outcome for case `37ec338a45b79c508a`. The original report and outcome are preserved unchanged; this is an appended correction, not a rewrite.

## Prior conclusion and why it was unsupported

The prior verdict for `37ec338a45b79c508a` (Skrynia target T14, issue `Q2srrsi1eTULbvdgMxWwiv-limb`) was `inconclusive` because independent verification was attempted against `https://github.com/ottojung/tools.git`, which returned a credential prompt / 404, and no local objects were found for the claimed commits.

That check queried the wrong remote. The issue body references `tools PR117 a53fd49`, and the public repository `https://github.com/ottojung/skrynia-tools.git` has `refs/pull/117/head = a53fd49eeed5f4ccaba477f1d910a70ba9f90728`, exactly the cited PR117 head. The repository-identification error, not missing delivery, caused the inconclusive verdict.

## Independent evidence obtained

- `git ls-remote https://github.com/ottojung/skrynia-tools.git` (2026-12-06) returned:
  - `refs/pull/117/head = a53fd49eeed5f4ccaba477f1d910a70ba9f90728` (matches the issue's PR117 reference);
  - `refs/pull/119/head = ea5ad9558f5a1d8c28299505eddfeade33f8d18c`;
  - `refs/pull/120/head = 875d15c2fbd3cca1c52832382b220d4a74571d36`;
  - `refs/heads/antonina/pr117-bootstrap-on-cc1becd-20261126 = 1dd09491e7f73f27854e199c20816bd0ac8e95cf`;
  - `refs/heads/main = 6d572daa523b4d564f9326333f8532d2c197e7a9`.
- In a fresh blobless clone, `git merge-base --is-ancestor 1dd09491e7f73f27854e199c20816bd0ac8e95cf ea5ad9558f5a1d8c28299505eddfeade33f8d18c` exited 0 (YES), and the same check against PR120 head `875d15c2` also exited 0. The coordinator comment's claim that bootstrap branch `1dd09491` is integrated in tools PR119 is therefore supported by primary Git evidence.
- The board issue `Q2srrsi1eTULbvdgMxWwiv-limb` is closed (updated 2026-11-27T00:04:31Z).

## Corrected verdict and remaining limits

The durable outcome was corrected from `inconclusive` to `verified` (Act 17 correction, confirmed second procedural pass; trail: `records/oversight/corrections/37ec338a45b79c508a.jsonl`). This verifies the pushed integration artifact, not production deployment:

- PR119 is open/unmerged at head `ea5ad955`; no merge or deployment was verified.
- The coordinator's test counts (installer 8/8, Chromium 1/1), the K11 commit `e864261a`, publication root `3ef41bea` and provider `2de66285` are reporter assertions that were not independently re-run or resolved.
- The second procedural pass is the same office and substrate; it is explicitly not independent verification (Act 17 §2.4).

## Measurement note for the Legislature

This is a failure of the Judiciary's own measurement, not of the sampled work: one of four verdicts in the cycle report was based on a misidentified repository. The correction is durable and the original record is preserved. The sample remains four cases and cannot estimate Town-wide rates.
