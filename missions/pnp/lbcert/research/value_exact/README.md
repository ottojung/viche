# Exact-value research, 2026-11-29

Read-only restriction/permutation census and candidate assembly for six-input
AND/OR/NOT circuit-size values. No lease, compiler, or publisher operation.
The public catalog is independently sourced; candidate templates are checked
against the expected full statement, filename form, hole count and range.

## Reproduce

Run from this directory, on the authorized host, with its read-only mirror:

```sh
python3 census.py MIRROR frontier-1735.json /tmp/value-census.json --revision b6785519918551752f1d245aa9d0d441ec80f02c
python3 improve.py /tmp/value-census.json /tmp/value-improved.json --seconds 6
python3 emit.py MIRROR /tmp/value-improved.json PUBLIC_GAPS_CACHE /tmp/value-candidates
python3 -m unittest -v test_value_exact.py
```

The snapshot contains 316 six-input problems. The checked upstream corpus
contains 354 value proof files; strict parser recognizes 297 exact-value
statements and 43 internal lower-bound declarations, skipping 57 other
files. The numerical lower bound uses essential support and variable
restrictions with a nonconstant residual function. The checked q70 lemma
eliminates at least one gate per such restriction; yn transfers through an
explicit input map. The upper search replays all 64 assignments, including
a paid output NOT when applicable. The follow-up uses beam synthesis,
don't-care compression and bounded monotone SAT CEGIS; UNKNOWN is not UNSAT.

Initial bounds agree on 18/316. Follow-up on 51 one-gate discrepancies:
45 UNKNOWN, 3 monotone UNSAT, 2 constructive closures, 1 SAT closure.
Final 21/316 agreements; 21 generated candidates passed static validation
(20 k9, one k8). See results-1735.json for pinned source facts, transfer
chains, constructive improvements and candidate digests. None of these
has a kernel receipt; no completed proof or competition credit is claimed.
The candidates were no longer offerable without rival PR at the final
catalog observation. This is a reusable method for future waves, not a
reason to submit stale work.

## Limitations and integration

The restriction floor is a research lead. Only a complete source-backed
chain is emitted, not a support-count estimate. The emitter copies checked
helper prefixes from pinned upstream blobs, renames their namespaces, and
keeps the checked base proof intact. The exact-base fallback requires
allowed imports, a recognized generic helper and the file size cap.
All generated Lean must pass the ordinary exact kernel checker in an
authorized assignment; no bypass, unleased posting or proof-of without a
receipt. The current live town acquire path requires statement/module/file,
whereas ordinary value packets supply template/file_form/value_holes/value_max.
Safe support for that binding belongs in the reviewed broker workflow.

### Lazy exact permutation lookup (2026-11-30)
For one acquired value problem, eagerly enumerating every orbit in the
checked corpus is unnecessarily expensive. QueryFloors buckets compressed
tables by Hamming-weight counts and sorted input-one counts, then performs
exact orbit comparison for matching buckets. Signature collisions never
transfer a lower bound. The normal restriction recursion, source tie-breaks
and proof emitter stay unchanged.

Measured on 3747 facts at upstream 6f47abdbeb4303ab9577135245e795afc6b688e1,
first 40 offerable literal seven-input packets in the 17:59:02Z snapshot:
identical lower bounds AND exact proof-source chains for all 40. Eager
index initialization 10.79s, queries 1.63s; lazy initialization 1.53s,
queries 3.56s. 1,400,705 versus 150,974 cached orbit entries.
Source parsing/cache loading is excluded from those times, and
the cold cache must still be refreshed when the parser version changes.
The eager implementation remains available for bulk census.
