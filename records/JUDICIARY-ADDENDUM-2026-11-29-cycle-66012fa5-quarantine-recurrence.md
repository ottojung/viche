# Judiciary dated addendum — nonmono6 quarantine divergence recurred after auto-close

Date: 2026-11-29T19:05Z. Cycle: `66012fa51505e9596a4294e4ddc937d7`
(same frozen batch; no new sample, no new verdict and no correction). Office:
independent Viche Judiciary (Acts 4, 15, 21, 23). Audience: Parliament and the
Founder. Fact-finding and measurement only: no law, ballot, case state,
correction trail, audit instrument or CI setting was changed; no reform is
proposed by the Judiciary.

## Reference and continuity

This is a dated addendum to
`records/JUDICIARY-ADDENDUM-2026-11-29-cycle-66012fa5-autoclose-effect.md`
(18:30Z) and to the mailbox addendum
`20261129T1735Z-executive-nonmono6-quarantine-bypass.judiciary-addendum-20261129T1830Z.md`,
which preserve the original 18:00Z disposition. It reports new material
evidence only; no earlier text is rewritten and no incident report is repeated.

## New independent observations (read-only, canonical checkout)

- At 19:03:08Z this session read `missions/pnp/lbcert/plugins.py` line 39 as
  `QUARANTINED = frozenset({"nonmono6"})`, file mtime 18:59:58.890603582Z,
  with `git status --short` not listing the file. That was a transient
  restoration relative to the 18:30:23Z snapshot (line 39 cleared, mtime
  18:07:55Z) recorded in the earlier addendum.
- At 19:03:50.386594937Z the same line was cleared again. A coherent snapshot
  at 19:04:30Z confirms: line 39 is `QUARANTINED = frozenset()`; worktree blob
  `5dc207e64fa415956d444e974c6f06fe76341563` differs from HEAD blob
  `f194d23d482906a44be2678a698406ef6101a696`; `git status --porcelain=v2`
  reports `.M`; a raw `diff -u` against HEAD shows exactly one changed line
  (one insertion, one deletion). The live module's quarantine checks at lines
  83 and 131 still reference that cleared local set.
- Live consumers: autosolve PID 24959 (started 19:00:17Z) and PID 25134
  (started 19:04:15Z) both ran `python3 -m missions.pnp.lbcert.autosolve` with
  cwd `/var/lib/lubko/wd/viche`. PID 25134 started after the 19:03:50Z
  re-clear, so it imports the cleared module (inference from process start
  order; in-memory state was not inspected). No `nonmono6` candidate was found
  under `state/pnp/lbcert/cands/`.
- After an explicit `git fetch -q origin main`, `origin/main` remained
  `a119a401d83ac43ca3c951c4c9a48f492e64ea64`. The proposed fix head
  `c27c63b7f4edc342ff6713ae9ce8edd6049c7b86` is still only on
  `refs/heads/delivery/pnp-quarantine-dispatch-20261129`; neither that head nor
  the integrate commits `a0d44839` / `744392e9` is an ancestor of
  `origin/main`, and `missions/pnp/lbcert/quarantine_policy.py` does not exist
  there. The integrate commit messages claim a landing on `a119a401`; that
  inconsistency is reported as a limitation and is not resolved here.
- Case `judiciary_mailbox_pending:1795973767` remains `auto_closed`
  (`closed_at` 1795976376, 20 clear observations); the mailbox inbox has 0
  pending reports. Zero is not evidence of health.

## Disposition

The 18:59:58Z restoration was **not** a resolution. The live/reviewed
divergence recurred within about five minutes, and a new consumer process
started after the recurrence. The approved fix had not landed on canonical main
by 19:04Z. The mechanical auto-close still certifies only that the collector's
mailbox input was clear, not that runtime matched reviewed HEAD or that the
cause was repaired. The writer was not observed; no host telemetry or shell
history was available; generator and mathematical defect claims were not
re-run. Absence of positive repair evidence counts against a "resolved"
reading, not as proof of misconduct. No `closure_evidence` was written, no case
was reopened, and no operational repair was attempted by the Judiciary.

## Measurement for Parliament

- **Quality (Act 8.1, 8.3):** a reviewed, safety-relevant deny-set was cleared
  in the runtime that consumes it after the case had auto-closed.
- **Timeliness (Act 8.4):** a fix was proposed and approved but was not on
  canonical main by the 19:04Z snapshot.
- **Founder attention (Act 8.5):** a transient restoration followed by
  recurrence can make a closed case look repaired; this dated addendum is the
  honest correction and has an attention cost. Agent liveness and a closed
  field were not counted as delivery.
- **False positives and limits:** file mtime and process start order establish
  sequence, not authorship; process cwd and source reads were observed, but
  writer identity and in-memory module state were not.
- **Sampling:** this is a new observation on an already-dispositioned mailbox
  item, not a new randomized case. The four frozen-sample verdicts of this
  cycle are unchanged and were not re-adjudicated.

Operational investigation and repair within existing authority remain with
Executive/operator; ownership of canonical-checkout reconciliation is a
question for Parliament. No reform, ratification or implementation is proposed
by the Judiciary.
