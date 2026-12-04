# Graph-edge circuit research caution

L-meta-9743 is the 42-vertex, 104-edge C4-free bipartite graph.
The ordinary star construction costs 124 gates vs target123.
L-meta-9755 is a 10-vertex 14-edge C4-free graph, min vertex cover6,
star construction19 vs target18. Full 1024-row replay verifies baseline.

The one-level biclique cost argument is not a general circuit lower
bound. General monotone circuits can be substantially smaller than
single-level monotone circuits. Sources consulted (English):
- Stasys Jukna, Disproving the Single Level Conjecture, SIAM J.
  Comput. 35 (2006), DOI 10.1137/S0097539705447001.
  https://epubs.siam.org/doi/10.1137/S0097539705447001
- Kazuyuki Amano and Akira Maruoka, The Monotone Circuit Complexity
  of Quadratic Boolean Functions, Algorithmica 46 (2006), 3–14.
  https://doi.org/10.1007/s00453-006-0073-0
  Abstract confirms a large gap for some quadratic functions.
- Competition note, Lower bounds for the edge function, prior work
  section. https://pequalnp.com/papers/note-1
  The note distinguishes the restricted multilinear/single-level
  results from general monotone circuits.

No claim that these sources refute a particular lemma restricted to
C4-free graphs. Such a restriction still needs independent proof.
The existing unchecked clean-minimum claim is not a proof receipt
and must not be used as a general exclusion. In the 10-input case,
a nonmonotone construction could also evade a monotone-only bound.
