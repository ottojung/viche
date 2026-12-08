#!/bin/sh
# Branch and parliamentary appointment lifecycle.
# One coherent command owns bootstrap, liveness, and health observations.
# Usage: branch.sh bootstrap OFFICE | liveness BRANCH | health | parliament clerk|seat ...

# Record a single observed terminal invocation through the shared ledger.
# The ordinary branch requires evidence capture before proceeding; the
# parliamentary path preserves its established best-effort capture behavior.
record_terminal() {
  rt_root=$1 rt_key=$2 rt_id=$3 rt_cwd=$4 rt_meta=$5 rt_now=$6 rt_strict=$7
  rt_kind=$(printf '%s\n' "$rt_meta" | jq -r '.state')
  rt_reason=$(printf '%s\n' "$rt_meta" | jq -r '.backend_error.classification // ""')
  rt_transient=$(printf '%s\n' "$rt_meta" | jq -r '.backend_error.transient // false')
  rt_invocation=$(printf '%s\n' "$rt_meta" | jq -r '.invocation_id // .run_id // .finished_at // ""')
  rt_finished=$(printf '%s\n' "$rt_meta" | jq -r '.finished_at // ""')
  case "$rt_kind" in
    failed|stopped|killed) ;;
    *) return 0 ;;
  esac
  if ! oc_capture_terminal_evidence "$town" "$rt_key" "$rt_id" "$rt_cwd" "$rt_meta"; then
    [ "$rt_strict" != yes ] || return 1
  fi
  rt_evidence=$(oc_terminal_evidence_path "$rt_id")
  if [ "$rt_kind" = failed ] && oc_is_transient "$rt_reason" "$rt_transient"; then
    rt_retry=$(printf '%s\n' "$rt_meta" | jq -r 'if .backend_error.automatic_retry_safe == true and .backend_error.transient == true then "yes" else "no" end')
    oc_record_failure "$rt_root" "$rt_key" "$rt_id" "$rt_invocation" "$rt_reason" "$rt_finished" "$rt_retry" "$rt_now" "$rt_cwd" "$rt_kind" "$rt_transient" "$rt_evidence" || return 1
    [ "$rt_retry" = yes ] || oc_mark_unsafe_hold "$rt_root" "$rt_key" "$rt_id" "$rt_invocation"
  else
    if ! oc_record_failure "$rt_root" "$rt_key" "$rt_id" "$rt_invocation" "$rt_reason" "$rt_finished" no "$rt_now" "$rt_cwd" "$rt_kind" "$rt_transient" "$rt_evidence"; then
      if [ "$rt_kind" = failed ] && [ "$rt_strict" = yes ]; then return 1; fi
    fi
    if [ "$rt_kind" = failed ]; then oc_surface_permanent "$rt_root" "$rt_id" "$rt_reason"; fi
  fi
}

bootstrap() (
# Independent durable government offices, never parliamentary voting seats.
set -eu
[ "$#" -eq 1 ] || exit 2
branch=$1
case "$branch" in
  executive) id=c1e00002; title=Executive ;;
  judiciary) id=c1e00008; title=Judiciary ;;
  innovation-centre)
    id=c1e00011; title="Legislative Innovation Centre"
    if grep -Eq '^## Act [0-9]+ — Executive Innovation Office Act \((re-)?enacted ' \
        "${VICHE_TOWN_ROOT:-/var/lib/lubko/wd/viche}/government/LAWS.md" 2>/dev/null; then
      title="Executive Innovation Office"
    fi ;;
  economy) id=c1e00012; title="Ministry of Economy" ;;
  statistics) id=c1e00013; title="Statistics Bureau" ;;
  foresight) id=c1e00014; title="Foresight Institute" ;;
  strategy) id=c1e00015; title="Ministry of Strategic Development" ;;
  spying) id=c1e00016; title="Ministry of Spying" ;;
  *) exit 2 ;;
esac
town=${VICHE_TOWN_ROOT:-/var/lib/lubko/wd/viche}
seats=${VICHE_SEATS_ROOT:-/var/lib/lubko/wd/viche-seats}
state=${VICHE_STATE_ROOT:-/var/lib/lubko/wd/viche-state}
liv=$state/liveness
cwd=$seats/branches/$branch
# Act 25: the old Innovation Centre worktree is historical. Once the dedicated
# Executive worktree exists, bootstrap/liveness must inspect the active one.
if [ "$branch" = innovation-centre ] &&
   { [ -f "$seats/branches/innovation-office/.git" ] ||
     [ -d "$seats/branches/innovation-office/.git" ]; }; then
  cwd=$seats/branches/innovation-office
fi
if cut -f 1 "$town/government/seats.tsv" | grep -Fxq "$id"; then
  echo "Office $branch must never share a parliamentary voting seat" >&2
  exit 1
fi
if [ ! -f "$cwd/.git" ] && [ ! -d "$cwd/.git" ]; then
  if [ -d "$cwd" ] && [ -n "$(ls -A "$cwd")" ]; then
    echo "Refusing to replace occupied office worktree: $cwd" >&2
    exit 1
  fi
  mkdir -p "$(dirname "$cwd")"
  git -C "$town" worktree add --detach "$cwd" HEAD
fi
. "$(CDPATH= cd "$(dirname "$0")" && pwd -P)/office-continuity.sh"
mkdir -p "$liv"
umask 077
id=$(/bin/sh "$town/government/appointments.sh" ensure "$branch")
meta=$(antonina agent status --id "$id" --json)
now=$(date +%s)
mode=$(printf '%s\n' "$meta" | jq -r '.state')
record_terminal "$liv" "$branch" "$id" "$cwd" "$meta" "$now" yes || exit 1
oc_commit_age_signal "$liv" "$id" "$cwd" "$now"
# Act 19 §3.1: the reset decision is decidable from the failure record alone
# and does not depend on the currently-observed state. An oscillating agent
# (failed -> re-dispatched -> running) is reset once it accumulates the
# threshold of consecutive transient failures inside the window.
oc_worktree=$cwd
reset_due=false
if oc_reset_due "$liv" "$branch" "$now"; then reset_due=true; fi
if [ "$reset_due" = true ]; then
  snapshot=$(mktemp -d "$liv/branch-$id-recovery-XXXXXX")
  printf '%s\n' "$meta" > "$snapshot/status.json"
  antonina agent log --id "$id" --lines 200 > "$snapshot/log.txt" 2>&1 || :
  git -C "$cwd" status --short > "$snapshot/worktree.txt"
  oc_quiesce_for_reset "$id" || exit 1
  id=$(/bin/sh "$town/government/appointments.sh" replace "$branch" "$id" branch-bootstrap act19_failure_threshold 'Act 19 threshold reset after durable failure evidence and quiescence')
  printf '%s\n' "$now" > "$liv/last-reset-$branch"
  meta=$(antonina agent status --id "$id" --json)
  oc_clear_failures "$liv" "$branch"
  printf '%s branch=%s session_reset=failure_count threshold=%s window=%s cooldown=%s evidence=%s\n' \
    "$(date -u +%FT%TZ)" "$branch" "$oc_threshold" "$oc_window" "$oc_cooldown" "$snapshot" \
    >> "$liv/recoveries.log"
  reset_due=true
  # The single replacement above completed this reset.
fi
# A terminal appointment alone never authorizes a new appointment: the shared
# supervisor decision point (inside terminal-continuity) reads the
# single-source per-office ledger and replaces only when it is due (Act 19
# §3.1 threshold, or aged terminal-continuity reconcile). When it is not due
# the office keeps its terminal appointment and the boot proceeds.
if [ "$reset_due" != true ] &&
   { [ "$mode" = failed ] || [ "$mode" = stopped ] || [ "$mode" = killed ]; } &&
   [ -f "$town/government/terminal-continuity.sh" ]; then
  /bin/sh "$town/government/terminal-continuity.sh" recover "$branch" || :
  id=$(/bin/sh "$town/government/appointments.sh" resolve "$branch")
  meta=$(antonina agent status --id "$id" --json)
fi
# Antonina selects the provider/model/variant under its own current policy.
# Appointment validity is determined by the managed agent state, not a pin.
)

liveness() (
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
case "$branch" in
  legislature)
    key=$(sed -n '1s/[[:space:]].*//p' "$town/government/seats.tsv")
    program=branch.sh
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
  /bin/sh "$town/government/branch.sh" bootstrap "$branch" > "$root/$branch-bootstrap.log" 2>&1 || bootstrap_ok=false
fi
id=
if [ "$branch" = legislature ]; then
  clerk_script=$town/government/branch.sh
  [ -f "$clerk_script" ] && /bin/sh "$clerk_script" parliament clerk || bootstrap_ok=false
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
  if [ "$branch" = legislature ]; then
    if /bin/sh "$town/government/branch.sh" parliament clerk > "$root/$branch-cycle.log" 2>&1; then cycle_ok=true; fi
  elif /bin/sh "$town/government/$program" > "$root/$branch-cycle.log" 2>&1; then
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
)

health() (
# Aggregate objective branch readiness; failure mandates inquiry, not punishment.
set -eu
state=${VICHE_STATE_ROOT:-/var/lib/lubko/wd/viche-state}
root=$state/branches
mkdir -p "$root"
now=${VICHE_BRANCH_NOW:-$(date +%s)}
max_age=${VICHE_BRANCH_MAX_AGE:-1800}
case "$now:$max_age" in *[!0-9:]*|:*|*:) exit 2;; esac
signals=
for branch in legislature executive judiciary; do
  path=$root/$branch.json
  if [ ! -s "$path" ]; then
    signals="${signals}${signals:+,}${branch}_missing"
    continue
  fi
  valid=$(jq -r --arg b "$branch" 'if .branch==$b and (.observed_at|type=="number") and
    (.readiness=="running" or .readiness=="ready" or .readiness=="unhealthy" or .readiness=="pending")
    then "yes" else "no" end' "$path" 2>/dev/null) || valid=no
  if [ "$valid" != yes ]; then
    signals="${signals}${signals:+,}${branch}_unreadable"
    continue
  fi
  at=$(jq -r '.observed_at' "$path")
  readiness=$(jq -r '.readiness' "$path")
  if [ "$at" -gt "$now" ] || [ $((now-at)) -gt "$max_age" ]; then
    signals="${signals}${signals:+,}${branch}_stale"
  elif [ "$readiness" = unhealthy ]; then
    signals="${signals}${signals:+,}${branch}_unhealthy"
  fi
done
# Mandatory legislative sub-institution. It is not a fourth government branch.
if [ -f "$state/inaugurated" ]; then
  innovation=$state/legislature/innovation-centre/health.json
  mode=legislative
  town=$(printenv VICHE_TOWN_ROOT || printf '%s\n' /var/lib/lubko/wd/viche)
  if grep -Eq '^## Act [0-9]+ — Executive Innovation Office Act \((re-)?enacted ' "$town/government/LAWS.md"; then
    innovation=$state/executive/innovation-office/health.json
    mode=executive
  fi
  if [ ! -s "$innovation" ]; then
    signals="${signals}${signals:+,}innovation_missing"
  else
    valid=$(jq -r --arg mode "$mode" '
      if .office=="innovation-centre" and .voting_seat==false and
         (($mode=="executive" and .executive_office==true and .legislative_branch==false and .controlled_by=="executive")
           or ($mode=="legislative" and .legislative_branch==true and .separate_summons==true)) and
         (.observed_at|type=="number") and (.last_dispatch_at|type=="number") and
         (.readiness=="running" or .readiness=="ready" or .readiness=="dispatched")
      then "yes" else "no" end' "$innovation" 2>/dev/null) || valid=no
    if [ "$valid" != yes ]; then
      signals="${signals}${signals:+,}innovation_unhealthy"
    else
      observed=$(jq -r '.observed_at' "$innovation")
      last=$(jq -r '.last_dispatch_at' "$innovation")
      mode=$(jq -r '.readiness' "$innovation")
      if [ "$observed" -gt "$now" ] || [ $((now-observed)) -gt "$max_age" ]; then
        signals="${signals}${signals:+,}innovation_stale"
      elif [ "$last" -eq 0 ] ||
        { [ "$mode" = ready ] && [ $((now-last)) -gt 28800 ]; }; then
        signals="${signals}${signals:+,}innovation_not_dispatched"
      fi
    fi
  fi
fi
# Monitoring is itself a fallible dependency: lack of positive evidence
# is evidence against declaring this town healthy.
evidence_age=${VICHE_EVIDENCE_MAX_AGE:-1200}
case "$evidence_age" in ''|*[!0-9]*) exit 2;; esac
# The evidence files below are stamped by independent, concurrently-running
# processes (the institutional-case collector stamps index.json; the Judiciary
# measurement and outcomes writers stamp their own files). Each process reads
# the clock at a slightly different instant, so a file can legitimately carry an
# observed_at a second or two ahead of the $now captured at this probe's start.
# Requiring at <= now then raises a spurious *_stale signal and a corrective
# case even though the evidence is freshly refreshed. Tolerate a small, bounded
# future skew while still rejecting grossly future-dated (broken/lying) stamps
# and evidence older than evidence_age. This does not weaken the staleness
# check: a stamp more than future_tolerance ahead, or older than evidence_age,
# still fails closed.
future_tolerance=${VICHE_EVIDENCE_FUTURE_TOLERANCE:-60}
case "$future_tolerance" in ''|*[!0-9]*) exit 2;; esac
fresh_evidence() {
  [ -s "$1" ] || return 1
  at=$(jq -er '.observed_at | select(type=="number" and .>=0)' "$1" 2>/dev/null) || return 1
  case "$at" in ''|*[!0-9]*) return 1;; esac
  skew=$((at - now))
  [ "$skew" -le "$future_tolerance" ] && [ $((now-at)) -le "$evidence_age" ]
}
if ! command -v python3 >/dev/null 2>&1 ||
   ! python3 -c 'import json, pathlib' >/dev/null 2>&1; then
  signals="${signals}${signals:+,}python_runtime_unhealthy"
fi
for observation in "outcomes:$state/institutional-outcomes/latest.json" "institutional_cases:$state/institutional-cases/index.json" "judiciary_measurements:$state/branches/judiciary-measurements.json"; do
  evidence_name=${observation%%:*}
  evidence_path=${observation#*:}
  if ! fresh_evidence "$evidence_path"; then
    signals="${signals}${signals:+,}${evidence_name}_stale"
  fi
done
# Unreviewed agent impediments are unresolved adverse evidence. A reviewer's
# own disposition or addendum is an answer, not a pending question, and must
# not hold the signal red forever. This is a deterministic filename convention
# because the mailbox has no metadata sidecar; it does not remove or rewrite
# any preserved report.
mailbox_dir="$state/oversight/judiciary-mailbox/inbox"
pending_mailbox=no
if [ -d "$mailbox_dir" ]; then
  for mailbox_file in "$mailbox_dir"/*.md; do
    [ -f "$mailbox_file" ] || continue
    mailbox_name=$(basename "$mailbox_file")
    case "$mailbox_name" in
      *disposition*|*addendum*) continue ;;
    esac
    pending_mailbox=yes
    break
  done
fi
if [ "$pending_mailbox" = yes ]; then
  signals="${signals}${signals:+,}judiciary_mailbox_pending"
fi
printf '%s\t%s\n' "$now" "${signals:-clear}" >> "$root/observations.tsv"
if [ -z "$signals" ]; then
  if [ -s "$root/incident.json" ]; then
    jq -c --argjson at "$now" '. + {cleared_at:$at,closure:"readiness_restored_not_delivery_verified"}' \
      "$root/incident.json" >> "$root/history.jsonl"
    rm -f "$root/incident.json"
  fi
  exit 0
fi
tmp=$(mktemp "$root/incident.XXXXXXXX")
jq -n --argjson at "$now" --arg s "$signals" \
  '{observed_at:$at,signals:($s|split(",")),
    assessment:"mandatory_branch_inquiry_not_proof_of_misconduct",
    caveat:"running_agent_not_proof_of_useful_work"}' > "$tmp"
mv -f "$tmp" "$root/incident.json"
echo "Viche: branch health inquiry: $signals" >&2
exit 1
)

parliament() (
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
mkdir -p "$root"
. "$(CDPATH= cd "$(dirname "$0")" && pwd -P)/office-continuity.sh"
now=$(date +%s)
terminal=false
case "$kind" in failed|stopped|killed) terminal=true;; esac
record_terminal "$root" "$seat_id" "$id" "$seat" "$meta" "$now" no || exit 1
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
)


case "${1:-}" in
  bootstrap|liveness|health|parliament)
    command=$1; shift; "$command" "$@" ;;
  *) echo "usage: branch.sh bootstrap|liveness|health|parliament ..." >&2; exit 2 ;;
esac
