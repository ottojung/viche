#!/bin/sh
# Continuity, intake and oversight tests; one isolated subshell per named case.
case "${1:-}" in
  --list)
    printf "%s\n" 'appointment-recovery-integration-smoke.sh' 'appointments-smoke.sh' 'audit-correction-smoke.sh' 'audit-cycle-identity-smoke.sh' 'continuity-incidents-smoke.sh' 'institutional-recovery-smoke.sh' 'intake-smoke.sh' 'office-failure-recorder-integration-smoke.sh' 'oversight-smoke.sh' 'terminal-continuity-o1-smoke.sh' 'cold-recovery-floor-smoke.sh' 'appointment-lock-signal-smoke.sh'
    ;;
  appointment-recovery-integration-smoke.sh)
    shift
    (
#!/bin/sh
# End-to-end Act 19 recovery through actual appointment and supervisor scripts.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/bin" "$d/town/government" "$d/seats/branches/executive" "$d/seats/c1a00001" "$d/state" "$d/mock"
printf 'c1a00001\tClerk\tintake\n' > "$d/town/government/seats.tsv"
cp "$repo/government/appointments.sh" "$repo/government/branch-bootstrap.sh" \
  "$repo/government/parliament-liveness.sh" "$repo/government/branch-liveness.sh" \
  "$repo/government/executive-cycle.sh" "$repo/government/office-continuity.sh" \
  "$repo/government/terminal-appointment-evidence.sh" "$repo/government/policy-sync.sh" \
  "$repo/government/predict-ledger.py" \
  "$repo/government/git-workflow.py" "$repo/government/board-query.py" \
  "$repo/government/AGENT-REPORTING-POLICY.md" \
  "$d/town/government/"
git -C "$d/seats/branches/executive" init -q
git -C "$d/seats/branches/executive" -c user.name=test -c user.email=test@example.test commit --allow-empty -qm baseline
git -C "$d/seats/c1a00001" init -q
git -C "$d/seats/c1a00001" -c user.name=test -c user.email=test@example.test commit --allow-empty -qm clerk
cat > "$d/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
  'agent status')
    id=$4
    [ -s "$MOCK_ROOT/$id.json" ] || exit 3
    cat "$MOCK_ROOT/$id.json" ;;
  'agent new')
    n=0; [ ! -s "$MOCK_ROOT/next" ] || n=$(cat "$MOCK_ROOT/next")
    n=$((n+1)); printf '%s\n' "$n" > "$MOCK_ROOT/next"
    id="id-$n"
    printf '{"state":"idle","model":null,"variant":null}\n' > "$MOCK_ROOT/$id.json"
    printf '%s\n' "$id" ;;
  'agent log')
    # Oscillating agent may have restarted running after its terminal event
    # but before the threshold reset; quiesce it before replacing.
    id=$4
    if [ "${MOCK_REVIVE_ON_LOG:-}" = "$id" ] && [ -s "$MOCK_ROOT/$id.json" ] &&
       [ "$(jq -r .state "$MOCK_ROOT/$id.json")" = failed ]; then
      jq '.state="running"' "$MOCK_ROOT/$id.json" > "$MOCK_ROOT/$id.next"
      mv "$MOCK_ROOT/$id.next" "$MOCK_ROOT/$id.json"
    fi
    printf 'captured log\n' ;;
  'agent stop')
    id=$4
    printf '%s\n' "$id" >> "$MOCK_ROOT/stops"
    if [ "${MOCK_STOP_FAIL:-}" = yes ]; then exit 3; fi
    jq '.state="stopped"' "$MOCK_ROOT/$id.json" > "$MOCK_ROOT/$id.next"
    mv "$MOCK_ROOT/$id.next" "$MOCK_ROOT/$id.json" ;;
  'agent run')
    printf 'run\n' >> "$MOCK_ROOT/runs"
    # The prompt travels in a private file, not in argv; record its bytes.
    pfile= prev=
    for arg in "$@"; do
      [ "$prev" != '--prompt-file' ] || pfile=$arg
      prev=$arg
    done
    [ -n "$pfile" ] && [ -f "$pfile" ] || { echo 'missing --prompt-file' >&2; exit 7; }
    cat "$pfile" >> "$MOCK_ROOT/run-args" ;;
  # An empty board: the ordinary eligible-issue inventory now always runs
  # beside open handoffs (Founder directive 2026-11-16).
  'board list') printf '[]\n' ;;
  'board show') printf '{"body":"","messages":[]}\n' ;;
  *) echo "unexpected Antonina call: $*" >&2; exit 9 ;;
esac
MOCK
chmod +x "$d/bin/antonina"
export PATH="$d/bin:$PATH" MOCK_ROOT="$d/mock" VICHE_TOWN_ROOT="$d/town" \
  VICHE_SEATS_ROOT="$d/seats" VICHE_STATE_ROOT="$d/state" VICHE_BRANCH_NOW=2000000000
set_status() {
  printf '{"state":"%s","model":null,"variant":"arbitrary-antonina-variant","finished_at":"%s","invocation_id":"%s","backend_error":{"classification":"%s","transient":%s,"automatic_retry_safe":%s}}\n' \
    "$1" "$2" "$3" "$4" "$5" "$6" > "$MOCK_ROOT/$7.json"
}
office=executive
ledger=$VICHE_STATE_ROOT/liveness/failures/events.tsv
registry=$VICHE_STATE_ROOT/appointments/appointments.tsv
base=$(date +%s)
run_branch() { /bin/sh "$VICHE_TOWN_ROOT/government/branch-bootstrap.sh" "$office"; }

# Real Antonina finished_at is a decimal UNIX second, not always an integer.
# This must be accepted and counted with an exact distinct invocation identity.
. "$repo/government/office-continuity.sh"
mkdir -p "$d/fractional"
oc_record_failure "$d/fractional" executive fixture-frac-id run-frac \
  upstream_endpoint_unavailable "$base.125" yes "$base" "$d/seats/branches/executive" ||
  { echo 'Act19 lost a legitimate fractional finished_at failure' >&2; exit 1; }
test -s "$d/fractional/failures/events.tsv"

# Failures are actually discovered by branch-bootstrap before the next ensure.
# Re-polling one failed invocation is idempotent; three identities across the
# original and replacement IDs trigger precisely one threshold reset.
mkdir -p "$VICHE_STATE_ROOT/appointments"
mkdir -p "$VICHE_SEATS_ROOT/branches/executive"
printf 'executive\texecutive-agent\n' > "$VICHE_STATE_ROOT/appointments/appointments.tsv"
id=executive-agent
set_status idle 99 initial idle false true "$id"
run_branch
# An unreadable status query may be a transient transport failure. It is NOT
# evidence that the incumbent stopped; never spawn a duplicate live appointee.
mv "$MOCK_ROOT/$id.json" "$MOCK_ROOT/$id.saved"
if /bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" ensure executive >/dev/null 2>&1; then
  echo 'Unsafe duplicate appointment on unreadable old status' >&2; exit 1
fi
test "$(awk -F '\t' '$1=="executive" {print $2}' "$registry")" = "$id"
mv "$MOCK_ROOT/$id.saved" "$MOCK_ROOT/$id.json"
set_status failed "$base" run-1 upstream_endpoint_unavailable true true "$id"
run_branch
test "$(wc -l < "$ledger")" -eq 1
id2=$(/bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" resolve "$office")
test "$id2" = "$id"
set_status failed "$((base+1))" run-2 upstream_endpoint_unavailable true true "$id2"
run_branch
id3=$(/bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" resolve "$office")
test "$id3" = "$id2"
set_status failed "$((base+2))" run-3 upstream_endpoint_unavailable true true "$id3"
MOCK_REVIVE_ON_LOG=$id3 run_branch
test "$(grep -c -Fx "$id3" "$MOCK_ROOT/stops")" -eq 1 ||
  { echo 'Running appointee was not stopped exactly once before reset' >&2; exit 1; }
id4=$(/bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" resolve "$office")
test "$id4" != "$id3"
# A concurrent supervisor still holding the old agent identity must NOT
# replace the new appointment after another observer won the reset.
if /bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" replace executive "$id3" concurrency-test stale_supervisor 'stale contender' >/dev/null 2>&1; then
  echo 'Stale supervisor overwrote newly recovered appointment' >&2; exit 1
fi
test "$(/bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" resolve executive)" = "$id4"
# The third distinct failure causes ONE replacement, not two. An earlier
# implementation called appointments.sh replace twice inside one supervisor.
test "$(cat "$MOCK_ROOT/next")" -eq 1 || { echo 'Multiple replacements for one Act19 threshold event' >&2; exit 1; }
test "$(wc -l < "$VICHE_STATE_ROOT/liveness/recoveries.log")" -eq 1
test "$(wc -l < "$ledger")" -eq 3
jq -e --arg prior "$id3" '.caller=="branch-bootstrap" and .trigger=="act19_failure_threshold" and .expected_prior_id==$prior and .reason!=""' \
  "$VICHE_STATE_ROOT/appointments/replacement-provenance.jsonl" >/dev/null
# A failed stop may not begin reset cooldown or replace a live appointee.
oc_quiesce_for_reset_test_id=$id4
set_status running "$((base+5))" run-running idle false true "$oc_quiesce_for_reset_test_id"
. "$repo/government/office-continuity.sh"
if MOCK_STOP_FAIL=yes oc_quiesce_for_reset "$oc_quiesce_for_reset_test_id"; then
  echo 'Failed quiescence incorrectly reported success' >&2; exit 1
fi
test "$(/bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" resolve executive)" = "$id4"
test "$(jq -r .state "$MOCK_ROOT/$id4.json")" = running
# Stop directly to restore a benign terminal state for subsequent fixtures.
oc_quiesce_for_reset "$oc_quiesce_for_reset_test_id"
test "$(jq -r .state "$MOCK_ROOT/$id4.json")" = stopped
test "$(awk -F '\t' '$1=="executive" {n++} END {print n+0}' "$registry")" -eq 1

# latest durable handoff and dirty worktree survive replacement; no duplicate
# IDs are registered or multiple replacements occur for a single event.
printf 'uncommitted handoff\n' > "$VICHE_SEATS_ROOT/branches/executive/handoff.txt"
git -C "$VICHE_SEATS_ROOT/branches/executive" status --short > "$d/dirty.status"
grep -Fq 'handoff.txt' "$d/dirty.status"
test "$(awk -F '\t' '$1=="executive" {n++} END {print n+0}' "$registry")" -eq 1

# Permanent authorization failure is surfaced and not entered in transient
# history; unsafe automatic retry gets a fresh appointment without replay.
set_status failed 103 run-auth invalid_api_key false false "$id4"
before=$(wc -l < "$registry")
run_branch
test "$(wc -l < "$registry")" -eq "$before"
grep -Fq 'permanent_failure classification=invalid_api_key' "$VICHE_STATE_ROOT/liveness/permanent-incidents.log"

set_status failed 104 run-unsafe upstream_endpoint_unavailable true false "$id4"
run_branch
id5=$(/bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" resolve "$office")
test "$id5" = "$id4"
test "$(wc -l < "$registry")" -eq 1
test -s "$VICHE_STATE_ROOT/liveness/unsafe-holds/executive"
printf 'founder charter fixture\n' > "$d/charter"
touch "$VICHE_STATE_ROOT/inaugurated"
export VICHE_CONSTITUTION="$d/charter"
if /bin/sh "$VICHE_TOWN_ROOT/government/executive-cycle.sh"; then
  echo 'unsafe terminal event must hold redispatch' >&2; exit 1
fi
test ! -s "$MOCK_ROOT/runs"

# A safe-to-retry failure remains held below threshold, but after the lawful
# reset a clean session resumes from the actual durable open handoff.
mkdir -p "$d/safe/town/government" "$d/safe/town/records" \
  "$d/safe/seats/branches/executive" "$d/safe/state/appointments"
cp "$repo/government/appointments.sh" "$repo/government/executive-cycle.sh" \
  "$repo/government/obligation-expiry.py" "$repo/government/terminal-appointment-evidence.sh" \
  "$repo/government/predict-ledger.py" \
  "$repo/government/git-workflow.py" "$repo/government/board-query.py" \
  "$repo/government/AGENT-REPORTING-POLICY.md" \
  "$d/safe/town/government/"
printf 'c1a00001\tClerk\tintake\n' > "$d/safe/town/government/seats.tsv"
printf 'executive\tsafe-id\n' > "$d/safe/state/appointments/appointments.tsv"
printf '{"state":"idle","model":null,"variant":null}\n' > "$MOCK_ROOT/safe-id.json"
printf 'charter\n' > "$d/safe/charter"
safe_id=$(python3 "$d/safe/town/government/obligation-expiry.py" queue add "$d/safe/town" test evidence 'resume this latest safe handoff')
mkdir -p "$d/safe/state"
touch "$d/safe/state/inaugurated"
export VICHE_TOWN_ROOT="$d/safe/town" VICHE_SEATS_ROOT="$d/safe/seats" \
  VICHE_STATE_ROOT="$d/safe/state" VICHE_CONSTITUTION="$d/safe/charter"
: > "$MOCK_ROOT/runs"
/bin/sh "$VICHE_TOWN_ROOT/government/executive-cycle.sh"
test "$(wc -l < "$MOCK_ROOT/runs")" -eq 1
grep -Fq 'resume this latest safe handoff' "$MOCK_ROOT/run-args"
grep -Fq "$safe_id" "$MOCK_ROOT/run-args"

# A *distinct, retry-safe* terminal invocation must admit a NEW explicit
# managed prompt (never automatic replay of a retry-unsafe side effect).
# Without this, no second or third real failure can occur and Act19's
# three-event threshold is unreachable despite the synthetic counter tests.
set_status failed 105 safe-run-2 upstream_endpoint_unavailable true true safe-id
: > "$MOCK_ROOT/runs"
/bin/sh "$VICHE_TOWN_ROOT/government/executive-cycle.sh"
test "$(wc -l < "$MOCK_ROOT/runs")" -eq 1 ||
  { echo 'retry-safe terminal agent cannot execute a distinct new prompt' >&2; exit 1; }

# The actual Clerk gate/liveness path exercises the same real appointment record.
export VICHE_TOWN_ROOT="$d/town" VICHE_SEATS_ROOT="$d/seats" VICHE_STATE_ROOT="$d/state"
clerk=$(/bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" ensure c1a00001)
set_status failed 105 clerk-run upstream_endpoint_unavailable true true "$clerk"
# A proven retry-safe transient Clerk may receive a NEW instruction.
# This ensures real repeated failures are possible before the threshold.
 /bin/sh "$VICHE_TOWN_ROOT/government/parliament-liveness.sh" clerk --gate
/bin/sh "$VICHE_TOWN_ROOT/government/parliament-liveness.sh" clerk
clerk2=$(/bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" resolve c1a00001)
test "$clerk2" = "$clerk"
test -s "$VICHE_STATE_ROOT/liveness/failures/events.tsv"
# Retry-unsafe Clerk must not re-dispatch, even before threshold/reset.
set_status failed 106 clerk-unsafe upstream_endpoint_unavailable true false "$clerk"
if /bin/sh "$VICHE_TOWN_ROOT/government/parliament-liveness.sh" clerk --gate; then
  echo 'retry-unsafe Clerk passed sitting gate' >&2; exit 1
fi

# A non-Clerk parliamentary seat has the SAME per-office three-distinct
# event rule, with one reset, not three observations of one failed prompt.
printf 'c1a00007\tContinuity member\tLegality\n' >> "$d/town/government/seats.tsv"
mkdir -p "$d/seats/c1a00007"
git -C "$d/seats/c1a00007" init -q
git -C "$d/seats/c1a00007" -c user.name=test -c user.email=test@example.test commit --allow-empty -qm baseline
seat=$(/bin/sh "$d/town/government/appointments.sh" ensure c1a00007)
for n in 1 2 3; do
  set_status failed "$((base+n))" "seat-invocation-$n" upstream_endpoint_unavailable true true "$seat"
  /bin/sh "$d/town/government/parliament-liveness.sh" seat c1a00007
done
seat_after=$(/bin/sh "$d/town/government/appointments.sh" resolve c1a00007)
[ "$seat_after" != "$seat" ] || { echo 'Parliamentary seat did not reset on three distinct failures' >&2; exit 1; }
[ "$(awk -F '\t' '$1=="c1a00007"{n++} END{print n+0}' "$d/state/appointments/appointments.tsv")" -eq 1 ]
test "$(grep -c 'seat=c1a00007 session_reset=' "$d/state/liveness/recoveries.log")" -eq 1
jq -e --arg prior "$seat" '.caller=="seat-liveness" and .trigger=="act19_failure_threshold" and .expected_prior_id==$prior and .reason!=""' \
  "$d/state/appointments/replacement-provenance.jsonl" >/dev/null

# A stopped or killed seat invocation is still a terminal event and must enter
# the single-source ledger with the correct columns. This branch used to sit
# after a generic "not failed" exit, so it was unreachable dead code.
seat_rows=$(wc -l < "$d/state/liveness/failures/events.tsv")
set_status stopped "$((base+11))" "seat-stopped-1" "" false false "$seat_after"
/bin/sh "$d/town/government/parliament-liveness.sh" seat c1a00007
test "$(wc -l < "$d/state/liveness/failures/events.tsv")" -eq "$((seat_rows+1))" ||
  { echo 'stopped seat event was not recorded' >&2; exit 1; }
awk -F '\t' -v seat="$seat_after" '
  $2=="c1a00007" && $4=="seat-stopped-1" {
    if ($3!=seat) exit 1
    if ($8!="stopped") exit 1
    if ($9!="false") exit 1
    if ($10=="") exit 1
    if ($10 ~ /seats/) exit 1
    found=1
  } END {exit !found}' "$d/state/liveness/failures/events.tsv" ||
  { echo 'stopped seat ledger row has wrong columns' >&2; exit 1; }
# A stopped/killed seat is not 'failed', but it is a terminal event and must
# still enter the single-source ledger. The terminal handling therefore has to
# precede the non-failed early exit; otherwise this row never exists.
printf 'c1a00008\tContinuity member\tLegality\n' >> "$d/town/government/seats.tsv"
mkdir -p "$d/seats/c1a00008"
git -C "$d/seats/c1a00008" init -q
git -C "$d/seats/c1a00008" -c user.name=test -c user.email=test@example.test commit --allow-empty -qm baseline
seat3=$(/bin/sh "$d/town/government/appointments.sh" ensure c1a00008)
set_status killed 108 seat-killed-invocation "" false false "$seat3"
/bin/sh "$d/town/government/parliament-liveness.sh" seat c1a00008
awk -F '\t' -v id="$seat3" '$3==id && $8=="killed"' "$VICHE_STATE_ROOT/liveness/failures/events.tsv" |
  grep -q . || { echo 'stopped/killed seat event was not recorded in the ledger' >&2; exit 1; }
echo 'appointment recovery integration tests passed'
    )
    ;;
  appointments-smoke.sh)
    shift
    (
#!/bin/sh
# Regression: a legal seat survives deletion and terminal failure of its appointee.
set -eu
town=${1:-$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir -p "$tmp/bin" "$tmp/town/government" "$tmp/seats/a1" "$tmp/seats/branches/executive" "$tmp/state" "$tmp/mock"
printf 'a1\tClerk\tFounder intake\n' > "$tmp/town/government/seats.tsv"
cp "$town/government/restart-orphan.sh" "$tmp/town/government/restart-orphan.sh"
cat > "$tmp/bin/antonina" <<'EOF'
#!/bin/sh
set -eu
if [ "$1" = agent ] && [ "$2" = new ]; then
  num=0; [ ! -f "$MOCK/counter" ] || num=$(cat "$MOCK/counter")
  num=$((num+1)); printf '%s\n' "$num" > "$MOCK/counter"
  id="fresh-$num"; printf idle > "$MOCK/$id"
  printf '%s\n' "$id"
elif [ "$1" = agent ] && [ "$2" = status ]; then
  id=$4
  [ -f "$MOCK/$id" ] || exit 1
  status=$(cat "$MOCK/$id")
  if [ "$status" = failed ]; then
    printf '{"state":"failed","finished_at":1792775220.5,"prompts":2,"backend_error":{"classification":"upstream_endpoint_unavailable","transient":true,"automatic_retry_safe":false}}\n'
  elif [ "$status" = failed-permanent ]; then
    printf '{"state":"failed","finished_at":1792775230.25,"prompts":3,"backend_error":{"classification":"invalid_api_key","transient":false,"automatic_retry_safe":false}}\n'
  elif [ "$status" = failed-restart ]; then
    printf '{"state":"failed","alive":false,"started_at":1999999990,"finished_at":2000000000.5,"last_error":"runner/model process disappeared without a captured exit status","backend_error":null,"exit_code":null,"exit_signal":null,"steers_pending":0,"next_steer":null}\n'
  elif [ "$status" = failed-restart-late ]; then
    printf '{"state":"failed","alive":false,"started_at":2000000001,"finished_at":2000000002,"last_error":"runner/model process disappeared without a captured exit status","backend_error":null,"exit_code":null,"exit_signal":null}\n'
  elif [ "$status" = failed-restart-with-error ]; then
    printf '{"state":"failed","alive":false,"started_at":1999999990,"finished_at":2000000000.5,"last_error":"runner/model process disappeared without a captured exit status","backend_error":{"classification":"invalid_api_key","transient":false},"exit_code":null,"exit_signal":null}\n'
  elif [ "$status" = failed-restart-with-steer ]; then
    printf '{"state":"failed","alive":false,"started_at":1999999990,"finished_at":2000000000.5,"last_error":"runner/model process disappeared without a captured exit status","backend_error":null,"exit_code":null,"exit_signal":null,"steers_pending":1}\n'
  else
    printf '{"state":"%s","model":null,"variant":"low"}\n' "$status"
  fi
else
  echo 'unexpected mocked command' >&2; exit 7
fi
EOF
chmod +x "$tmp/bin/antonina"
export MOCK=$tmp/mock
export VICHE_TOWN_ROOT=$tmp/town
export VICHE_SEATS_ROOT=$tmp/seats
export VICHE_STATE_ROOT=$tmp/state
PATH=$tmp/bin:$PATH; export PATH
# PID1 birth override is only honored inside test-only government fixtures.
VICHE_TEST_NO_SYNC=1 VICHE_TEST_PID1_BIRTH=2000000000
export VICHE_TEST_NO_SYNC VICHE_TEST_PID1_BIRTH
script=$town/government/appointments.sh
a=$(/bin/sh "$script" ensure a1)
[ "$a" = fresh-1 ] || exit 1
b=$(/bin/sh "$script" ensure a1)
[ "$a" = "$b" ] || exit 1
r=$(/bin/sh "$script" resolve a1)
[ "$r" = "$a" ] || exit 1
# A clean exit is reusable, not an unknown state or a failed appointment.
printf clearexit > "$MOCK/$a"
[ "$(/bin/sh "$script" ensure a1)" = "$a" ]
[ "$(/bin/sh "$script" resolve a1)" = "$a" ]
# A transient/unrecognized status ("unknown" while a session transitions) must
# not break identity resolution; otherwise one sample flaps oversight incidents
# and liveness/sitting callers. Mutations still require a terminal state.
printf unknown > "$MOCK/$a"
[ "$(/bin/sh "$script" resolve a1)" = "$a" ] || { echo 'resolve failed on transient unknown status' >&2; exit 1; }
printf clearexit > "$MOCK/$a"
test "$(cat "$MOCK/counter")" -eq 1
rm "$MOCK/$a"
if /bin/sh "$script" resolve a1 >/dev/null 2>&1; then echo 'resolve invented missing agent' >&2; exit 1; fi
if /bin/sh "$script" ensure a1 >/dev/null 2>&1; then echo 'unreadable agent was replaced' >&2; exit 1; fi
[ ! -d "$tmp/state/appointments/terminal-evidence/fresh-1" ]
[ "$(awk -F '\t' '$1=="a1"{print $2}' "$tmp/state/appointments/appointments.tsv")" = fresh-1 ]
# Even confirmed stopped stays assigned until explicit supervisor replacement.
printf stopped > "$MOCK/$a"
[ "$(/bin/sh "$script" ensure a1)" = fresh-1 ]
if VICHE_TEST_FAIL_REGISTRY_SWAP=yes /bin/sh "$script" replace a1 "$a" appointments-smoke fixture 'injected failed swap'; then
  echo 'injected registry swap unexpectedly succeeded' >&2; exit 1
fi
[ "$(/bin/sh "$script" resolve a1)" = "$a" ] || { echo 'failed swap changed incumbent' >&2; exit 1; }
intent=$(printf '%s\n' "$tmp"/state/appointments/replacement-intents/*.json)
[ -s "$intent" ] || { echo 'failed swap lost prepared intent' >&2; exit 1; }
jq -e --arg prior "$a" '.state=="prepared" and .caller=="appointments-smoke" and
  .trigger=="fixture" and .expected_prior_id==$prior and .proposed_successor=="fresh-2" and
  .reason=="injected failed swap" and .transaction!=""' "$intent" >/dev/null
test "$(cat "$MOCK/counter")" -eq 2
if /bin/sh "$script" replace a1 "$a" >/dev/null 2>&1; then echo 'replacement accepted missing context' >&2; exit 1; fi
c=$(/bin/sh "$script" replace a1 "$a" appointments-smoke fixture 'injected failed swap')
[ "$c" = fresh-2 ] || exit 1
[ "$(cat "$MOCK/counter")" -eq 2 ] || { echo 'retry created a duplicate replacement agent' >&2; exit 1; }
[ "$(/bin/sh "$script" resolve a1)" = "$c" ]
jq -e --arg prior "$a" --arg successor "$c" '.state=="committed" and
  .expected_prior_id==$prior and .successor==$successor and .transaction!=""' \
  "$tmp/state/appointments/replacement-provenance.jsonl" >/dev/null
jq -e '.state=="stopped" and .agent_id=="fresh-1"' \
  "$tmp/state/appointments/terminal-evidence/fresh-1/event.json" >/dev/null
printf failed > "$MOCK/$c"
[ "$(/bin/sh "$script" ensure a1)" = fresh-2 ]
x=$(/bin/sh "$script" replace a1 "$c" appointments-smoke fixture 'confirmed failed fixture agent')
[ "$x" = fresh-3 ] || exit 1
# Preserve the real failed status, no duplicate observation of this invocation.
jq -e '.state=="failed" and .agent_id=="fresh-2" and .office=="a1" and
       .finished_at==1792775220.5 and .prompts==2 and
       .failure_class=="upstream_endpoint_unavailable" and
       .transient==true and .automatic_retry_safe==false' \
  "$tmp/state/appointments/terminal-evidence/fresh-2/event.json" >/dev/null
[ -s "$tmp/state/appointments/terminal-evidence/fresh-2/status.json" ]
# The mock has no 'agent log'; this MUST be explicitly marked unavailable,
# not masquerade as a successfully captured log. Worktree is not Git either.
jq -e '.log_captured==false and .worktree_status_captured==false and
       .worktree_head_captured==false' \
  "$tmp/state/appointments/terminal-evidence/fresh-2/event.json" >/dev/null
[ "$(wc -l < "$tmp/state/appointments/terminal-events.jsonl")" -eq 2 ]
# Recovery after a crash between primary evidence publication and index append:
sed -i '/"agent_id":"fresh-2"/d' "$tmp/state/appointments/terminal-events.jsonl"
[ "$(wc -l < "$tmp/state/appointments/terminal-events.jsonl")" -eq 1 ]
/bin/sh "$town/government/terminal-appointment-evidence.sh" a1 fresh-2 "$tmp/seats/a1" </dev/null
[ "$(wc -l < "$tmp/state/appointments/terminal-events.jsonl")" -eq 2 ]
[ "$(/bin/sh "$script" ensure a1)" = fresh-3 ]
[ "$(wc -l < "$tmp/state/appointments/terminal-events.jsonl")" -eq 2 ]
y=$(/bin/sh "$script" replace a1 "$x" appointments-smoke fixture 'confirmed failed fixture agent')
[ "$y" = fresh-4 ] || exit 1
e=$(/bin/sh "$script" ensure executive)
[ "$e" = fresh-5 ] || exit 1
# A confirmed nontransient terminal failure must retain false, not be erased
# into null by jq's alternative operator (false // null is null).
printf failed-permanent > "$MOCK/$e"
[ "$(/bin/sh "$script" ensure executive)" = "$e" ]
f=$(/bin/sh "$script" replace executive "$e" appointments-smoke fixture 'permanent failure fixture')
[ "$f" = fresh-6 ] || exit 1
jq -e '.state=="failed" and .failure_class=="invalid_api_key" and
        .transient==false and .automatic_retry_safe==false and
        .prompts==3 and .finished_at==1792775230.25' \
  "$tmp/state/appointments/terminal-evidence/fresh-5/event.json" >/dev/null
[ "$(wc -l < "$tmp/state/appointments/appointments.tsv")" -eq 2 ] || exit 1
# A verified container-restart orphan is a new independent appointment, NOT
# a first-failure Act19 transient reset or continuation of the previous prompt.
printf failed-restart > "$MOCK/$f"
g=$(/bin/sh "$script" ensure executive)
[ "$g" = fresh-7 ] || { echo 'Restart orphan did not renew' >&2; exit 1; }
jq -e '.state=="failed" and .agent_id=="fresh-6" and .failure_class==null' \
  "$tmp/state/appointments/terminal-evidence/fresh-6/event.json" >/dev/null
jq -e '.kind=="container_restart_orphan_new_appointment_no_prompt_replay" and
       .previous=="fresh-6" and .successor=="fresh-7"' \
  "$tmp/state/appointments/restart-renewals.jsonl" >/dev/null
[ "$(/bin/sh "$script" ensure executive)" = "$g" ]
[ "$(wc -l < "$tmp/state/appointments/restart-renewals.jsonl")" -eq 1 ]
jq -e '.caller=="appointments.ensure" and .trigger=="restart_orphan" and
       .expected_prior_id=="fresh-6" and .reason=="confirmed PID1 restart orphan; no prompt replay"' \
  "$tmp/state/appointments/replacement-provenance.jsonl" >/dev/null
# An unrelated failure that happened after this incarnation began must NOT
# be mistaken for an orphan, even if the error text was identical.
printf failed-restart-late > "$MOCK/$g"
[ "$(/bin/sh "$script" ensure executive)" = "$g" ]
h=$(/bin/sh "$script" replace executive "$g" appointments-smoke fixture 'late restart signature fixture')
[ "$h" = fresh-8 ]
# A backend error is not a missing-container-process error.
printf failed-restart-with-error > "$MOCK/$h"
[ "$(/bin/sh "$script" ensure executive)" = "$h" ]
i=$(/bin/sh "$script" replace executive "$h" appointments-smoke fixture 'backend error fixture')
[ "$i" = fresh-9 ]
# Pending steers require explicit review; do not discard their intent.
printf failed-restart-with-steer > "$MOCK/$i"
[ "$(/bin/sh "$script" ensure executive)" = "$i" ]
j=$(/bin/sh "$script" replace executive "$i" appointments-smoke fixture 'pending steer fixture')
[ "$j" = fresh-10 ]
# Even true container orphans may not bypass an explicit unsafe hold.
mkdir -p "$tmp/state/liveness/holds/executive"
hold_now=$(date +%s)
cat > "$tmp/state/liveness/holds/executive/h1.hold" <<EOF
office=executive
owner=executive
reason=unsafe
start=$hold_now
expiry=$((hold_now + 3600))
enforcement=appointments.sh
EOF
printf failed-restart > "$MOCK/$j"
[ "$(/bin/sh "$script" ensure executive)" = "$j" ]
[ "$(wc -l < "$tmp/state/appointments/restart-renewals.jsonl")" -eq 1 ]
# A post-registry provenance rename failure is a successful replacement with
# its prepared intent retained for reconciliation, never a failed retry signal.
printf stopped > "$MOCK/$y"
before=$(cat "$MOCK/counter")
recovered=$(VICHE_TEST_FAIL_PROVENANCE_RENAME=yes /bin/sh "$script" replace a1 "$y" appointments-smoke fixture 'provenance rename failure')
[ "$(/bin/sh "$script" resolve a1)" = "$recovered" ]
test "$(cat "$MOCK/counter")" -eq "$((before+1))"
prepared=$(printf '%s\n' "$tmp"/state/appointments/replacement-intents/*.json)
jq -e --arg prior "$y" --arg successor "$recovered" \
  '.state=="prepared" and .expected_prior_id==$prior and .proposed_successor==$successor and
   .caller=="appointments-smoke" and .reason=="provenance rename failure"' "$prepared" >/dev/null
[ "$(/bin/sh "$script" ensure a1)" = "$recovered" ]
test "$(cat "$MOCK/counter")" -eq "$((before+1))"
# No secret powers granted by supplying an unknown role key.
if /bin/sh "$script" ensure a2 >/dev/null 2>&1; then exit 1; fi
printf 'a1\tbad-1\na1\tbad-2\n' > "$tmp/state/appointments/appointments.tsv"
if /bin/sh "$script" ensure a1 >/dev/null 2>&1; then echo 'duplicate appointee accepted' >&2; exit 1; fi
echo 'appointment recovery tests passed'
    )
    ;;
  audit-correction-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic test of Act 17 (Audit Verdict Correction Act): superseding verdicts,
# the Git-anchored append-only corrections trail, corrected_finding visibility,
# finality (one correction per cycle, no bare re-flip) and honest procedural
# (not independent) second-pass labelling.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/bin" "$scratch/state/oversight/random/cases" \
    "$scratch/state/oversight/random/outcomes" "$scratch/town/records" \
    "$scratch/seats/branches/judiciary"
printf 'authoritative fixture\n' > "$scratch/charter"
: > "$scratch/town/records/SUMMONED.txt"
git -C "$scratch/town" init -q -b main
git -C "$scratch/town" -c user.name=Fixture -c user.email=fixture@example.invalid \
  commit --allow-empty -qm 'initial Git state: no effective corrections yet'
CASE=0123456789abcdef01
TOKEN=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
printf '{"case_id":"%s","population":"ignored_work","id":"301","at":2000000000}\n' \
    "$CASE" > "$scratch/state/oversight/random/cases/$CASE.json"
cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
"agent list")
    printf '{"agents":[{"id":"c1e00008"}],"unreadable":0}\n' ;;
"agent status")
    printf '{"state":"idle","model":"test-provider/example","variant":"low"}\n' ;;
*) echo "unexpected mock call: $*" >&2; exit 90 ;;
esac
MOCK
chmod +x "$scratch/bin/antonina"
PATH=$scratch/bin:$PATH
VICHE_STATE_ROOT=$scratch/state
VICHE_TOWN_ROOT=$scratch/town
VICHE_SEATS_ROOT=$scratch/seats
VICHE_CONSTITUTION=$scratch/charter
VICHE_OVERSIGHT_NOW=2000000000
VICHE_AUDIT_CYCLE_ID=$TOKEN
printf '%s\n' "$TOKEN" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000000\t%s\n' "$TOKEN" > "$scratch/state/oversight/audit-cycle-identities.tsv"
export PATH VICHE_STATE_ROOT VICHE_TOWN_ROOT VICHE_SEATS_ROOT VICHE_CONSTITUTION VICHE_OVERSIGHT_NOW VICHE_AUDIT_CYCLE_ID

trail="$scratch/town/records/oversight/corrections/$CASE.jsonl"
CTRL="$repo/government/audit-accountability.py"

# 1. Ordinary filing of a non-finding verdict (the prior lockout target).
python3 "$CTRL" report --case "$CASE" --verdict not_assigned \
    --evidence "board #301 original sample" >/dev/null

# 2. A correction of that non-finding is now permitted (Act 17 §2.1/§2.5).
python3 "$CTRL" report --case "$CASE" --verdict finding \
    --evidence "commit:deadbeef stronger replay" --correction \
    --cycle-id "$TOKEN" \
    --supersedes not_assigned --auditor c1e00008 --reason_code corrected_on_replay \
    --why_stronger "replayed the full sample with an independent evaluator" >/dev/null

# 3. Git-anchored authoritative trail exists and records the pending correction.
[ -s "$trail" ]
grep -q '"correction": true' "$trail"
grep -q '"confirmed": false' "$trail"
grep -q '"supersedes": "not_assigned"' "$trail"
grep -q '"phase": "correction_filed"' "$trail"
grep -q "\"cycle_id\": \"$TOKEN\"" "$trail"

# 4. Until the second procedural pass, the current verdict is unchanged and the
#    case is reported correction_pending (Act 17 §2.4).
python3 "$CTRL" check > "$scratch/check"
jq -e '[.signals[].type]|index("correction_pending")' "$scratch/check" >/dev/null
jq -e --arg c "$CASE" '.signals[]|select(.type=="correction_pending" and .case_id==$c)' \
    "$scratch/check" >/dev/null
# current verdict in the cache is still the prior one
jq -e --arg c "$CASE" '.verdict' "$scratch/state/oversight/random/outcomes/$CASE.json" >/dev/null
[ "$(jq -r .verdict "$scratch/state/oversight/random/outcomes/$CASE.json")" = not_assigned ]

# 5. Second procedural pass (same office/model — NOT independent) confirms it.
python3 "$CTRL" report --case "$CASE" --confirm --evidence "second procedural replay" >/dev/null
python3 "$CTRL" check > "$scratch/check"
jq -e --arg c "$CASE" '.signals[]|select(.type=="correction_not_effective" and .case_id==$c)' "$scratch/check" >/dev/null
# Only a committed Git version, not a writable state-dir cache or untracked
# file, makes that first confirmed correction legally effective.
git -C "$scratch/town" add records/oversight/corrections/"$CASE".jsonl
git -C "$scratch/town" -c user.name=Fixture -c user.email=fixture@example.invalid \
  commit -qm 'anchor first confirmed correction'
grep -q '"phase": "second_procedural_pass_not_independent"' "$trail"
grep -q '"confirmed": true' "$trail"
[ "$(jq -r .verdict "$scratch/state/oversight/random/outcomes/$CASE.json")" = finding ]
python3 "$CTRL" check > "$scratch/check"
if jq -e '[.signals[].type]|index("correction_pending")' "$scratch/check" >/dev/null; then
    echo "correction_pending cleared after confirmation" >&2; exit 1
fi

# 6. A finding may be corrected to a non-finding in a distinct dispatch cycle;
#    confirmation of that correction does not consume another slot.
TOKEN2=bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb
VICHE_AUDIT_CYCLE_ID=$TOKEN2
printf '%s\n' "$TOKEN2" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000001\t%s\n' "$TOKEN2" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
python3 "$CTRL" report --case "$CASE" --verdict not_assigned \
    --evidence "commit:cafebabe still stronger retraction" --correction \
    --cycle-id "$TOKEN2" \
    --supersedes finding --auditor c1e00008 --reason_code retracted_on_stronger_evidence \
    --why_stronger "new replay shows the original finding was a false positive" >/dev/null
python3 "$CTRL" report --case "$CASE" --confirm --evidence "procedural retraction replay" >/dev/null
# This uncommitted retraction is a false-positive corrected_finding signal
# unless check() derives its effective state from Git HEAD instead of cache.
python3 "$CTRL" check > "$scratch/check"
jq -e --arg c "$CASE" '.signals[]|select(.type=="correction_not_effective" and .case_id==$c)' "$scratch/check" >/dev/null
jq -e --arg c "$CASE" '.signals[]|select(.type=="unresolved_finding" and .case_id==$c)' "$scratch/check" >/dev/null
git -C "$scratch/town" add records/oversight/corrections/"$CASE".jsonl
git -C "$scratch/town" -c user.name=Fixture -c user.email=fixture@example.invalid \
  commit -qm 'anchor second confirmed correction'
python3 "$CTRL" check > "$scratch/check"
jq -e '[.signals[].type]|index("corrected_finding")' "$scratch/check" >/dev/null
if jq -e '[.signals[].type]|index("unresolved_finding")' "$scratch/check" >/dev/null; then
    echo "corrected finding must not raise unresolved_finding" >&2; exit 1
fi

# After a confirmed finding correction, ordinary verdict submission cannot
# bypass the correction evidence and cycle-token requirements.
if python3 "$CTRL" report --case "$CASE" --verdict finding \
    --evidence "ordinary overwrite" 2>/dev/null; then
    echo "ordinary report bypassed post-correction safeguards" >&2; exit 1
fi
if python3 "$CTRL" report --case "$CASE" --confirm --evidence "unbound confirmation" \
    --cycle-id "$TOKEN" 2>/dev/null; then
    echo "confirmation of non-pending correction accepted" >&2; exit 1
fi

# The other correction direction (not_assigned -> finding) clears the
# corrected_from_finding signal. Ordinary reports must still be blocked both
# during the pending correction and after its confirmation.
CASE_PENDING=121212121212121212
printf '{"case_id":"%s","population":"ignored_work","id":"311","at":2000000000}\n' \
    "$CASE_PENDING" > "$scratch/state/oversight/random/cases/$CASE_PENDING.json"
TOKEN_PENDING=12121212121212121212121212121212
VICHE_AUDIT_CYCLE_ID=$TOKEN_PENDING
printf '%s\n' "$TOKEN_PENDING" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000016\t%s\n' "$TOKEN_PENDING" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
python3 "$CTRL" report --case "$CASE_PENDING" --verdict not_assigned --evidence "initial" >/dev/null
python3 "$CTRL" report --case "$CASE_PENDING" --verdict finding --evidence "stronger" \
    --correction --cycle-id "$TOKEN_PENDING" --supersedes not_assigned --auditor c1e00008 \
    --reason_code corrected_to_finding --why_stronger "materially stronger evidence" >/dev/null
if python3 "$CTRL" report --case "$CASE_PENDING" --verdict not_assigned --evidence "pending overwrite" 2>/dev/null; then
    echo "ordinary verdict changed a pending correction" >&2; exit 1
fi
python3 "$CTRL" report --case "$CASE_PENDING" --confirm --evidence "confirmation" >/dev/null
if python3 "$CTRL" report --case "$CASE_PENDING" --verdict not_assigned --evidence "confirmed overwrite" 2>/dev/null; then
    echo "ordinary verdict changed a confirmed finding correction" >&2; exit 1
fi

# A non-finding-to-non-finding correction also establishes durable correction
# history and cannot be overwritten by ordinary reporting after confirmation.
CASE_NONFINDING=131313131313131313
printf '{"case_id":"%s","population":"ignored_work","id":"312","at":2000000000}\n' \
    "$CASE_NONFINDING" > "$scratch/state/oversight/random/cases/$CASE_NONFINDING.json"
TOKEN_NONFINDING=13131313131313131313131313131313
VICHE_AUDIT_CYCLE_ID=$TOKEN_NONFINDING
printf '%s\n' "$TOKEN_NONFINDING" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000017\t%s\n' "$TOKEN_NONFINDING" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
python3 "$CTRL" report --case "$CASE_NONFINDING" --verdict not_assigned --evidence "initial" >/dev/null
python3 "$CTRL" report --case "$CASE_NONFINDING" --verdict inconclusive --evidence "stronger" \
    --correction --cycle-id "$TOKEN_NONFINDING" --supersedes not_assigned --auditor c1e00008 \
    --reason_code correction_nonfinding --why_stronger "materially stronger evidence" >/dev/null
python3 "$CTRL" report --case "$CASE_NONFINDING" --confirm --evidence "confirmation" >/dev/null
if python3 "$CTRL" report --case "$CASE_NONFINDING" --verdict not_assigned --evidence "confirmed overwrite" 2>/dev/null; then
    echo "ordinary verdict changed a confirmed non-finding correction" >&2; exit 1
fi

orphan_case=969696969696969696
printf '{"case_id":"%s","population":"ignored_work","id":"310","at":2000000000}\n' \
    "$orphan_case" > "$scratch/state/oversight/random/cases/$orphan_case.json"
TOKEN18=cdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcd
VICHE_AUDIT_CYCLE_ID=$TOKEN18
printf '%s\n' "$TOKEN18" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000015\t%s\n' "$TOKEN18" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
python3 "$CTRL" report --case "$orphan_case" --verdict not_assigned --evidence "orphan prior" >/dev/null
python3 - "$scratch/state/oversight/random/outcomes/$orphan_case.json" <<'PY'
import json,sys
p=sys.argv[1]
data=json.load(open(p)); data.update(correction_pending=True, history=[{
 "correction":True,"confirmed":False,"verdict":"finding","supersedes":"not_assigned"}])
json.dump(data,open(p,"w"))
PY
if python3 "$CTRL" report --case "$orphan_case" --confirm --evidence "no trail row" 2>/dev/null; then
    echo "confirmation without authoritative correction entry accepted" >&2; exit 1
fi

# 7. Pending correction blocks a second same-cycle correction.
TOKEN3=cccccccccccccccccccccccccccccccc
VICHE_AUDIT_CYCLE_ID=$TOKEN3
printf '%s\n' "$TOKEN3" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000002\t%s\n' "$TOKEN3" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
python3 "$CTRL" report --case "$CASE" --verdict verified \
    --evidence "commit:feedface third look" --correction \
    --cycle-id "$TOKEN3" \
    --supersedes not_assigned --auditor c1e00008 --reason_code third \
    --why_stronger "yet another replay" >/dev/null
if python3 "$CTRL" report --case "$CASE" --verdict finding \
    --evidence "commit:feedface dup" --correction --supersedes not_assigned \
    --cycle-id "$TOKEN3" \
    --auditor c1e00008 --reason_code dup --why_stronger "again" 2>/dev/null; then
    echo "second concurrent pending correction must be refused" >&2; exit 1
fi
# 8. Guardrails: a correction missing why_stronger / reason_code / auditor /
#    supersedes, or citing the original evidence, is refused.
if python3 "$CTRL" report --case "$CASE" --verdict inconclusive \
    --evidence "commit:x1" --correction --supersedes verified \
    --cycle-id "$TOKEN3" \
    --auditor c1e00008 --reason_code no_why --why_stronger "" 2>/dev/null; then
    echo "empty why_stronger must be refused" >&2; exit 1
fi
if python3 "$CTRL" report --case "$CASE" --verdict inconclusive \
    --evidence "commit:x1" --correction --supersedes verified \
    --cycle-id "$TOKEN3" \
    --auditor c1e00008 --reason_code no_why --why_stronger "diff" 2>/dev/null; then
    echo "duplicate evidence must be refused" >&2; exit 1
fi
if python3 "$CTRL" report --case "$CASE" --verdict inconclusive \
    --evidence "board #301 original sample" --correction --supersedes verified \
    --cycle-id "$TOKEN3" \
    --auditor c1e00008 --reason_code orig --why_stronger "same ref" 2>/dev/null; then
    echo "original evidence reuse must be refused" >&2; exit 1
fi

# 9. verified_fixed still requires a previous finding (unchanged).
CASE2=fedcba9876543210fe
printf '{"case_id":"%s","population":"claimed_delivery","id":"218","at":2000000000}\n' \
    "$CASE2" > "$scratch/state/oversight/random/cases/$CASE2.json"
if python3 "$CTRL" report --case "$CASE2" --verdict verified_fixed \
    --evidence "commit:nope" 2>/dev/null; then
    echo "verified_fixed without a prior finding must be refused" >&2; exit 1
fi

# 11. The trail is append-only: the number of committed lines equals the number
#    of correction/confirmation filings (no overwrite).
n=$(wc -l < "$trail")
[ "$n" -ge 4 ]

# A separate case exercises current/stale/forged/missing tokens without being
# confounded by its verdict history.
CASE3=abcdefabcdefabcdef
printf '{"case_id":"%s","population":"ignored_work","id":"303","at":2000000000}\n' \
    "$CASE3" > "$scratch/state/oversight/random/cases/$CASE3.json"
TOKEN5=55555555555555555555555555555555
VICHE_AUDIT_CYCLE_ID=$TOKEN5
printf '%s\n' "$TOKEN5" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000003\t%s\n' "$TOKEN5" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
VICHE_AUDIT_CYCLE_ENFORCE=1
export VICHE_AUDIT_CYCLE_ID
export VICHE_AUDIT_CYCLE_ENFORCE
python3 "$CTRL" report --case "$CASE3" --verdict not_assigned --evidence "start #303" >/dev/null
for invalid in forged stale missing; do
    case $invalid in
        forged) token=dddddddddddddddddddddddddddddddd ;;
        stale) token=$TOKEN ;;
        missing) token= ;;
    esac
    if python3 "$CTRL" report --case "$CASE3" --verdict finding \
        --evidence "rejected $invalid" --correction --cycle-id "$token" \
        --supersedes not_assigned --auditor c1e00008 --reason_code invalid \
        --why_stronger "not accepted" 2>/dev/null; then
        echo "invalid or stale cycle token accepted: $invalid" >&2; exit 1
    fi
done
# A valid current dispatch token files and confirms a correction.
python3 "$CTRL" report --case "$CASE3" --verdict finding --evidence "new cycle" \
    --correction --cycle-id "$TOKEN5" --supersedes not_assigned --auditor c1e00008 \
    --reason_code new_cycle --why_stronger "new dispatch evidence" >/dev/null
python3 "$CTRL" report --case "$CASE3" --confirm --evidence "confirmation" >/dev/null
if python3 "$CTRL" report --case "$CASE3" --verdict finding --evidence "same cycle retry" \
    --correction --cycle-id "$TOKEN5" --supersedes finding --auditor c1e00008 \
    --reason_code retry --why_stronger "retry after confirmation" 2>/dev/null; then
    echo "same-cycle correction after confirmation must be refused" >&2; exit 1
fi
# After confirmation, the same identity remains spent; a fresh current token
# can be issued only for a separate dispatch.
TOKEN6=66666666666666666666666666666666
VICHE_AUDIT_CYCLE_ID=$TOKEN6
printf '%s\n' "$TOKEN6" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000004\t%s\n' "$TOKEN6" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
if python3 "$CTRL" report --case "$CASE3" --verdict finding --evidence "missing token" \
    --correction --supersedes inconclusive --auditor c1e00008 \
    --reason_code missing --why_stronger "missing" 2>/dev/null; then
    echo "missing cycle token must fail closed" >&2; exit 1
fi
CASE4=ababababababababab
printf '{"case_id":"%s","population":"ignored_work","id":"304","at":2000000000}\n' \
    "$CASE4" > "$scratch/state/oversight/random/cases/$CASE4.json"
TOKEN19=abababababababababababababababab
VICHE_AUDIT_CYCLE_ID=$TOKEN19
printf '%s\n' "$TOKEN19" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000011\t%s\n' "$TOKEN19" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
python3 "$CTRL" report --case "$CASE4" --verdict not_assigned --evidence "forged case original" >/dev/null

# Legacy correction history without cycle_id remains untouched/unclassified.
TOKEN11=bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbc
VICHE_AUDIT_CYCLE_ID=$TOKEN11
printf '%s\n' "$TOKEN11" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000008\t%s\n' "$TOKEN11" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
python3 "$CTRL" report --case "$CASE2" --verdict not_assigned --evidence "old original" >/dev/null
legacy_trail="$scratch/town/records/oversight/corrections/$CASE2.jsonl"
printf '{"case_id":"%s","correction":true,"confirmed":true}\n' "$CASE2" > "$legacy_trail"
cp "$legacy_trail" "$scratch/legacy-before"
TOKEN12=bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbd
VICHE_AUDIT_CYCLE_ID=$TOKEN12
printf '%s\n' "$TOKEN12" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000009\t%s\n' "$TOKEN12" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
if python3 "$CTRL" report --case "$CASE2" --verdict finding --evidence "fresh evidence" \
    --correction --cycle-id "$TOKEN12" --supersedes not_assigned --auditor c1e00008 \
    --reason_code legacy --why_stronger "fresh evidence" 2>/dev/null; then
    echo "legacy correction trail without cycle_id must fail closed" >&2; exit 1
fi
cmp "$scratch/legacy-before" "$legacy_trail"

# A legacy correction row is preserved, but its absent identity cannot be
# assigned a guessed cycle or used as a safe basis for a new correction.
legacy_case=989898989898989898
printf '{"case_id":"%s","population":"ignored_work","id":"308","at":2000000000}\n' \
    "$legacy_case" > "$scratch/state/oversight/random/cases/$legacy_case.json"
TOKEN15=eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee
VICHE_AUDIT_CYCLE_ID=$TOKEN15
printf '%s\n' "$TOKEN15" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000012\t%s\n' "$TOKEN15" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
python3 "$CTRL" report --case "$legacy_case" --verdict not_assigned --evidence "before old trail" >/dev/null
legacy_trail="$scratch/town/records/oversight/corrections/$legacy_case.jsonl"
printf '{"case_id":"%s","correction":true,"confirmed":true}\n' "$legacy_case" > "$legacy_trail"
cp "$legacy_trail" "$scratch/legacy-before"
TOKEN16=ffffffffffffffffffffffffffffffff
VICHE_AUDIT_CYCLE_ID=$TOKEN16
printf '%s\n' "$TOKEN16" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000013\t%s\n' "$TOKEN16" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
if python3 "$CTRL" report --case "$legacy_case" --verdict finding --evidence "new" \
    --correction --cycle-id "$TOKEN16" --supersedes not_assigned --auditor c1e00008 \
    --reason_code old_trail --why_stronger "new" 2>/dev/null; then
    echo "legacy authoritative correction without cycle_id must fail closed" >&2; exit 1
fi
cmp "$scratch/legacy-before" "$legacy_trail"

malformed_case=999999999999999999
printf '{"case_id":"%s","population":"ignored_work","id":"307","at":2000000000}\n' \
    "$malformed_case" > "$scratch/state/oversight/random/cases/$malformed_case.json"
TOKEN13=cccccccccccccccccccccccccccccccc
VICHE_AUDIT_CYCLE_ID=$TOKEN13
printf '%s\n' "$TOKEN13" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000010\t%s\n' "$TOKEN13" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
python3 "$CTRL" report --case "$malformed_case" --verdict not_assigned --evidence "prior" >/dev/null
malformed_trail="$scratch/town/records/oversight/corrections/$malformed_case.jsonl"
printf '{"case_id":"%s","correction":true,"confirmed":true}\nnot-json\n' \
    "$malformed_case" > "$malformed_trail"
TOKEN9=99999999999999999999999999999999
VICHE_AUDIT_CYCLE_ID=$TOKEN9
printf '%s\n' "$TOKEN9" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000000\t%s\n' "$TOKEN9" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
if python3 "$CTRL" report --case "$malformed_case" --verdict finding --evidence "new" \
    --correction --cycle-id "$TOKEN9" --supersedes not_assigned --auditor c1e00008 \
    --reason_code malformed --why_stronger "stronger" 2>/dev/null; then
    echo "malformed authoritative correction trail did not fail closed" >&2; exit 1
fi
[ "$(wc -l < "$malformed_trail")" -eq 2 ]

# A current-token file without the matching durable dispatch-ledger entry is
# forged and rejected; no environment variable alone creates a dispatch.
no_token_case=979797979797979797
printf '{"case_id":"%s","population":"ignored_work","id":"309","at":2000000000}\n' \
    "$no_token_case" > "$scratch/state/oversight/random/cases/$no_token_case.json"
TOKEN17=abababababababababababababababab
VICHE_AUDIT_CYCLE_ID=$TOKEN17
printf '%s\n' "$TOKEN17" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000014\t%s\n' "$TOKEN17" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
python3 "$CTRL" report --case "$no_token_case" --verdict not_assigned --evidence "no-token prior" >/dev/null
rm "$scratch/state/oversight/current-audit-cycle"
if python3 "$CTRL" report --case "$no_token_case" --verdict finding --evidence "no current dispatch" \
    --correction --cycle-id "$TOKEN17" --supersedes not_assigned --auditor c1e00008 \
    --reason_code no_current --why_stronger "should fail closed" 2>/dev/null; then
    echo "missing current dispatch token accepted" >&2; exit 1
fi
TOKEN10=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaab
VICHE_AUDIT_CYCLE_ID=$TOKEN10
printf '%s\n' "$TOKEN10" > "$scratch/state/oversight/current-audit-cycle"
if python3 "$CTRL" report --case "$CASE4" --verdict finding --evidence "forged dispatch" \
    --correction --cycle-id "$TOKEN10" --supersedes not_assigned --auditor c1e00008 \
    --reason_code forged --why_stronger "unsupported" 2>/dev/null; then
    echo "unledgered dispatch token accepted" >&2; exit 1
fi
# Two CLI submissions racing for the SAME case and cycle must not both
# pass the read/check/append gate. This is a real concurrent-process test.
RACE_CASE=454545454545454545
RACE_TOKEN=45454545454545454545454545454545
printf '{"case_id":"%s","population":"ignored_work","id":"301","at":2000000000}\n' \
  "$RACE_CASE" > "$scratch/state/oversight/random/cases/$RACE_CASE.json"
printf '%s\n' "$RACE_TOKEN" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000020\t%s\n' "$RACE_TOKEN" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
python3 "$CTRL" report --case "$RACE_CASE" --verdict not_assigned --evidence "baseline" >/dev/null
for contender in first second; do
 (
  set +e
  python3 "$CTRL" report --case "$RACE_CASE" --verdict finding \
    --evidence "strong-$contender" --correction --cycle-id "$RACE_TOKEN" \
    --supersedes not_assigned --auditor c1e00008 --reason_code parallel \
    --why_stronger "verified-new-$contender" > "$scratch/race-$contender.out" 2> "$scratch/race-$contender.err"
  echo "$?" > "$scratch/race-$contender.rc"
 ) &
done
wait
a=$(cat "$scratch/race-first.rc")
b=$(cat "$scratch/race-second.rc")
if ! { [ "$a" -eq 0 ] && [ "$b" -ne 0 ]; } &&
   ! { [ "$b" -eq 0 ] && [ "$a" -ne 0 ]; }; then
  echo "Concurrent same-cycle correction cap was bypassed: $a $b" >&2
  exit 1
fi
[ "$(wc -l < "$scratch/town/records/oversight/corrections/$RACE_CASE.jsonl")" -eq 1 ]
# Historical failure: a state cache advertises corrected_finding but its
# two correction rows were never Git anchored. Act17 §2.2 keeps the original
# finding operative. Do not create an imaginary independent confirmation.
UNANCHORED=787878787878787878
printf '{"case_id":"%s","population":"ignored_work","id":"999","at":2000000000}\n' \
  "$UNANCHORED" > "$scratch/state/oversight/random/cases/$UNANCHORED.json"
printf '{"case_id":"%s","verdict":"not_assigned","at":2000000000,"evidence_ref":"cached unanchored retraction","corrected_from_finding":true,"correction_pending":false,"history":[{"correction":true,"confirmed":true,"supersedes":"finding","verdict":"not_assigned"}]}\n' \
  "$UNANCHORED" > "$scratch/state/oversight/random/outcomes/$UNANCHORED.json"
python3 "$CTRL" check > "$scratch/check"
jq -e --arg c "$UNANCHORED" '.signals[]|select(.type=="correction_not_effective" and .case_id==$c)' "$scratch/check" >/dev/null
jq -e --arg c "$UNANCHORED" '.signals[]|select(.type=="unresolved_finding" and .case_id==$c)' "$scratch/check" >/dev/null
if jq -e --arg c "$UNANCHORED" '.signals[]|select(.type=="corrected_finding" and .case_id==$c)' "$scratch/check" >/dev/null; then
  echo 'Uncommitted cache falsely corrected an unresolved finding' >&2; exit 1
fi
# Exact historical failure pattern: original inconclusive -> (unanchored)
# finding -> (unanchored) not_assigned. Both invalid corrections cannot
# generate corrected_finding or turn the original inconclusive into finding.
TWO_STEP=898989898989898989
printf '{"case_id":"%s","population":"ignored_work","id":"998","at":2000000000}\n' \
 "$TWO_STEP" > "$scratch/state/oversight/random/cases/$TWO_STEP.json"
printf '{"case_id":"%s","verdict":"not_assigned","at":2000000000,"evidence_ref":"cached second retraction","corrected_from_finding":true,"history":[{"correction":true,"confirmed":true,"supersedes":"inconclusive","verdict":"finding"},{"correction":true,"confirmed":true,"supersedes":"finding","verdict":"not_assigned"}]}\n' \
 "$TWO_STEP" > "$scratch/state/oversight/random/outcomes/$TWO_STEP.json"
python3 "$CTRL" check > "$scratch/check"
jq -e --arg c "$TWO_STEP" '.signals[]|select(.type=="correction_not_effective" and .case_id==$c)' "$scratch/check" >/dev/null
if jq -e --arg c "$TWO_STEP" '.signals[]|select((.type=="corrected_finding" or .type=="unresolved_finding") and .case_id==$c)' "$scratch/check" >/dev/null; then
 echo 'Unanchored two-step history changed original inconclusive verdict' >&2;exit 1
fi
# Excess same-cycle correction after a legacy (cycle-unidentified)
# confirmation is refused fail-closed (Act 17 §2.6.1 finality). Mirrors the
# real pattern: two corrections tied to one frozen draw with no distinct
# documented cycle; later corrections must not be accepted on that chain.
CASE5=505050505050505050
printf '{"case_id":"%s","population":"ignored_work","id":"305","at":2000000000}\n' "$CASE5" \
    > "$scratch/state/oversight/random/cases/$CASE5.json"
TOKEN21=ecececececececececececececececec
VICHE_AUDIT_CYCLE_ID=$TOKEN21
printf '%s\n' "$TOKEN21" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000021\t%s\n' "$TOKEN21" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
python3 "$CTRL" report --case "$CASE5" --verdict not_assigned --evidence "initial legacy-chain case" >/dev/null
legacy_outcomes="$scratch/state/oversight/random/outcomes/$CASE5.json"
python3 - "$legacy_outcomes" <<'PY'
import json,sys
p=sys.argv[1]; d=json.load(open(p))
d["history"]=[{"correction":True,"confirmed":True,"verdict":"finding",
               "supersedes":"not_assigned","cycle_id":None,"at":1792738483}]
d["verdict"]="finding"; d["correction_pending"]=False
json.dump(d,open(p,"w"))
PY
if python3 "$CTRL" report --case "$CASE5" --verdict not_assigned --evidence "excess legacy correction" \
    --correction --cycle-id "$TOKEN21" --supersedes finding --auditor c1e00008 \
    --reason_code excess --why_stronger "excess correction on unidentified legacy cycle" 2>/dev/null; then
    echo "excess correction on legacy-identified chain accepted" >&2; exit 1
fi
# A correction repeating the cycle identity of the last confirmed correction
# is refused ("finality"), even with a new current token.
TOKEN22=b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1
VICHE_AUDIT_CYCLE_ID=$TOKEN22
printf '%s\n' "$TOKEN22" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000022\t%s\n' "$TOKEN22" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
TOKEN_A=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
VICHE_AUDIT_CYCLE_ID=$TOKEN_A
printf '%s\n' "$TOKEN_A" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000023\t%s\n' "$TOKEN_A" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
python3 - "$legacy_outcomes" "$TOKEN_A" <<'PY'
import json,sys
p=sys.argv[1]; token=sys.argv[2]
d=json.load(open(p))
d["history"]=[{"correction":True,"confirmed":True,"verdict":"finding",
               "supersedes":"not_assigned","cycle_id":token,"at":1792738483}]
d["correction_finality_cycle_id"]=token
json.dump(d,open(p,"w"))
PY
if python3 "$CTRL" report --case "$CASE5" --verdict not_assigned --evidence "same final cycle" \
    --correction --cycle-id "$TOKEN_A" --supersedes finding --auditor c1e00008 \
    --reason_code finality --why_stronger "repeat of confirmed correction cycle" 2>/dev/null; then
    echo "same-cycle correction after confirmation accepted" >&2; exit 1
fi
echo 'Act 17 audit correction smoke passed'
    )
    ;;
  audit-cycle-identity-smoke.sh)
    shift
    (
#!/bin/sh
# A frozen sampled cohort, not each incident dispatch, is one correction cycle.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/town/government" "$d/state/oversight/random" "$d/seats/branches/judiciary" "$d/bin"
cp "$repo/government/audit-cycle.sh" "$d/town/government/audit-cycle.sh"
cp "$repo/government/agent-state.sh" "$d/town/government/agent-state.sh"
cp "$repo/government/AGENT-REPORTING-POLICY.md" "$d/town/government/AGENT-REPORTING-POLICY.md"
printf 'Charter\n' > "$d/charter"
printf 'observation\n' > "$d/state/oversight/observations.tsv"
printf 'incident\n' > "$d/state/oversight/incident.json"
cat > "$d/town/government/appointments.sh" <<'APPOINT'
#!/bin/sh
printf 'judicial-fixture-agent\n'
APPOINT
cat > "$d/town/government/audit-selection.py" <<'SAMPLE'
import json,os,pathlib
now=int(os.environ['VICHE_OVERSIGHT_NOW'])
r=pathlib.Path(os.environ['VICHE_STATE_ROOT'])/'oversight/random'
v={'at':now,'seed_after_snapshot':'b'*64,
   'cases':[{'case_id':'0123456789abcdef01'}]}
(r/'latest.json').write_text(json.dumps(v)+'\n')
print(json.dumps(v))
SAMPLE
cat > "$d/bin/antonina" <<'ANTONINA'
#!/bin/sh
case "$1 $2" in
 'agent status') printf '{"state":"idle"}\n' ;;
 'agent run')
    root=$VICHE_STATE_ROOT/oversight
    [ -s "$root/current-audit-cycle" ] || exit 3
    token=$(cat "$root/current-audit-cycle")
    awk -F '\t' -v t="$token" '$2==t{found++} END{exit found!=1}' \
      "$root/audit-cycle-identities.tsv" || exit 4
    printf '%s\n' "$token" >> "$MOCK_RUNS"
    [ "${MOCK_FAIL_RUN:-no}" != yes ] ;;
 *) echo "Unexpected Antonina: $*" >&2; exit 2 ;;
esac
ANTONINA
chmod +x "$d/town/government/appointments.sh" "$d/bin/antonina"
base=2000000000
python3 - "$d/state/oversight/random/latest.json" "$base" <<'PY'
import json,sys
open(sys.argv[1],'w').write(json.dumps({'at':int(sys.argv[2]),
 'seed_after_snapshot':'a'*64,'cases':[{'case_id':'0123456789abcdef01'}]})+'\n')
PY
export VICHE_STATE_ROOT="$d/state" VICHE_TOWN_ROOT="$d/town" \
 VICHE_SEATS_ROOT="$d/seats" VICHE_CONSTITUTION="$d/charter" \
 VICHE_OVERSIGHT_NOW="$base" VICHE_AUDIT_CHECKS=0 VICHE_AUDIT_SELECTION=1 \
 MOCK_RUNS="$d/runs" PATH="$d/bin:$PATH"
run() { /bin/sh "$d/town/government/audit-cycle.sh"; }
run
first=$(cat "$d/state/oversight/current-audit-cycle")
[ "${#first}" -eq 32 ]
[ "$(wc -l < "$d/state/oversight/audit-cycle-identities.tsv")" -eq 1 ]
[ "$(wc -l < "$MOCK_RUNS")" -eq 1 ]

# The incident-driven 30min dispatch retains the same frozen sample.
VICHE_OVERSIGHT_NOW=$((base+1801));export VICHE_OVERSIGHT_NOW
run
second=$(cat "$d/state/oversight/current-audit-cycle")
[ "$second" = "$first" ] || { echo 'Duplicate cycle for frozen batch' >&2; exit 1; }
[ "$(wc -l < "$d/state/oversight/audit-cycle-identities.tsv")" -eq 1 ]
[ "$(wc -l < "$MOCK_RUNS")" -eq 2 ]

# A fresh sample after six hours opens a new legally distinguishable cycle.
VICHE_OVERSIGHT_NOW=$((base+21601));export VICHE_OVERSIGHT_NOW
run
third=$(cat "$d/state/oversight/current-audit-cycle")
[ "$third" != "$first" ] || exit 1
[ "$(wc -l < "$d/state/oversight/audit-cycle-identities.tsv")" -eq 2 ]
[ "$(wc -l < "$MOCK_RUNS")" -eq 3 ]

# Ambiguous detached launch must have durable token before it starts and
# cannot cause an immediate duplicate dispatch on retry.
VICHE_OVERSIGHT_NOW=$((base+43202));export VICHE_OVERSIGHT_NOW
if MOCK_FAIL_RUN=yes run >/dev/null 2>&1; then
 echo 'Ambiguous launch unexpectedly succeeded' >&2; exit 1
fi
fourth=$(cat "$d/state/oversight/current-audit-cycle")
[ "$fourth" != "$third" ] || exit 1
[ "$(wc -l < "$d/state/oversight/audit-cycle-identities.tsv")" -eq 3 ]
before=$(wc -l < "$MOCK_RUNS")
run
[ "$(wc -l < "$MOCK_RUNS")" -eq "$before" ] ||
 { echo 'Immediate duplicate after ambiguous launch' >&2; exit 1; }
echo 'Act17 frozen-sample identity and pre-launch durability passed'
    )
    ;;
  continuity-incidents-smoke.sh)
    shift
    (
#!/bin/sh
# Repeated observing of one failure is not N failures or N unsafe holds.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
. "$repo/government/office-continuity.sh"
mkdir -p "$tmp/liveness"
oc_mark_unsafe_hold "$tmp/liveness" executive agent-1 run-1
oc_mark_unsafe_hold "$tmp/liveness" executive agent-1 run-1
[ "$(wc -l < "$tmp/liveness/unsafe-holds/executive")" -eq 1 ]
# Act 35 §6(4): the writer records the required machine-readable fields once.
hold_rec=$(printf '%s\n' "$tmp"/liveness/holds/executive/*.hold)
[ -f "$hold_rec" ] || { echo 'No structured hold record written' >&2; exit 1; }
for field in owner reason start expiry enforcement; do
  grep -Eq "^$field=.+" "$hold_rec" || { echo "Hold record missing $field" >&2; exit 1; }
done
[ "$(ls "$tmp/liveness/holds/executive" | wc -l)" -eq 1 ]
oc_mark_unsafe_hold "$tmp/liveness" executive agent-1 run-2
[ "$(wc -l < "$tmp/liveness/unsafe-holds/executive")" -eq 2 ]
oc_surface_permanent "$tmp/liveness" agent-1 ""
oc_surface_permanent "$tmp/liveness" agent-1 ""
grep -Fq 'unclassified_failure classification=missing_backend_classification' \
 "$tmp/liveness/permanent-incidents.log"
if grep -Fq 'permanent_failure classification=missing_backend_classification' "$tmp/liveness/permanent-incidents.log"; then
 echo 'Missing classification was fabricated as permanent' >&2; exit 1
fi
[ "$(wc -l < "$tmp/liveness/permanent-incidents.log")" -eq 1 ]
oc_surface_permanent "$tmp/liveness" agent-2 invalid_api_key
oc_surface_permanent "$tmp/liveness" agent-2 invalid_api_key
[ "$(wc -l < "$tmp/liveness/permanent-incidents.log")" -eq 2 ]
grep -Fq 'permanent_failure classification=invalid_api_key' \
 "$tmp/liveness/permanent-incidents.log"
# If the append-only incident log is lost before durable publication, no
# stale auxiliary marker may prevent a later observation from reporting it.
cp "$tmp/liveness/permanent-incidents.log" "$tmp/previous-log"
: > "$tmp/liveness/permanent-incidents.log"
oc_surface_permanent "$tmp/liveness" agent-2 invalid_api_key
[ "$(wc -l < "$tmp/liveness/permanent-incidents.log")" -eq 1 ]
echo 'Idempotent holds and honest incident classifications smoke passed'
    )
    ;;
  institutional-recovery-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic institutional continuity, case lifecycle and executive-only enactment gate.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/bin" "$d/town/government" "$d/seats/branches/innovation-centre" "$d/state/branches" "$d/mock"
git -C "$d/seats/branches/innovation-centre" init -q
git -C "$d/seats/branches/innovation-centre" -c user.name=fixture -c user.email=fixture@example.com commit --allow-empty -qm baseline
mkdir -p "$d/seats/branches/innovation-office"
git -C "$d/seats/branches/innovation-office" init -q
git -C "$d/seats/branches/innovation-office" -c user.name=fixture -c user.email=fixture@example.com commit --allow-empty -qm office-baseline
printf 'old-agent\n' > "$d/mock/registry"
printf '{"state":"failed","alive":false,"active_runner":false,"native_session_id":"ses_fixture","steers_pending":0,"backend_error":{"transient":true,"automatic_retry_safe":false,"classification":"transient_backend_server_error"}}\n' > "$d/mock/old-agent.json"
printf '{"state":"idle","alive":false,"active_runner":false}\n' > "$d/mock/new-agent.json"
cat > "$d/town/government/appointments.sh" <<'MOCK'
#!/bin/sh
case "$1" in
  resolve|ensure) cat "$MOCK_ROOT/registry" ;;
  replace)
    [ "$3" = "$(cat "$MOCK_ROOT/registry")" ] || exit 1
    printf '%s\n' "$*" >> "$MOCK_ROOT/replacements"
    printf 'new-agent\n' > "$MOCK_ROOT/registry"
    printf 'new-agent\n' ;;
  *) exit 5 ;;
esac
MOCK
cat > "$d/bin/antonina" <<'MOCK'
#!/bin/sh
case "$1 $2" in
  'agent status')
    if [ "$4" = real-new ]; then printf '{"state":"idle"}\n'
    else cat "$MOCK_ROOT/$4.json"; fi ;;
  'agent new') printf '%s\n' "$*" > "$MOCK_ROOT/new-agent-args"; printf 'real-new\n' ;;
  'agent run') printf '%s\n' "$*" >> "$MOCK_ROOT/runs" ;;
  *) exit 6 ;;
esac
MOCK
chmod +x "$d/bin/antonina" "$d/town/government/appointments.sh"
cp "$repo/government/INSTITUTIONAL-MANUAL.md" "$d/town/government/INSTITUTIONAL-MANUAL.md"
cp "$repo/government/AGENT-REPORTING-POLICY.md" "$d/town/government/AGENT-REPORTING-POLICY.md"
printf '# Historic Act 14 — Legislative Centre\n' > "$d/town/government/LAWS.md"
printf 'Founder-controlled fixture Constitution\n' > "$d/charter"
export PATH="$d/bin:$PATH" MOCK_ROOT="$d/mock"
cp "$repo/government/AGENT-REPORTING-POLICY.md" "$d/town/government/AGENT-REPORTING-POLICY.md"
cp "$repo/government/git-workflow.py" "$d/town/government/git-workflow.py"
export VICHE_TOWN_ROOT="$d/town" VICHE_SEATS_ROOT="$d/seats" VICHE_STATE_ROOT="$d/state" VICHE_CONSTITUTION="$d/charter"

# No legislative transfer without an actually enacted law record.
if /bin/sh "$repo/government/executive-innovation-cycle.sh" 2>/dev/null; then
  echo 'Executive migration accepted without legal enactment' >&2; exit 1
fi
test ! -e "$MOCK_ROOT/runs"

# A terminal 5xx is recorded in the single-source per-office ledger by the
# office supervisor; terminal continuity by itself does not replace while
# the shared supervisor decision point is not due — a fresh terminal event
# never triggers an immediate new appointment.
cp "$repo/government/office-continuity.sh" "$d/town/government/office-continuity.sh"
. "$repo/government/office-continuity.sh"
oc_record_failure "$d/state/liveness" innovation-centre old-agent run-old \
  transient_backend_server_error "$(date +%s)" "no" "$(date +%s)" \
  "$d/seats/branches/innovation-centre" failed true ""
: > "$MOCK_ROOT/replacements"
if /bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre 2>"$d/fresh-err"; then
  echo 'terminal continuity replaced without the decision point being due' >&2; exit 1
fi
test "$(cat "$MOCK_ROOT/registry")" = old-agent
test "$(wc -l < "$MOCK_ROOT/replacements")" -eq 0
grep -Fq 'not due for replacement' "$d/fresh-err"
# Once the terminal event ages past the decision point cooldown, the office
# is due: a newly dead office earns a NEW reconciliation appointment with
# durable evidence, never a literal replay of the failed native turn. The
# ledger is the single source of terminal events; age the recorded event to
# simulate the passage of time.
awk -v aged="$(( $(date +%s) - 3600 ))" '
  NR == 1 { sub(/^[0-9]+/, aged); print; next }
  { print }
' "$d/state/liveness/failures/events.tsv" > "$d/state/liveness/failures/events.tsv.aged"
mv "$d/state/liveness/failures/events.tsv.aged" "$d/state/liveness/failures/events.tsv"
/bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre
test "$(cat "$MOCK_ROOT/registry")" = new-agent
test "$(wc -l < "$MOCK_ROOT/replacements")" -eq 1
jq -e '.state=="awaiting_reconciliation" and .previous_agent=="old-agent" and .successor_agent=="new-agent" and .old_session_preserved==true' "$d/state/continuity/reconciliation-innovation-centre.json" >/dev/null
# Act 25 continuity evidence must point at the clean Executive worktree, not
# the historical legislative one, while the latter remains intact.
test "$(jq -r '.worktree_head' "$d/state/continuity/reconciliation-innovation-centre.json")" = \
  "$(git -C "$d/seats/branches/innovation-office" rev-parse HEAD)"
test "$(git -C "$d/seats/branches/innovation-centre" rev-parse --verify HEAD)" != \
  "$(git -C "$d/seats/branches/innovation-office" rev-parse HEAD)"
/bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre
test "$(wc -l < "$MOCK_ROOT/replacements")" -eq 1
/bin/sh "$repo/government/terminal-continuity.sh" instruction innovation-centre > "$d/reconciliation-prompt"
grep -Fq 'Do NOT blindly' "$d/reconciliation-prompt"
grep -Fq 'old-agent' "$d/reconciliation-prompt"

# Deterministic cross-branch case survives agent/process restarts.
printf '{"signals":["innovation_stale"],"observed_at":1000}\n' > "$d/state/branches/incident.json"
export VICHE_CASE_NOW=1000
python3 "$repo/government/institutional-cases.py" reconcile > "$d/cases"
jq -e '.open_cases | length==2' "$d/cases" >/dev/null
jq -e '.state=="open" and .owner=="executive"' "$d/state/institutional-cases/continuity_unverified_innovation-centre.json" >/dev/null
jq -e '.state=="open" and .owner=="executive" and .first_seen==1000' "$d/state/institutional-cases/innovation_stale.json" >/dev/null
jq -e '.closure_rule | startswith("closes automatically after")' "$d/state/institutional-cases/innovation_stale.json" >/dev/null
rm "$d/state/branches/incident.json"
VICHE_CASE_NOW=1100 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.state=="open"' "$d/state/institutional-cases/innovation_stale.json" >/dev/null
VICHE_CASE_NOW=1200 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.state=="open" and .clear_observations==2 and (.last_clear_observed_at==1200)' "$d/state/institutional-cases/innovation_stale.json" >/dev/null
jq -e '.state=="open"' "$d/state/institutional-cases/continuity_unverified_innovation-centre.json" >/dev/null
# A matching Judiciary verification clears the underlying signal, but signal
# absence alone must NOT close the case; it stays open for agent-led
# investigation and independent disposition.
printf '{"previous_agent":"old-agent","successor_agent":"new-agent","verified_by":"judiciary","verification_scope":"external_effect_reconciled","evidence_ref":"fixture:independent-reviewed-effects"}\n' > "$d/state/continuity/verified-innovation-centre.json"
VICHE_CASE_NOW=1300 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
VICHE_CASE_NOW=1400 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.state=="open" and .clear_observations==2' "$d/state/institutional-cases/continuity_unverified_innovation-centre.json" >/dev/null

# An existing case must follow a changed owner mapping, not keep the owner
# recorded when it was first created.
printf '{"id":"judiciary_mailbox_pending:1","signal":"judiciary_mailbox_pending","state":"open","first_seen":1,"last_seen":1,"clear_observations":0,"owner":"legislature"}\n' > "$d/state/institutional-cases/judiciary_mailbox_pending.json"
VICHE_CASE_NOW=1500 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.owner=="judiciary" and .state=="open"' "$d/state/institutional-cases/judiciary_mailbox_pending.json" >/dev/null

# A JSON-list evidence file beside case objects must be preserved without
# crashing either reconcile or report.
printf '[{"case":"evidence","note":"list"}]\n' > "$d/state/institutional-cases/addendum-fixture.json"
addendum_sum=$(sha256sum "$d/state/institutional-cases/addendum-fixture.json" | cut -d ' ' -f1)
VICHE_CASE_NOW=1600 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
VICHE_CASE_NOW=1600 python3 "$repo/government/institutional-cases.py" report >/dev/null
test "$(sha256sum "$d/state/institutional-cases/addendum-fixture.json" | cut -d ' ' -f1)" = "$addendum_sum"

# A historical verified_closed label without a case-bound closure artifact
# must remain visible as unresolved rather than silently counting as resolution.
printf '{"id":"legacy_closed:900","signal":"legacy_closed","state":"verified_closed","first_seen":900,"last_seen":900,"verification":"two successive deterministic health checks without signal"}\n' > "$d/state/institutional-cases/legacy_closed.json"
VICHE_CASE_NOW=1700 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.unresolved_without_closure_evidence | map(.id) | index("legacy_closed:900") != null' "$d/state/institutional-cases/index.json" >/dev/null
jq -e '.state=="verified_closed"' "$d/state/institutional-cases/legacy_closed.json" >/dev/null
# A complete Clerk-recorded closure artifact that cites an independent
# Judiciary disposition is accepted; an incomplete or self-declared one is not.
printf '{"id":"legacy_closed_ok:901","signal":"legacy_closed_ok","state":"verified_closed","first_seen":901,"last_seen":901,"closure_evidence":{"closure_eligible":true,"disposition":"confirmed_resolved","verified_by":"judiciary","verifier":"judge-a","evidence_ref":"fixture:independent-review","recorded_by":"clerk"}}\n' > "$d/state/institutional-cases/legacy_closed_ok.json"
printf '{"id":"legacy_closed_bad:902","signal":"legacy_closed_bad","state":"verified_closed","first_seen":902,"last_seen":902,"closure_evidence":{"closure_eligible":true,"disposition":"confirmed_resolved","verified_by":"judiciary","verifier":"judge-b","evidence_ref":"fixture:not-clerk","recorded_by":"executive"}}\n' > "$d/state/institutional-cases/legacy_closed_bad.json"
printf '{"id":"legacy_closed_self:903","signal":"legacy_closed_self","state":"verified_closed","first_seen":903,"last_seen":903,"closure_evidence":{"closure_eligible":true,"disposition":"confirmed_resolved","verified_by":"executive","verifier":"self","evidence_ref":"fixture:self-declared","recorded_by":"clerk"}}\n' > "$d/state/institutional-cases/legacy_closed_self.json"
VICHE_CASE_NOW=1800 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.unresolved_without_closure_evidence | map(.id) | index("legacy_closed_ok:901") == null' "$d/state/institutional-cases/index.json" >/dev/null
jq -e '.unresolved_without_closure_evidence | map(.id) | index("legacy_closed_bad:902") != null' "$d/state/institutional-cases/index.json" >/dev/null
jq -e '.unresolved_without_closure_evidence | map(.id) | index("legacy_closed_self:903") != null' "$d/state/institutional-cases/index.json" >/dev/null
# The command output carries the same unresolved obligations as the index, so
# an empty open_cases list cannot be read as "everything is resolved".
VICHE_CASE_NOW=1800 python3 "$repo/government/institutional-cases.py" report > "$d/report-closures"
jq -e '.open_cases | map(.id) | index("legacy_closed:900") == null' "$d/report-closures" >/dev/null
jq -e '.unresolved_without_closure_evidence | map(.id) | index("legacy_closed:900") != null' "$d/report-closures" >/dev/null
jq -e '.unresolved_without_closure_evidence | map(.id) | index("legacy_closed_ok:901") == null' "$d/report-closures" >/dev/null
jq -e '.unresolved_without_closure_evidence_count == (.unresolved_without_closure_evidence | length)' "$d/report-closures" >/dev/null

# First-ever signals have no prior case to archive; opening them must not crash.
printf '{"signals":["new_case"],"observed_at":1850}\n' > "$d/state/branches/incident.json"
VICHE_CASE_NOW=1850 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.id=="new_case:1850" and .state=="open" and .observations==1' "$d/state/institutional-cases/new_case.json" >/dev/null
rm "$d/state/institutional-cases/new_case.json" "$d/state/branches/incident.json"

# A signal re-firing after a verified close archives the superseded object
# in an individually indexed JSON record, preserving old ID and evidence.
printf '{"id":"refire_case:2000","signal":"refire_case","state":"verified_closed","first_seen":2000,"last_seen":2000,"verified_at":2000,"observations":5,"owner":"judiciary"}\n' > "$d/state/institutional-cases/refire_case.json"
printf '{"signals":["refire_case"],"observed_at":1900}\n' > "$d/state/branches/incident.json"
VICHE_CASE_NOW=1900 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.state=="open" and .id=="refire_case:1900" and .first_seen==1900 and .observations==1 and .clear_observations==0' "$d/state/institutional-cases/refire_case.json" >/dev/null
archived="$d/state/institutional-cases/archive-refire_case-2000.json"
jq -e '.id=="refire_case:2000" and .state=="verified_closed" and .verified_at==2000 and .observations==5 and .archive_reason=="re-fire after close"' "$archived" >/dev/null
# An unsupported historical closure remains an explicit obligation in the index.
jq -e '.unresolved_without_closure_evidence | map(.id) | index("refire_case:2000") != null' "$d/state/institutional-cases/index.json" >/dev/null
# Simulate a crash AFTER archive write but BEFORE swapping the live case.
# Retrying the same old case must reuse the exact archive without corruption.
archive_digest=$(sha256sum "$archived" | cut -d' ' -f1)
printf '{"id":"refire_case:2000","signal":"refire_case","state":"verified_closed","first_seen":2000,"last_seen":2000,"verified_at":2000,"observations":5,"owner":"judiciary"}\n' > "$d/state/institutional-cases/refire_case.json"
VICHE_CASE_NOW=1920 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
test "$(sha256sum "$archived" | cut -d' ' -f1)" = "$archive_digest"
jq -e '.state=="open" and .id=="refire_case:1920"' "$d/state/institutional-cases/refire_case.json" >/dev/null
# Signal absence afterwards must not duplicate the archive: only re-fire archives.
rm "$d/state/branches/incident.json"
VICHE_CASE_NOW=1950 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
test "$(find "$d/state/institutional-cases" -maxdepth 1 -name 'archive-refire_case-*.json' | wc -l)" -eq 1
jq -e '.state=="open" and .clear_observations==1' "$d/state/institutional-cases/refire_case.json" >/dev/null

# Founder directive 2026-11-16: a case whose signal stays clear for the
# configured run of observations closes itself, with a machine closure record.
VICHE_CASE_AUTOCLOSE_CLEAR=3 VICHE_CASE_NOW=1960 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.state=="open" and .clear_observations==2' "$d/state/institutional-cases/refire_case.json" >/dev/null
VICHE_CASE_AUTOCLOSE_CLEAR=3 VICHE_CASE_NOW=1970 python3 "$repo/government/institutional-cases.py" reconcile > "$d/cases-after-close"
jq -e '.state=="auto_closed" and .closed_at==1970 and .clear_observations==3
  and .closure_evidence.disposition=="auto_clear"
  and (.closure_evidence.scope | contains("not a finding"))' "$d/state/institutional-cases/refire_case.json" >/dev/null
jq -e '.open_cases | map(.signal) | index("refire_case") == null' "$d/cases-after-close" >/dev/null
VICHE_CASE_NOW=1975 python3 "$repo/government/institutional-cases.py" report | jq -e '.open_cases | map(.signal) | index("refire_case") == null' >/dev/null
jq -e '(.auto_closed | map(.id) | index("refire_case:1920") != null) and .auto_closed_count >= 1
  and (.active | index("refire_case:1920") == null)
  and (.unresolved_without_closure_evidence | map(.id) | index("refire_case:1920") == null)' \
  "$d/state/institutional-cases/index.json" >/dev/null
# Further clear observations leave a closed case alone.
VICHE_CASE_AUTOCLOSE_CLEAR=3 VICHE_CASE_NOW=1980 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.state=="auto_closed" and .clear_observations==3' "$d/state/institutional-cases/refire_case.json" >/dev/null
# A re-fire after auto-closure archives it and opens a fresh case.
printf '{"signals":["refire_case"],"observed_at":1990}\n' > "$d/state/branches/incident.json"
VICHE_CASE_AUTOCLOSE_CLEAR=3 VICHE_CASE_NOW=1990 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.state=="open" and .id=="refire_case:1990"' "$d/state/institutional-cases/refire_case.json" >/dev/null
jq -e '.state=="auto_closed" and .archive_reason=="re-fire after close"' "$d/state/institutional-cases/archive-refire_case-1920.json" >/dev/null
# A still-firing case never auto-closes, however low the threshold.
for n in 1 2 3; do VICHE_CASE_AUTOCLOSE_CLEAR=1 VICHE_CASE_NOW=$((1990 + n)) python3 "$repo/government/institutional-cases.py" reconcile >/dev/null; done
jq -e '.state=="open" and .clear_observations==0 and .observations==4' "$d/state/institutional-cases/refire_case.json" >/dev/null
rm "$d/state/branches/incident.json"
# Zero disables automatic closure entirely.
for n in 1 2 3 4; do VICHE_CASE_AUTOCLOSE_CLEAR=0 VICHE_CASE_NOW=$((2000 + n)) python3 "$repo/government/institutional-cases.py" reconcile >/dev/null; done
jq -e '.state=="open" and .clear_observations==4' "$d/state/institutional-cases/refire_case.json" >/dev/null

# After a real enactment, new Executive work has a clean worktree, separate
# from the historical legislative one. Mock only the dispatcher prerequisites.
git -C "$d/town" init -q
git -C "$d/town" -c user.name=fixture -c user.email=fixture@example.com commit --allow-empty -qm baseline
printf '## Act 23 — Executive Innovation Office Act (enacted 2026-10-25 by recorded vote)\n' > "$d/town/government/LAWS.md"
printf '#!/bin/sh\nexit 0\n' > "$d/town/government/branch-bootstrap.sh"
chmod +x "$d/town/government/branch-bootstrap.sh"
cp "$repo/government/institutional-cases.py" "$d/town/government/institutional-cases.py"
cp "$repo/government/terminal-continuity.sh" "$d/town/government/terminal-continuity.sh"
/bin/sh "$repo/government/executive-innovation-cycle.sh"
jq -e '.executive_office==true and .legislative_branch==false and .controlled_by=="executive" and .voting_seat==false' "$d/state/executive/innovation-office/health.json" >/dev/null
grep -Fq 'EXECUTIVE INNOVATION OFFICE' "$MOCK_ROOT/runs"
grep -Fq 'Do not stop with a status memo' "$MOCK_ROOT/runs"
grep -Fq "$d/seats/branches/innovation-office" "$MOCK_ROOT/runs"
test -e "$d/seats/branches/innovation-office/.git"
# The historical Centre retains its own separate repository and evidence.
git -C "$d/seats/branches/innovation-centre" rev-parse --verify HEAD >/dev/null
! grep -Fq 'permanent LEGISLATIVE' "$MOCK_ROOT/runs"
# Exercise the real appointment path, not the fixture stub: Act 25's stable
# key must create the disposable agent in the clean office worktree.
mkdir -p "$d/real/town/government" "$d/real/seats/branches/innovation-office" "$d/real/state"
printf 'c1a00001\tClerk\tintake\n' > "$d/real/town/government/seats.tsv"
printf '## Act 25 — Executive Innovation Office Act (enacted 2026-11-08T12:15:51Z by recorded vote)\n' > "$d/real/town/government/LAWS.md"
git -C "$d/real/seats/branches/innovation-office" init -q
git -C "$d/real/seats/branches/innovation-office" -c user.name=fixture -c user.email=fixture@example.com commit --allow-empty -qm office
VICHE_TOWN_ROOT="$d/real/town" VICHE_SEATS_ROOT="$d/real/seats" VICHE_STATE_ROOT="$d/real/state" \
  PATH="$d/bin:$PATH" /bin/sh "$repo/government/appointments.sh" ensure innovation-centre >/dev/null
grep -Fq 'innovation-office' "$MOCK_ROOT/new-agent-args"
! grep -Fq 'innovation-centre' "$MOCK_ROOT/new-agent-args"
echo 'Institutional continuity + executive innovation gate smoke passed'


# Git-only case recovery: closed history, unsubstantiated closure and an open
# obligation survive without an observation index. No restored case is allowed
# to auto-close merely because the new host has not produced observations.
rt="$d/recovery-town"
rs="$d/recovery-state"
mkdir -p "$rt/records/oversight" "$rt/government" "$d/case-capture/institutional-cases"
git -C "$rt" init -q
python3 - "$d/case-capture/institutional-cases" <<'PYCASE'
import json,sys
from pathlib import Path
folder=Path(sys.argv[1])
for signal,state in (("old_open","open"),("unsubstantiated","verified_closed")):
 row={"signal":signal,"id":signal+":100","first_seen":100,"last_seen":100,
      "observations":2,"clear_observations":19,"state":state,"owner":"executive",
      "private_note":"must not publish this unrelated text"}
 (folder/(signal+".json")).write_text(json.dumps(row))
PYCASE
VICHE_STATE_ROOT="$d/case-capture" python3 "$repo/government/institutional-cases.py" checkpoint > "$rt/records/oversight/cases.json"
! grep -q 'private_note' "$rt/records/oversight/cases.json"
git -C "$rt" add .
git -C "$rt" -c user.name=Fixture -c user.email=fixture@example.invalid commit -qm checkpoint
VICHE_TOWN_ROOT="$rt" VICHE_STATE_ROOT="$rs" python3 "$repo/government/institutional-cases.py" report > "$d/restore-result"
jq -e '.recovery_review_required and (.open_cases|length)==1 and .unresolved_without_closure_evidence_count==1' "$d/restore-result" >/dev/null
test ! -e "$rs/institutional-cases/index.json"
test "$(jq -r .clear_observations "$rs/institutional-cases/old_open.json")" -eq 0
VICHE_TOWN_ROOT="$rt" VICHE_STATE_ROOT="$rs" VICHE_CASE_AUTOCLOSE_CLEAR=1 VICHE_CASE_NOW=200 python3 "$repo/government/institutional-cases.py" reconcile > "$d/restored-reconcile"
jq -e '.recovery_review_required and (.open_cases|length)==1' "$d/restored-reconcile" >/dev/null
if VICHE_TOWN_ROOT="$rt" VICHE_STATE_ROOT="$rs" python3 "$repo/government/institutional-cases.py" checkpoint >/dev/null 2>&1; then
 echo 'recovered incomplete floor was republished as complete' >&2; exit 1
fi
printf '\n' >> "$rt/records/oversight/cases.json"
if VICHE_TOWN_ROOT="$rt" VICHE_STATE_ROOT="$d/tampered-state" python3 "$repo/government/institutional-cases.py" report >/dev/null 2>&1; then
 echo 'uncommitted case checkpoint accepted' >&2; exit 1
fi
echo 'Institutional case checkpoint: no replay, no auto-closure from absent sensors, exact committed input'
    )
    ;;
  intake-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic regression: busy clerk must receive Founder messages despite sitting skip.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' 0
mkdir -p "$d/bin" "$d/town/government" "$d/state" "$d/seats/c1a00001" "$d/charter" "$d/mock"
printf 'c1a00001\tClerk\tFounder intake\n' > "$d/town/government/seats.tsv"
printf 'Protected constitution fixture\n' > "$d/charter/CONSTITUTION.md"
printf 'Report material blockers to the Judiciary mailbox.\n' > "$d/town/government/AGENT-REPORTING-POLICY.md"
cat > "$d/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
'board show')
  while [ "$#" -gt 0 ]; do
    case "$1" in --page) page=$2; shift 2;; *) shift;; esac
  done
  jq -c --argjson page "$page" '{messages:(.messages | (length) as $n | .[([0,$n-$page*50]|max):($n-($page-1)*50)])}' "$MOCK_DIR/comments"
  ;;
'board feed')
  if [ ! -s "$MOCK_DIR/feed" ]; then
    echo '{"entries":[]}'
  else
    page=1
    limit=100
    while [ "$#" -gt 0 ]; do
      case "$1" in --page) page=$2; shift 2;; --limit) limit=$2; shift 2;; *) shift;; esac
    done
    jq -c --argjson start "$(((page-1)*limit))" --argjson end "$((page*limit))" \
      '{entries:(.entries[$start:$end])}' "$MOCK_DIR/feed"
  fi
  ;;
'agent status')
  printf '{"state":"%s"}\n' "$(cat "$MOCK_DIR/status")"
  ;;
'agent run')
  if [ "${MOCK_FAIL:-0}" = 1 ]; then exit 9; fi
  printf '%s\n' "$*" >> "$MOCK_DIR/prompts"
  while [ "$#" -gt 0 ]; do
    if [ "$1" = --prompt ]; then
      shift
      printf '%s\n' "$1" > "$MOCK_DIR/last-prompt"
      break
    fi
    shift
  done
  printf '1\n' >> "$MOCK_DIR/calls"
  ;;
*) echo "Unexpected mock Antonina call: $*" >&2; exit 9;;
esac
MOCK
chmod +x "$d/bin/antonina"
cat > "$d/mock/comments" <<'JSON'
{"messages":[{"id":"a","author":"other","createdAt":"2026-10-14T01:00:00Z","body":"ignore"},{"id":"b","author":"Vitalik","createdAt":"2026-10-14T02:00:00Z","body":"Issue #298 Janitor Office"}]}
JSON
printf 'running\n' > "$d/mock/status"
PATH="$d/bin:$PATH"
MOCK_DIR="$d/mock"
VICHE_TOWNHALL_ID=302
mkdir -p "$d/town/government"
cp "$repo/tests/appointment-id-stub.sh" "$d/town/government/appointments.sh"
VICHE_TOWN_ROOT="$d/town"
VICHE_SEATS_ROOT="$d/seats"
VICHE_STATE_ROOT="$d/state"
VICHE_CONSTITUTION_DIR="$d/charter"
export PATH MOCK_DIR VICHE_TOWNHALL_ID VICHE_TOWN_ROOT VICHE_SEATS_ROOT VICHE_STATE_ROOT VICHE_CONSTITUTION_DIR
/bin/sh "$repo/government/founder-intake.sh"
[ "$(wc -l < "$d/mock/calls")" -eq 1 ]
grep -q -- '--steer' "$d/mock/prompts"
grep -Fq "current $d/town/AGENTS.md and $d/town/government/LAWS.md" "$d/mock/last-prompt"
grep -Fq 'initiate or delegate productive work only for issues explicitly assigned to billy-dev through the Antonina execution-target/dispatch surface' "$d/mock/last-prompt"
grep -Fq 'an issue title alone is not an assignment' "$d/mock/last-prompt"
grep -Fq 'Preserve existing in-flight work and handoffs' "$d/mock/last-prompt"
grep -Fq 'Antonina controls provider and model selection' "$d/mock/last-prompt"
if grep -Fq 'Viche+Kawun exclusive scope' "$d/mock/last-prompt" ||
   grep -Fq 'free model' "$d/mock/last-prompt" ||
   grep -Fq 'model pin' "$d/mock/last-prompt"; then
  echo 'Stale project or model restriction remains in Founder-intake prompt' >&2; exit 1
fi
[ "$(find "$d/state/founder-inbox/ack" -type f | wc -l)" -eq 0 ]
[ "$(find "$d/state/founder-inbox/sent" -name '*.json' | wc -l)" -eq 1 ]
/bin/sh "$repo/government/founder-intake.sh"
[ "$(wc -l < "$d/mock/calls")" -eq 1 ]
# Failed backend retains durable pending queue; an idle clerk can be restarted.
cat > "$d/mock/comments" <<'JSON'
{"messages":[{"id":"a","author":"other","createdAt":"2026-10-14T01:00:00Z","body":"ignore"},{"id":"b","author":"Vitalik","createdAt":"2026-10-14T02:00:00Z","body":"first"},{"id":"c","author":"Vitalik","createdAt":"2026-10-14T03:00:00Z","body":"second"}]}
JSON
if MOCK_FAIL=1 /bin/sh "$repo/government/founder-intake.sh" >/dev/null 2>&1; then
  echo 'Expected backend failure' >&2; exit 1
fi
[ "$(find "$d/state/founder-inbox/pending" -name '*.json' | wc -l)" -eq 1 ]
printf '0\n' > "$d/state/founder-inbox/next-dispatch"
printf 'failed\n' > "$d/mock/status"
/bin/sh "$repo/government/founder-intake.sh"
[ "$(wc -l < "$d/mock/calls")" -eq 2 ]
if tail -n 1 "$d/mock/prompts" | grep -q -- '--steer'; then exit 1; fi
# Pagination regression: 55 comments must retrieve a Founder message on page 2.
jq -n '{messages:[range(0;55)|{id:(.|tostring),author:(if .==3 then "Vitalik" else "other" end),createdAt:"2026-10-14T04:00:00Z",body:"paginated instruction"}]}' > "$d/mock/comments"
/bin/sh "$repo/government/founder-intake.sh"
[ "$(wc -l < "$d/mock/calls")" -eq 3 ]
[ "$(find "$d/state/founder-inbox/sent" -name '*.json' | wc -l)" -eq 3 ]
# A previously sent event without a receipt is requeued after ten minutes.
oldfile=$(find "$d/state/founder-inbox/sent" -name '*.json' | head -n 1)
touch -d '11 minutes ago' "$oldfile"
/bin/sh "$repo/government/founder-intake.sh"
[ "$(wc -l < "$d/mock/calls")" -eq 4 ]
# Feed cursors are opaque event identities, not necessarily numeric positions.
# The saved anchor can be on a later page; process every newer item exactly once.
jq -n '{entries:[range(0;502)|
  {id:("sha256:message-"+(.|tostring)),position:(1000-.),
   author:(if .==0 then "Vitalik" else "other" end),
   issueNumber:"303",at:"2026-10-15T01:00:00Z",body:"new instruction"}]}' > "$d/mock/feed"
printf '%s\n' 'sha256:message-501' > "$d/state/founder-inbox/feed-cursor"
/bin/sh "$repo/government/founder-intake.sh"
[ "$(cat "$d/state/founder-inbox/feed-cursor")" = 'sha256:message-0' ]
[ "$(wc -l < "$d/mock/calls")" -eq 5 ]
# A non-Founder opaque anchor must stop the scan even if a Founder message
# appears later on the same page. No old message may enter the queue.
jq -n '{entries:[
  {id:"new-other",position:1002,author:"other",issueNumber:"303"},
  {id:"sha256:message-0",position:1000,author:"other",issueNumber:"303"},
  {id:"older-founder",position:999,author:"Vitalik",issueNumber:"303",body:"must not dispatch"}]}' > "$d/mock/feed"
/bin/sh "$repo/government/founder-intake.sh"
[ "$(cat "$d/state/founder-inbox/feed-cursor")" = 'new-other' ]
[ "$(wc -l < "$d/mock/calls")" -eq 5 ]
# Preserve the legacy numeric cursor boundary, including non-Founder entries.
printf '%s\n' '1000' > "$d/state/founder-inbox/feed-cursor"
/bin/sh "$repo/government/founder-intake.sh"
[ "$(cat "$d/state/founder-inbox/feed-cursor")" = 'new-other' ]
[ "$(wc -l < "$d/mock/calls")" -eq 5 ]
# Keep the current anchor present for the repeated-observation regression.

/bin/sh "$repo/government/founder-intake.sh"
[ "$(wc -l < "$d/mock/calls")" -eq 5 ]
# An unknown prior anchor must never be silently skipped during a cutover.
printf '%s\n' 'sha256:missing-event' > "$d/state/founder-inbox/feed-cursor"
if /bin/sh "$repo/government/founder-intake.sh" >/dev/null 2>&1; then
  echo 'Missing founder feed anchor was incorrectly accepted' >&2; exit 1
fi
[ "$(cat "$d/state/founder-inbox/feed-cursor")" = 'sha256:missing-event' ]
# A complete checkpoint restores only exact matching acknowledgments; an
# unresolved legacy receipt must never become an acknowledgment on recovery.
mkdir -p "$d/town/records/founder-intake" "$d/snapshot/pending" "$d/snapshot/sent" "$d/snapshot/ack"
cp "$repo/government/founder-incidents.py" "$d/town/government/"
python3 - "$d/snapshot" "$d/mock" <<'PYFIX'
import hashlib,json,sys
from pathlib import Path
q,mock=map(Path,sys.argv[1:])
town="sha256:"+"A"*43; feed="sha256:"+"B"*43
for k,v in (("town-cursor",town),("feed-cursor",feed)):
 (q/k).write_text(v+"\n")
known="known-founder-event"
key=hashlib.sha256(known.encode()).hexdigest()
bad="f"*64
for k,event in ((key,known),(bad,"old-inconsistent-id")):
 (q/"sent"/(k+".json")).write_text(json.dumps({"id":event,"author":"Vitalik","body":"private fixture body"}))
 (q/"ack"/k).touch()
(mock/"comments").write_text(json.dumps({"messages":[{"id":town,"author":"other"},{"id":"new-founder","author":"Vitalik","body":"new instruction"}]}))
(mock/"feed").write_text(json.dumps({"entries":[{"id":feed,"author":"other","position":1}]}))
PYFIX
tool="$d/town/government/founder-incidents.py"
cpfile="$d/town/records/founder-intake/checkpoint.json"
if python3 "$tool" checkpoint-intake --inbox "$d/snapshot" > /dev/null 2>&1; then
  echo 'FAIL: strict checkpoint accepted mismatched event ID' >&2; exit 1
fi
python3 "$tool" checkpoint-intake --floor --inbox "$d/snapshot" > "$cpfile"
jq -e '(.acknowledged|length)==1 and (.unverified|length)==1' "$cpfile" >/dev/null
! grep -q 'private fixture body' "$cpfile"
VICHE_STATE_ROOT="$d/recovered"; export VICHE_STATE_ROOT
if /bin/sh "$repo/government/founder-intake.sh" >/dev/null 2>&1; then
  echo 'FAIL: recovery with unresolved receipt and newer event did not block' >&2; exit 1
fi
q="$VICHE_STATE_ROOT/founder-inbox"
[ "$(find "$q/ack" -type f | wc -l)" -eq 1 ]
[ "$(find "$q/pending" -name '*.json' | wc -l)" -eq 1 ]
[ -f "$q/recovery-review-required" ]
[ -f "$q/recovery-unverified.json" ]
[ "$(wc -l < "$d/mock/calls")" -eq 5 ]
if python3 "$tool" restore-intake "$cpfile" --inbox "$q" >/dev/null 2>&1; then
  echo 'FAIL: restore replaced existing local state' >&2; exit 1
fi
# A settled checkpoint with both anchors still present and no newer Founder
# event can resume without a needless operator hold.
jq '.unverified=[]' "$cpfile" > "$d/settled"
mv "$d/settled" "$cpfile"
jq '.messages=[.messages[0]]' "$d/mock/comments" > "$d/settled"
mv "$d/settled" "$d/mock/comments"
VICHE_STATE_ROOT="$d/settled-state"; export VICHE_STATE_ROOT
/bin/sh "$repo/government/founder-intake.sh"
[ ! -e "$VICHE_STATE_ROOT/founder-inbox/recovery-review-required" ]
[ "$(wc -l < "$d/mock/calls")" -eq 5 ]
echo 'Founder intake checkpoint recovery: exact receipts, unknown quarantine, no replay, no overwrite'
echo 'Viche Founder intake smoke passed'
    )
    ;;
  office-failure-recorder-integration-smoke.sh)
    shift
    (
#!/bin/sh
# Real integration path for Act 19 §3: the office supervisor (branch-bootstrap)
# records every terminal appointment event in the single-source per-office
# ledger (with retry-safe and durable evidence); the shared supervisor decision
# point (oc_supervisor_replacement_due) gates every new appointment;
# terminal-continuity and sitting consult the same decision point.
#
# Property under test: a failed/stopped/killed appointment by itself causes NO
# new Antonina ID and NO registry overwrite. Replacements happen only when the
# decision point is due: the Act 19 §3.1 threshold, or the aged
# terminal-continuity reconcile boundary.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM

mkdir -p "$d/bin" \
         "$d/town/government" \
         "$d/seats/branches/executive" "$d/seats/branches/judiciary" \
         "$d/seats/branches/economy" "$d/seats/branches/innovation-centre" \
         "$d/state" "$d/mock"
printf 'c1a00001\tClerk\tintake\n' > "$d/town/government/seats.tsv"
for f in appointments.sh branch-bootstrap.sh office-continuity.sh \
         terminal-continuity.sh terminal-appointment-evidence.sh sitting.sh \
         AGENT-REPORTING-POLICY.md; do
    cp "$repo/government/$f" "$d/town/government/$f"
done
for branch in executive judiciary economy innovation-centre; do
    git -C "$d/seats/branches/$branch" init -q
    git -C "$d/seats/branches/$branch" -c user.name=fixture -c user.email=fixture@example.com \
        commit --allow-empty -qm "$branch-baseline"
done

cat > "$d/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
  'agent status')
    id=$4
    [ -s "$MOCK_ROOT/$id.json" ] || exit 3
    cat "$MOCK_ROOT/$id.json" ;;
  'agent new')
    n=0; [ ! -s "$MOCK_ROOT/next" ] || n=$(cat "$MOCK_ROOT/next")
    n=$((n+1)); printf '%s\n' "$n" > "$MOCK_ROOT/next"
    id="id-$n"
    printf '{"state":"idle","model":null,"variant":null}\n' > "$MOCK_ROOT/$id.json"
    printf '%s\n' "$id" ;;
  'agent log')
    printf 'captured log\n' ;;
  'agent stop')
    id=$4
    jq '.state="stopped"' "$MOCK_ROOT/$id.json" > "$MOCK_ROOT/$id.next"
    mv "$MOCK_ROOT/$id.next" "$MOCK_ROOT/$id.json" ;;
  'board list') printf '[]\n' ;;
  'board show') printf '{"body":"","messages":[]}\n' ;;
  *) echo "unexpected Antonina call: $*" >&2; exit 9 ;;
esac
MOCK
chmod +x "$d/bin/antonina"
export PATH="$d/bin:$PATH" MOCK_ROOT="$d/mock" \
       VICHE_TOWN_ROOT="$d/town" VICHE_SEATS_ROOT="$d/seats" VICHE_STATE_ROOT="$d/state"

# Real scripts under test, sourced from the fixture town.
. "$d/town/government/office-continuity.sh"
mkdir -p "$VICHE_STATE_ROOT/appointments"
liv=$VICHE_STATE_ROOT/liveness
registry=$VICHE_STATE_ROOT/appointments/appointments.tsv
ledger=$liv/failures/events.tsv

# $1 state, $2 finished_at, $3 invocation, $4 classification,
# $5 transient, $6 automatic_retry_safe, $7 agent id
set_status() {
  printf '{"state":"%s","alive":false,"active_runner":false,"model":null,"variant":"low","finished_at":"%s","invocation_id":"%s","backend_error":{"classification":"%s","transient":%s,"automatic_retry_safe":%s}}\n' \
    "$1" "$2" "$3" "$4" "$5" "$6" > "$MOCK_ROOT/$7.json"
}
run_branch() { /bin/sh "$VICHE_TOWN_ROOT/government/branch-bootstrap.sh" "$1"; }
registry_row() { awk -F '\t' -v k="$1" '$1==k {print $2}' "$registry"; }
ledger_rows_for() { awk -F '\t' -v k="$1" '$2==k {n++} END {print n+0}' "$ledger"; }

# --- Part 1: the office supervisor path (branch-bootstrap) ------------------
printf '{"state":"idle","model":null,"variant":"low"}\n' > "$MOCK_ROOT/executive-agent.json"
printf 'executive\texecutive-agent\n' > "$registry"
base=$(date +%s)

# A: a single transient failure enters the ledger; no new appointment.
set_status failed "$((base+1))" run-a1 upstream_endpoint_unavailable true true executive-agent
run_branch executive
test "$(registry_row executive)" = executive-agent
test "$(ledger_rows_for executive)" -eq 1
test "$(awk -F '\t' -v k=executive '$2==k && $8=="failed" {n++} END {print n+0}' "$ledger")" -eq 1
test "$(awk -F '\t' -v k=executive '$2==k && $6=="yes" {n++} END {print n+0}' "$ledger")" -eq 1
test "$(awk -F '\t' -v k=executive '$2==k && $9=="true" {n++} END {print n+0}' "$ledger")" -eq 1
test -s "$VICHE_STATE_ROOT/appointments/terminal-evidence/executive-agent"
# A fresh terminal event is NOT an immediate replacement.
if oc_supervisor_replacement_due "$liv" executive "$(date +%s)" failed; then
  echo 'decision point fired on a fresh terminal event' >&2; exit 1
fi

# B: a second distinct transient failure is still below the threshold.
set_status failed "$((base+2))" run-a2 upstream_endpoint_unavailable true true executive-agent
run_branch executive
test "$(registry_row executive)" = executive-agent
test "$(ledger_rows_for executive)" -eq 2
if oc_supervisor_replacement_due "$liv" executive "$(date +%s)" failed; then
  echo 'decision point fired below the Act 19 threshold' >&2; exit 1
fi

# C: the third distinct transient failure inside the window reaches the
# Act 19 §3.1 threshold: branch-bootstrap performs exactly one replacement.
set_status failed "$((base+3))" run-a3 upstream_endpoint_unavailable true true executive-agent
run_branch executive
new_exec_id=$(/bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" resolve executive)
test "$new_exec_id" != executive-agent
test "$(registry_row executive)" = "$new_exec_id"
test "$(wc -l < "$VICHE_STATE_ROOT/liveness/recoveries.log")" -eq 1

# C2: a permanent (non-transient) failure records the same complete row shape.
# Regression: a stray "$tflag" before "$now" shifted now into the workdir
# column (so the head column became "-") and pushed terminal_state, the
# transient flag and the evidence path one column too far right.
exec_head=$(git -C "$d/seats/branches/executive" rev-parse HEAD)
set_status failed "$((base+4))" run-a4 auth_invalid false false "$new_exec_id"
run_branch executive
permanent_row=$(awk -F '\t' -v k=executive '$2==k && $5=="auth_invalid"' "$ledger")
test -n "$permanent_row"
test "$(printf '%s\n' "$permanent_row" | awk -F '\t' '{print $7}')" = "$exec_head"
test "$(printf '%s\n' "$permanent_row" | awk -F '\t' '{print $8}')" = failed
test "$(printf '%s\n' "$permanent_row" | awk -F '\t' '{print $9}')" = false
test "$(printf '%s\n' "$permanent_row" | awk -F '\t' '{print $10}')" = "$(oc_terminal_evidence_path "$new_exec_id")"

# --- Part 2: the terminal-continuity decision-point path -------------------
# D: a freshly dead office below threshold — terminal continuity defers.
judge_id=$(/bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" ensure judiciary)
set_status failed "$(date +%s)" run-judge-fresh upstream_endpoint_unavailable true true "$judge_id"
run_branch judiciary
test "$(registry_row judiciary)" = "$judge_id"
if oc_supervisor_replacement_due "$liv" judiciary "$(date +%s)" failed; then
  echo 'decision point fired on a fresh terminal event (judiciary)' >&2; exit 1
fi

# E: an aged terminal event — the decision point is due: terminal continuity
# replaces the dead appointment with a new reconcilatory one.
econ_id=$(/bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" ensure economy)
set_status failed "$(( $(date +%s) - 3600 ))" run-econ-death upstream_endpoint_unavailable true true "$econ_id"
run_branch economy
econ_id_after=$(registry_row economy)
test "$econ_id_after" != "$econ_id"
jq -e '.state=="awaiting_reconciliation" and .previous_agent=="'"$econ_id"'"' \
  "$d/state/continuity/reconciliation-economy.json" >/dev/null
test -s "$d/state/liveness/last-reset-economy"

# --- Part 3: sitting consults the same decision point -----------------------
# F: sitting on a fresh death defers (no immediate new appointment).
innov_id=$(/bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" ensure innovation-centre)
set_status failed "$(date +%s)" run-inv-0 upstream_endpoint_unavailable true true "$innov_id"
oc_record_failure "$liv" innovation-centre "$innov_id" run-inv-0 upstream_endpoint_unavailable "$(date +%s)" yes "$(date +%s)" "$d/seats/branches/innovation-centre" failed true "$(oc_terminal_evidence_path "$innov_id")"
/bin/sh "$VICHE_TOWN_ROOT/government/sitting.sh" innovation-centre
test "$(registry_row innovation-centre)" = "$innov_id"
if oc_supervisor_replacement_due "$liv" innovation-centre "$(date +%s)" failed; then
  echo 'decision point fired on a fresh terminal event (innovation-centre)' >&2; exit 1
fi

# F2: the §3.1 threshold is reached — sitting replaces through the shared
# decision point and re-resolves the seat before returning.
oc_record_failure "$liv" innovation-centre "$innov_id" run-inv-1 upstream_endpoint_unavailable "$(date +%s)" yes "$(date +%s)" "$d/seats/branches/innovation-centre" failed true "$(oc_terminal_evidence_path "$innov_id")"
oc_record_failure "$liv" innovation-centre "$innov_id" run-inv-2 upstream_endpoint_unavailable "$(date +%s)" yes "$(date +%s)" "$d/seats/branches/innovation-centre" failed true "$(oc_terminal_evidence_path "$innov_id")"
set_status failed "$(date +%s)" run-inv-2 upstream_endpoint_unavailable true true "$innov_id"
/bin/sh "$VICHE_TOWN_ROOT/government/sitting.sh" innovation-centre
innov_id_after=$(registry_row innovation-centre)
test "$innov_id_after" != "$innov_id"
jq -e '.state=="awaiting_reconciliation" and .previous_agent=="'"$innov_id"'"' \
  "$d/state/continuity/reconciliation-innovation-centre.json" >/dev/null

echo 'Office failure-recorder real-integration smoke passed'
    )
    ;;
  oversight-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic test of independent, clocked failure detection and auditor dispatch.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/bin" "$scratch/town/government" "$scratch/town/records" "$scratch/state" "$scratch/seats/branches/judiciary"
printf 'authoritative fixture\n' > "$scratch/charter"
: > "$scratch/town/records/SUMMONED.txt"
cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
"board comment")
    printf "posted\\n" >> "$NOTICES"
    ;;
"board list")
    printf '%s\n' "$MOCK_BOARD"
    ;;
"agent status")
    case "$*" in
        *c1e00008*) printf '{"state":"%s","model":"%s","variant":"%s"}\n' "$AUDIT_STATE" "$MODEL" "$VARIANT";;
        *) printf '{"state":"%s","last_activity_at":%s,"backend_error":{"classification":"%s"}}\n' "$EXEC_STATE" "$LAST" "$ERROR";;
    esac
    ;;
"agent run")
    case "$*" in
        *"authoritative fixture"*) printf 'audit-dispatch\n' >> "$DISPATCHES";;
        *) exit 70;;
    esac
    ;;
*) exit 90 ;;
esac
MOCK
chmod +x "$scratch/bin/antonina"
PATH=$scratch/bin:$PATH
mkdir -p "$scratch/town/government"
cp "$repo/tests/appointment-id-stub.sh" "$scratch/town/government/appointments.sh"
cp "$repo/government/AGENT-REPORTING-POLICY.md" "$scratch/town/government/AGENT-REPORTING-POLICY.md"
cp "$repo/government/git-workflow.py" "$scratch/town/government/git-workflow.py"
cp "$repo/government/agent-state.sh" "$scratch/town/government/agent-state.sh"
VICHE_TOWN_ROOT=$scratch/town
VICHE_SEATS_ROOT=$scratch/seats
VICHE_STATE_ROOT=$scratch/state
VICHE_CONSTITUTION=$scratch/charter
VICHE_OVERSIGHT_REPO=$scratch/unavailable-kawun
VICHE_OVERSIGHT_NOW=20000
VICHE_OVERSIGHT_ISSUE_PATTERN=Kawun
VICHE_OVERSIGHT_ISSUE_PATTERN=Kawun
MOCK_BOARD='[{"number":152,"title":"Kawun: audit secrets"},{"number":43,"title":"Unrelated project"}]'
EXEC_STATE=failed
ERROR=upstream_endpoint_unavailable
LAST=19500
AUDIT_STATE=idle
MODEL=test-provider/example
VARIANT=low
DISPATCHES=$scratch/dispatches
NOTICES=$scratch/notices
VICHE_TOWNHALL_ID=302
export PATH VICHE_TOWN_ROOT VICHE_SEATS_ROOT VICHE_STATE_ROOT VICHE_CONSTITUTION
export VICHE_OVERSIGHT_REPO VICHE_OVERSIGHT_ISSUE_PATTERN VICHE_OVERSIGHT_NOW MOCK_BOARD EXEC_STATE ERROR LAST
VICHE_AUDIT_SELECTION=0
VICHE_AUDIT_CHECKS=0
export AUDIT_STATE MODEL VARIANT DISPATCHES NOTICES VICHE_TOWNHALL_ID VICHE_AUDIT_SELECTION VICHE_AUDIT_CHECKS
/bin/sh "$repo/government/oversight-watch.sh"
incident=$scratch/state/oversight/incident.json
jq -e '.first_seen == 20000 and (.signals | index("executive_failed")) and .open_assigned_issues_first_page == 1' "$incident" >/dev/null
/bin/sh "$repo/government/audit-cycle.sh"
[ "$(wc -l < "$DISPATCHES")" -eq 1 ]
/bin/sh "$repo/government/audit-cycle.sh"
[ "$(wc -l < "$DISPATCHES")" -eq 1 ]

VICHE_OVERSIGHT_NOW=28001
export VICHE_OVERSIGHT_NOW
/bin/sh "$repo/government/oversight-watch.sh"
jq -e '.parliamentary_response_overdue == true and .parliamentary_hearing_recorded == false and .first_seen == 20000' "$incident" >/dev/null
[ "$(wc -l < "$NOTICES")" -eq 1 ]
/bin/sh "$repo/government/oversight-watch.sh"
[ "$(wc -l < "$NOTICES")" -eq 1 ]

printf '%s\n' '{"incident_id":20000,"evidence_ref":"https://example.com/hearing"}' > "$scratch/state/oversight/hearings/20000.json"
/bin/sh "$repo/government/oversight-watch.sh"
jq -e '.parliamentary_response_overdue == false and .parliamentary_hearing_recorded == true' "$incident" >/dev/null
printf '%s\n' c1a00008 > "$scratch/town/records/SUMMONED.txt"
/bin/sh "$repo/government/audit-cycle.sh"
[ "$(wc -l < "$DISPATCHES")" -eq 2 ]

: > "$scratch/town/records/SUMMONED.txt"
MODEL=other-provider/other-model
export MODEL
/bin/sh "$repo/government/audit-cycle.sh"
[ "$(wc -l < "$DISPATCHES")" -eq 2 ]
MODEL=test-provider/example
EXEC_STATE=idle
MOCK_BOARD='[]'
export MODEL EXEC_STATE MOCK_BOARD
/bin/sh "$repo/government/oversight-watch.sh"
[ ! -e "$incident" ]
[ -s "$scratch/state/oversight/history.jsonl" ]
echo 'Independent oversight smoke checks passed'
    )
    ;;
  terminal-continuity-o1-smoke.sh)
    shift
    (
#!/bin/sh
# O1: stopped/killed appointments must never auto-renew. A null intent does
# NOT prove accidental termination (an out-of-band human SIGTERM looks
# identical), so ambiguous terminal states record a durable hold for
# agent-led Executive investigation instead of blindly replacing. Only a
# positively dead failed backend turn keeps the automatic reconciliatory
# appointment; explicit stop intent and live runners must never respawn.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/bin" "$d/town/government" "$d/seats/branches/innovation-centre" "$d/seats/branches/innovation-office" "$d/seats/c1a00001" "$d/state" "$d/mock"
git -C "$d/seats/branches/innovation-centre" init -q
git -C "$d/seats/branches/innovation-centre" -c user.name=fixture -c user.email=fixture@example.com commit --allow-empty -qm baseline
git -C "$d/seats/branches/innovation-office" init -q
git -C "$d/seats/branches/innovation-office" -c user.name=fixture -c user.email=fixture@example.com commit --allow-empty -qm office
git -C "$d/seats/c1a00001" init -q
git -C "$d/seats/c1a00001" -c user.name=fixture -c user.email=fixture@example.com commit --allow-empty -qm clerk
printf 'c1a00001\tClerk\tintake\n' > "$d/town/government/seats.tsv"
cat > "$d/town/government/appointments.sh" <<'MOCK'
#!/bin/sh
case "$1" in
  resolve|ensure) cat "$MOCK_ROOT/registry" ;;
  replace)
    [ "$3" = "$(cat "$MOCK_ROOT/registry")" ] || exit 1
    printf '%s\n' "$*" >> "$MOCK_ROOT/replacements"
    printf 'new-agent\n' > "$MOCK_ROOT/registry"
    printf 'new-agent\n' ;;
  *) exit 5 ;;
esac
MOCK
cat > "$d/bin/antonina" <<'MOCK'
#!/bin/sh
case "$1 $2" in
  'agent status') cat "$MOCK_ROOT/$4.json" ;;
  'agent log') echo "mock log" ;;
  *) exit 6 ;;
esac
MOCK
chmod +x "$d/bin/antonina" "$d/town/government/appointments.sh"
cp "$repo/government/terminal-continuity.sh" "$d/town/government/terminal-continuity.sh"
export PATH="$d/bin:$PATH" MOCK_ROOT="$d/mock"
export VICHE_TOWN_ROOT="$d/town" VICHE_SEATS_ROOT="$d/seats" VICHE_STATE_ROOT="$d/state"

# Control: a positively dead failed backend turn enters the single-source
# ledger; terminal continuity by itself does not replace while the shared
# supervisor decision point is not due — a fresh terminal event never
# triggers an immediate new appointment.
printf 'old-agent\n' > "$d/mock/registry"
: > "$d/mock/replacements"
printf '{"state":"failed","alive":false,"active_runner":false,"intent":null,"native_session_id":"ses_failed","steers_pending":0,"finished_at":1000.0,"backend_error":{"classification":"transient_backend_server_error","transient":true,"automatic_retry_safe":false}}\n' > "$d/mock/old-agent.json"
cp "$repo/government/office-continuity.sh" "$d/town/government/office-continuity.sh"
. "$repo/government/office-continuity.sh"
if /bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre 2>"$d/fresh-err"; then
  echo 'terminal continuity replaced without the decision point being due' >&2; exit 1
fi
test "$(cat "$d/mock/registry")" = old-agent
test "$(wc -l < "$d/mock/replacements")" -eq 0
grep -Fq 'not due for replacement' "$d/fresh-err"
# Once the terminal event ages past the decision point cooldown, the office
# is due: a newly dead office earns a new reconciliatory appointment with
# durable evidence, never a prompt replay of the uncertain turn.
now_s=$(date +%s)
oc_record_failure "$d/state/liveness" innovation-centre old-agent run-old-aged \
  upstream_endpoint_unavailable "$((now_s - 3600))" yes "$now_s" \
  "$d/seats/branches/innovation-centre" failed true ""
/bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre
test "$(cat "$d/mock/registry")" = new-agent
test "$(wc -l < "$d/mock/replacements")" -eq 1
jq -e '.state=="awaiting_reconciliation" and .previous_agent=="old-agent"' "$d/state/continuity/reconciliation-innovation-centre.json" >/dev/null

reset_office() {
  printf 'old-agent\n' > "$d/mock/registry"
  : > "$d/mock/replacements"
  rm -f "$d/state/continuity/reconciliation-innovation-centre.json"
  rm -f "$d/state/liveness/unsafe-holds/innovation-centre"
  # Each scenario is independent: the replacement boundary recorded by an
  # earlier scenario must not suppress a later one. The durable aged ledger
  # event remains, so the shared decision point can still be exercised.
  rm -f "$d/state/liveness/last-reset-innovation-centre"
}

# Null-intent killed: ambiguous (human SIGTERM looks identical). No renewal;
# a durable hold is recorded exactly once for agent-led investigation.
reset_office
printf '{"state":"killed","alive":false,"active_runner":null,"intent":null,"native_session_id":"ses_killed","steers_pending":0,"finished_at":2000.0,"backend_error":null}\n' > "$d/mock/old-agent.json"
if /bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre 2>"$d/killed-err"; then
  echo 'killed null-intent strand auto-renewed' >&2; exit 1
fi
test "$(cat "$d/mock/registry")" = old-agent
test "$(wc -l < "$d/mock/replacements")" -eq 0
test ! -e "$d/state/continuity/reconciliation-innovation-centre.json"
grep -Fq 'old-agent' "$d/state/liveness/unsafe-holds/innovation-centre"
grep -Fq 'ambiguous intent' "$d/killed-err"
# Repeated polls are not new invocations: the same hold is recorded once.
if /bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre 2>/dev/null; then
  echo 'killed re-poll unexpectedly renewed' >&2; exit 1
fi
test "$(wc -l < "$d/state/liveness/unsafe-holds/innovation-centre")" -eq 1
test "$(wc -l < "$d/mock/replacements")" -eq 0

# Positively identified model-capacity kill: a provider quota stop is not an
# ambiguous worker termination. It reconciles to a fresh appointment, and no
# blocking hold is left behind for an office that no automatic path could clear.
reset_office
printf '{"state":"killed","alive":false,"active_runner":null,"intent":null,"native_session_id":"ses_quota","steers_pending":0,"finished_at":2500.0,"backend_error":{"classification":"model_quota_exhausted","transient":false,"automatic_retry_safe":false}}\n' > "$d/mock/old-agent.json"
if ! /bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre 2>"$d/quota-err"; then
  echo 'model-quota kill did not reconcile' >&2; exit 1
fi
test "$(cat "$d/mock/registry")" = new-agent
test "$(wc -l < "$d/mock/replacements")" -eq 1
test ! -e "$d/state/liveness/unsafe-holds/innovation-centre"
grep -Fq 'model quota exhaustion' "$d/quota-err"

# Positively identified in-band supervisor stop: the budget engine records the
# exact appointment and reason. It is not an ambiguous out-of-band kill, so it
# reconciles to a fresh appointment and the old cause record is archived.
reset_office
mkdir -p "$d/state/liveness/terminal-causes"
printf '2600\tbudget_supervisor_hold:meter_or_session_binding_unknown_after_launch\told-agent\tr123\n' > "$d/state/liveness/terminal-causes/old-agent"
printf '{"state":"killed","alive":false,"active_runner":null,"intent":null,"native_session_id":"ses_timeout","steers_pending":0,"finished_at":2600.0,"backend_error":null}\n' > "$d/mock/old-agent.json"
if ! /bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre 2>"$d/timeout-err"; then
  echo 'identified in-band stop did not reconcile' >&2; exit 1
fi
test "$(cat "$d/mock/registry")" = new-agent
test "$(wc -l < "$d/mock/replacements")" -eq 1
test ! -e "$d/state/liveness/unsafe-holds/innovation-centre"
test -s "$d/state/liveness/archived-terminal-causes/old-agent"
grep -Fq 'budget_supervisor_hold' "$d/timeout-err"

# A malformed cause record is not identification: keep the hold.
reset_office
printf '2600\tnot a valid cause\told-agent\tr124\n' > "$d/state/liveness/terminal-causes/old-agent"
printf '{"state":"killed","alive":false,"active_runner":null,"intent":null,"native_session_id":"ses_timeout2","steers_pending":0,"finished_at":2601.0,"backend_error":null}\n' > "$d/mock/old-agent.json"
if /bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre 2>/dev/null; then
  echo 'malformed cause cleared a hold' >&2; exit 1
fi
test "$(cat "$d/mock/registry")" = old-agent
grep -Fq 'old-agent' "$d/state/liveness/unsafe-holds/innovation-centre"
rm -f "$d/state/liveness/terminal-causes/old-agent"

# Explicit stop intent: a positive manual stop must never respawn.
reset_office
printf '{"state":"stopped","alive":false,"active_runner":false,"intent":"stop","native_session_id":"ses_stop","steers_pending":0,"finished_at":3000.0,"backend_error":null}\n' > "$d/mock/old-agent.json"
if /bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre 2>"$d/stop-err"; then
  echo 'intentional stop respawned' >&2; exit 1
fi
test "$(cat "$d/mock/registry")" = old-agent
test "$(wc -l < "$d/mock/replacements")" -eq 0
grep -Fq 'intentionally stopped' "$d/stop-err"

# Live runner: an uncertain active process must never be duplicated.
reset_office
printf '{"state":"stopped","alive":false,"active_runner":true,"intent":null,"native_session_id":"ses_live","steers_pending":0,"finished_at":4000.0,"backend_error":null}\n' > "$d/mock/old-agent.json"
if /bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre 2>"$d/live-err"; then
  echo 'live runner duplicated' >&2; exit 1
fi
test "$(cat "$d/mock/registry")" = old-agent
test "$(wc -l < "$d/mock/replacements")" -eq 0
test ! -e "$d/state/liveness/unsafe-holds/innovation-centre"
grep -Fq 'live process' "$d/live-err"

# Unknown: a transient observation is neither terminal nor idle evidence.
reset_office
printf '{"state":"unknown","alive":true,"active_runner":null,"intent":null,"native_session_id":"ses_unknown","steers_pending":0,"backend_error":null}\n' > "$d/mock/old-agent.json"
if ! /bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre 2>/dev/null; then
  echo 'unknown observation treated as terminal' >&2; exit 1
fi
test "$(cat "$d/mock/registry")" = old-agent
test "$(wc -l < "$d/mock/replacements")" -eq 0
test ! -e "$d/state/liveness/unsafe-holds/innovation-centre"

# Clerk gate: a terminally killed Clerk must block intake/sitting dispatch,
# not pass silently. A healthy idle Clerk still passes.
printf 'clerk-agent\n' > "$d/mock/registry"
printf '{"state":"killed","alive":false,"active_runner":false,"intent":null,"native_session_id":"ses_clerk","steers_pending":0,"finished_at":5000.0,"backend_error":null}\n' > "$d/mock/clerk-agent.json"
if /bin/sh "$repo/government/parliament-liveness.sh" clerk --gate 2>"$d/gate-err"; then
  echo 'Clerk gate passed a killed appointment' >&2; exit 1
fi
grep -Fq 'clerk-agent' "$d/state/liveness/unsafe-holds/c1a00001"
printf '{"state":"idle","alive":false,"active_runner":false,"intent":null,"native_session_id":"ses_clerk2","steers_pending":0,"backend_error":null}\n' > "$d/mock/clerk-agent.json"
rm -f "$d/state/liveness/unsafe-holds/c1a00001"
if ! /bin/sh "$repo/government/parliament-liveness.sh" clerk --gate 2>/dev/null; then
  echo 'Clerk gate blocked a healthy appointment' >&2; exit 1
fi

# Clerk gate branch in isolation (no terminal-continuity to run first): a
# still-terminal killed Clerk at gate time is refused reconciliation, not reuse.
mkdir -p "$d/town2/government"
cp "$d/town/government/appointments.sh" "$d/town2/government/appointments.sh"
cp "$d/town/government/seats.tsv" "$d/town2/government/seats.tsv"
printf 'clerk-agent\n' > "$d/mock/registry"
printf '{"state":"killed","alive":false,"active_runner":false,"intent":null,"native_session_id":"ses_clerk3","steers_pending":0,"finished_at":6000.0,"backend_error":null}\n' > "$d/mock/clerk-agent.json"
if VICHE_TOWN_ROOT="$d/town2" /bin/sh "$repo/government/parliament-liveness.sh" clerk --gate 2>"$d/gate2-err"; then
  echo 'Clerk gate passed terminal killed state' >&2; exit 1
fi
grep -Fq 'reconciliation required' "$d/gate2-err"
echo 'Terminal-continuity O1 hold-not-renew smoke passed'
    )
    ;;
  cold-recovery-floor-smoke.sh)
    shift
    (
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' 0
VICHE_TOWN_ROOT=$repo
VICHE_STATE_ROOT=$scratch/state
export VICHE_TOWN_ROOT VICHE_STATE_ROOT
mkdir -p "$VICHE_STATE_ROOT"
# All input is committed source, ledgers or reachable Git history.
# A linked worktree may see unpublished branch objects, unlike a fresh clone.
# Require the exact independently reviewed legacy marker to be in HEAD ancestry.
marker_commit=$(python3 "$repo/government/history.py" --root "$repo" read records/reviews/CLERK-ACT27-LEGACY-MARKER-INDEPENDENT-REVIEW-20261120.md | sed -n 's/.*marker commit `\([0-9a-f]\{40\}\)`.*/\1/p')
test -n "$marker_commit"
git -C "$repo" merge-base --is-ancestor "$marker_commit" HEAD
python3 "$repo/government/history.py" verify
python3 "$repo/government/bills.py" verify-archive
python3 "$repo/government/proceed-ledger.py" verify "$repo" "$VICHE_STATE_ROOT"
python3 "$repo/government/founder-incidents.py" restore-intake "$repo/records/founder-intake/checkpoint.json" --inbox "$VICHE_STATE_ROOT/founder-inbox"
python3 "$repo/government/budget-recovery.py" restore "$repo/records/knowledge/budget-recovery.json" "$VICHE_STATE_ROOT/knowledge/budget"
python3 "$repo/government/institutional-cases.py" report > "$scratch/cases.json"
python3 - "$repo" "$scratch" <<'PYRECOVERY'
import importlib.util,json,pathlib,sys
repo,scratch=map(pathlib.Path,sys.argv[1:])
state=scratch/"state"
def read(path): return json.loads(path.read_text())
def load(name):
 spec=importlib.util.spec_from_file_location(name,repo/"government"/(name+".py"))
 m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
intake=read(repo/"records/founder-intake/checkpoint.json")
inbox=state/"founder-inbox"
assert {p.name for p in (inbox/"ack").iterdir()}==set(intake["acknowledged"])
assert not list((inbox/"pending").iterdir())
assert not list((inbox/"sent").iterdir())
assert (inbox/"recovery-review-required").is_file()
if intake["unverified"]:
 assert read(inbox/"recovery-unverified.json")==intake["unverified"]
budget=read(repo/"records/knowledge/budget-recovery.json")
restored=state/"knowledge/budget"
assert (restored/"recovery-unverified.json").is_file()
assert {p.stem for p in (restored/"reservations").glob("*.json")}=={r["id"] for r in budget["rows"]}
for row in budget["rows"]:
 assert read(restored/"reservations"/(row["id"]+".json"))==row
cases=read(repo/"records/oversight/cases.json")
report=read(scratch/"cases.json")
assert report["recovery_review_required"] is True
case_module=load("institutional-cases")
rows=[r["case"] for r in cases["records"].values()]
assert {r["id"] for r in report["open_cases"]}=={r["id"] for r in rows if r["state"]=="open"}
assert report["unresolved_without_closure_evidence_count"]==sum(case_module.closure_unsubstantiated(r) for r in rows)
audit=load("audit-accountability")
ledger=repo/"records/oversight/corrections/ledger.jsonl"
ids={json.loads(l)["case_id"] for l in ledger.read_text().splitlines() if l}
confirmed=sum(audit.committed_confirmed_correction(case_id) is not None for case_id in sorted(ids))
assert confirmed>0
assert not audit.current_cycle_token()
print("Cold recovery floor: %d audit cases, %d confirmed corrections, %d institutional cases, %d known liabilities, %d acknowledged receipts" % (len(ids),confirmed,len(rows),len(budget["rows"]),len(intake["acknowledged"])))
print("Recovery reconciliation remains required; no claim of full operational recovery")
PYRECOVERY
    )
    ;;
  appointment-lock-signal-smoke.sh)
    shift
    (
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
python3 - "$repo" <<'PYLOCK'
import os,pathlib,signal,subprocess,sys,tempfile,time
repo=pathlib.Path(sys.argv[1])
with tempfile.TemporaryDirectory() as directory:
    root=pathlib.Path(directory)
    town,state,seats,binpath=[root/n for n in ("town","state","seats","bin")]
    for p in (town/"government",state/"appointments",seats/"c1a00001",binpath):
        p.mkdir(parents=True)
    (town/"government/seats.tsv").write_text("c1a00001\tClerk\tintake\n")
    registry=state/"appointments/appointments.tsv"
    registry.write_text("c1a00001\tfixture-agent\n")
    mock=binpath/"antonina"
    mock.write_text("""#!/bin/sh
set -eu
[ "$1 $2" = "agent status" ] || exit 99
if [ "${BLOCK_STATUS:-}" = yes ]; then
  touch "$FIXTURE_ROOT/entered"
  while [ ! -e "$FIXTURE_ROOT/release" ]; do sleep 0.05; done
fi
printf '{"state":"idle"}\n'
""")
    mock.chmod(0o755)
    env=dict(os.environ,PATH=str(binpath)+":"+os.environ["PATH"],
             VICHE_TOWN_ROOT=str(town),VICHE_STATE_ROOT=str(state),
             VICHE_SEATS_ROOT=str(seats),VICHE_SESSION_ROTATION="off",
             FIXTURE_ROOT=str(root),BLOCK_STATUS="yes")
    command=["/bin/sh",str(repo/"government/appointments.sh"),"ensure","c1a00001"]
    first=subprocess.Popen(command,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    second=None
    try:
        deadline=time.monotonic()+5
        while not (root/"entered").exists() and time.monotonic()<deadline:
            time.sleep(.02)
        assert (root/"entered").exists() and (state/"appointments/lock").is_dir()
        # Second caller cannot enter while the first retains its critical section.
        second=subprocess.Popen(command,env=dict(env,BLOCK_STATUS="no"),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        first.send_signal(signal.SIGTERM)
        (root/"release").touch()
        out,err=first.communicate(timeout=10)
        assert first.returncode==130,(first.returncode,out,err)
        out,err=second.communicate(timeout=12)
        assert second.returncode==0 and out==b"fixture-agent\n",(second.returncode,out,err)
        assert not (state/"appointments/lock").exists()
        assert registry.read_text()=="c1a00001\tfixture-agent\n"
    finally:
        (root/"release").touch()
        for proc in (first,second):
            if proc is not None and proc.poll() is None:
                proc.kill();proc.communicate(timeout=5)
print("Appointment lock signal: holder exits, successor serialized, registry unchanged")
PYLOCK
    )
    ;;
  *) echo "Usage: $0 --list | TEST-NAME" >&2; exit 2 ;;
esac
