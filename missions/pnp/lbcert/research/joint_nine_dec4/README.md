# Joint circuit cone and matrix support research
See joint/JOINT-NINE.md for exact numerical exclusions and limitations.
No Lean receipts or competition credit. All 7831 maximal residual
banks excluded by two native implementations. Streaming replay avoids
large raw terminal files. To rebuild from joint/, compile live_banks.c,
free_bank.c and residual_audit.c separately with cc -O3 -std=c11, and
joint_stream.c together with residual_library.c. The two nine-gate
stream runs use arguments 239 9 5000000 and 255 9 5000000.
For the original replay, generate raw live banks as described in the
note, run residual_live.py 9. For the independent audit, feed rows
index, 6, number of available signals, then sorted union of IN and
free signals from nine-case-results.json. Phase SAT requires python-sat.
Matrix table5739452190, L-meta-124787: prior 49 supports; K12
all excluded (47 prior restriction, two new exact core screens).
At K13, square and rectangular restrictions leave support2047
(all inputs except zero column). Direct K13 native attempt timed out.
Alternate core and constructive attempts are research only. Reuse
one_not_dec3/{census,transfer,conditional,rectangular,controls}.py,
core-1.json, mono-core.json, paid36-mask.c and the experimental
paid36-wide.c from pg5_rectangle_dec4 (or original scratch).
No exact value claimed; numerical interval [13,15].
