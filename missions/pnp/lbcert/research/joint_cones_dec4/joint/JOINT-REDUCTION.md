# Conditional joint-circuit exclusions for L-clb-212

Research only, no Lean receipt or competition submission. Table F=1981
(row masks 13,11,7,0), G=65535 XOR F on the 4x4 one-hot domain.
Goal rule out a joint monotone circuit of at most 15 gates.

## Normalization

The actual Lean Monotone2 permits constants, unary gates, repeated
operands, and out-of-range/forward wire references (read false).
On the fixed domain, propagate constants and copies, remove dead
gates, and merge equal semantic wire masks. A minimal joint circuit
has two distinct nonprimary nonconstant outputs, every gate binary
with distinct earlier inputs, all internal masks distinct and
nonconstant. No increase in gate count.

Outputs can be made incomparable in the DAG: if F feeds G, replace
F by false on edges in G's downstream cone. All G-positive cells
already have F=false; on G-negative cells monotonicity ensures G
stays false. Since F's own ancestors cannot depend on F, this
preserves F. Constant propagation removes the affected gates.
Similarly if G feeds F. Put the two outputs last, in fixed order.

For any input edge into a gate exclusive to the F cone, a signal s
zero on all F-positive cells can be replaced by false on that edge,
and a signal true on all F-negative cells can be replaced by true.
On one side the output is unchanged, on the other monotonicity
preserves its value. The consumer can then be eliminated by a
constant or a copy. Its downstream consumers are exclusive too.
Thus a minimum joint DAG permits only signals with (s&F)!=0 and
(s&G)!=G to cross from the G cone to F-exclusive gates. Dual for G.
These conditions concern the boundary, not every shared ancestor.

G requires the four row selectors and columns 1,2,3. If one is
omitted, monotonicity of the function on remaining one-hot inputs
would imply its positive row/column is contained in each other
row/column, contradicted by an explicit cell pair. Column0 may be
omitted. F similarly needs rows0,1,2 and all four columns. The
single-output numerical minima are F=10 and G=6 (prior mono-core
census; G=6 also follows from 7 essential inputs and connected
binary DAG). Both ordinary constructions can be combined at16.

## Exact live-wire bank enumeration

For fixed support S (239 or255) and exact complement-cone gate
count k, start with all selectors in S live. Process every binary
gate, retain a source precisely if it will be used again, and
drop it after its last use. New signal is live until consumed.
All gates in the G cone lead to its output. At the end only G
remains. Every operation is AND/OR of two live masks. Exclude
constants, repeated masks, input duplicates and F itself by
normalization. Every positive/negative G cell pair must remain
directionally separated by at least one live wire, or no monotone
continuation is possible. Remaining gate count >= live_count-1;
each retained operand consumes one unit of slack. These are
necessary conditions, so no feasible minimal cone is lost.
Memo keys include exact sorted live masks and all generated masks;
hash collisions cannot give false rejection. Output bank sets are
deduplicated. A cap is not exhaustion.

live_banks.c completed k=6,7,8 for applicable supports. Independent
read-once and repeated-source formula enumerations (banks6.py,
banks7.py) agree exactly for k6 and k7. independent_live.py uses
Python exact state sets and precomputed directional separation
bitsets rather than native hashing; it checks the full output sets.

For each bank B, the F-exclusive remainder may use all eight
primary selectors and all boundary-eligible signals in B for
free. Ignoring costs of their ancestor gates is sound: those gates
are already counted in the G cone. The remainder has at most
15-k gates. Search is exact counted live-wire search (free_bank.c,
adapted from prior paid36-fast.c, no NOT). Initial support size
<=15-k+1 for a single live output. Complete directional and
read-once partition guards are the prior verified native methods.
Quotient by simultaneous permutation of the first three rows
and their matching columns; this preserves F and G. Superset
banks dominate subset banks for existence, so testing maximal
representatives suffices. A found residual is replayed together
with a real G bank; an exhaustive none is a numerical exclusion.

k6: 24 banks, four eligible signal sets; all four residuals none
at9 new gates. k7: 924 banks, 220 eligible sets, 49 symmetry
classes, 25 maximal; all 25 residuals none at8. k8: 22779 distinct
banks (23223 terminal emissions), 4912 eligible sets, 877
symmetry classes, 410 maximal; all 410 residuals none at7.
Thus the entire G cone <=8 stratum is numerically excluded.
G cone9..14 remains. The strengthened SAT model uses this
restriction and the prior F>=10 numerical bound.

## SAT and other research

joint_sat.py and joint_cones.py encode a normalized <=k joint
DAG with exact row semantics, inactive padding and two output
gates. The latter encodes exact cone membership and the boundary
constant-substitution restriction. Independent exhaustive forward
bank controls: 284 agreements, including 84 SAT. Both full
15-gate searches ended at budget, not UNSAT. joint_remaining.py
adds numerical cone floors and is a separate bounded experiment.

parity_dpll.py (in php/) explores BPHP(5,2) using parity branching,
affine flat generalization, and explicit weakening and resolution.
778 trials, best243 lines (40 axiom, 50 weakening, 153 resolution),
worse than the accepted152-line reference. Independent Gaussian
elimination audit; not a useful improved witness. Ordinary PHP5/4
public reference 156 lines L-pcx-714, previously 157 L-pcx-183;
140-line goal remains unresolved. No proof receipt.

No external claim acquired. No formalization of these numerical
exclusions yet. No change to staffing or storage safety limits.
