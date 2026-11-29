# Experimental graph witness transfer

This offline research tool is **not a proof generator or production plugin**.
Its output is an AND/OR circuit, not a proof that a circuit is optimal.

For eight-input graph functions, evaluate candidate DAGs on the 28
two-element and eight singleton assignments first. Hash the resulting graph
against every permutation of target graphs. Only then check every assignment
of all eight input bits. The C search enumerates zero, one, or two edits to
literal public circuits (gate operation or input wire), trims dead gates,
and reports strict improvements. Python independently remaps labels and
checks all 256 assignments, both before search and on every result.

## Reproduction

From the repository root, with a local public P vs NP Git mirror:
```sh
D=missions/pnp/lbcert/research/compression
python3 "$D/graph_extract.py" /path/to/mirror.git \
  5feb6a4dbedc063bb6ff212e5b8cb94c492a7164 /tmp/seeds.json 3500
python3 "$D/graph_neighbor.py" /tmp/seeds.json "$D/benchmark.json" /tmp/results.json 180
python3 tests/pnp-graph-neighbor.py
```

Extraction reads literal gate data from accepted upstream commits and
independently checks their truth tables; the commit and blob hashes stay
attached to each seed and hit. It does not execute source text. The
benchmark is a fixed capture of 72 offerable positive graph instances at
approximately 05:56 UTC on 2026-11-29; offerability can change. Baselines
were built with 20 trials of the existing greedy gate-cover builder.

## Observed result

On billy-dev, the pinned 3500-commit extraction yielded 266 distinct gap
witnesses (56 of size 14, 170 of size 15, 38 of size 16, 2 of size 17).
The 72 targets had 1,744,704 labeled orbit masks (zero cross-target aliases).
23,339,816 mutation probes found seven fully replayed one-gate improvements,
all 17 to 16: L-meta-60281, L-meta-35188, L-meta-52582, L-meta-59555,
L-meta-59486, L-meta-59559, and L-meta-59541. No corresponding lower bound
closed; no proof or leaderboard credit is claimed. An independent trial
extending the existing care-set resynthesis to eight inputs (0.5 seconds
each) improved none of these 72. That extension is not deployed.

The main next experiment is to combine improved witnesses with stronger
paid-NOT lower bounds or broader seed diversity. Never treat failure to find
a circuit as a lower bound, or publish a witness as an equivalence theorem.
