# Joint Petersen supergraph witnesses

Research for L-meta-4074. The problem is a two-output circuit, not two
independent circuit-size estimates. Both signals must be incomparable,
and their intersection must equal the ten-vertex Petersen edge function.
Input 10 is NOT input 0; this search does not use that extra signal.

Enumerate monotone terms AND(OR(A),OR(B)). Each term records which of the
15 edge-minimal inputs and which of the 15 maximal independent sets it
accepts. Partition maximal independent sets between two rejection duties,
greedily cover the edge inputs in both signals, then jointly factor their
OR selectors and shared term unions. Replay both outputs on all 1024
assignments; incomparable outputs are checked explicitly.

In 180 seconds (seed 4074), 8469 trials over 23575 terms produced a
22-gate witness. It is preserved in witness22.json. The required
17-gate bound was NOT met. This neither proves a lower bound nor
constitutes a publishable solution. No lease or proof receipt.

    python3 test.py
    python3 search.py --seconds 180 --output /tmp/petersen-best.json

Next: optimize shared conjunctions rather than only OR selectors, or
derive a proper joint-output lower certificate. Treat failures as unknown.
