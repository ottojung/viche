#!/bin/sh
# Ordinary-government branch supervisor; no protected constitutional changes.
set -eu
[ "$#" -eq 1 ] || exit 2
branch=$1
town=${VICHE_TOWN_ROOT:-/var/lib/lubko/wd/viche}
state=${VICHE_STATE_ROOT:-/var/lib/lubko/wd/viche-state}
root=$state/branches
# Act 35 §6(4): shared hold registry reader.
_bl_self=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
if [ -f "$_bl_self/office-continuity.sh" ]; then
  . "$_bl_self/office-continuity.sh"
elif [ -f "$town/government/office-continuity.sh" ]; then
  . "$town/government/office-continuity.sh"
fi
mkdir -p "$root"
umask 077
clerk_argument=
case "$branch" in
  legislature)
    key=$(sed -n '1s/[[:space:]].*//p' "$town/government/seats.tsv")
    program=parliament-liveness.sh
    clerk_argument=clerk
    duty=constitutional_sitting ;;
  executive)
    key=executive
    program=executive-cycle.sh
    duty=independent_delivery ;;
  judiciary)
    key=judiciary
    program=audit-cycle.sh
    duty=independent_randomized_review ;;
  *) echo "Unknown branch: $branch" >&2; exit 2 ;;
esac
now=${VICHE_BRANCH_NOW:-$(date +%s)}
case "$now" in ''|*[!0-9]*) exit 2;; esac
cycle_ok=false
bootstrap_ok=true
if [ "$branch" != legislature ]; then
  /bin/sh "$town/government/branch-bootstrap.sh" "$branch" > "$root/$branch-bootstrap.log" 2>&1 || bootstrap_ok=false
fi
id=
if [ "$branch" = legislature ]; then
  clerk_script=$town/government/parliament-liveness.sh
  [ -f "$clerk_script" ] && /bin/sh "$clerk_script" clerk || bootstrap_ok=false
  id=$(/bin/sh "$town/government/appointments.sh" resolve "$key" 2>/dev/null) || bootstrap_ok=false
else
  registry=${VICHE_STATE_ROOT:-/var/lib/lubko/wd/viche-state}/appointments/appointments.tsv
  if [ -s "$registry" ]; then id=$(awk -F '\t' -v k="$key" '$1==k {print $2}' "$registry"); fi
fi
if [ -z "$id" ]; then bootstrap_ok=false; fi
if [ "$bootstrap_ok" = true ] && [ -n "$id" ] && [ -s "$town/government/$program" ]; then
  current=$(antonina agent status --id "$id" --json 2>/dev/null | jq -r '.state // "unknown"') || current=unknown
  # "unknown" is a transient runtime sample, not positive evidence of death
  # (see appointments.sh resolve). Re-probe briefly before withholding the
  # cycle; a persistent unknown still withholds it, but was not declared on one
  # arbitrary sample.
  root_probe=0
  while [ "$current" = unknown ] && [ "$root_probe" -lt 3 ]; do
    root_probe=$((root_probe + 1))
    sleep 1
    current=$(antonina agent status --id "$id" --json 2>/dev/null | jq -r '.state // "unknown"' 2>/dev/null) || current=unknown
  done
  case "$current" in
    stopped|killed|unknown) bootstrap_ok=false ;;
    failed)
      # A failed office can receive a NEW prompt only if its invocation was
      # positively classified as transient and retry-safe.
      chk=$(antonina agent status --id "$id" --json 2>/dev/null) || bootstrap_ok=false
      if [ "$bootstrap_ok" = true ]; then
        retry_safe=$(printf '%s\n' "$chk" | jq -r 'if .backend_error.automatic_retry_safe == true and .backend_error.transient == true then "yes" else "no" end')
        [ "$retry_safe" = yes ] || bootstrap_ok=false
        if type hold_clear >/dev/null 2>&1; then
          hold_clear "$key" "$state/liveness" >/dev/null 2>&1 || bootstrap_ok=false
        else
          [ ! -s "$state/liveness/unsafe-holds/$key" ] || bootstrap_ok=false
        fi
      fi ;;
  esac
fi
if [ "$bootstrap_ok" = true ] && [ -n "$id" ] && [ -s "$town/government/$program" ]; then
  if /bin/sh "$town/government/$program" ${clerk_argument:-} > "$root/$branch-cycle.log" 2>&1; then
    cycle_ok=true
  fi
fi
readable=false
agent_state=unknown
model=unknown
variant=unknown
if [ -n "$id" ]; then
  meta=$(antonina agent status --id "$id" --json 2>/dev/null) || meta=
  # Same transient-unknown rule: do not report "unhealthy" on one unreadable or
  # transitional sample. Re-probe a bounded number of times.
  meta_probe=0
  while [ "$meta_probe" -lt 3 ]; do
    if [ -n "$meta" ]; then
      probe_state=$(printf '%s\n' "$meta" | jq -r '.state // "unknown"' 2>/dev/null) || probe_state=unknown
    else
      probe_state=unknown
    fi
    [ "$probe_state" = unknown ] || break
    meta_probe=$((meta_probe + 1))
    sleep 1
    meta=$(antonina agent status --id "$id" --json 2>/dev/null) || meta=
  done
  if [ -n "$meta" ]; then
    if agent_state=$(printf '%s\n' "$meta" | jq -er '.state' 2>/dev/null); then
      readable=true
      model=$(printf '%s\n' "$meta" | jq -r '.model // "unknown"')
      variant=$(printf '%s\n' "$meta" | jq -r '.variant // "unknown"')
    fi
  fi
fi
readiness=unhealthy
if [ "$cycle_ok" = true ] && [ "$readable" = true ]; then
  case "$agent_state" in
    running) readiness=running ;;
    idle|clearexit) readiness=ready ;;
    *) readiness=unhealthy ;;
  esac
fi
# Detect a repeatedly idle Executive despite independently observed eligible work.
if [ "$branch" = executive ] && [ "$readiness" = ready ] &&
   [ -s "$root/eligible-issues.json" ]; then
  backlog=$(jq -r '.count // 0' "$root/eligible-issues.json")
  if [ "$backlog" -gt 0 ]; then
    activity=$(printf '%s\n' "$meta" | jq -r '.last_activity_at // 0 | floor')
    previous=0
    [ ! -s "$root/executive-activity" ] || previous=$(cat "$root/executive-activity")
    if [ "$activity" -gt "$previous" ]; then
      printf '%s\n' "$activity" > "$root/executive-activity"
      printf '%s\n' "$now" > "$root/executive-pending-since"
    fi
    [ -s "$root/executive-pending-since" ] || printf '%s\n' "$now" > "$root/executive-pending-since"
    since=$(cat "$root/executive-pending-since")
    if [ $((now-since)) -ge 1800 ]; then
      readiness=unhealthy
      # Founder directive 2026-11-16 (item 4): an Executive that was deliberately
      # not dispatched because nothing it reads changed is idle on purpose, not
      # unhealthy. Only a skip recorded within the last 15 minutes counts, so a
      # stuck cycle (no skip, no dispatch) is still flagged.
      gate_file=$state/dispatch-gate/executive.json
      if [ -s "$gate_file" ] &&
         [ "$(jq -r --argjson now "$now" '((.skips_since_dispatch // 0) > 0) and (($now - (.last_skip_at // 0)) < 900)' "$gate_file" 2>/dev/null)" = true ]; then
        readiness=ready
      fi
    else
      readiness=pending
    fi
  fi
fi
# Legislature is dispatched by constitutional sitting() AFTER this check.
# An agent that is idle between sessions is ready, not proven productive.
receipt=$(mktemp "$root/$branch.XXXXXX")
jq -n --arg branch "$branch" --arg id "$id" --arg duty "$duty" \
  --arg key "$key" --arg state "$agent_state" --arg readiness "$readiness" \
  --arg model "$model" --arg variant "$variant" \
  --argjson at "$now" --argjson cycle_ok "$cycle_ok" \
  '{branch:$branch,seat:$key,agent_id:$id,duty:$duty,observed_at:$at,
    readiness:$readiness,agent_state:$state,cycle_accepted:$cycle_ok,
    model:$model,variant:$variant,
    caveat:"readiness_not_proof_of_agent_progress_or_completed_work"}' > "$receipt"
mv -f "$receipt" "$root/$branch.json"
if [ "$readiness" = unhealthy ]; then
  echo "Viche: $branch branch unhealthy (agent=$agent_state, cycle=$cycle_ok)" >&2
  exit 1
fi
printf 'Viche: %s branch %s (agent=%s)\n' "$branch" "$readiness" "$id"
