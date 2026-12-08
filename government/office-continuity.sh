#!/bin/sh
# Act 19 (Office Continuity and Handoff Integrity Act) §3 shared supervisor
# helpers. Sourced by the office supervisors; never executed directly.
# POSIX /bin/sh only: no `local`, no bashisms, no top-level side effects.
# All variables are prefixed oc_ so callers are not clobbered.
#
# Topology: `liveness/failures/events.tsv` is the SINGLE-SOURCE per-office
# failure-event recorder (one durable, append-only ledger per office).
# `oc_supervisor_replacement_due` is the SINGLE supervisor decision point:
# every path that might replace an appointment (branch-bootstrap,
# terminal-continuity, seat-liveness, clerk-liveness, sitting) consults it,
# so a terminal appointment by itself never authorizes a new disposable
# Antonina ID or a registry overwrite.
#
# §3.1 starting values set by the Legislature (records/bills/office-continuity-act.md):
#   oc_threshold consecutive transient failures, oc_window seconds (30 min),
#   oc_cooldown seconds between resets for the same office (1800 s).
# Retuning is a recorded, Judiciary-reviewed change to this file, not a silent knob.

oc_threshold=3
oc_window=1800
oc_cooldown=1800

# A failure counts toward the reset only when the runtime classifies it as
# transient: the observed classes from the 2026-10-17 API-key expiry
# (unrecognized_backend_failure) and endpoint outages, or any classification
# whose `transient` flag is true. Everything else is permanent: surfaced, never
# silently reset.
oc_is_transient() {
  [ "$2" = true ] && return 0
  case "$1" in
    upstream_endpoint_unavailable|unrecognized_backend_failure) return 0 ;;
  esac
  return 1
}

# Record a terminal invocation once, independently of its disposable agent ID.
# Event identity is (agent ID, finished_at, invocation id when supplied). This
# makes repeated polling idempotent while preserving separate runs of one agent.
# Line format (tab-separated, append-only):
#   finished_seconds office agent_id invocation classification retry_safe
#   head terminal_state transient_flag evidence_path
# terminal_state (failed|stopped|killed) and the trailing columns are
# optional: legacy rows without them stay readable. Supervisors record every
# terminal appointment event (failed/stopped/killed) so the ledger is the
# single source of terminal events; the supervisor decision point below reads
# it. Progress guard (§3.1.2): a durable commit since the previous failure
# breaks the consecutive streak, so the record is truncated before appending.
oc_record_failure() {
  # $1 liveness dir, $2 office key, $3 agent id, $4 invocation identity,
  # $5 classification, $6 finished_at, $7 retry-safe (yes/no), $8 now,
  # $9 workdir, $10 terminal_state, $11 transient flag, $12 evidence path.
  mkdir -p "$1/failures" || return 1
  oc_log=$1/failures/events.tsv
  oc_sha=$(git -C "$9" rev-parse HEAD 2>/dev/null || printf -- -)
  if [ -n "$4" ]; then oc_event=$4; elif [ -n "$6" ] || [ -n "$8" ]; then oc_event=${6:-$8}; else return 1; fi
  if [ -n "$6" ]; then oc_finished=$6; elif [ -n "$8" ]; then oc_finished=$8; else return 1; fi
  case "$oc_event" in ''|*[!a-zA-Z0-9_.:-]*) return 1;; esac
  # Antonina's finished_at is often fractional UNIX seconds. Preserve the
  # exact invocation identity, but use integer seconds for the window math.
  printf '%s\n' "$oc_finished" | grep -Eq '^[0-9]+(\.[0-9]+)?$' || return 1
  oc_finished_seconds=${oc_finished%%.*}
  if [ -s "$oc_log" ] && awk -F '\t' -v office="$2" -v id="$3" -v inv="$oc_event" \
      '$2==office && $3==id && $4==inv {found=1} END {exit !found}' "$oc_log"; then
    return 0
  fi
  # A head transition is durable progress even if a later checkout returns to
  # an earlier commit. Advance the per-office streak watermark before the new
  # event so pre-progress rows can never be counted again.
  oc_head_marker=$1/last-head-$2
  oc_previous_head=
  if [ -s "$oc_head_marker" ]; then
    oc_previous_head=$(cat "$oc_head_marker")
  elif [ -s "$oc_log" ]; then
    oc_previous_head=$(awk -F '\t' -v office="$2" '$2==office {head=$7} END {print head}' "$oc_log")
  fi
  if [ "$oc_sha" != - ] && [ -n "$oc_previous_head" ] && [ "$oc_previous_head" != "$oc_sha" ]; then
    oc_count=$(wc -l < "$oc_log")
    printf '%s\n' "$oc_count" > "$1/reset-sequence-$2"
  fi
  if [ "$oc_sha" != - ]; then printf '%s\n' "$oc_sha" > "$oc_head_marker"; fi
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
    "$oc_finished_seconds" "$2" "$3" "$oc_event" "$5" "$7" "$oc_sha" \
    "${10:-}" "${11:-}" "${12:-}" >> "$oc_log"
  return 0
}

# Ledger evidence path for a departed agent ID: durable terminal evidence is
# retained at $VICHE_STATE_ROOT/appointments/terminal-evidence/<agent_id>
# (the layout appointments.sh writes on replacement and terminal-continuity
# receipts reference).
oc_terminal_evidence_path() {
  # $1 agent id
  printf 'appointments/terminal-evidence/%s\n' "$1"
}

# Capture durable terminal evidence once per departed agent ID. Idempotent:
# evidence captured during a replacement (appointments.sh) or an earlier
# observation is not recaptured. Supervisors call this before
# oc_record_failure so the ledger row can reference real evidence for every
# terminal event, replaced or not.
oc_capture_terminal_evidence() {
  # $1 town, $2 office, $3 agent id, $4 cwd, $5 meta JSON
  [ -f "$1/government/appointments.sh" ] || return 0
  if [ -d "${VICHE_STATE_ROOT:-/var/lib/lubko/wd/viche-state}/appointments/terminal-evidence/$3" ]; then
    return 0
  fi
  printf '%s\n' "$5" | /bin/sh "$1/government/appointments.sh" terminal-evidence "$2" "$3" "$4" >/dev/null 2>&1 || :
  return 0
}

# Before a lawful threshold reset, require the existing invocation to be
# quiescent so two live agents cannot edit the same seat worktree. Stop only
# when the current observed invocation is running; preserve evidence first.
oc_quiesce_for_reset() {
  oc_reset_id=$1
  oc_stop_meta=$(antonina agent status --id "$oc_reset_id" --json) || return 1
  oc_stop_state=$(printf '%s\n' "$oc_stop_meta" | jq -er '.state') || return 1
  case "$oc_stop_state" in
    running)
      antonina agent stop --id "$oc_reset_id" >&2 || return 1
      oc_stop_try=0
      while [ "$oc_stop_try" -lt 8 ]; do
        oc_stop_meta=$(antonina agent status --id "$oc_reset_id" --json) || return 1
        oc_stop_state=$(printf '%s\n' "$oc_stop_meta" | jq -er '.state') || return 1
        case "$oc_stop_state" in stopped|killed|failed) return 0 ;; esac
        oc_stop_try=$((oc_stop_try+1))
        sleep 1
      done
      echo "Viche: $oc_reset_id did not quiesce; keeping current appointment" >&2
      return 1 ;;
    idle|clearexit|stopped|killed|failed) return 0 ;;
    *) return 1 ;;
  esac
}

# Decide from the failure record alone (§3.1.5) whether a bounded reset is due:
# at least oc_threshold transient failures inside oc_window, cooldown expired.
# The currently-observed agent state is irrelevant to this decision.
oc_reset_due() {
  # $1 liveness dir, $2 office key, $3 now; returns 0 when a reset is due
  oc_log=$1/failures/events.tsv
  [ -s "$oc_log" ] || return 1
  oc_count=0
  oc_after=0
  if [ -s "$1/reset-sequence-$2" ]; then
    oc_after=$(cat "$1/reset-sequence-$2")
    case "$oc_after" in ''|*[!0-9]*) oc_after=0;; esac
  fi
  oc_now_sha=
  if [ -n "${oc_worktree:-}" ]; then
    oc_now_sha=$(git -C "$oc_worktree" rev-parse HEAD 2>/dev/null || true)
  fi
  oc_line=0
  while IFS="$(printf '\t')" read -r oc_finished oc_office oc_agent oc_inv oc_cls oc_retry_safe oc_sha oc_tstate oc_transient oc_evidence; do
    oc_line=$((oc_line+1))
    [ "$oc_line" -gt "$oc_after" ] || continue
    case "$oc_finished" in ''|*[!0-9]*) continue ;; esac
    [ "$oc_office" = "$2" ] || continue
    # Reset-eligible: an observed terminal failure the runtime classifies as
    # transient. Legacy rows without a stored transient flag stay eligible on
    # their classification (supervisors historically recorded only transient
    # failures); recorded stopped/killed events are never threshold resets.
    if [ -n "$oc_tstate" ] && [ "$oc_tstate" != "failed" ]; then continue; fi
    if [ -n "$oc_transient" ]; then
      if ! oc_is_transient "$oc_cls" "$oc_transient"; then continue; fi
    else
      oc_is_transient "$oc_cls" "" >/dev/null 2>&1 || continue
    fi
    if [ -n "$oc_now_sha" ] && [ "$oc_sha" != "$oc_now_sha" ]; then continue; fi
    if [ $((oc_finished + oc_window)) -gt "$3" ]; then
      oc_count=$((oc_count + 1))
    fi
  done < "$oc_log"
  [ "$oc_count" -ge "$oc_threshold" ] || return 1
  oc_last=0
  if [ -s "$1/last-reset-$2" ]; then
  oc_last=$(cat "$1/last-reset-$2")
    case "$oc_last" in ''|*[!0-9]*) oc_last=0 ;; esac
  fi
  [ $((oc_last + oc_cooldown)) -le "$3" ] || return 1
  return 0
}

# THE supervisor decision point (Act 19 §3, single-source per-office ledger):
# consults the durable failure ledger; a terminal appointment by itself NEVER
# authorizes a new Antonina ID or a registry overwrite. Replacement is due
# when either:
#   (1) the Act 19 §3.1 threshold reset is due (oc_reset_due); or
#   (2) terminal continuity is due: the office is terminally dead
#       ($4 in failed|stopped|killed), the ledger has a recorded terminal
#       event for this office, that event has aged past oc_cooldown (no
#       immediate replacement of a freshly dead office), and no reset has
#       been recorded for the office since that event (the replacement
#       boundary).
# Every path that might replace an appointment (branch-bootstrap,
# terminal-continuity, seat-liveness, clerk-liveness, sitting) must consult
# this function first.
oc_supervisor_replacement_due() {
  # $1 liveness dir, $2 office, $3 now, $4 terminal state
  if oc_reset_due "$1" "$2" "$3"; then
    return 0
  fi
  case "$4" in
    failed|stopped|killed) : ;;
    *) return 1 ;;
  esac
  oc_log=$1/failures/events.tsv
  [ -s "$oc_log" ] || return 1
  oc_newest=0
  while IFS="$(printf '\t')" read -r oc_f1 oc_f2 oc_f3 oc_f4 oc_f5 oc_f6 oc_f7 oc_tstate oc_transient oc_evidence; do
    [ "$oc_f2" = "$2" ] || continue
    # A legacy row predates the terminal columns and records an observed
    # terminal failure; treat it as failed rather than stranding an office
    # whose newest event can never become replaceable.
    case "$oc_tstate" in
      failed|stopped|killed|'') : ;;
      *) continue ;;
    esac
    case "$oc_f1" in ''|*[!0-9]*) continue ;; esac
    if [ "$oc_f1" -gt "$oc_newest" ]; then
      oc_newest=$oc_f1
      :
    fi
  done < "$oc_log"
  [ "$oc_newest" -gt 0 ] || return 1
  # The office is replaced only after its newest terminal event ages past
  # the cooldown; a fresh terminal event never triggers an immediate swap.
  [ $((oc_newest + oc_cooldown)) -gt "$3" ] && return 1
  oc_last_reset=0
  if [ -s "$1/last-reset-$2" ]; then
    oc_last_reset=$(cat "$1/last-reset-$2")
    case "$oc_last_reset" in ''|*[!0-9]*) oc_last_reset=0 ;; esac
  fi
  # A reset recorded since the terminal event means the office is already
  # being re-established; do not replace it again while it is alive.
  [ "$oc_last_reset" -lt "$oc_newest" ] || return 1
  return 0
}

# Clear the consecutive-failure record after a reset so the next streak starts
# at zero. History remains auditable in recoveries.log and the incident log.
oc_clear_failures() {
  # Keep the append-only history and establish the next per-office streak
  # boundary at the event ledger's current end.
  mkdir -p "$1/failures" || return 1
  oc_log=$1/failures/events.tsv
  oc_count=0
  [ ! -f "$oc_log" ] || oc_count=$(wc -l < "$oc_log")
  printf '%s\n' "$oc_count" > "$1/reset-sequence-$2"
  return 0
}

# --- Act 35 §6(4) hold registry (shared reader and writer) ------------------
# One implementation for every enforcing program. The authoritative registry
# is append-only:
#
#   LIVENESS/holds/<office>/<hold-id>.hold    structured record, key=value lines
#   LIVENESS/unsafe-holds/<office>            legacy 3-field lines (compat only)
#
# A structured record carries office, owner, reason, start, expiry (epoch
# seconds) and enforcement (the read paths that consult it), plus optional
# status (active|cleared|expired|renewed|replaced), protected (0|1) and
# protected_by (the office that recorded a §2(5) determination).
#
# Legacy 3-field lines have no owner or expiry. They are preserved and
# surfaced as VOID, never silently treated as a valid hold or as absent:
# Act 35 §6(3) makes an administrative hold without owner or expiry void, so
# it may not stop work. A structured record written alongside it governs.
#
# hold_blocks OFFICE [LIVENESS_DIR]
#   0  blocked: a valid unexpired hold, or a protected control past expiry
#      whose protection was recorded by a competent office other than the
#      enforcer
#   1  not blocked: no hold, or only void/expired-administrative/inactive holds
#   2  fail-safe blocked: the registry is unreadable or a record is malformed
# Prints a one-line reason for every non-trivial decision. No writes.
hold_blocks() {
  oc_h_office=$1
  oc_h_live=${2:-${VICHE_STATE_ROOT:-/var/lib/lubko/wd/viche-state}/liveness}
  oc_h_now=$(date +%s)
  oc_h_block=0
  oc_h_corrupt=0

  oc_h_dir=$oc_h_live/holds/$oc_h_office
  if [ -e "$oc_h_dir" ]; then
    if [ ! -d "$oc_h_dir" ] || [ ! -r "$oc_h_dir" ] || [ ! -x "$oc_h_dir" ]; then
      echo "HOLD-FAIL-SAFE office=$oc_h_office registry-unreadable"
      return 2
    fi
    # A clear/replace event is append-only: it keeps the original record and
    # names it in supersedes=<id>. Collect target=clearer first so an active
    # record and its later clear event can be resolved together, and so the
    # reader can check that a protected control was cleared by the office
    # competent under its own law (Act 35 §6(5)), not merely by any writer.
    oc_h_superseded=$(awk '
      function emit() {
        if (sup == "") return
        n=split(sup,a,",")
        for (j=1;j<=n;j++) if (a[j]!="") print a[j] "=" own
        sup=""; own=""
      }
      FNR==1 { emit() }
      { line=$0; sub(/\r$/,"",line)
        if (line ~ /^[[:space:]]*$/ || line ~ /^#/) next
        i=index(line,"=")
        if (i==0) next
        k=substr(line,1,i-1); v=substr(line,i+1)
        if (k=="owner") own=v
        else if (k=="supersedes") sup=(sup=="" ? v : sup "," v) }
      END { emit() }' \
      "$oc_h_dir"/* 2>/dev/null | sort -u | tr '\n' ' ')
    for oc_h_f in "$oc_h_dir"/*; do
      [ -e "$oc_h_f" ] || continue
      oc_h_name=${oc_h_f##*/}
      if [ -d "$oc_h_f" ]; then
        oc_h_corrupt=1
        echo "HOLD-CORRUPT office=$oc_h_office file=$oc_h_name unexpected-directory"
        continue
      fi
      case $oc_h_name in
        *.hold) ;;
        *) oc_h_corrupt=1
           echo "HOLD-CORRUPT office=$oc_h_office file=$oc_h_name unexpected-file"
           continue ;;
      esac
      if [ ! -r "$oc_h_f" ]; then
        oc_h_corrupt=1
        echo "HOLD-CORRUPT office=$oc_h_office file=$oc_h_name unreadable"
        continue
      fi
      oc_h_line=$(awk -v now="$oc_h_now" -v office="$oc_h_office" -v superseded="$oc_h_superseded" '
        BEGIN { n=split(superseded,ss," "); for (j=1;j<=n;j++) if (ss[j]!="") {
                  i=index(ss[j],"="); id=substr(ss[j],1,i-1); cl=substr(ss[j],i+1)
                  sup[id]=sup[id] " " cl " " } }
        { line=$0; sub(/\r$/,"",line)
          if (line ~ /^[[:space:]]*$/ || line ~ /^#/) next
          i=index(line,"=")
          if (i==0) { bad=1; next }
          k=substr(line,1,i-1); v=substr(line,i+1)
          if (k=="id") id=v
          else if (k=="owner") o=v
          else if (k=="reason") r=v
          else if (k=="start") s=v
          else if (k=="expiry") e=v
          else if (k=="enforcement") en=v
          else if (k=="status") st=v
          else if (k=="protected") p=v
          else if (k=="protected_by") pb=v }
        END {
          if (bad) { print "malformed\t\t\t\t\t"; exit }
          if (id != "" && (id in sup)) {
            # Act 35 §6(5): a protected control may be cleared only by the
            # office competent under its own law (protected_by). Any other
            # clear event is ignored and the control remains in force.
            if (p==1 && pb!="" && pb!=office && index(sup[id], " " pb " ") == 0) {
              # not competent: fall through to active/expired evaluation
            } else {
              print "superseded\t" o "\t" e "\t" p "\t" pb "\t" en; exit } }
          if (st=="" || st=="active") {
            if (o=="" || r=="" || s=="" || e=="" || en=="") {
              print "void\t" o "\t" e "\t" p "\t" pb "\t" en; exit }
            if (s !~ /^[0-9]+$/ || e !~ /^[0-9]+$/) {
              print "malformed\t" o "\t" e "\t" p "\t" pb "\t" en; exit }
            # Act 35 §2(5): this Act does not set a protected control expiry,
            # and only a competent office other than the enforcer may record
            # that determination.
            if (e <= now && !(p==1 && pb!="" && pb!=office)) {
              print "expired\t" o "\t" e "\t" p "\t" pb "\t" en; exit }
            print "active\t" o "\t" e "\t" p "\t" pb "\t" en; exit
          }
          if (st=="cleared" || st=="expired" || st=="renewed" || st=="replaced") {
            print "inactive\t" o "\t" e "\t" p "\t" pb "\t" en; exit }
          print "malformed\t" o "\t" e "\t" p "\t" pb "\t" en
        }' "$oc_h_f")
      oc_h_status=$(printf '%s\n' "$oc_h_line" | cut -f1)
      oc_h_owner=$(printf '%s\n' "$oc_h_line" | cut -f2)
      oc_h_expiry=$(printf '%s\n' "$oc_h_line" | cut -f3)
      oc_h_prot=$(printf '%s\n' "$oc_h_line" | cut -f4)
      oc_h_pby=$(printf '%s\n' "$oc_h_line" | cut -f5)
      case $oc_h_status in
        active)
          if [ "$oc_h_prot" = 1 ] && [ -n "$oc_h_pby" ] && [ "$oc_h_pby" != "$oc_h_office" ]; then
            oc_h_block=1
            echo "HOLD-BLOCK office=$oc_h_office file=$oc_h_name protected-by=$oc_h_pby expiry=$oc_h_expiry"
          else
            oc_h_block=1
            echo "HOLD-BLOCK office=$oc_h_office file=$oc_h_name owner=$oc_h_owner expiry=$oc_h_expiry"
          fi ;;
        void)
          echo "HOLD-VOID office=$oc_h_office file=$oc_h_name missing-required-field" ;;
        expired)
          echo "HOLD-EXPIRED office=$oc_h_office file=$oc_h_name expiry=$oc_h_expiry" ;;
        inactive|superseded) : ;;
        *)
          oc_h_corrupt=1
          echo "HOLD-CORRUPT office=$oc_h_office file=$oc_h_name unparseable" ;;
      esac
    done
  fi

  # Legacy compatibility path. Bytes are preserved; a nonempty legacy file is
  # reported as void rather than silently ignored or treated as valid.
  oc_h_legacy=$oc_h_live/unsafe-holds/$oc_h_office
  if [ -e "$oc_h_legacy" ]; then
    if [ -d "$oc_h_legacy" ] || [ ! -r "$oc_h_legacy" ]; then
      oc_h_corrupt=1
      echo "HOLD-CORRUPT office=$oc_h_office file=unsafe-holds unreadable"
    elif [ -s "$oc_h_legacy" ]; then
      oc_h_n=$(awk 'NF {n++} END {print n+0}' "$oc_h_legacy")
      if [ "$oc_h_n" -gt 0 ]; then
        echo "HOLD-VOID-LEGACY office=$oc_h_office lines=$oc_h_n unowned-legacy-format"
      fi
    fi
  fi

  [ "$oc_h_corrupt" = 1 ] && return 2
  [ "$oc_h_block" = 1 ] && return 0
  return 1
}

# Convenience predicate: true only when no active hold and the registry is
# readable. A fail-safe registry defect is NOT clear.
hold_clear() {
  hold_blocks "$@"
  oc_h_rc=$?
  [ "$oc_h_rc" -eq 1 ]
}

# Stable projection of every hold key under a liveness dir (structured and
# legacy), with the reader's decision. Used by dispatch-skip fingerprints so a
# registry change is an input change and a defect is never optimized away.
hold_registry_digest() {
  oc_g_live=${1:-${VICHE_STATE_ROOT:-/var/lib/lubko/wd/viche-state}/liveness}
  {
    for oc_g_f in "$oc_g_live"/holds/* "$oc_g_live"/unsafe-holds/*; do
      [ -e "$oc_g_f" ] || continue
      printf '%s\n' "${oc_g_f##*/}"
    done
  } | sort -u | while IFS= read -r oc_g_office; do
    oc_g_rc=0
    oc_g_msg=$(hold_blocks "$oc_g_office" "$oc_g_live") || oc_g_rc=$?
    printf '%s\t%s\t%s\n' "$oc_g_office" "$oc_g_rc" "$oc_g_msg"
  done
}

# Write one durable structured hold record. Idempotent: an existing record is
# never rewritten, so repeated observations and append-only history survive.
# $1 liveness dir, $2 office, $3 hold id, $4 owner, $5 reason,
# $6 enforcement, [$7 ttl seconds], [$8 protected], [$9 protected_by]
oc_record_hold() {
  oc_w_dir=$1/holds/$2
  mkdir -p "$oc_w_dir" || return 1
  oc_w_id=$(printf '%s' "$3" | tr -c 'A-Za-z0-9._-' '_' | cut -c1-180)
  [ -n "$oc_w_id" ] || oc_w_id=hold
  oc_w_file=$oc_w_dir/$oc_w_id.hold
  if [ -e "$oc_w_file" ]; then
    return 0
  fi
  oc_w_now=$(date +%s)
  oc_w_ttl=${7:-86400}
  case $oc_w_ttl in ''|*[!0-9]*) oc_w_ttl=86400 ;; esac
  oc_w_exp=$((oc_w_now + oc_w_ttl))
  oc_w_tmp=$(mktemp "$oc_w_dir/.tmp.XXXXXX") || return 1
  {
    printf 'office=%s\n' "$2"
    printf 'id=%s\n' "$oc_w_id"
    printf 'owner=%s\n' "$4"
    printf 'reason=%s\n' "$5"
    printf 'start=%s\n' "$oc_w_now"
    printf 'expiry=%s\n' "$oc_w_exp"
    printf 'enforcement=%s\n' "$6"
    printf 'status=active\n'
    [ -z "${8:-}" ] || printf 'protected=%s\n' "$8"
    [ -z "${9:-}" ] || printf 'protected_by=%s\n' "$9"
  } > "$oc_w_tmp" || { rm -f "$oc_w_tmp"; return 1; }
  mv -f "$oc_w_tmp" "$oc_w_file"
}

# Append a clear event for an existing hold. The original record is preserved
# byte-for-byte; the reader retires the named id when it sees supersedes=<id>.
# Idempotent: repeated calls do not add a second clear event for the same id.
# $1 liveness dir, $2 office, $3 hold id, $4 cleared by, [$5 reason]
oc_clear_hold() {
  oc_c_dir=$1/holds/$2
  oc_c_id=$(printf '%s' "$3" | tr -c 'A-Za-z0-9._-' '_' | cut -c1-180)
  [ -n "$oc_c_id" ] || return 1
  [ -f "$oc_c_dir/$oc_c_id.hold" ] || return 1
  if awk -v id="$oc_c_id" -v clearer="$4" '
      function emit() {
        n=split(sup,a,",")
        for (j=1;j<=n;j++) if (a[j]==id && own==clearer) found=1
        sup=""; own=""
      }
      FNR==1 { emit() }
      { line=$0; sub(/\r$/,"",line); i=index(line,"=")
        if (i==0) next
        k=substr(line,1,i-1); v=substr(line,i+1)
        if (k=="owner") own=v
        else if (k=="supersedes") sup=(sup=="" ? v : sup "," v) }
      END { emit(); exit(found?0:1) }' "$oc_c_dir"/*.hold 2>/dev/null; then
    return 0
  fi
  # Act 35 §6(5): a protected control may be cleared only by the office
  # competent under its own law. Do not append a clear event otherwise.
  oc_c_prot=$(awk -F= '$1=="protected"{print $2; exit}' "$oc_c_dir/$oc_c_id.hold" 2>/dev/null | tr -d '\r')
  oc_c_pby=$(awk -F= '$1=="protected_by"{sub(/^[^=]*=/,"");print;exit}' "$oc_c_dir/$oc_c_id.hold" 2>/dev/null | tr -d '\r')
  if [ "$oc_c_prot" = 1 ] && [ -n "$oc_c_pby" ] && [ "$4" != "$oc_c_pby" ]; then
    echo "oc_clear_hold: protected control $oc_c_id may be cleared only by $oc_c_pby" >&2
    return 1
  fi
  oc_c_now=$(date +%s)
  oc_c_event=$oc_c_id.$oc_c_now.cleared
  oc_c_tmp=$(mktemp "$oc_c_dir/.tmp.XXXXXX") || return 1
  {
    printf 'office=%s\n' "$2"
    printf 'id=%s\n' "$oc_c_event"
    printf 'owner=%s\n' "$4"
    printf 'reason=%s\n' "${5:-cleared}"
    printf 'start=%s\n' "$oc_c_now"
    printf 'expiry=%s\n' "$oc_c_now"
    printf 'enforcement=%s\n' 'hold_blocks'
    printf 'status=cleared\n'
    printf 'supersedes=%s\n' "$oc_c_id"
  } > "$oc_c_tmp" || { rm -f "$oc_c_tmp"; return 1; }
  mv -f "$oc_c_tmp" "$oc_c_dir/$oc_c_event.hold"
}

# Mark an unsafe failed invocation as requiring explicit handoff review before
# any new session can dispatch work. The durable intent remains open in the
# handoff queue; this marker prevents an automatic duplicate side effect.
oc_mark_unsafe_hold() {
  # $1 liveness dir, $2 office key, $3 agent id, $4 invocation, [$5 reason]
  mkdir -p "$1/unsafe-holds" || return 1
  oc_hold_file=$1/unsafe-holds/$2
  oc_hold_line=$(printf '%s\t%s\t%s' "$2" "$3" "$4")
  # Repeated 3-minute observations are not new invocations; the same
  # unsafe hold must be recorded ONCE, not 158 times or once per sitting.
  if [ -s "$oc_hold_file" ] && grep -Fxq "$oc_hold_line" "$oc_hold_file"; then
    :
  else
    printf '%s\n' "$oc_hold_line" >> "$oc_hold_file"
  fi
  # The legacy line above is history only; this structured record is the
  # authoritative hold an enforcing program consults.
  oc_hold_id=$(printf '%s-%s-%s' "$2" "$3" "$4" | tr -c 'A-Za-z0-9._-' '_' | cut -c1-180)
  oc_record_hold "$1" "$2" "$oc_hold_id" "${VICHE_HOLD_OWNER:-$2}" \
    "${5:-unsafe-invocation}" \
    'sitting.sh,appointments.sh,office-continuity.sh,executive-cycle.sh,branch.sh'
}

# Surface a permanent or UNCLASSIFIED failure exactly once per agent and
# classification. An absent backend_error is NOT evidence of permanence.
# Durable incident records survive restart without flooding each sitting.
oc_surface_permanent() {
  # $1 liveness dir, $2 agent id, $3 classification
  mkdir -p "$1" || return 1
  case "$2:$3" in *[!a-zA-Z0-9_:-]*|'') return 1;; esac
  if [ -n "$3" ]; then
    oc_kind=permanent_failure
    oc_class=$3
  else
    oc_kind=unclassified_failure
    oc_class=missing_backend_classification
  fi
  # The durable append IS the dedup marker. A crash before appending
  # must not leave a separate empty marker that suppresses future reports.
  # Every seat/agent has its own immutable id; repeated observations of that
  # same incident cannot increment the count. Concurrent record attempts
  # may append the same line twice, but can never erase or suppress it.
  oc_record="id=$2 $oc_kind classification=$oc_class surfaced-not-reset"
  if [ -f "$1/permanent-incidents.log" ] &&
     grep -Fq "$oc_record" "$1/permanent-incidents.log"; then
    return 0
  fi
  printf '%s %s\n' "$(date -u +%FT%TZ)" "$oc_record" >> "$1/permanent-incidents.log" || return 1
  echo "Viche: $oc_kind id=$2 classification=$oc_class surfaced, not reset (Act 19 §3.1)" >&2
  return 0
}

# Per-office commit-age signal (§3.3): recorded only while the office has
# uncommitted work. This is an observation (weak proxy), not a quota: it makes
# bounded work loss visible instead of looking merely "busy".
oc_commit_age_signal() {
  # $1 liveness dir, $2 agent id, $3 workdir, $4 now
  if [ ! -d "$3/.git" ] && [ ! -f "$3/.git" ]; then
    return 0
  fi
  oc_dirty=$(git -C "$3" status --porcelain 2>/dev/null || true)
  [ -n "$oc_dirty" ] || return 0
  oc_head=$(git -C "$3" rev-parse HEAD 2>/dev/null) || return 0
  [ -n "$oc_head" ] || return 0
  oc_cts=$(git -C "$3" show -s --format=%ct "$oc_head" 2>/dev/null) || return 0
  case "$oc_cts" in ''|*[!0-9]*) return 0 ;; esac
  mkdir -p "$1/commit-age" || return 1
  oc_age=$(($4 - oc_cts))
  printf '%s id=%s head=%s commit_age_seconds=%s uncommitted=yes\n' \
    "$(date -u +%FT%TZ)" "$2" "$oc_head" "$oc_age" >> "$1/commit-age.log"
  printf '%s %s %s\n' "$4" "$oc_cts" "$oc_head" > "$1/commit-age/$2"
  return 0
}

# Bounded observation of managed agent state. Observation alone never grants dispatch authority.
# Shared POSIX helpers for probing a managed Antonina agent's state.
# Sourced, never executed. No network, no scheduler, no state of its own.
#
# Why: Antonina intermittently reports state "unknown" (or fails the status
# query) while a session transitions or recovers. One such sample is not
# evidence that an office is dead, and it is also not evidence that it is idle.
# Callers must therefore re-probe boundedly and then decide; this helper only
# reports what was observed and never invents a state.
#
# agent_state_probe <agent-id> [retries] [delay-seconds]
#   Sets:
#     AGENT_STATE           final observed state, or "unknown"
#     AGENT_STATE_ATTEMPTS  number of status probes performed
#     AGENT_STATE_REASON    why the final value is not a recognized state
#     AGENT_STATE_RAW       single-line, truncated last raw status
#     AGENT_STATE_META      last raw status JSON, or empty
#   Always returns 0.
agent_state_probe() {
  as_id=$1
  as_retries=${2:-3}
  as_delay=${3:-1}
  case "$as_retries" in ''|*[!0-9]*|0) as_retries=1 ;; esac
  case "$as_delay" in ''|*[!0-9]*) as_delay=1 ;; esac
  AGENT_STATE_ATTEMPTS=0
  AGENT_STATE_REASON=
  AGENT_STATE_RAW=
  AGENT_STATE=
  AGENT_STATE_META=
  while [ "$AGENT_STATE_ATTEMPTS" -lt "$as_retries" ]; do
    AGENT_STATE_ATTEMPTS=$((AGENT_STATE_ATTEMPTS + 1))
    if as_meta=$(antonina agent status --id "$as_id" --json 2>/dev/null); then
      AGENT_STATE_META=$as_meta
      AGENT_STATE_RAW=$(printf '%s' "$as_meta" | tr '\n' ' ' | cut -c1-200)
      AGENT_STATE=$(printf '%s\n' "$as_meta" | jq -r '.state // empty' 2>/dev/null) || AGENT_STATE=
      [ -n "$AGENT_STATE" ] || AGENT_STATE=unknown
    else
      AGENT_STATE=unknown
      AGENT_STATE_REASON="status query failed"
    fi
    case "$AGENT_STATE" in
      unknown) [ -n "$AGENT_STATE_REASON" ] || AGENT_STATE_REASON="agent reports 'unknown'" ;;
      *) return 0 ;;
    esac
    [ "$AGENT_STATE_ATTEMPTS" -lt "$as_retries" ] || break
    sleep "$as_delay"
  done
  return 0
}

# dispatch_failure_log <logfile>
# Surface the captured dispatch log instead of hiding the concrete cause in a
# file only an operator would find. Prints the path and its last lines to stderr.
dispatch_failure_log() {
  df_log=$1
  if [ -s "$df_log" ]; then
    printf 'Viche: dispatch log %s (last lines):\n' "$df_log" >&2
    tail -n 5 "$df_log" 2>/dev/null | sed 's/^/Viche:   /' >&2 || :
  else
    printf 'Viche: dispatch log %s is empty or missing\n' "$df_log" >&2
  fi
}

# Direct invocation exposes the deterministic dispatch gate. Sourcing this
# library never interprets its caller's arguments or changes shell options.
if [ "${0##*/}" = office-continuity.sh ]; then
# Skip a model dispatch when nothing the office reads has changed (Founder
# directive 2026-11-16, item 4). Measured cost of not having this: the
# Executive ran 222 times in 18 hours at about 105K tokens a pass, and 175 of
# 223 reports opened with the same recovery note.
#
#   office-continuity.sh check KEY [MAX_AGE_SECONDS] < normalized-inputs
#       exit 0   dispatch (stdout says why: first_pass, inputs_changed,
#                heartbeat or gate_off)
#       exit 10  skip: inputs are byte-identical to the last dispatched pass
#                and that pass is younger than MAX_AGE_SECONDS (default 21600)
#   office-continuity.sh commit KEY
#       record the fingerprint from the last `check` as dispatched. Call it
#       only after the dispatch was accepted; if it is not called the next
#       cycle dispatches again, so a failed launch never silences an office.
#   office-continuity.sh board-signature ISSUE...
#       print "<issue> <updatedAt> <latest-message-id>" per issue; a cheap
#       stable summary of Founder/agent activity. Exits 1 if any lookup fails
#       so callers can fail open (a broken probe must never suppress work).
#   office-continuity.sh incident-signature FILE
#       print a stable, actionable summary of an incident file: first_seen,
#       id and the sorted set of signal KINDS. Audit health snapshots carry
#       hundreds of findings whose evidence_ref prose is rewritten every
#       cycle; hashing that prose woke every office every audit cycle even
#       though nothing actionable had changed (Act 30 s.8). A genuinely new
#       signal kind or incident id still changes the fingerprint. A broken
#       probe emits the raw file so the office is not silenced.
#   office-continuity.sh clerk-signature TOWN
#       print the Clerk's substantive tree signature: the exact Git objects of
#       the trees a Clerk sitting reads. A raw HEAD woke the Clerk on every
#       integration commit anywhere, including its own continuity records,
#       which then advanced HEAD again; records-only churn is not an input.
#       A failure emits the current time so a broken probe still wakes it.
#   office-continuity.sh stats [SINCE_EPOCH]
#       print "<key> <dispatches> <skips>" counted from the event log.
#
# VICHE_DISPATCH_GATE=off disables skipping entirely. A heartbeat guarantees
# every gated office still runs at least once per MAX_AGE_SECONDS.
set -eu
state=${VICHE_STATE_ROOT:-/var/lib/lubko/wd/viche-state}
dir=$state/dispatch-gate
town=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
# Act 35 §6(4): consult the shared durable hold registry, never mere file
# presence. Sourced from this script's own directory so it is one reader.
cmd=${1:-}
[ -n "$cmd" ] || { echo 'usage: office-continuity.sh check|commit|board-signature|stats ...' >&2; exit 2; }
shift

case "$cmd" in
  board-signature)
    [ "$#" -ge 1 ] || exit 2
    # Bounded parallel fetch with identical input-order output; see
    # government/board-query.py. A failed lookup still exits non-zero so
    # the caller fails open rather than suppressing work on a broken probe.
    exec python3 "$town/government/board-query.py" signature "$@"
    ;;
  incident-signature)
    [ "$#" -ge 1 ] || exit 2
    incident_file=$1
    # Only stable identity is an actionable gate input. Object signals carry
    # a volatile evidence_ref (fresh cycle ids and timestamps each audit
    # pass); string signals are already stable tokens. Keep the kind of each
    # signal, not its prose. jq -cS gives byte-identical output for the same
    # set regardless of the producer's ordering.
    jq -cS '{first_seen, id,
      signals: ([.signals[]? | if type == "string" then . else (.type // "unknown") end] | sort | unique)}' \
      "$incident_file" 2>/dev/null || cat "$incident_file"
    ;;
  clerk-signature)
    [ "$#" -ge 1 ] || exit 2
    # Signature of the trees a Clerk sitting actually reads, not of HEAD.
    # records-only commits (continuity notes, cursor appends, other offices'
    # prose) must not wake the Clerk; a law, bill, ballot, summons, proceed
    # request or Judiciary record must. ls-tree -r is stable and tolerates
    # paths that do not exist yet. On failure emit the time: fail open.
    git -C "$1" ls-tree -r HEAD -- government records/bills records/ballots \
      records/judiciary records/proceed records/summons records/SUMMONED.txt \
      2>/dev/null || date +%s
    # Summons/SUMMONED now live in durable state (canonical-checkout principle),
    # which Git cannot see; hash them so a real summons still wakes the Clerk.
    st=${VICHE_STATE_ROOT:-/var/lib/lubko/wd/viche-state}
    if [ -d "$st/summons" ]; then
      for f in "$st"/summons/*.md; do
        [ -f "$f" ] || continue
        printf 'summons %s ' "${f##*/}"
        cksum < "$f"
      done
    fi
    if [ -f "$st/SUMMONED.txt" ]; then
      printf 'SUMMONED '
      cksum < "$st/SUMMONED.txt"
    fi
    ;;
  check|commit)
    [ "$#" -ge 1 ] || exit 2
    key=$1
    case "$key" in ''|*[!a-zA-Z0-9_-]*) echo 'invalid gate key' >&2; exit 2 ;; esac
    umask 077
    mkdir -p "$dir"
    now=$(date +%s)
    json=$dir/$key.json
    pending=$dir/$key.pending
    events=$dir/events.tsv
    if [ "$cmd" = commit ]; then
      [ -s "$pending" ] || exit 0
      fp=$(cut -f 1 "$pending")
      prev_total=0
      [ ! -s "$json" ] || prev_total=$(jq -r '.total_dispatches // 0' "$json" 2>/dev/null || echo 0)
      prev_skips=0
      [ ! -s "$json" ] || prev_skips=$(jq -r '.total_skips // 0' "$json" 2>/dev/null || echo 0)
      tmp=$(mktemp "$dir/.tmp.XXXXXX")
      jq -n --arg fp "$fp" --argjson now "$now" --argjson t "$((prev_total+1))" --argjson s "$prev_skips" \
        '{fingerprint:$fp,last_dispatch_at:$now,skips_since_dispatch:0,total_dispatches:$t,total_skips:$s}' > "$tmp"
      mv -f "$tmp" "$json"
      printf '%s\t%s\tdispatch\t%s\n' "$now" "$key" "$(cut -f 2 "$pending")" >> "$events"
      rm -f "$pending"
      exit 0
    fi
    max_age=${2:-21600}
    case "$max_age" in ''|*[!0-9]*) max_age=21600 ;; esac
    # Act 31: a change in the office's own deliveries (landed, rejected, red,
    # conflict) is an input of every office, so the proposer wakes to act on it.
    # Fingerprint only the stable, actionable projection of each entry (branch,
    # head, status). The full office record also carries prose fields ("reason",
    # "log", "candidate", "reviewer_agent") that change without any status
    # change: a stuck delivery whose "reason" flipped between null and a
    # "waiting: untracked canonical file..." message on each integrator pass
    # woke Economy every ~10 min with no actionable change
    # (Act 29 s.7 / P-1795832443-b5a4). Fall back to the raw file if jq is
    # unavailable, so a broken probe still fails open rather than silencing work.
    fp=$({ cat; jq -cS 'map({branch, head, status})' "$state/delivery/office/$key.json" 2>/dev/null || cat "$state/delivery/office/$key.json" 2>/dev/null || :; } | sha256sum | cut -d ' ' -f 1)
    reason=
    hold_rc=0
    hold_msg=
    if type hold_blocks >/dev/null 2>&1; then
      hold_msg=$(hold_blocks "$key" "$state/liveness") || hold_rc=$?
    elif [ -s "$state/liveness/unsafe-holds/$key" ]; then
      # Minimal fixture or older tree without the shared reader: preserve the
      # legacy file-presence behavior rather than fail open on a missing function.
      hold_rc=0; hold_msg="legacy unsafe-hold file present"
    else
      hold_rc=1
    fi
    if [ "${VICHE_DISPATCH_GATE:-on}" = off ]; then
      reason=gate_off
    elif [ "$hold_rc" -ne 1 ]; then
      # An unresolved safety hold (0) is an owned incident, not an idle
      # identical pass, and a registry defect (2) must never become silent
      # dispatch. Keep dispatching the responsible office in both cases.
      reason=unresolved_hold
    elif [ ! -s "$json" ]; then
      reason=first_pass
    else
      last_fp=$(jq -r '.fingerprint // ""' "$json" 2>/dev/null || echo '')
      last_at=$(jq -r '.last_dispatch_at // 0' "$json" 2>/dev/null || echo 0)
      case "$last_at" in ''|*[!0-9]*) last_at=0 ;; esac
      if [ "$fp" != "$last_fp" ]; then
        reason=inputs_changed
      elif [ $((now-last_at)) -ge "$max_age" ]; then
        reason=heartbeat
      fi
    fi
    if [ -n "$reason" ]; then
      printf '%s\t%s\n' "$fp" "$reason" > "$pending"
      printf '%s\n' "$reason"
      exit 0
    fi
    skips=0
    total=0
    last_dispatch=$now
    if [ -s "$json" ]; then
      skips=$(jq -r '.skips_since_dispatch // 0' "$json" 2>/dev/null || echo 0)
      total=$(jq -r '.total_skips // 0' "$json" 2>/dev/null || echo 0)
      last_dispatch=$(jq -r '.last_dispatch_at // 0' "$json" 2>/dev/null || echo "$now")
    fi
    tmp=$(mktemp "$dir/.tmp.XXXXXX")
    jq --argjson s "$((skips+1))" --argjson t "$((total+1))" --argjson now "$now" \
       '.skips_since_dispatch=$s | .total_skips=$t | .last_skip_at=$now' "$json" > "$tmp"
    mv -f "$tmp" "$json"
    printf '%s\t%s\tskip\tunchanged\n' "$now" "$key" >> "$events"
    echo "unchanged since $last_dispatch"
    exit 10
    ;;
  stats)
    since=${1:-0}
    case "$since" in ''|*[!0-9]*) since=0 ;; esac
    [ -s "$dir/events.tsv" ] || exit 0
    awk -F '\t' -v since="$since" '$1 >= since {if ($3=="dispatch") d[$2]++; else if ($3=="skip") s[$2]++; seen[$2]=1}
      END {for (k in seen) printf "%s\t%d\t%d\n", k, d[k], s[k]}' "$dir/events.tsv" | sort
    ;;
  *)
    echo "unknown command: $cmd" >&2
    exit 2
    ;;
esac

fi
