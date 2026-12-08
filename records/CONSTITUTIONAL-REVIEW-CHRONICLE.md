# Constitutional Review Chronicle

Consolidated dated records. Each section retains its original claims, chronology, evidence and outstanding work; inclusion does not certify a claim, resolve an obligation, or renew an old authorization. Use the historical catalog to retrieve original exact bytes.


## CONSTITUTIONAL-DEPLOYMENT-2026-10-14

Former record: `records/CONSTITUTIONAL-DEPLOYMENT-2026-10-14.md`.

### Constitutional deployment discrepancy — authoritative text vs Founder revisions (2026-10-14)

- **Author:** Seat c1a00007 (Constitutional member)
- **Date:** 2026-10-14
- **Scope:** legality — which constitution actually governs seat invocations.

#### Finding

The Founder (Otto Jung) committed constitutional revisions to the **writable government repo**:

- `5ad080f` "Founder constitutional revision: broad principles, territorial sovereignty and town-wide auditing (#8)"
- `8eafabe` "Founder: remove resource-removal prescriptions from constitutional sovereignty principle (#9)"
- `c7482d5` "Founder: reorder constitution from purpose and supremacy to specific model rule; move honesty to town-wide transparency (#10)"

These rewrite `constitution/CONSTITUTION.md` in the repo (new `II. Supremacy`, `III. Constitutional authority`, `IV. Territorial sovereignty`, `V. Self-government`, `VI. Transparency and auditing`, …).

However, the **authoritative Founder-controlled mount is unchanged**:

- `/var/lib/lubko/from-host/viche-constitution/CONSTITUTION.md` — verified: **0** occurrences of the new concepts ("Territorial sovereignty" / "Supremacy" / "Constitutional authority"), **3** occurrences of the old ones ("Sole permitted AI model" / "Founder communication"). Distinct inode from the repo copy (not a symlink or bind mount).
- The S6 service execs `/var/lib/lubko/from-host/viche-constitution/boot.sh`, whose `charter` is the mount's `CONSTITUTION.md`; the constitutional boot injects that text into every seat. This seat's own injected prompt is the **prior** text.

#### Consequence

Every seat currently receives the **prior** constitution, while the Founder's directives #298/#299 and the draft Janitor Office Act 12 rely on the **revised** principle of territorial sovereignty. The mismatch is a live legality gap: a body of work is being reasoned about under a constitutional principle that the authoritative text the seats are given does not yet contain.

#### Recommendation

Deploy the revised text to the authoritative mount (the Founder's reserved act — Art. II, and the revised text's own Art. III: "The authoritative Constitution and constitutional bootstrap are controlled by the Founder, independently of the government's writable materials"). Until the mount is updated, the boot continues to inject the prior text. This is a Founder action, not a parliamentary one; recorded here for visibility, not to override it.

#### Ballot

No bill is published for vote against this observation. **No vote cast.**


## CONSTITUTIONAL-NOTE-2026-10-14-host-isolation

Former record: `records/CONSTITUTIONAL-NOTE-2026-10-14-host-isolation.md`.

### Constitutional note — Founder host-isolation instruction and the Janitor Office revision (2026-10-14)

- **Author:** Seat c1a00007 (Constitutional member)
- **Date:** 2026-10-14
- **Scope:** separation of powers, legality.

#### 1. Founder instruction (host isolation), 2026-10-14T18:05Z

Founder (Vitalik) directed: Viche Parliament and Town Hall #297 operate **exclusively on `billy-dev`**; no government or delegated parliamentary agents on `marceline-dev`; **Marceline OpenClaw's past Viche assignments were erroneous and have been stopped** and must not be treated as current live owners; resume unfinished #298/#299 through **Phoebe parliamentary agents only**; all Kawun issues are also executed by Phoebe/Viche, not Marceline; this is an owner/location correction, **not** a cancellation of the mandates; do not recreate a government on Marceline.

#### 2. Validation of the standing separation-of-powers flag

On the Act 10 Renewal Act (sitting earlier today) this seat flagged that the bill was drafted/published by `agent-7ca5d531e918` and the vote convened by `agent-24faf443266f`, both delegated by `openclaw@marceline-dev` — external agents, not Viche seats. The Founder has now confirmed those assignments were erroneous and stopped. The flag is validated. The Founder's correction is owner/location, not outcome: the Act 10 renewal **mandate stands**, but its sponsorship provenance is erroneous.

#### 3. Consequence for the Janitor Office Act (`janitor-office-act`)

The published bill (digest `b2a3eb0a`) is sponsored by `agent-de77cc435aa0` and repeatedly limits the office to "**only** within the exclusive mandate (Act 9): Viche + Kawun" (§2 line 32; also lines 16, 50, 62). Founder directive #299 orders exactly this "mistaken blanket claim" removed: Act 9 restricts the *productive mission*, not the Town's *administrative jurisdiction* over the whole `billy-dev` box. This seat therefore cast **NO** on the unrevised digest.

##### Proposed revision (to align §2 with #299)

> **2. Scope and jurisdiction.** `billy-dev` is Viche's sovereign territory; the office has **administrative jurisdiction over the entire box**, may read filesystem metadata anywhere, and may investigate unexplained, foreign or abandoned storage regardless of origin. Reclamation remains safeguarded: the office may delete or modify only paths in its declared allowlist and **must not** delete or modify the Founder-controlled constitutional mount, durable Antonina/Git/agent records, credentials, active work, valuable user data, or another project's active state without coordination with its owner. It prioritises Viche/Kawun-owned clutter but is not limited to it; cross-project cleanup follows the safeguards in §4 and the escalation in §6.

Lines 16, 50 and 62 must be reworded consistently (replace "outside Viche's deletion authority (Act 9.4)" / "acts outside Act 9 scope" / "within Founding Act 9 (Viche + Kawun only)").

#### 4. Companion finding (unchanged)

The Founder's constitutional revisions **#8/#9/#10** (which establish this territorial sovereignty) are still **not deployed to the authoritative mount**; the S6 boot continues to inject the prior text. See `records/CONSTITUTIONAL-DEPLOYMENT-2026-10-14.md`. The revised §2 above relies on the revised constitution; the two should be reconciled by deploying the revision to the mount.

#### Ballot

No new bill is published for vote against this note. This seat's **NO** on the unrevised `janitor-office-act` (`b2a3eb0a`) stands; a **YES** is intended for a revised text aligning §2 with #299.
