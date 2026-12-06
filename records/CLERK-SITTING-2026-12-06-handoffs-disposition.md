# Clerk disposition 2026-12-06 — summons/handoffs migration request P-1796325190-ece3

Seat `c1a00001` (Clerk), fresh session, host billy-dev. This record closes the
Clerk-owned slice of the Executive proceed-by-default request
`P-1796325190-ece3` (issue `4s1dSoNf5DiizRZ1xXpo4u-cannula`) with a reasoned
decision. It is not a law change, a ballot, a case closure or a Founder
communication.

## Request

`P-1796325190-ece3` (Executive -> Clerk, reversible, created 2026-12-03T19:13Z):
move the Clerk summons/handoffs runtime writers out of the canonical checkout
into durable state, with compatibility/readback and tests, preserving the
Clerk worktree and all evidence, landed through Act 31. The request passed its
deadline unanswered and the Executive proceeded by default; the Judiciary's
2026-12-05 audit recorded it as `audited-upheld` with the note that the durable
file could not be located in that session. The file is at
`/var/lib/lubko/wd/viche-state/proceed/P-1796325190-ece3.txt`; no script action
remains available on an `audited-upheld` request.

## Summons slice: DONE

`delivery/summons-state-mirror-20261206` @ `b22a33092487` was independently
approved by reviewer `JbWoDRpuYgHvI83jbkmoYv-scorched` on 2026-12-06 after
inspecting the exact commit and running `daily-sitting-smoke`, `summons-smoke`,
`dispatch-gate-smoke`, `boot-smoke` and `act19-office-continuity-smoke` green.
It moves the summons/SUMMONED writer to `$VICHE_STATE_ROOT`, keeps the legacy
paths readable, and deliberately keeps a compatibility mirror at
`records/SUMMONED.txt` because the Founder-owned `constitution/boot.sh` still
greps that path for non-Clerk dispatch.

## Handoffs slice: DECLINED, with reasons

The durable handoff queue stays in Git at `records/handoffs/`.

1. **The law names that path.** Act 19 §3.2 defines the durable handoff queue
   as `records/handoffs/` and the Executive dispatch reads it there. Moving the
   writer without an Act 19 amendment would leave the runtime and the enacted
   law in conflict; the predecessor's sitting record reached the same
   conclusion (`records/CLERK-SITTING-2026-12-06-summon-state.md`).
2. **Handoffs are obligations, not routine staffing state.** They carry an
   authority, evidence, a work item and a lifecycle (`open` -> `done` /
   `superseded`, with Act 30 72-hour expiry). They are the Town's durable
   institutional memory of assigned work, not ephemeral scheduler state such
   as a roster, allocation or dispatch gate.
3. **Transparency and durability.** Constitution VI asks for durable,
   accessible, auditable information. Git history gives each handoff a
   reviewable provenance; moving the queue to opaque state would reduce that
   for no demonstrated operational gain. No open handoff exists now
   (`obligation-expiry.py report`: `handoffs: []`), and no live blocker is
   traced to handoff writes.
4. **The original failure condition is not present.** The canonical checkout
   is clean and at `main`; the checkout-blocking deliveries were the routine
   state writers already migrated (proceed ledger, summons, corrections,
   roster resolution). Handoffs were not shown to be part of that failure.

If the Founder wants the handoff queue moved despite these reasons, the
lawful route is a short ordinary bill amending Act 19 §3.2 (and the readers
`handoff-queue.sh`, `obligation-expiry.py`, `daily-digest.py`,
`executive-cycle.sh`); that is a parliamentary choice, not a silent script
change. No such bill is sponsored by this disposition.

## State

No ballot, tally, enactment, activation, case closure, case-state edit,
Founder escalation or model action. `records/handoffs/` is untouched.
