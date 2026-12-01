# Global decomposition experiments (2026-12-01)

Research-only tools. No acquisition, publication, checker invocation or
production routing. A witness is a computational upper bound, not a Lean
receipt. UNSAT concerns only the encoded restricted search; unknown and
build-timeout mean no conclusion. Do not reuse those labels as lower bounds.

## Methods

* peel.py: alternate positive and negative rectangles, pure on the
  residual promise. Build the decision list in reverse with shared bank
  unions, replay all cells, remove unused gates.
* exact_profile.py: SAT synthesis with a prescribed depth profile,
  monotone extremal rows or general full-table counterexample refinement.
* semantic_cover.py: choose shared semantic masks and alternative
  producer DAG edges, paying once per selected signal, plus the cover
  combination gates. Strict formula-rank decrease ensures acyclicity.
* semantic_cover_cached.py: pre-index the same uncapped producer relation
  once per library. Producer cap sampling differs; compare results as
  experiments, not identical solver runs.
* crown_compressed.py: merge opposite banks in adjacent blocks, preserving
  the label of every promised pair. Search quotient circuits and lift.
* corpus_equiv.py: read-only accepted-source census of three newly
  observed six-input targets, with a caller-supplied immutable pin.

The retained inputs are public statement metadata for the tested subset.
No raw catalogue, credential, or shared state is required.

## Reproduction

From the Viche root set PYTHONPATH to the repository root and change into
this directory. Requires python-sat, as used by the existing research
engines. Use scratch output paths to avoid overwriting the observations.

    python3 test_global.py
    python3 peel.py inputs.json L-meta-89563 /tmp/peel.json --seconds 420
    python3 exact_profile.py 18368754481176832000 13 /tmp/mono.json --seconds 900 --per-profile 8 --mono
    python3 exact_profile.py 18368754481176832000 13 /tmp/general.json --seconds 900 --per-profile 8
    python3 semantic_cover.py inputs.json /tmp/cover.json --seconds 660 --per 10 --depth 4
    python3 semantic_cover_cached.py inputs.json /tmp/cached.json --seconds 420 --per 7 --depth 4
    python3 crown_compressed.py /tmp/crown.json --seconds 540
    python3 corpus_equiv.py MIRROR adc28ceaeb4641538d5d2d96c7027dfc83727ed4 inputs.json /tmp/corpus-study

The two-crown control lifts a 13-gate quotient witness with eight OR
merges to the known 21-gate construction; the 12-gate quotient search
would give a 20-gate physical circuit. A failure here cannot exclude
20-gate circuits that do not factor through this quotient.

The source census uses the local pinned upstream tree, not a claim of
current remote freshness. The parser recognized 4,812 facts in 13,480
files and skipped 8,820 unrecognized exact theorems. No exact match
was found for the three tested targets. Existing numerical binary
floors 10,10,9 and witnesses 14,14,13 remain separated.

The 32x32 rectangle experiment produced a 372-gate best candidate across
42 trials, worse than the checked 170-gate baseline. Both six-input
13-gate profile experiments examined 120 profiles each (12 restricted
UNSAT and 108 unknown each), without a witness. In particular they
do not establish the separation needed to repair L-meta-44417.

No target proof was certified or submitted. The checked baselines are
not claimed optimal. The main conclusion is to avoid repeating these
specific search families without a structural or algorithmic change.

## Completed producer and quotient searches

* semantic-cover-results.json: 30 cases, {'unknown': 32, 'uncovered': 10, 'unsat': 10, 'build-timeout': 8}, zero witnesses.
* semantic-cached-results.json: 30 cases, {'unknown': 41, 'uncovered': 10, 'unsat': 9}, zero witnesses.
* crown-quotient-results.json: 68 cases, {'unknown': 53, 'unsat': 15}, zero witnesses.

The pre-indexed search finished all 30 cases without build-timeout,
whereas the direct version recorded eight build-timeouts. The budgets
were different (7 vs 10 seconds per attempt), so this is not a controlled
speedup estimate. Uncapped producer equivalence was sampled on 180 masks.
