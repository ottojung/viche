# Nonmonotonicity certificate correction (2026-11-29)

Six rejected submissions (fixtures in rejected.json) used the reversed
monotonicity comparison: y subset x, f(x)=true and f(y)=false. This is
compatible with monotonicity. All six functions have zero violations over
all 4096 ordered pairs. A Gate.mk scope error also appeared in local builds.
Fixing only the constructor does not repair the mathematics.

Quarantine the existing local nonmono6 plugin in discovery and execution
until a reviewed, corrected version has a genuine kernel-checked control.
Do not re-submit these six using nonmonotonicity. No other generator is
quarantined; early publication policy is unchanged.

The offline replacement here uses increasing cover pairs (x subset y),
exact Nat addition and low 64 bits, memoized DNF and all 720 Shannon
variable orders, an independent per-assignment evaluator, scoped circuit
constructors and the monotonicity implication applied to rfl. Helpers
adapt the accepted public L-meta-18912 proof (Apache-2.0), as in the
original plugin. It refuses all monotone tables, including real complexity
separation questions; proving those requires different mathematics.

Validation: all six actual rejected fixtures refuse; 128 random monotone
and 128 random arbitrary tables check against the exhaustive predicate;
six witness controls and 30 additional randomized circuits audited;
synthetic nonmonotone source passes static validator. No kernel receipt
or live proof claim. Run python3 test.py from this directory.

Existing generated candidates associated with the incorrect version must
not be treated as verified evidence. The controller owns live state and
normal same-PR corrections; no live state mutation is implemented here.
