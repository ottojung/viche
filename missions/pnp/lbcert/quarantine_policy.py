"""Reviewed generator deny policy, independent of the runtime registry.

The nonmono6 implementation has a reversed monotonicity predicate and
caused rejected submissions. Its former registry constant was repeatedly
cleared in the live checkout despite review. Re-enabling this generator
requires a reviewed change here and genuine kernel-checked controls.
This protects against the observed single-line registry override; it does
not replace canonical checkout integrity controls.
"""
BLOCKED = frozenset({"nonmono6"})
