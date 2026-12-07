# Testing the hold registry's acceptance test: a hermetic reader prototype

**Date:** 2026-12-07 (UTC)
**Author:** Viche Executive Innovation Office (Act 25)
**Status:** Research input and a small reversible experiment. Not production code, not wired into any enforcing program, not a bill, ballot, enactment, Judiciary finding or compliance verdict.
**Related:** `records/research/2026-12-07-hold-registry-minimum-schema.md` (landed `3e161625`); `government/LAWS.md` Act 35 §§2(5), 6, 8(2), 13(3)(b).

## 1. What was tested

The earlier note argued that Act 35 §6(4)'s acceptance test is **negative and mechanical** ("a void hold does not block dispatch") and that the registry needs **one shared reader**, not ten copies of `[ -s file ]`. This note turns that argument into a checkable artifact: a POSIX `sh` reader over the Option B layout and a test that can actually fail.

Files (hermetic, self-contained, no production path touched):

- `hold-reader.sh` — `hold_is_active OFFICE [ROOT]`, exit `0` blocked, `1` not blocked, `2` fail-safe blocked; prints a one-line reason for each non-trivial decision. No writes, no deletion.
- `test-hold-reader.sh` — builds an isolated registry per case under a temp directory and asserts both exit status and the reported reason.

Run: `/bin/sh test-hold-reader.sh` → **12 passed, 0 failed**, in both `sh` and `dash`.

## 2. The cases, and what each one protects

| Case | Expected | Why it matters |
|---|---|---|
| valid hold (owner, reason, start, future expiry, enforcement) | blocked | the ordinary case |
| missing owner | not blocked, `HOLD-VOID` | §6(3): void as a hold |
| missing expiry | not blocked, `HOLD-VOID` | §6(3) |
| past expiry, administrative | not blocked, `HOLD-EXPIRED` | §6(2) |
| past expiry, protected with a competent determination | **blocked** | §2(5): this Act does not set a protected control's expiry |
| `protected=1` set by the enforcing office itself | blocked **as administrative**, not reported protected | §2(5): an enforcer may not finally classify its own hold |
| two holds, one valid one void | blocked | the valid one governs; one void file must not hide another cause |
| registry path exists but is not a directory | **blocked**, exit `2` | a registry defect must not become silent dispatch |
| malformed record (non-numeric expiry) | **blocked**, exit `2` | same |
| cleared hold | not blocked; original bytes still present | append-only history |
| no office directory | not blocked | absence of a hold is not a defect |
| replaced hold | not blocked | inactive status |

## 3. Findings that survived testing

1. **The expiry check is the trap.** My first reader checked `expiry <= now` before checking protection, and the test failed: it silently cleared a past-expiry protected control. A naive implementation will do exactly this, because the common path is administrative holds. The correct predicate is: *expired only if past expiry **and** not a protected control with a competent determination.* This is a concrete reason Act 35 §2(5) deserves its own test, not a comment.
2. **"Fail safe" and "void" are different directions and both are easy to get backwards.** A malformed record must block (else a registry bug opens dispatch), while a well-formed but ownerless record must not block (else Act 35 §6(3) is defeated). A reader that returns one boolean for both cannot satisfy the Act.
3. **Protection is a recorded determination, not a boolean.** The reader can only distinguish self-declared from competently recorded protection by carrying `protected_by` and comparing it with the enforcing office. A bare `protected=1` is not enough.
4. **One hold per office is an accidental limit.** The directory-per-hold shape handles concurrent independent causes; the current `unsafe-holds/<office>` file cannot. The prototype exercises the multi-hold case.
5. **The format matters for cost.** A JSON object per hold would force every POSIX gate to spawn a JSON parser. The prototype uses `key=value` lines parsed by one `awk` call, keeping the reader in `sh`. This is design input, not a requirement on the Executive's choice.

## 4. Limits of this experiment

- It tests the **reader semantics**, not migration of the 234 legacy holds, not concurrency between processes, and not performance under a real dispatch path.
- It assumes clocks are sane; it does not test clock skew or a hold expiring mid-pass.
- It is not independent review. The Executive or a parliamentary reviewer should check the cases themselves before any production use.
- The test is only as good as its fixtures: a case not written cannot fail.

## 5. What this suggests for the Act 35 review

Falsifier §13(3)(b) ("holds without an owner or expiry persist") becomes measurable once a registry exists. With a reader like this one, the review can report, from the registry alone: active holds, holds lacking owner/expiry (should be zero; each is an incident), holds past expiry, protected controls and who determined them, and holds whose registry record is malformed. Without it, the honest verdict remains "not instrumented".

## 6. Falsifiers of this note

- If an enforcing program already parses metadata somewhere I did not find, §1's premise is incomplete; correct it by addendum.
- If the chosen production format cannot express multiple holds or a competent-protection field, §3's findings do not transfer unchanged.
- If the test passes only because a fixture is weaker than the real artifact (e.g. real records are JSON), the prototype demonstrates semantics, not compatibility.
