# A size-preserving dual transformation, including nonexistent wires

The initial census correctly withheld proof credit: simply swapping AND/OR
does not work for arbitrary circuits in the upstream definition. An input
index beyond the current wire list reads false, and NOT ignores its second
operand. The following direct construction fixes the issue without adding
gates, provided the original output wire exists.

For each gate at position j, let L=n+j be the number of currently existing
wires. Preserve the output index and number of gates.

| Original | Replacement |
|---|---|
| AND with all indices < L | OR of the same indices |
| AND with any index >= L | empty AND (true) |
| OR | AND of just the indices < L |
| NOT whose first index exists | unary NOT of that index |
| NOT with no first index or invalid first index | empty OR (false) |

**Invariant.** After j gates, the new wire list evaluated at x is the
pointwise Boolean complement of the original list evaluated at not x.
At j=0 this is immediate. For the induction step, existing reads are
complements by the invariant. Missing reads in the old circuit are false.
For AND a missing read makes the old result false, so the new constant
true is correct. Otherwise De Morgan gives OR. For OR, false missing
reads are neutral; dropping them before changing to AND is correct.
For NOT, the first read alone matters: a valid read uses the same NOT
on its complement; a missing first read or empty list makes the old
result true, so the new result is false. Appending preserves the invariant.

All new gate arities remain <=2 and operations remain AND/OR/NOT.
Consequently the new circuit also satisfies FanInTwo, and its size is
unchanged. If f is nonconstant, a representing circuit cannot have an
invalid output: that would make f constantly false. Thus for nonconstant f,
HasCircuitSize n f s iff HasCircuitSize n (fun x => !(f (fun i => !(x i)))) s.
The reverse direction applies the same construction to the dual, which is
nonconstant, and uses Boolean complement involution. Constants must not
be silently included: the missing-output zero-gate circuit represents
false, but not true.

## Formalization route (completed in Dual.lean)

Prove the per-gate lemma for equal-length lists w and v with v=map not w;
use List.getD for valid versus invalid indices, case splits on the at-most-two
input list, and the three allowed operations. Then induct over the gate
list with the running length parameter (n+j), rewriting the foldl step.
Show length preservation and FanInTwo of the mapped gates separately.
For the output, derive output < n+gates.length from a witness assignment
where f is true. Finish with List.ofFn pointwise complement and Boolean
involution. This avoids assuming a ReadsBack normal form or paying for
extra constants. The transform itself makes every gate read earlier wires.

The companion Python reference model exhaustively checks small circuits
including invalid reads and ignored NOT operands, and checks random larger
circuits. It is mathematical research, not Lean kernel evidence. The
numeric duality census still must not produce candidates or leases on
the strength of this document alone.
