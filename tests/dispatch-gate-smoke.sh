#!/bin/sh
# Act 30 §5: skip a model dispatch when every input is identical to the last
# dispatched pass; a heartbeat, a change, a failed launch or a broken probe
# always lets work through.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/state" "$d/bin"
export VICHE_STATE_ROOT="$d/state" PATH="$d/bin:$PATH"
gate="/bin/sh $repo/government/dispatch-gate.sh"

check() { # key max_age input -> sets rc, prints reason
  rc=0
  out=$(printf '%s' "$3" | $gate check "$1" "$2") || rc=$?
}

# First pass dispatches. Not committed yet, so the next pass dispatches again:
# a failed or ambiguous launch never silences an office.
check exec 7200 'inputs A'; test "$rc" -eq 0; test "$out" = first_pass
check exec 7200 'inputs A'; test "$rc" -eq 0; test "$out" = first_pass
$gate commit exec
jq -e '.total_dispatches == 1 and .skips_since_dispatch == 0' "$d/state/dispatch-gate/exec.json" >/dev/null

# Identical inputs now skip (exit 10) and are counted.
check exec 7200 'inputs A'; test "$rc" -eq 10
check exec 7200 'inputs A'; test "$rc" -eq 10
jq -e '.skips_since_dispatch == 2 and .total_skips == 2 and .total_dispatches == 1' "$d/state/dispatch-gate/exec.json" >/dev/null

# An unresolved owned safety hold is actionable even when every ordinary
# input is unchanged; it must not be suppressed by the idle-pass optimization.
mkdir -p "$d/state/liveness/holds/exec"
hold_now=$(date +%s)
cat > "$d/state/liveness/holds/exec/h1.hold" <<EOF
office=exec
owner=exec
reason=hold requires owner action
start=$hold_now
expiry=$((hold_now + 3600))
enforcement=dispatch-gate.sh
EOF
check exec 7200 'inputs A'; test "$rc" -eq 0; test "$out" = unresolved_hold
$gate commit exec
check exec 7200 'inputs A'; test "$rc" -eq 0; test "$out" = unresolved_hold
rm "$d/state/liveness/holds/exec/h1.hold"
check exec 7200 'inputs A'; test "$rc" -eq 10
# Act 35 §6(4) negative acceptance test: a legacy 3-field hold is void and
# must not be treated as an active hold by the gate.
mkdir -p "$d/state/liveness/unsafe-holds"
printf 'exec\told-id\tunsafe\n' > "$d/state/liveness/unsafe-holds/exec"
check exec 7200 'inputs A'; test "$rc" -eq 10
rm "$d/state/liveness/unsafe-holds/exec"

# A skip does not move the fingerprint; a change dispatches and is reported as such.
check exec 7200 'inputs B'; test "$rc" -eq 0; test "$out" = inputs_changed
$gate commit exec
jq -e '.total_dispatches == 3 and .skips_since_dispatch == 0 and .total_skips == 4' "$d/state/dispatch-gate/exec.json" >/dev/null
check exec 7200 'inputs B'; test "$rc" -eq 10
check exec 7200 'inputs A'; test "$rc" -eq 0; test "$out" = inputs_changed   # going back is a change too
$gate commit exec

# Heartbeat: unchanged inputs still dispatch once the last dispatch is older than MAX_AGE.
old=$(( $(date +%s) - 8000 ))
jq --argjson t "$old" '.last_dispatch_at = $t' "$d/state/dispatch-gate/exec.json" > "$d/tmp.json"
mv "$d/tmp.json" "$d/state/dispatch-gate/exec.json"
check exec 7200 'inputs A'; test "$rc" -eq 0; test "$out" = heartbeat
check exec 86400 'inputs A'; test "$rc" -eq 10                                # a longer window still skips

# Keys are independent.
check clerk 7200 'inputs A'; test "$rc" -eq 0; test "$out" = first_pass

# The switch turns skipping off but still records.
$gate commit clerk
check clerk 7200 'inputs A'; test "$rc" -eq 10
rc=0; out=$(printf 'inputs A' | VICHE_DISPATCH_GATE=off $gate check clerk 7200) || rc=$?
test "$rc" -eq 0; test "$out" = gate_off

# Bad arguments are refused, not guessed.
rc=0; printf x | $gate check 'bad key!' 2>/dev/null || rc=$?; test "$rc" -eq 2
rc=0; $gate bogus 2>/dev/null || rc=$?; test "$rc" -eq 2

# Event log and stats feed the digest.
$gate stats 0 | awk -F '\t' '$1=="exec" && $2==4 && $3==6 {ok=1} END {exit !ok}'
since=$(( $(date +%s) + 3600 ))
test -z "$($gate stats "$since")"

# board-signature: one stable line per issue; any lookup failure exits 1 so callers fail open.
cat > "$d/bin/antonina" <<'MOCK'
#!/bin/sh
[ "$1 $2" = 'board show' ] || exit 9
case "$4" in
  302) printf '{"updatedAt":"2026-11-16T10:00:00Z","messages":[{"id":"sha256:m302"},{"id":"older"}]}\n' ;;
  301) printf '{"updatedAt":"2026-11-15T10:00:00Z","messages":[]}\n' ;;
  *) exit 3 ;;
esac
MOCK
chmod +x "$d/bin/antonina"
sig=$($gate board-signature 302 301)
test "$sig" = '302 2026-11-16T10:00:00Z sha256:m302
301 2026-11-15T10:00:00Z -'
rc=0; $gate board-signature 302 999 >/dev/null 2>&1 || rc=$?; test "$rc" -eq 1
rc=0; $gate board-signature 'a b' >/dev/null 2>&1 || rc=$?; test "$rc" -eq 2

# clerk-signature: records-only churn is not an input of a Clerk sitting, but
# a government/law change is. A raw HEAD used to wake the Clerk on every
# integration commit (including its own continuity records).
mkdir -p "$d/town/government" "$d/town/records/continuity"
printf a > "$d/town/government/x"
printf a > "$d/town/records/continuity/x"
git -C "$d/town" init -q
git -C "$d/town" add -A
git -C "$d/town" -c user.name=t -c user.email=t@t commit -qm one
sig_a=$($gate clerk-signature "$d/town")
printf b > "$d/town/records/continuity/x"
git -C "$d/town" -c user.name=t -c user.email=t@t commit -qam two
test "$sig_a" = "$($gate clerk-signature "$d/town")"          # records-only churn is stable
printf b > "$d/town/government/x"
git -C "$d/town" -c user.name=t -c user.email=t@t commit -qam three
test "$sig_a" != "$($gate clerk-signature "$d/town")"          # a government change wakes it
rc=0; $gate clerk-signature "$d/not-a-repo" >/dev/null 2>&1 || rc=$?
test "$rc" -eq 0                                              # a broken probe fails open

# Act 31 own-delivery projection: only actionable delivery changes wake an
# office. Volatile prose in "reason" (a stuck delivery's "waiting:..." message
# flipping to null on each integrator pass) must not re-dispatch, while a real
# status change still must (Act 29 s.7 / P-1795832443-b5a4).
mkdir -p "$d/state/delivery/office"
cat > "$d/state/delivery/office/wake.json" <<'JSON'
[{"branch":"delivery/x","head":"aaa","status":"approved","reason":"waiting: untracked canonical file"}]
JSON
check wake 86400 'stable inputs'; test "$rc" -eq 0; test "$out" = first_pass
$gate commit wake
# Reason-only drift: status/branch/head unchanged -> unchanged, so skip.
cat > "$d/state/delivery/office/wake.json" <<'JSON'
[{"branch":"delivery/x","head":"aaa","status":"approved","reason":null}]
JSON
check wake 86400 'stable inputs'; test "$rc" -eq 10
# A genuine status change (approved -> rejected) must wake the office.
cat > "$d/state/delivery/office/wake.json" <<'JSON'
[{"branch":"delivery/x","head":"aaa","status":"rejected","reason":null}]
JSON
check wake 86400 'stable inputs'; test "$rc" -eq 0; test "$out" = inputs_changed

# Incident health snapshots: audit-accountability.py rewrites evidence_ref
# prose (fresh cycle ids and timestamps) every cycle. Only a new signal kind
# or incident identity is actionable (Act 30 s.8); prose churn must not wake
# every office. A broken probe still fails open to the raw file.
inc="$d/state/incident.json"
cat > "$inc" <<'JSON'
{"first_seen":null,"id":null,"at":1000,"signals":[{"type":"unresolved_finding","case_id":"abc","evidence_ref":"Cycle one. prose A"}]}
JSON
sig_a=$($gate incident-signature "$inc")
cat > "$inc" <<'JSON'
{"first_seen":null,"id":null,"at":2000,"signals":[{"type":"unresolved_finding","case_id":"xyz","evidence_ref":"Cycle two. prose B"}]}
JSON
test "$sig_a" = "$($gate incident-signature "$inc")"          # prose/case churn is stable
cat > "$inc" <<'JSON'
{"first_seen":11,"id":"i1","signals":["executive_inactive","telemetry_unavailable"]}
JSON
sig_str=$($gate incident-signature "$inc")
printf '%s' "$sig_str" | jq -e '.first_seen == 11 and .signals == ["executive_inactive","telemetry_unavailable"]' >/dev/null
cat > "$inc" <<'JSON'
{"first_seen":11,"id":"i1","signals":["executive_inactive","telemetry_unavailable","agent_failed"]}
JSON
test "$sig_str" != "$($gate incident-signature "$inc")"        # a new kind is a change
printf 'not json' > "$inc"
test "$(cat "$inc")" = "$($gate incident-signature "$inc")"    # malformed fails open

cat > "$inc" <<'JSON'
{"first_seen":null,"id":null,"signals":[{"type":"unresolved_finding","case_id":"abc","evidence_ref":"prose A"}]}
JSON
feed=$($gate incident-signature "$inc")
check wakeinc 86400 "$feed"; test "$rc" -eq 0; test "$out" = first_pass
$gate commit wakeinc
cat > "$inc" <<'JSON'
{"first_seen":null,"id":null,"signals":[{"type":"unresolved_finding","case_id":"zzz","evidence_ref":"fresh prose"}]}
JSON
feed=$($gate incident-signature "$inc")
check wakeinc 86400 "$feed"; test "$rc" -eq 10                  # prose churn alone skips
cat > "$inc" <<'JSON'
{"first_seen":null,"id":null,"signals":[{"type":"repeated_finding","case_id":"zzz","evidence_ref":"fresh prose"}]}
JSON
feed=$($gate incident-signature "$inc")
check wakeinc 86400 "$feed"; test "$rc" -eq 0; test "$out" = inputs_changed

echo 'dispatch gate smoke passed'
