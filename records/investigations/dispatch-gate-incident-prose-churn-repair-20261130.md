# Dispatch-gate incident prose churn — root cause and repair (2026-11-30)

## Authority and scope

Operational repair of existing Founder directive 2026-11-16 item 8 ("unchanged
means no pass"), implemented in the shared dispatch gate. No law, ballot, seat,
constitutional, model or canonical-bootstrap change. Recovery-steward standing
mandate: fix architectural sources of repeated failures, not per-incident
monitors. Act 21 gate applies to the `government/` + `tests/` change; the
integration queue runs the exact-candidate suite.

## Root cause (independently observed this session)

`government/dispatch-gate.sh check` fingerprints the normalized inputs supplied
by its callers. Three callers projected every incident file as
`jq -cS '{first_seen,signals,id}'`:

- `government/recovery-steward-cycle.sh:87`
- `government/sitting.sh:311` (Clerk, Executive, Economy, Judiciary, ... seats)
- `government/audit-cycle.sh:245` (Judiciary audit draw)

`state/oversight/random/incident.json` is not an incident in the narrow sense:
`government/audit-accountability.py check` writes the entire audit health
snapshot there whenever any finding exists (`first_seen: null`, `id: null`,
270 object signals with long `evidence_ref` prose embedding frozen cycle ids,
timestamps and case text). That file is 131,620 bytes and is rewritten on every
audit cycle.

Because the gate hashed the **whole** `signals` array, the fingerprint changed
each audit cycle even when nothing actionable changed. Observed consequences:

- `recovery-steward/gate.log` = `inputs_changed`; events show dispatches at
  1796021364 (~06:49Z), 1796022096 (~07:01Z), 1796022827 (~07:13Z), ~12 min
  apart, each followed by a no-change pass. Predecessor left 13 consecutive
  no-change handoff commits (21:04Z–03:33Z).
- The same window shows `inputs_changed` dispatches for executive (1796021372,
  1796021937, 1796022408, 1796022647) and clerk (1796021537, 1796022064,
  1796022557, 1796022800).
- Cumulative gate stats: clerk 2074 dispatch / 2548 skip; executive 1523/665;
  economy 395/206; recovery-steward 492/3656.

This is the same class of defect the gate's own header documents for delivery
office prose (`reason` flipping woke Economy every ~10 min, P-1795832443-b5a4),
but at a different, unfixed input.

## Repair

- Added `dispatch-gate.sh incident-signature FILE`: stable projection of
  `{first_seen, id, signals: <sorted unique signal kinds>}`. Object signals
  project to `.type`; string signals (the `oversight/incident.json` schema)
  keep their token. Volatile `evidence_ref`/`caveat`/`detail` prose and array
  ordering are excluded. If `jq` fails, the raw file is emitted so a broken
  probe still fails open and wakes the office rather than silencing it.
- All three callers now use the helper instead of the inline volatile jq.
- `tests/dispatch-gate-smoke.sh` gained regression coverage: prose/case churn
  yields an identical signature; a new signal kind or string token changes it;
  malformed JSON fails open; end-to-end gate prose churn skips while a new kind
  wakes.

## Verification (this worktree, 2026-11-30)

- `/bin/sh -n` clean on all five touched scripts.
- Canonical harness: `suite-env.sh /bin/sh tests/dispatch-gate-smoke.sh` →
  `dispatch gate smoke passed`.
- `suite-env.sh` recovery-steward-smoke and institutional-recovery-smoke both
  passed.
- Real data: the live 131,620-byte `oversight/random/incident.json` reduces to
  `{"first_seen":null,"id":null,"signals":["corrected_finding",
  "correction_not_effective","correction_pending","repeated_finding",
  "unresolved_finding","unresolved_inconclusive"]}`; rewriting every
  `evidence_ref` and `at` produced a byte-identical signature.

## What this does and does not change

Office gates still wake on: a genuinely new signal kind, a new incident
`first_seen`/`id`, fresh audit cycle ids (the Judiciary draw includes `cycle_id`
and mailbox/case projections), delivery status changes, board signatures,
mailbox and handoff changes, and the six-hour heartbeat. Individual new audit
findings of an already-known kind no longer wake offices that do not act on
them; the audit itself still runs `audit-accountability.py check` every pass
and records findings in its normal durable files. Gate independence and the
Act 21 quality gate are untouched.

## Residual uncertainty

The projected gate fingerprint is inferred from the gate code and inputs; a
full production verification requires the integrator's exact-candidate suite
and observing subsequent dispatch events after deployment. No claim is made
that audit findings have been substantively resolved.
