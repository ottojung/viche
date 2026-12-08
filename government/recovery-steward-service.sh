#!/bin/sh
# One bounded transaction, or the independent supervised retry loop.
if [ "${1:-}" = --once ]; then
 shift
 [ "$#" -eq 0 ] || exit 2
 (
# This launcher does not decide what needs repair. The agent does.
set -eu
town=${VICHE_TOWN_ROOT:-/var/lib/lubko/wd/viche}
seats=${VICHE_SEATS_ROOT:-/var/lib/lubko/wd/viche-seats}
state=${VICHE_STATE_ROOT:-/var/lib/lubko/wd/viche-state}
root=$state/recovery-steward
cwd=$seats/branches/recovery-steward
# Act 35 §6(4): shared hold registry reader/writer.
_rs_self=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
if [ -f "$_rs_self/office-continuity.sh" ]; then
  . "$_rs_self/office-continuity.sh"
elif [ -f "$town/government/office-continuity.sh" ]; then
  . "$town/government/office-continuity.sh"
fi
mkdir -p "$root" "$(dirname "$cwd")"
umask 077
exec 9>"$root/dispatch.lock"
flock -n 9 || exit 0
# Keep the institutional-case index fresh and re-evaluate corrective cases on
# every supervisor pass, including when this agent is already running; a
# stale index or unprocessed clear observation must not wait for an idle agent.
if [ -f "$town/government/institutional-cases.py" ]; then
  python3 "$town/government/institutional-cases.py" reconcile >/dev/null 2>&1 || true
fi
if [ ! -f "$cwd/.git" ] && [ ! -d "$cwd/.git" ]; then
  [ ! -e "$cwd" ] || { echo 'Recovery worktree path occupied' >&2; exit 1; }
  git -C "$town" worktree add --detach "$cwd" HEAD
fi
id=$(/bin/sh "$town/government/appointments.sh" ensure recovery-steward)
. "$town/government/office-continuity.sh"
agent_state_probe "$id"
meta=$AGENT_STATE_META
mode=$AGENT_STATE
[ -n "$meta" ] || meta='{}'
fresh=no
case "$mode" in
  running) exit 0 ;;
  stopped|killed)
    # This supervisor must obey the same stop-intent protection it applies
    # to other offices. An out-of-band human stop can have null intent.
    mkdir -p "$state/liveness/unsafe-holds"
    hold=$state/liveness/unsafe-holds/recovery-steward
    invocation=$(printf '%s\n' "$meta" | jq -r '.invocation_id // .finished_at // ""')
    line=$(printf 'recovery-steward\t%s\t%s' "$id" "$invocation")
    if [ ! -s "$hold" ] || ! grep -Fxq "$line" "$hold"; then
      printf '%s\n' "$line" >> "$hold"
    fi
    if type oc_record_hold >/dev/null 2>&1; then
      oc_rs_id=$(printf 'recovery-steward-%s-%s' "$id" "$invocation" | tr -c 'A-Za-z0-9._-' '_' | cut -c1-180)
      oc_record_hold "$state/liveness" recovery-steward "$oc_rs_id" \
        recovery-steward "terminal-$mode" 'recovery-steward-cycle.sh,office-continuity.sh'
    fi
    echo "Recovery steward terminally $mode; manual Executive investigation required; no auto-renewal" >&2
    exit 1 ;;
  failed)
    # No replay: the appointment service snapshots the old session first.
    printf '%s\n' "$meta" | jq -e '.alive == false and (.active_runner == false or .active_runner == null)' >/dev/null ||
      { echo 'Cannot duplicate active runner' >&2; exit 1; }
    printf '%s\n' "$meta" | jq -e '(.intent // "") != "stop"' >/dev/null ||
      { echo 'Recovery steward intentionally stopped; refuse auto-renewal' >&2; exit 1; }
    id=$(/bin/sh "$town/government/appointments.sh" replace recovery-steward "$id" recovery-steward terminal_new_session 'Fresh recovery investigator after terminal failure; no prompt or tool replay')
    fresh=yes ;;
  idle|clearexit) : ;;
  *) echo "Recovery steward state '$mode' unresolved after $AGENT_STATE_ATTEMPTS probe(s): $AGENT_STATE_REASON" >&2
     echo "Viche: raw_status=$AGENT_STATE_RAW" >&2
     exit 1 ;;
esac
now=$(date +%s)
last=0
[ ! -s "$root/last-dispatch" ] || last=$(cat "$root/last-dispatch")
case "$last" in ''|*[!0-9]*) last=0 ;; esac
interval=3600
if [ -s "$state/branches/incident.json" ] ||
   [ -s "$state/oversight/random/incident.json" ] ||
   [ -s "$state/oversight/incident.json" ]; then interval=600; fi
# A recorded unsafe hold is an institutional blocker, not a reason to
# restart its stopped agent. Use the EXISTING expert investigator sooner;
# the launcher must not infer intent, authorize renewal or clear evidence.
for evidence in "$state"/liveness/unsafe-holds/*; do
  if [ -f "$evidence" ] && [ -s "$evidence" ]; then
    interval=600
    break
  fi
done
# Consult the structured registry too: a valid (or fail-safe unreadable) hold
# is an institutional blocker and deserves the shorter cadence. A void or
# expired administrative record alone does not.
if type hold_blocks >/dev/null 2>&1; then
  for hold_dir in "$state"/liveness/holds/*; do
    [ -d "$hold_dir" ] || continue
    hold_rc=0
    hold_blocks "${hold_dir##*/}" "$state/liveness" >/dev/null 2>&1 || hold_rc=$?
    if [ "$hold_rc" -ne 1 ]; then
      interval=600
      break
    fi
  done
fi
# Public Post correspondence cannot preempt recovery/safety scheduling.
if [ "$fresh" != yes ] && [ "$last" -gt 0 ] && [ "$now" -ge "$last" ] &&
   [ $((now-last)) -lt "$interval" ]; then exit 0; fi
charter=${VICHE_CONSTITUTION:-}
[ -n "$charter" ] && [ -s "$charter" ] ||
  { echo 'Authoritative Founder charter unavailable' >&2; exit 1; }
# Founder directive 2026-11-16 (item 4): skip a pass whose inputs did not change.
# A fresh session (fresh=yes) always dispatches; a six-hour heartbeat guarantees
# a periodic pass.
if [ "$fresh" != yes ] && [ -f "$town/government/office-continuity.sh" ]; then
  if type hold_registry_digest >/dev/null 2>&1; then
    holds=$(hold_registry_digest "$state/liveness")
  else
    holds=$(find "$state/liveness/unsafe-holds" -maxdepth 1 -type f -size +0 2>/dev/null | sort || :)
  fi
  if { printf '%s\n' "$holds"
       for incident_file in "$state/branches/incident.json" "$state/oversight/random/incident.json" "$state/oversight/incident.json"; do
         if [ -s "$incident_file" ]; then /bin/sh "$town/government/office-continuity.sh" incident-signature "$incident_file" || cat "$incident_file"; fi
       done
       if [ -f "$town/government/institutional-cases.py" ]; then
         python3 "$town/government/institutional-cases.py" report 2>/dev/null |
           jq -cS '[.open_cases[]? | {id,signal,state,owner}]' 2>/dev/null || :
       fi; } |
     /bin/sh "$town/government/office-continuity.sh" check recovery-steward "${VICHE_RECOVERY_GATE_MAX_AGE:-21600}" > "$root/gate.log"; then
    :
  else
    echo "Recovery steward: pass skipped, nothing it reads has changed since the last pass" >&2
    exit 0
  fi
fi
recovery_policy=$(python3 "$town/government/history.py" policy recovery --root "$town") ||
  { echo 'Recovery stewardship mandate missing' >&2; exit 1; }
prompt=$(cat <<EOF
=== AUTHORITATIVE FOUNDER CONSTITUTION ===
$(cat "$charter")
=== END CONSTITUTION ===
$recovery_policy
Current town: $town
Current durable state: $state
Your worktree: $cwd
Current UTC: $(date -u +%FT%TZ)
EOF
)
# Mail is only viewed during already authorized sessions. A forged
# correspondence cannot wake Recovery or displace protected incident handling.
if [ -f "$town/government/post.py" ]; then
  post_mail=$(python3 "$town/government/post.py" preview --office recovery-steward) || post_mail='Post preview unavailable'
  prompt=$(printf '%s\n\n%s\n' "$prompt" "$post_mail")
fi
reporting_policy=$(python3 "$town/government/history.py" policy reporting --root "$town") || { echo "Viche: mandatory Founder agent policy missing" >&2; exit 1; }
if [ -f "$town/government/appointments.sh" ]; then
  prompt=$(printf '%s\n%s\n' "$prompt" "$(/bin/sh "$town/government/appointments.sh" handover show recovery-steward "$id" || :)")
fi
prompt=$(printf '%s\n\n%s\n' "$prompt" "$reporting_policy")
if ! antonina agent run --id "$id" --cwd "$cwd" --prompt "$prompt" --detach > "$root/dispatch.log" 2>&1; then
  echo "Recovery steward dispatch failed for agent $id" >&2
  dispatch_failure_log "$root/dispatch.log"
  exit 1
fi
printf '%s\n' "$now" > "$root/last-dispatch"
[ ! -f "$town/government/office-continuity.sh" ] || /bin/sh "$town/government/office-continuity.sh" commit recovery-steward
printf '%s\t%s\t%s\n' "$(date -u +%FT%TZ)" "$id" "$fresh" >> "$root/dispatches.tsv"
echo "Recovery steward dispatched: $id"

 )
 exit $?
fi
[ "$#" -eq 0 ] || exit 2
# Independent of Viche's parliamentary/executive/judicial cycle.
# This service only keeps a general-purpose AI recovery investigator available.
. /home/lubko/.profile
set -eu
export VICHE_TOWNHALL_ID=302
export VICHE_TOWN_ROOT=/var/lib/lubko/wd/viche
export VICHE_SEATS_ROOT=/var/lib/lubko/wd/viche-seats
export VICHE_STATE_ROOT=/var/lib/lubko/wd/viche-state
export VICHE_CONSTITUTION=/var/lib/lubko/from-host/viche-constitution/CONSTITUTION.md
trap 'exit 0' TERM INT
while :; do
  /bin/sh "$VICHE_TOWN_ROOT/government/recovery-steward-service.sh" --once ||
    echo 'Viche recovery steward launcher failed; independent supervisor will retry' >&2
  sleep 180 & wait "$!" || exit 0
done
