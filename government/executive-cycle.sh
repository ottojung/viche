#!/bin/sh
# Continuously reconcile executive delivery without parliamentary summons.
# Called by ordinary government boot; does not modify protected constitution.
# The Economy is an independently scheduled Executive unit. Explicit
# subcommand, independent locks and no coordinator execution on this path.
# Separate task-independent mission lifecycle entry; never convenes an office.
if [ "${1:-}" = missions ]; then
 shift
 (
# Task-independent, nonblocking mission lifecycle and status hooks.
# New or retired tasks change only missions/, never government code.
set -eu
town=${VICHE_TOWN_ROOT:-/var/lib/lubko/wd/viche}
state=${VICHE_STATE_ROOT:-/var/lib/lubko/wd/viche-state}
mode=${1:-normal}
case "$mode" in normal|executive) ;; *) exit 2 ;; esac
for mission in "$town"/missions/*; do
    [ -d "$mission" ] || continue
    name=${mission##*/}
    case "$name" in ''|*[!a-z0-9-]*) continue ;; esac
    if [ "$mode" = executive ]; then
        [ -f "$mission/executive.sh" ] && [ -s "$mission/mandate.md" ] || continue
        dir=$state/missions/$name
        mkdir -p "$dir" || continue
        # Executive's standing, deterministic duties only. No model turn,
        # other office, or mission hook may serialize this delegated path.
        (
            flock -n 9 || exit 0
            timeout -k 5 240 /bin/sh "$mission/executive.sh" ||
                echo "Viche: delegated Executive duty $name deferred; retry" >&2
        ) 9>"$dir/executive.lock" >>"$dir/executive.log" 2>&1 </dev/null &
        continue
    fi
    [ -f "$mission/cycle.sh" ] || [ -f "$mission/status.sh" ] || continue
    dir=$state/missions/$name
    mkdir -p "$dir" || continue
    (
        flock -n 9 || exit 0
        if [ -f "$mission/cycle.sh" ]; then
            timeout -k 2 150 /bin/sh "$mission/cycle.sh" ||
                echo "Viche: mission $name hook failed; retry next cycle" >&2
        fi
        if [ -f "$mission/status.sh" ]; then
            snapshot=$(timeout -k 2 15 /bin/sh "$mission/status.sh") || exit 0
            [ "${#snapshot}" -le 65536 ] || exit 0
            printf '%s\n' "$snapshot" | python3 -m json.tool >/dev/null || exit 0
            tmp=$(mktemp "$dir/.status.XXXXXXXX") || exit 0
            printf '%s\n' "$snapshot" > "$tmp"
            mv "$tmp" "$dir/status.json"
        fi
    ) 9>"$dir/cycle.lock" >>"$dir/cycle.log" 2>&1 </dev/null &
done

 )
 exit $?
fi
if [ "${1:-}" = economy ]; then
 shift
 [ "$#" -eq 0 ] || exit 2
 (
# Executive Ministry of Economy under enacted Act 29.
#
# Two independent halves:
#   1. Funding refresh: deterministic, no model call (it probes FREE models only).
#      Keeps the Antonina model list in tier order: free, contributor, Luna, paid.
#      Runs in the background under a lock, every 6h (hourly while funding is
#      at risk), and never blocks any other office.
#   2. The Ministry's agent: researches free models, ranks them within the free
#      tier, finds waste elsewhere in the Town. Dispatched at most every 12h and
#      only when what it reads has changed (office-continuity.sh).
set -eu
town=$(printenv VICHE_TOWN_ROOT || printf '%s\n' /var/lib/lubko/wd/viche)
seats=$(printenv VICHE_SEATS_ROOT || printf '%s\n' /var/lib/lubko/wd/viche-seats)
state=$(printenv VICHE_STATE_ROOT || printf '%s\n' /var/lib/lubko/wd/viche-state)
charter=$(printenv VICHE_CONSTITUTION || true)
grep -Eq '^## Act [0-9]+ — Ministry of Economy Act ' "$town/government/LAWS.md" || exit 0
root=$state/executive/economy
econ=$state/economy
cwd=$seats/branches/economy
mkdir -p "$root" "$econ"
now=$(date +%s)

# ---- 1. deterministic funding refresh --------------------------------------
if [ -f "$town/government/economy.py" ]; then
  last=0
  [ ! -s "$root/last-refresh" ] || last=$(cat "$root/last-refresh")
  case "$last" in ''|*[!0-9]*) last=0 ;; esac
  interval=21600
  if [ -s "$econ/report.json" ] &&
     [ "$(jq -r 'if .funding_risk != "none" or
         ((.free_health_evidence_risk // "none") != "none")
         then "risk" else "none" end' "$econ/report.json" 2>/dev/null)" != none ]; then
    interval=3600
  fi
  if [ $((now-last)) -ge "$interval" ]; then
    (
      flock -n 9 || exit 0
      printf '%s\n' "$now" > "$root/last-refresh"
      timeout 900 nice python3 "$town/government/economy.py" models refresh ||
        echo "Viche: economy model refresh failed; model list left as it was" >&2
    ) 9>"$root/refresh.lock" >> "$root/refresh.log" 2>&1 < /dev/null &
  fi
fi

# ---- 1b. deterministic resource steward (disk, inodes, memory, load) ----------
# Measures, forecasts time-to-full and acts early through the Janitor's own
# pipeline; no model call. Every 30 minutes, every 10 while anything is short.
resource_level=ok
if [ -f "$town/government/economy.py" ]; then
  last=0
  [ ! -s "$root/last-resource-refresh" ] || last=$(cat "$root/last-resource-refresh")
  case "$last" in ''|*[!0-9]*) last=0 ;; esac
  interval=1800
  if [ -s "$econ/resources.json" ]; then
    resource_level=$(jq -r '.overall // "ok"' "$econ/resources.json" 2>/dev/null || echo ok)
    case "$resource_level" in critical) interval=300 ;; short) interval=600 ;; esac
  fi
  if [ $((now-last)) -ge "$interval" ]; then
    (
      flock -n 8 || exit 0
      printf '%s\n' "$now" > "$root/last-resource-refresh"
      timeout -k 5 900 nice python3 "$town/government/economy.py" resources refresh ||
        echo "Viche: economy resource refresh failed; nothing was changed by it" >&2
    ) 8>"$root/resources.lock" >> "$root/resources.log" 2>&1 < /dev/null &
  fi
fi

# ---- 2. the Ministry's agent -------------------------------------------------
[ -n "$charter" ] && [ -s "$charter" ] || exit 0
python3 "$town/government/history.py" policy economy --root "$town" >/dev/null || { echo 'Ministry mandate missing' >&2; exit 1; }
if [ ! -e "$cwd/.git" ]; then
  [ ! -e "$cwd" ] || { echo "Refusing occupied non-Git Ministry workspace" >&2; exit 1; }
  git -C "$town" worktree add --detach "$cwd" HEAD || exit 1
fi
/bin/sh "$town/government/branch.sh" bootstrap economy > "$root/bootstrap.log" 2>&1 || exit 1
id=$(/bin/sh "$town/government/appointments.sh" ensure economy)
meta=$(antonina agent status --id "$id" --json)
mode=$(printf '%s\n' "$meta" | jq -r '.state // "unknown"')
last=0
[ ! -s "$root/last-dispatch" ] || last=$(cat "$root/last-dispatch")
case "$last" in ''|*[!0-9]*) exit 1 ;; esac
readiness=$mode
case "$mode" in
  running) readiness=running ;;
  idle|clearexit)
    readiness=ready
    agent_interval=43200
    case "$resource_level" in short|critical) agent_interval=7200 ;; esac
    capacity_signal=unknown
    if [ -s "$econ/resources.json" ]; then
      capacity_signal=$(jq -cS '.capacity.dispatch_signal // "unknown"' "$econ/resources.json" 2>/dev/null) || capacity_signal=unknown
    fi
    previous_capacity=$(cat "$root/last-capacity-signal" 2>/dev/null || printf unknown)
    # Public Post content cannot change the Economy office's launch cadence.
    if [ "$last" -eq 0 ] || [ $((now-last)) -ge "$agent_interval" ] || [ "$capacity_signal" != "$previous_capacity" ]; then
      orders='No specific Executive order: keep the Town funded, research the free models, find waste.'
      [ ! -s "$econ/orders.md" ] || orders=$(cat "$econ/orders.md")
      report='{"note":"no funding report yet; the first refresh runs within the hour"}'
      [ ! -s "$econ/report.json" ] || report=$(cat "$econ/report.json")
      resources='{"note":"no resource report yet; the first refresh runs within the hour"}'
      [ ! -s "$econ/resources.json" ] || resources=$(jq -c 'del(.policy)' "$econ/resources.json" 2>/dev/null || cat "$econ/resources.json")
      cases='{"open_cases":[]}'
      [ ! -f "$town/government/institutional-cases.py" ] ||
        cases=$(python3 "$town/government/institutional-cases.py" report) || exit 1
      recovery=$(/bin/sh "$town/government/terminal-continuity.sh" instruction economy) || exit 1
      proceed=
      [ ! -f "$town/government/obligation-expiry.py" ] ||
        proceed=$(python3 "$town/government/obligation-expiry.py" proceed brief "$town" economy) || proceed=
      gate=dispatch
      if [ -f "$town/government/office-continuity.sh" ]; then
        # Fingerprint only stable inputs: timestamps and probe logs change every refresh.
        if { printf '%s\n%s\n%s\n' "$orders" "$recovery" "$proceed"
             printf '%s\n' "$report" | jq -cS 'del(.at,.backup,.probes_run,.previous_order)' 2>/dev/null || printf '%s\n' "$report"
             # Resources: only the status of each, so a percentage drifting by 0.1 does not wake the agent.
             # Exclude the CPU-derived load status and capacity.dispatch_signal: they drift with live
             # load and caused ~66 economy wakeups/day with no stable input changing (Act 29 s.7/P-1795821311-4d7b).
             if [ -s "$econ/resources.json" ]; then
               # needs_founder embeds live numbers (e.g. disk percentages and hours
               # to full) that are rewritten every ~10 min while disk is short, so
               # hashing the raw text woke Economy on every refresh with no stable
               # input changing (Act 29 s.7/P-1795828244-819f). Fingerprint only
               # whether there is a need; a status change still wakes via overall/s.
               jq -cS '{overall, s: (.resources | map_values(.status) | del(.load)), needs: (.needs_founder | length > 0)}' "$econ/resources.json" 2>/dev/null || :
             fi
             printf '%s\n' "$cases" | jq -cS '[.open_cases[]? | {id,signal,state,owner}]' 2>/dev/null || :
             } | /bin/sh "$town/government/office-continuity.sh" check economy 86400 > "$root/gate.log"; then
          gate=dispatch
        else
          gate=skip
        fi
      fi
      if [ "$gate" = dispatch ]; then
        prompt=$(cat <<EOF
You are the MINISTRY OF ECONOMY, an Executive office (Act 29) reporting to the
Executive coordinator. You are not a fourth branch or a parliamentary voter and
you cannot enact law. Judiciary independently measures results. The Founder
alone originates external productive missions.
=== FOUNDER CONSTITUTION ===
$(cat "$charter")
=== END CONSTITUTION ===
Read your mandate at the Economy section in $town/government/INSTITUTIONAL-MANUAL.md and the CANONICAL
$town/government/LAWS.md (Acts 29 and 30 in particular). Your working files are
in $econ; your worktree is $cwd.
Model order is tiered and enforced by government/economy.py: free models
first, then contributor models, then Luna, then paid models at the bottom.
All configured models request low reasoning effort. You steer within a tier through
$econ/model-policy.json; you never put a paid model above a free one.
=== EXECUTIVE ORDERS ===
$orders
=== END ORDERS ===
=== LATEST FUNDING REPORT (deterministic, from the last refresh) ===
$report
=== END FUNDING REPORT ===
=== LATEST RESOURCE REPORT (deterministic: disk, inodes, memory, load, Town-owned growth) ===
$resources
=== END RESOURCE REPORT ===
Report utilization, avoidable waste and resource-specific constraints independently.
Do not prescribe agent counts, staffing increments, concurrency caps, staffing
freezes or workload assignments. Retract inherited staffing recommendations
from earlier reports. The Executive oversees staffing and allocation; mission-specific delegated
controllers reconcile routine staffing according to their mandates.
Report evidence and resource-cost mitigations, not a staffing plan.
Your mandate is the availability of EVERY scarce resource, not only model funding
(Act 29 section 6). government/economy.py measures and forecasts and has
already run the safe Janitor steps listed under actions_this_pass; you act on what
it cannot: pick quarantine candidates with evidence (Act 12.4), run
government/janitor.sh modes yourself when the report says short or critical, ask
another office for a bounded action through government/obligation-expiry.py proceed, and
raise anything still short as one line beginning NEEDS-FOUNDER: on Town Hall.
You never touch records/, government/, credentials, live processes or anything
unverified (Act 12.5), and you never delete outside the Janitor's quarantine path.
=== PERSISTENT HEALTH CASES ===
$cases
=== END CASES ===
$recovery
$proceed
EOF
)
        if [ -f "$town/government/post.py" ]; then
          post_mail=$(python3 "$town/government/post.py" preview --office economy) || post_mail='Post preview unavailable'
          prompt=$(printf '%s\n\n%s\n' "$prompt" "$post_mail")
        fi
reporting_policy=$(python3 "$town/government/history.py" policy reporting --root "$town") || { echo "Viche: mandatory Founder agent policy missing" >&2; exit 1; }
        if [ -f "$town/government/appointments.sh" ]; then
          prompt=$(printf '%s\n%s\n' "$prompt" "$(/bin/sh "$town/government/appointments.sh" handover show economy "$id" || :)")
        fi
        prompt=$(printf '%s\n\n%s\n' "$prompt" "$reporting_policy")
        antonina agent run --id "$id" --cwd "$cwd" --prompt "$prompt" --detach > "$root/dispatch.log" 2>&1 || exit 1
        [ ! -f "$town/government/office-continuity.sh" ] || /bin/sh "$town/government/office-continuity.sh" commit economy
        printf '%s\n' "$now" > "$root/last-dispatch"
        printf '%s\n' "$capacity_signal" > "$root/last-capacity-signal"
        last=$now
        readiness=dispatched
      else
        readiness=skipped_unchanged
      fi
    fi ;;
  *) echo "Ministry of Economy unhealthy: $mode" >&2; exit 1 ;;
esac
tmp=$(mktemp "$root/health.XXXXXXXX")
jq -n --arg id "$id" --arg mode "$mode" --arg ready "$readiness" \
   --argjson now "$now" --argjson last "$last" \
  '{office:"economy",executive_office:true,legislative_branch:false,
    voting_seat:false,controlled_by:"executive",agent_id:$id,agent_state:$mode,
    readiness:$ready,observed_at:$now,last_dispatch_at:$last,
    quality_verified:false,note:"readiness_not_proof_of_efficiency"}' > "$tmp"
mv -f "$tmp" "$root/health.json"

 )
 exit $?
fi
[ "$#" -eq 0 ] || exit 2
set -eu
town=${VICHE_TOWN_ROOT:-/var/lib/lubko/wd/viche}
seats=${VICHE_SEATS_ROOT:-/var/lib/lubko/wd/viche-seats}
state=${VICHE_STATE_ROOT:-/var/lib/lubko/wd/viche-state}
charter=${VICHE_CONSTITUTION:?founder-owned charter required}
[ -f "$state/inaugurated" ] || exit 0
# Act 35 §6(4): one shared hold reader, sourced from the script's own tree.
_exec_self=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
if [ -f "$_exec_self/office-continuity.sh" ]; then
  . "$_exec_self/office-continuity.sh"
elif [ -f "$town/government/office-continuity.sh" ]; then
  . "$town/government/office-continuity.sh"
fi
# Act 22 §3.3: regenerate the derived calibration report on every active
# Executive cycle. A malformed ledger is an operational failure, not a quiet
# successful cycle with stale or missing metrics.
#
# The canonical checkout is an exact copy of main and must not be used as a
# live workspace (Founder directive, issue 4s1dSoNf5DiizRZ1xXpo4u-cannula).
# Write the derived report to the state directory; the Git copy is landed
# deliberately through Act 31 by its owning office when it belongs in Git.
VICHE_PREDICT_CALIBRATION="$state/predictions/calibration.json" \
python3 "$town/government/predict-ledger.py" score || {
  echo "Viche: Act 22 calibration regeneration failed" >&2
  exit 1
}
if [ -f "$town/government/institutional-cases.py" ]; then
  python3 "$town/government/institutional-cases.py" reconcile >/dev/null 2>&1 || true
fi
id=$(/bin/sh "$town/government/appointments.sh" ensure executive)
[ -n "$id" ] || { echo "Viche: missing executive seat" >&2; exit 1; }
if type hold_blocks >/dev/null 2>&1; then
  hold_rc=0
  hold_msg=$(hold_blocks executive "$state/liveness") || hold_rc=$?
  if [ "$hold_rc" -ne 1 ]; then
    echo "Viche: unsafe Executive failed invocation is on durable hold: $hold_msg" >&2
    exit 1
  fi
elif [ -s "$state/liveness/unsafe-holds/executive" ]; then
  echo "Viche: unsafe Executive failed invocation is on durable hold" >&2
  exit 1
fi
# Act 19 §3.2: the durable handoff queue at $town/records/handoffs/ is read
# FIRST, before any failure-prone work (board fetch, agent status). If the
# script fails before this read, no dispatch occurs at all. Open handoffs are
# carried in the dispatch alongside the ordinary eligible-issue work (Founder
# directive 2026-11-16); they no longer suspend it.
handoffs=$(python3 "$town/government/obligation-expiry.py" queue list-open "$town") || exit 1
# A transient backend failure can make Antonina return 'unknown' or an
# unparseable status. Re-read a bounded number of times before deciding, and on
# exhaustion fail with a distinct, actionable diagnostic. 'unknown' is NEVER
# treated as idle: dispatching to an agent whose state is unknown could
# duplicate work on an agent that is actually running.
state_retries=${VICHE_AGENT_STATE_RETRIES:-3}
state_delay=${VICHE_AGENT_STATE_DELAY:-1}
case "$state_retries" in ''|*[!0-9]*|0) state_retries=1 ;; esac
case "$state_delay" in ''|*[!0-9]*) state_delay=1 ;; esac
attempt=1
reason=
while :; do
  if ! status=$(antonina agent status --id "$id" --json 2>/dev/null); then
    current=
    reason="status query failed"
  else
    current=$(printf '%s\n' "$status" | jq -r '.state // empty' 2>/dev/null) || current=
    [ -n "$current" ] || reason="status has no parseable .state field"
  fi
  case "$current" in
    running|failed|idle|clearexit) reason=; break ;;
  esac
  [ -n "$reason" ] || reason="unrecognized agent state '$current'"
  [ "$attempt" -lt "$state_retries" ] || break
  attempt=$((attempt+1))
  sleep "$state_delay"
done
if [ -n "$reason" ]; then
  raw=$(printf '%s' "${status:-}" | tr '\n' ' ' | cut -c1-200)
  echo "Viche: executive agent '$id' has no usable state after $attempt attempt(s): $reason" >&2
  echo "Viche: raw_status=$raw" >&2
  echo "Viche: refusing to dispatch on an unknown state; re-read later. Check 'antonina agent status --id $id --json'; if the agent no longer exists, re-resolve with 'appointments.sh ensure executive'." >&2
  exit 1
fi
case "$current" in
  running) exit 0 ;;
  failed)
    retry_safe=$(printf '%s\n' "$status" | jq -r 'if .backend_error.automatic_retry_safe == true and .backend_error.transient == true then "yes" else "no" end')
    [ "$retry_safe" = yes ] || { echo "Viche: failed Executive not provably retry-safe" >&2; exit 1; }
    ;;
  idle|clearexit) : ;;
  *) echo "Viche: unexpected executive state $current" >&2; exit 1 ;;
esac
cwd=$seats/branches/executive
[ -d "$cwd" ] && [ -s "$charter" ] || exit 1
  eligible=$(python3 "$town/government/board-query.py" eligible) || exit 1
  # Local Git inventory is read-only and never blocks research dispatch.
  delivery=$(python3 "$town/government/git-workflow.py" inventory --brief) || {
    echo "Viche: delivery candidate inventory unavailable" >&2
    delivery="inventory unavailable; inspect Git worktrees before inferring no work"
  }
  mission_mandates=
  for mandate in "$town"/missions/*/mandate.md; do
    [ -f "$mandate" ] || continue
    mission_mandates="$mission_mandates
$(cat "$mandate")"
  done
  prompt=$(cat <<EOF
You are Viche executive liaison. This is independent executive delivery,
NOT a parliamentary sitting. Do not do the parliamentary Clerk work.
=== AUTHORITATIVE CONSTITUTION ===
$(cat "$charter")
=== END AUTHORITATIVE CONSTITUTION ===
Follow current Founder mandates and current ordinary laws. Report contradictory older law rather than treating an unenacted bill as law.
Before interacting with Antonina board or agents, read $town/government/INSTITUTIONAL-MANUAL.md. Use the documented commands and JSON shapes; consult command-specific --help when uncertain. Treat parser failures as errors, never as empty work or zero comments.
Follow the current task-independent operational agenda at $town/government/INSTITUTIONAL-MANUAL.md.
=== FOUNDER-AUTHORIZED ACTIVE MISSION MANDATES ===
$mission_mandates
=== END ACTIVE MISSION MANDATES ===
Verified issue assignments, independent of the target registry:
$eligible

REVIEWABLE WORKTREE INVENTORY (facts, not authority to merge):
$delivery

To land Viche work, commit on a branch in your worktree and run $town/government/propose-delivery.sh --office executive SLUG; the Act 31 integration queue verifies and lands it (see $town/government/INSTITUTIONAL-MANUAL.md). Do not land by hand and do not rebuild a delivery because main moved. A PR is not required. Law reaches main only with an "Enacts: BILL" trailer and a passing tally; the Constitution never does.
Act on every eligible issue by constructive work. Read descriptions and
comments; do not treat an empty target registry as no work. Respect standing
mission mandates and their own explicit completion conditions.
A billy-dev assignment governs WHERE agents execute and keep worktrees, NOT ordinary GitHub infrastructure: GitHub Actions CI/tests/builds/verification on GitHub-hosted runners is authorized and must stay enabled for any assigned repository. Never delete or disable working workflows merely because an issue is assigned to billy-dev. Require verified passing CI when applicable (a green run, not a claim).
Maintain durable issue ownership, dependencies, completed work and blockers.
Verify current issue comments, agents and PRs before assigning; avoid duplicates.
Prioritize tested merged deliverables, not ceremonial discussion or agent counts.
Parallelize constructive independent work without numerical worker limits.
Use Antonina-managed agents, leaving model selection to Antonina.
Your worktree is $cwd.
EOF
)
if [ -n "$handoffs" ]; then
  # Founder directive 2026-11-16 repeals the Act 19 §3.2.3 preemption: open
  # handoffs are ADDED to the ordinary Executive dispatch and never replace
  # it. A handoff waiting on the Clerk, Judiciary, Auditor or Parliament had
  # suspended all Executive delivery for a week (2026-11-08..15).
  prompt=$(cat <<EOF
$prompt

=== OPEN DURABLE HANDOFFS (records/handoffs/; Act 19 queue) ===
$handoffs
=== END OPEN HANDOFFS ===
Act now on each handoff whose next action belongs to the Executive, then mark
it done (with an evidence link) or superseded using
python3 government/obligation-expiry.py queue mark. A handoff whose next action belongs to
another office (Clerk, Judiciary, Auditor, Parliament) is listed for awareness
only: do not wait on it, do not re-report it as a blocker every pass, and never
let it suspend the eligible-issue work above.
EOF
)
fi
# Optional mission-specific diagnostics are supplied by the missions, never
# wired into the Executive itself. They are advisory, bounded and read-only.
mission_diagnostics=
mission_dispatch_signature=
mission_coordination_due=no
for diagnostic in "$town"/missions/*/status.sh; do
  [ -f "$diagnostic" ] || continue
  label=${diagnostic%/status.sh}
  label=${label##*/}
  # Some mission diagnostics legitimately require several seconds to enumerate
  # current work and the live agent roster. Keep the bound realistic.
  line=$(timeout 45 /bin/sh "$diagnostic" 2>/dev/null) ||
    line='{"status":"unavailable","action":"investigate diagnostic failure"}'
  mission_diagnostics="$mission_diagnostics
$label: $line"
  if printf '%s\n' "$line" | jq -e 'if has("executive_coordination_due") then .executive_coordination_due == true else .coordination_due == true end' >/dev/null 2>&1; then
    mission_coordination_due=yes
  fi
  # Missions may expose a compact incident-level Executive signal separately
  # from fast-changing worker rosters. Other missions keep their existing signal.
  signal=$(printf '%s\n' "$line" | jq -cS '
      if type=="object" then
        (.executive_dispatch_signal // .dispatch_signal // {status,counts,by_state})
      else . end' 2>/dev/null) || signal="unreadable"
  mission_dispatch_signature="$mission_dispatch_signature
$label:$signal"
done
prompt=$(cat <<EOF
$prompt

=== MISSION READ-ONLY DIAGNOSTICS ===
$mission_diagnostics
=== END MISSION DIAGNOSTICS ===
You are the orchestrator, not the supervisor of individual tool calls.
Reconcile actionable allocation gaps and deliver useful handoffs first.
Workers own their methods and experiments. Delegate substantive investigations;
never sleep or poll worker computations in the Executive session. Make the
coordination decisions, then finish the pass without waiting for their effects.
Do not make a Git delivery or dated report for routine staffing, focus, resource
allocation or replenishment. Existing mission state, assignment and operational
logs are the durable record. Record a concise new rationale there when needed.
Deliver only material outcomes, actual software/law changes and consequential
orders; no separate integration to attest a routine operation.
Do not infer successful mission outcomes from a diagnostic, agent exit, or
depleted queue. Check live assignments and pursue new useful work when any
Founder's standing objective is still open.
EOF
)
# Economy's report is the resource authority; missing/stale evidence is not zero.
economy_capacity='{"status":"unmeasured","action":"obtain fresh Economy report"}'
if [ -s "$state/economy/resources.json" ]; then
  economy_capacity=$(jq -c --argjson now "$(date +%s)" '
    if (.epoch | type) == "number" and $now >= .epoch and ($now-.epoch) <= 3600
    then {at,overall,capacity,resources: {memory:.resources.memory,load:.resources.load,model_funding:.resources.model_funding}}
    else {status:"stale",action:"obtain fresh Economy report"} end' "$state/economy/resources.json" 2>/dev/null) || economy_capacity='{"status":"unmeasured"}'
fi
economy_signature=$(printf '%s\n' "$economy_capacity" | jq -cS '.capacity.dispatch_signal // {status}' 2>/dev/null) || economy_signature=unreadable
prompt=$(cat <<EOF
$prompt

=== MINISTRY OF ECONOMY: RESOURCE CAPACITY AND WASTE ===
$economy_capacity
=== END ECONOMY REPORT ===
The Ministry reports resource facts; staffing recommendations in older reports
are not authoritative. You alone decide staffing. Allocate independent work
early in this pass, before lengthy reviews. Optimize verified delivery, not
headcount. CPU contention constrains CPU-heavy local jobs, not automatically
model-bound reasoning or independent research. Keep these fronts in flight
while bounding expensive builds/searches and peak memory/disk usage.
Use each measured resource dimension and model quota separately. Missing
measurements are unknown, not zero. With useful work pending, expand and
replenish until a workload-specific constraint or marginal output justifies
otherwise; explain the actual constraint and mitigate it. No numerical worker
cap or artificial resource consumption. Preserve existing safety and funding
policy. Do not wait for one worker or a long review before assigning other
independent work. Delegate long investigations rather than monopolizing
the Executive coordinator. Only the Executive dispatches workers outside
missions with delegated programmatic staffing. When a mission delegates
lifecycle to a controller, inspect health and adjust policy rather than
refilling manually.
EOF
)
cases='{"open_cases":[]}'
if [ -f "$town/government/institutional-cases.py" ]; then
  cases=$(python3 "$town/government/institutional-cases.py" report) || exit 1
fi
recovery=
if [ -f "$town/government/terminal-continuity.sh" ]; then
  recovery=$(/bin/sh "$town/government/terminal-continuity.sh" instruction executive) || exit 1
fi
prompt=$(cat <<EOF
$prompt
$recovery
=== MANDATORY INSTITUTIONAL CORRECTIVE CASES ===
$cases
=== END CORRECTIVE CASES ===
Prioritize Town continuity and correcting confirmed institutional failures.
Implement permitted operational repairs without legislative delay; request
Parliament's vote for changes that alter law. Keep Judiciary independent.
Never close cases merely by dispatching, commenting or merging.
EOF
)
proceed=
if [ -f "$town/government/obligation-expiry.py" ]; then
  proceed=$(python3 "$town/government/obligation-expiry.py" proceed brief "$town" executive || :)
  [ -z "$proceed" ] || prompt=$(printf '%s\n\n%s\n' "$prompt" "$proceed")
fi
# Public pilot messages are read during regular work, never as instructions.
# Mail cannot change the Executive dispatch fingerprint or create a worker.
if [ -f "$town/government/post.py" ]; then
  post_mail=$(python3 "$town/government/post.py" preview --office executive) || post_mail='Post preview unavailable'
  prompt=$(printf '%s\n\n%s\n' "$prompt" "$post_mail")
fi
# Founder directive 2026-11-16 (item 4): do not pay for a model pass when every
# input is identical to the last dispatched pass. Measured: 222 passes in 18h at
# about 105K tokens each, 175 of them restating the same recovery note. The gate
# fails open (a broken probe never suppresses work) and a heartbeat guarantees a
# pass at least every VICHE_EXECUTIVE_GATE_MAX_AGE seconds (default 2h).
if [ -f "$town/government/office-continuity.sh" ]; then
  elig_numbers=$(printf '%s\n' "$eligible" | jq -r '.eligible[]?.number' 2>/dev/null || :)
  # shellcheck disable=SC2086
  if ! board_sig=$(/bin/sh "$town/government/office-continuity.sh" board-signature "${VICHE_TOWNHALL_ID:-302}" $elig_numbers 2>/dev/null); then
    board_sig="board-unavailable-$(date +%s)"
  fi
  mkdir -p "$state/branches"
  gate_age=${VICHE_EXECUTIVE_GATE_MAX_AGE:-7200}
  # Actionable unresolved coordination gets a bounded retry even when the
  # diagnostic is unchanged. This does not preempt a running Executive.
  if [ "$mission_coordination_due" = yes ]; then
    case "$gate_age" in ''|*[!0-9]*) gate_age=7200 ;; esac
    [ "$gate_age" -le 120 ] || gate_age=120
  fi
  if { printf '%s\n' "$eligible" "$delivery" "$handoffs" "$recovery" "$board_sig" "$proceed"
       git -C "$town" rev-parse HEAD 2>/dev/null || :
       printf '%s\n' "$cases" | jq -cS '[.open_cases[]? | {id,signal,state,owner}]' 2>/dev/null || printf '%s\n' "$cases"
       printf '%s\n' "$mission_dispatch_signature" "$economy_signature"; } |
     /bin/sh "$town/government/office-continuity.sh" check executive "$gate_age" > "$state/branches/executive-gate.log"; then
    :
  else
    echo "Viche: executive dispatch skipped, nothing it reads has changed since the last pass" >&2
    exit 0
  fi
fi
reporting_policy=$(python3 "$town/government/history.py" policy reporting --root "$town") || { echo "Viche: mandatory Founder agent policy missing" >&2; exit 1; }
if [ -f "$town/government/appointments.sh" ]; then
  prompt=$(printf '%s\n%s\n' "$prompt" "$(/bin/sh "$town/government/appointments.sh" handover show executive "$id" || :)")
fi
prompt=$(printf '%s\n\n%s\n' "$prompt" "$reporting_policy")
# The assembled prompt embeds every active mission mandate, mission diagnostic,
# handoff and the Founder reporting policy. It now regularly exceeds the
# kernel's per-argument ceiling (131072 bytes), so passing it as one --prompt
# argument makes every dispatch fail with E2BIG. The officer is then reported
# unhealthy and cannot dispatch the very work that would repair it. Antonina's
# --prompt-file reads the identical prompt from a private regular file and never
# puts it in argv or the environment: only the transport changes, not the
# prompt, the gate or the dispatch authority.
prompt_dir=$state/branches
mkdir -p "$prompt_dir"
previous_umask=$(umask)
umask 077
prompt_file=$(mktemp "$prompt_dir/executive-prompt.XXXXXX")
trap 'rm -f "$prompt_file"' EXIT HUP INT TERM
printf '%s\n' "$prompt" > "$prompt_file"
umask "$previous_umask"
# antonina requires an absolute path, a regular file owned by this user and no
# group/world access bits. mktemp supplies a 0600 file; normalise the path.
prompt_file=$(cd "${prompt_file%/*}" && pwd -P)/${prompt_file##*/}
antonina agent run --id "$id" --cwd "$cwd" --prompt-file "$prompt_file" --detach
[ ! -f "$town/government/office-continuity.sh" ] || /bin/sh "$town/government/office-continuity.sh" commit executive
mkdir -p "$state/branches"
date +%s > "$state/branches/executive-last-dispatch"
