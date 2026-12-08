#!/bin/sh
# Shared parliamentary session recovery. The Clerk additionally checks its
# failure threshold even when idle and gates unsafe intake/sitting dispatch.
set -eu
town=${VICHE_TOWN_ROOT:-/var/lib/lubko/wd/viche}
seats=${VICHE_SEATS_ROOT:-/var/lib/lubko/wd/viche-seats}
root=${VICHE_STATE_ROOT:-/var/lib/lubko/wd/viche-state}/liveness
role=${1:-}
gate=false
case "$role" in
  clerk)
    shift
    case "$#:${1:-}" in 0:) ;; 1:--gate) gate=true ;; *) exit 2;; esac
    seat_id=$(head -n 1 "$town/government/seats.tsv" | cut -f1)
    caller=clerk-liveness
    mkdir -p "$root"
    umask 077 ;;
  seat)
    [ "$#" -eq 2 ] || exit 2
    seat_id=$2
    case "$seat_id" in ''|*[!0123456789abcdef]*) exit 2;; esac
    title=$(awk -F '\t' -v id="$seat_id" '$1==id {print $2; found=1; exit} END {if(!found) exit 1}' "$town/government/seats.tsv")
    [ -n "$title" ] || exit 1
    caller=seat-liveness ;;
  *) echo 'usage: parliament-liveness.sh clerk [--gate] | seat SEAT_ID' >&2; exit 2;;
esac
seat=$seats/$seat_id
id=$(/bin/sh "$town/government/appointments.sh" ensure "$seat_id")
[ -n "$id" ] || exit 1
meta=$(antonina agent status --id "$id" --json)
kind=$(printf '%s\n' "$meta" | jq -r '.state')
reason=$(printf '%s\n' "$meta" | jq -r '.backend_error.classification // ""')
mkdir -p "$root"
. "$(CDPATH= cd "$(dirname "$0")" && pwd -P)/office-continuity.sh"
now=$(date +%s)
tflag=$(printf '%s\n' "$meta" | jq -r '.backend_error.transient // false')
invocation=$(printf '%s\n' "$meta" | jq -r '.invocation_id // .run_id // .finished_at // ""')
finished=$(printf '%s\n' "$meta" | jq -r '.finished_at // ""')
terminal=false
case "$kind" in
  failed|stopped|killed)
    terminal=true
    oc_capture_terminal_evidence "$town" "$seat_id" "$id" "$seat" "$meta" || :
    if [ "$kind" = failed ] && oc_is_transient "$reason" "$tflag"; then
      retry_safe=$(printf '%s\n' "$meta" | jq -r 'if .backend_error.automatic_retry_safe == true and .backend_error.transient == true then "yes" else "no" end')
      oc_record_failure "$root" "$seat_id" "$id" "$invocation" "$reason" "$finished" "$retry_safe" "$now" "$seat" "$kind" "$tflag" "$(oc_terminal_evidence_path "$id")"
      [ "$retry_safe" = yes ] || oc_mark_unsafe_hold "$root" "$seat_id" "$id" "$invocation"
    else
      oc_record_failure "$root" "$seat_id" "$id" "$invocation" "$reason" "$finished" no "$now" "$seat" "$kind" "$tflag" "$(oc_terminal_evidence_path "$id")" || :
      if [ "$kind" = failed ]; then oc_surface_permanent "$root" "$id" "$reason"; fi
    fi ;;
esac
oc_commit_age_signal "$root" "$id" "$seat" "$now"
if [ "$role" = seat ] && [ "$terminal" = false ]; then exit 0; fi
oc_worktree=$seat
if oc_reset_due "$root" "$seat_id" "$now"; then
  umask 077
  [ -d "$seat" ] || exit 1
  snapshot=$(mktemp -d "$root/recovery-$id-$(date -u +%Y%m%dT%H%M%SZ)-XXXXXX")
  printf '%s\n' "$meta" > "$snapshot/agent-status.json"
  antonina agent log --id "$id" --lines 200 > "$snapshot/agent-log-tail.txt" 2>&1 || :
  git -C "$seat" status --short > "$snapshot/worktree-status.txt"
  git -C "$seat" rev-parse HEAD > "$snapshot/worktree-head.txt"
  oc_quiesce_for_reset "$id" || exit 1
  id=$(/bin/sh "$town/government/appointments.sh" replace "$seat_id" "$id" "$caller" act19_failure_threshold 'Act 19 threshold reset after durable failure evidence and quiescence')
  printf '%s\n' "$now" > "$root/last-reset-$seat_id"
  oc_clear_failures "$root" "$seat_id"
  printf '%s seat=%s session_reset=failure_count threshold=%s window=%s cooldown=%s evidence=%s\n' \
    "$(date -u +%FT%TZ)" "$seat_id" "$oc_threshold" "$oc_window" "$oc_cooldown" "$snapshot" >> "$root/recoveries.log"
elif [ "$terminal" = true ] && [ -f "$town/government/terminal-continuity.sh" ]; then
  /bin/sh "$town/government/terminal-continuity.sh" recover "$seat_id" || :
  if [ "$role" = clerk ]; then
    id=$(/bin/sh "$town/government/appointments.sh" resolve "$seat_id")
    meta=$(antonina agent status --id "$id" --json)
    kind=$(printf '%s\n' "$meta" | jq -r '.state')
  fi
fi
if [ "$gate" = true ]; then
  case "$kind" in
    failed)
      retry_safe=$(printf '%s\n' "$meta" | jq -r 'if .backend_error.automatic_retry_safe == true and .backend_error.transient == true then "yes" else "no" end')
      [ "$retry_safe" = yes ] && hold_clear "$seat_id" "$root" >/dev/null 2>&1 ||
        { echo "Viche: Clerk terminal failure not safe to re-dispatch" >&2; exit 1; } ;;
    stopped|killed)
      echo "Viche: Clerk appointment terminally $kind; reconciliation required" >&2
      exit 1 ;;
  esac
fi
