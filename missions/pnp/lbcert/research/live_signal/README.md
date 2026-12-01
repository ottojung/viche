# Live-state search and shared-interpolant experiments

Research only: no compiler, acquisition, receipt or publisher integration.
December 1, 2026 UTC, billy-dev; public detailed catalogue leads observed
during a desk acquisition pause. Zero rival PR count is an indexed snapshot,
not offerability or a guarantee of exclusivity.

The C searches retain a set of useful signals instead of all gates.
Unary NOT consumes its own budget. A connected output cone with k remaining
binary gates uses at most k+1 distinct live signals. Directional separation
of positive and negative rows is necessary for a monotone continuation;
if NOT remains, ordinary separation is necessary. Drop constant internal
signals and merge equal semantics; the targets tested are nonconstant.
Exact memo keys include both remaining gate budgets. Hash collisions only
evict cache entries, never establish exclusions. Both searches are bounded.
A node cap or timeout is not a lower bound; even completed exclusions are
numerical findings, not Lean certificates.

Reproduction in a temporary directory (do not overwrite historical results):
copy the C/Python search files and promise-small-results.json there, then

    cc -O3 paid-search.c -o paid-search
    cc -O3 promise-paid.c -o promise-paid
    python3 paid-test.py
    python3 promise-exact-three.py
    python3 promise-controls.py

Independent forward enumeration controls: 2200 full-table comparisons,
192 promise comparisons. Both use all retained wires, not live-state
pruning. On the three-by-three promise the 24 nonconstant row/column/
transpose orbits have numerical optimum differences 0 (17 classes) or
1 (7 classes). Twenty-three sampled four-by-four general circuits have
monotone witnesses within their reachable gate count plus three.
This supports the small cases of L-meta-19158, not its universal claim.

Current lead experiments: paid search attempted 73 six-input rows (37
negative, 31 equivalence, 5 exact-value), most too large for the budget.
22 paid-search tests: one witness, one completed exclusion, 14 timeouts,
6 node limits. The binary screen was inconclusive in 20 and completed
two exclusions. No separation certificate. The 31 matrix leads with zero
direct indexed rival PRs and bounds at most 11 all remained unknown
under the bounded portfolio (up to four paid NOTs).

interpolants.py enumerates width-five compatible monotone interpolants,
using the complete microcircuit library and merging semantically equal
signals, with a bounded recursive outer split for width seven. All
7581 width-five monotone tables were checked against their library
expressions (constants included); random six-input controls replayed.
On 95 live/related rows, six witnesses improved, but none closed the
exact bound or produced a static proof candidate. Do not enable this
in the posting lane on that evidence.

Results include gate witnesses and bounds for later independent replay.
The raw desk catalogue and PR metadata remain outside this repository.
