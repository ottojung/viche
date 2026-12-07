#!/bin/sh
# Deterministic terminal-appointment continuity under Constitution VIII / Acts 2,5.
# This is a NEW reconciliatory appointment, never a replay of an uncertain turn.
set -eu
[ "$#" -eq 2 ] || { echo 'Usage: terminal-continuity.sh recover|instruction KEY' >&2; exit 2; }
operation=$1 office=$2
case "$office" in
  ''|*[!a-zA-Z0-9_-]*) echo 'Invalid office identifier' >&2; exit 2 ;;
esac
town=${VICHE_TOWN_ROOT:-/var/lib/lubko/wd/viche}
seats=${VICHE_SEATS_ROOT:-/var/lib/lubko/wd/viche-seats}
state=${VICHE_STATE_ROOT:-/var/lib/lubko/wd/viche-state}
root=$state/continuity
# Any parliamentary seat or independent office can need continuity.
if [ -r "$town/government/seats.tsv" ] &&
   awk -F '\t' -v key="$office" '$1==key {found=1} END {exit !found}' "$town/government/seats.tsv"; then
  cwd=$seats/$office
else
  cwd=$seats/branches/$office
fi
# Act 25: continuity for the stable innovation-centre key belongs to the clean
# Executive office worktree once it exists, not the historical legislative one.
if [ "$office" = innovation-centre ] &&
   { [ -f "$seats/branches/innovation-office/.git" ] ||
     [ -d "$seats/branches/innovation-office/.git" ]; }; then
  cwd=$seats/branches/innovation-office
fi
receipt=$root/reconciliation-$office.json

if [ "$operation" = instruction ]; then
  [ -s "$receipt" ] || exit 0
  jq -er '.state == "awaiting_reconciliation"' "$receipt" >/dev/null 2>&1 || exit 0
  echo '=== MANDATORY RECOVERY OF PRIOR APPOINTMENT (NOT PROMPT REPLAY) ==='
  jq -c '{office,previous_agent,successor_agent,classification,terminal_evidence,worktree_head,old_session_preserved,at}' "$receipt"
  # Act 30: every obligation has an owner who can close it alone, and an expiry.
  ttl_hours=${VICHE_OBLIGATION_TTL_HOURS:-72}
  case "$ttl_hours" in ''|*[!0-9]*) ttl_hours=72 ;; esac
  if [ "$ttl_hours" -gt 0 ]; then
    clock=$(jq -r '(.renewed_at // .at // "")' "$receipt")
    expires=$(date -u -d "$clock + $ttl_hours hours" +%FT%TZ 2>/dev/null || :)
    [ -z "$expires" ] || echo "This instruction EXPIRES at $expires (Act 30). You own it and can close it alone:"
    echo "python3 $town/government/obligation-expiry.py close receipt $office --evidence 'what you checked'"
    echo "or renew it with a reason: python3 $town/government/obligation-expiry.py renew receipt $office --reason '...'"
  fi
  cat <<EOF
The previous agent failed during an uncertain backend turn. Do NOT blindly
repeat its previous prompt, tools, posts, commits, grants, external actions, or
messages. The original conversation may have performed side effects.
First inspect durable Git/board/task state and the terminal evidence above.
Review any pending steering/handoffs and reconcile what was completed.
Only then continue authorized unfinished work, independently of that old
conversation. If an external effect cannot be established safely, explicitly
record the uncertainty and request independent review. Never erase evidence.
=== END RECOVERY INSTRUCTION ===
EOF
  exit 0
fi
[ "$operation" = recover ] || exit 2
mkdir -p "$root"
umask 077
# The single-source supervisor decision point (Act 19 §3): consult the
# durable per-office failure ledger before creating any new appointment.
# Older trees without office-continuity.sh keep legacy replace-on-failure
# behavior.
if [ -f "$town/government/office-continuity.sh" ]; then
    . "$town/government/office-continuity.sh"
fi
# Protect from concurrent boot/rescue processes; no double appointment.
exec 9>"$root/lock-$office"
flock -x 9
id=$(/bin/sh "$town/government/appointments.sh" resolve "$office") || exit 1
meta=$(antonina agent status --id "$id" --json) || exit 1
mode=$(printf '%s\n' "$meta" | jq -er '.state')
# Crash recovery: registry commit can succeed before our receipt is finalized.
# Repair the durable handoff from the actual appointment registry, without
# allocating a second successor or losing the OLD terminal evidence.
if [ -s "$receipt" ]; then
  prior=$(jq -r '.previous_agent // ""' "$receipt")
  phase=$(jq -r '.state // ""' "$receipt")
  if [ "$phase" = preparing ] && [ -n "$prior" ] && [ "$prior" != "$id" ]; then
    tmp=$(mktemp "$root/reconciled.XXXXXXXX")
    jq -c --arg new "$id" '. + {state:"awaiting_reconciliation",successor_agent:$new}' "$receipt" > "$tmp"
    mv -f "$tmp" "$receipt"
    echo "Continuity: restored committed $office appointment after interrupted transaction" >&2
  fi
fi
case "$mode" in
  failed|stopped|killed) : ;;
  *) exit 0 ;;
esac
# Terminal metadata by itself does not prove the old process has exited.
printf '%s\n' "$meta" | jq -e '.alive == false and (.active_runner == false or .active_runner == null)' >/dev/null || {
  echo "Continuity: terminal $office still has a live process; refuse duplicate" >&2
  exit 1
}
# A stopped or killed worker is unavailable, but that alone is not authority
# to repeat its work: an out-of-band human stop (SIGTERM, container stop)
# looks identical to a backend kill when intent is null. Never auto-renew
# stopped/killed here. Record a durable hold for agent-led Executive
# investigation and exit non-zero so supervisors surface it instead of
# silently stranding.
if [ "$mode" = stopped ] || [ "$mode" = killed ]; then
  invocation=$(printf '%s\n' "$meta" | jq -r '.invocation_id // .run_id // .finished_at // ""')
  intent=$(printf '%s\n' "$meta" | jq -r '.intent // ""')
  capacity_cls=$(printf '%s\n' "$meta" | jq -r '.backend_error.classification // ""')
  steers=$(printf '%s\n' "$meta" | jq -r '.steers_pending // 0')
  # Positive in-band causes are durable records written by the component that
  # stopped the agent (budget supervisor hold, or the office cycle's wrapper
  # timeout trap). They name the exact appointment, so a known internal stop is
  # distinguishable from an out-of-band human SIGTERM. An absent, malformed or
  # mismatched record is NOT a cause: keep the hold.
  cause=
  cause_file=$state/liveness/terminal-causes/$id
  if [ -s "$cause_file" ]; then
    cause=$(awk -F "$(printf '\t')" -v id="$id" \
      '$3==id && $2 ~ /^[a-zA-Z0-9_.:-]+$/ {c=$2} END {print c}' "$cause_file")
  fi
  # A positively identified model-capacity stop is a provider failure, not an
  # ambiguous worker termination: the backend names quota exhaustion, there is
  # no stop intent and no pending steer to lose. Reconcile it through the same
  # fresh-appointment path as a failed turn (never a prompt replay) instead of
  # a blocking hold that no automatic path can clear. Any other killed/stopped
  # state keeps the hold-not-renew rule: a human SIGTERM still looks identical.
  if [ "$mode" = killed ] && [ "$intent" != stop ] && [ "$steers" = 0 ] &&
     { [ "$capacity_cls" = model_quota_exhausted ] || [ -n "$cause" ]; }; then
    if [ -n "$cause" ]; then
      echo "Continuity: $office positively identified in-band stop ($cause); fresh appointment, no prompt replay" >&2
    else
      echo "Continuity: $office killed by model quota exhaustion; fresh appointment, no prompt replay" >&2
    fi
  else
    mkdir -p "$state/liveness/unsafe-holds"
    hold=$state/liveness/unsafe-holds/$office
    line=$(printf '%s\t%s\t%s' "$office" "$id" "$invocation")
    if [ ! -s "$hold" ] || ! grep -Fxq "$line" "$hold"; then
      printf '%s\n' "$line" >> "$hold"
    fi
    # Act 35 §6(4): the structured record is authoritative; the legacy line
    # above is preserved history. Owner, reason, start, expiry and the
    # enforcing programs are recorded durably.
    if type oc_record_hold >/dev/null 2>&1; then
      oc_tc_id=$(printf '%s-%s-%s' "$office" "$id" "$invocation" | tr -c 'A-Za-z0-9._-' '_' | cut -c1-180)
      oc_record_hold "$state/liveness" "$office" "$oc_tc_id" "$office" \
        "terminal-$mode${intent:+ intent=$intent}" 'terminal-continuity.sh,appointments.sh'
    fi
    if [ "$intent" = stop ]; then
      echo "Continuity: $office was intentionally stopped; no automatic replacement (hold recorded for authorized review)" >&2
    else
      echo "Continuity: $office terminally $mode with ambiguous intent; no automatic replacement (hold recorded for agent-led investigation)" >&2
    fi
    exit 1
  fi
fi
# Single supervisor decision point (Act 19 §3): a terminal appointment by
# itself never authorizes a new Antonina ID or a registry overwrite. When the
# office ledger says replacement is due (the Act 19 §3.1 threshold, or the
# aged terminal-continuity reconcile boundary), the replacement below
# proceeds; otherwise the office keeps its terminal appointment.
oc_now=$(date +%s)
# Act 19 §3.1 progress guard: the decision point compares recorded failure
# heads against the office's current worktree head, so it must be told which
# worktree is current. Without this, a durable commit since the failures would
# not break the consecutive-failure streak.
oc_worktree=$cwd
if [ -f "$town/government/office-continuity.sh" ]; then
    if ! oc_supervisor_replacement_due "$state/liveness" "$office" "$oc_now" "$mode"; then
        echo "Continuity: $office terminal $mode is not due for replacement (Act 19 supervisor decision point)" >&2
        exit 1
    fi
fi
printf '%s\n' "$meta" | jq -e '(.intent // "") != "stop"' >/dev/null || {
  echo "Continuity: failed $office was intentionally stopped; no automatic replacement" >&2
  exit 1
}
cls=$(printf '%s\n' "$meta" | jq -r '.backend_error.classification // "unknown"')
transient=$(printf '%s\n' "$meta" | jq -r '.backend_error.transient // false')
# Classification is useful diagnostic evidence, NOT an exhaustive permission
# table for a distinct safe investigation. Any dead agent can be replaced
# after preserving evidence. The fresh session MUST assess provider failures,
# credentials and uncertain effects before performing original work.
[ -d "$cwd" ] && git -C "$cwd" rev-parse HEAD >/dev/null || exit 1
head=$(git -C "$cwd" rev-parse HEAD)
session=$(printf '%s\n' "$meta" | jq -r '.native_session_id // ""')
# Persist the pending safety instruction first, then atomically register
# a new appointment. appointments.sh itself snapshots terminal status/log/Git.
tmp=$(mktemp "$root/pending.XXXXXXXX")
printf '%s\n' "$meta" | jq -c \
  --arg office "$office" --arg old "$id" --arg cls "$cls" \
  --arg git_head "$head" --arg at "$(date -u +%FT%TZ)" \
  --arg old_session "$session" \
  '{state:"preparing",office:$office,previous_agent:$old,
    successor_agent:null,classification:$cls,at:$at,
    terminal_evidence:("appointments/terminal-evidence/" + $old),
    worktree_head:$git_head,old_session_preserved:($old_session!=""),
    old_session_id:$old_session,steers_pending:(.steers_pending//0),
    next_steer:(.next_steer//null)}' > "$tmp"
mv -f "$tmp" "$receipt"
if ! new=$(/bin/sh "$town/government/appointments.sh" replace "$office" "$id" terminal-continuity terminal_new_appointment 'Constitution VIII: dead office reappointed with durable evidence; no replay of uncertain turn'); then
  echo "Continuity: replacement of $office failed; pending evidence retained" >&2
  exit 1
fi
tmp=$(mktemp "$root/reconciled.XXXXXXXX")
jq -c --arg new "$new" '. + {state:"awaiting_reconciliation",successor_agent:$new}' "$receipt" > "$tmp"
mv -f "$tmp" "$receipt"
# The replacement is a reset of this office's per-office streak boundary.
if [ -f "$town/government/office-continuity.sh" ]; then
    mkdir -p "$state/liveness"
    printf '%s\n' "$oc_now" > "$state/liveness/last-reset-$office"
fi
# A hold on the OLD request is valid evidence, not a prohibition on a NEW
# reconciliatory appointment. Archive it instead of erasing it.
hold=$state/liveness/unsafe-holds/$office
if [ -s "$hold" ] && grep -Fq "$id" "$hold"; then
  mkdir -p "$state/liveness/archived-unsafe-holds"
  mv "$hold" "$state/liveness/archived-unsafe-holds/$office-$id" || :
fi
# The structured registry record for the OLD appointment is evidence too:
# archive it (a move preserves bytes) so it cannot keep blocking the NEW one.
if [ -d "$state/liveness/holds/$office" ]; then
  mkdir -p "$state/liveness/archived-holds"
  for hold_rec in "$state/liveness/holds/$office"/*.hold; do
    [ -f "$hold_rec" ] || continue
    if grep -Fq "$id" "$hold_rec"; then
      mv "$hold_rec" "$state/liveness/archived-holds/$office-$id-${hold_rec##*/}" || :
    fi
  done
fi
printf '%s\t%s\t%s\t%s\n' "$(date -u +%FT%TZ)" "$office" "$id" "$new" >> "$root/reappointments.tsv"
# The positive cause is evidence for this reconciliation; archive it rather
# than deleting it. It is keyed by the immutable old appointment id.
if [ -n "${cause_file:-}" ] && [ -s "$cause_file" ]; then
  mkdir -p "$state/liveness/archived-terminal-causes"
  mv "$cause_file" "$state/liveness/archived-terminal-causes/$id" || :
fi
echo "Viche continuity: $office reappointed from $id to $new; no prompt replay" >&2
