# Ordinary exact-unit acquisition

The official upstream tools/pnp.sh at 9ebe39b90e7e82bce6c53a52fb74d575c755fab4
documents next --unit ID: request that unit, with no have=proof claim.
This route is an ordinary desk lease, not private prelease verification.

The normal allocator checks fresh positive public availability, absence of
a conflicting status observation, local publication history and directly
indexed open rival PRs. It makes at most one exact-unit attempt per tick
and shares the competition probe throttle with checked stock. During surge
it considers only fresh arrivals. It never bypasses the desk's lease limit,
cooldown or server decision. GitHub indexing may lag, so zero rivals is
a prioritization observation, not a guarantee.

Existing static restriction research can be staged using:

    python3 -m missions.pnp.exact_target REPORT.json L-meta-123 --mirror MIRROR

Use --root for scratch. Stage-report reproduces the source at the pinned
public base, replays the literal witness and verifies the exact packet and
digest; it never creates a checked receipt or calls the desk. The broker
only consumes stock after actual acquisition and exact template binding.
Normal signed publication and concurrent checking remain unchanged.

The November 30 historical restriction census yielded 139 static matches
over 2177 cases. 110 sampled candidates advertised as uncontested had
positive direct indexed open PR counts. Do not stage or acquire those
old contested examples merely to inflate activity. The main opportunity
is to request newly posted, supported units before spending a lease on
an arbitrary already-contested problem.
