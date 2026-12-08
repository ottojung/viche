#!/bin/sh
# Map durable logical seat/office keys to disposable Antonina agent IDs.
set -eu
# Evidence/continuity subcommands are separate, read-only with respect to
# the managed agent and its worktree. Only ensure/replace alter appointments.
case "${1:-}" in
handover) shift; (
# Fresh context per completed government turn (Founder, 2026-11-24).
# due ID: rotate a used, positively idle/clearexit appointment; no model call.
# write KEY OLD_ID NEW_ID: persist only identity and durable record pointers.
# show KEY ID: display the short pointer note to an unused successor.
# Never inject the predecessor's conversation or thinking history. Durable
# institutional records are the memory, not the previous session.
set -eu
state=${VICHE_STATE_ROOT:-/var/lib/lubko/wd/viche-state}
town=${VICHE_TOWN_ROOT:-/var/lib/lubko/wd/viche}
dir=$state/handover
cmd=${1:-}

valid_id() { case "$1" in ''|*[!a-zA-Z0-9_-]*) return 1;; esac; return 0; }

case "$cmd" in
  due)
    [ "$#" -eq 2 ] && valid_id "$2" || exit 2
    meta=$(antonina agent status --id "$2" --json 2>/dev/null) || exit 1
    st=$(printf '%s\n' "$meta" | jq -r '.state // empty' 2>/dev/null) || exit 1
    case "$st" in idle|clearexit) :;; *) exit 1;; esac
    # clearexit itself is evidence that the appointment has completed a turn.
    [ "$st" != clearexit ] || exit 0
    # Idle is also used for newly created, never-invoked appointments.
    # A native session or positive prompt count proves this one is not fresh.
    printf '%s\n' "$meta" | jq -e '
      ((.prompts // 0) | type=="number" and .>0) or
      ((.native_session_id // "") | type=="string" and length>0)
    ' >/dev/null
    ;;
  write)
    [ "$#" -eq 4 ] && valid_id "$2" && valid_id "$3" && valid_id "$4" || exit 2
    key=$2 old=$3 new=$4
    mkdir -p "$dir"
    umask 077
    tmp=$(mktemp "$dir/.note.XXXXXX")
    {
      printf 'successor: %s\n' "$new"
      printf 'predecessor: %s\n' "$old"
      printf 'office: %s\n' "$key"
      printf 'rotated_at: %s\n' "$(date -u +%FT%TZ)"
      printf '%s\n' '---'
      printf 'You are a FRESH session for office %s. Your predecessor %s was\n' "$key" "$old"
      printf 'retired after completing its government turn.\n'
      printf 'Its conversation is NOT authority and is not carried forward.\n'
      printf 'Reconstruct your assignment from durable records under %s/records,\n' "$town"
      printf 'records/handoffs/, the Town Hall cursor, the Antonina board, and %s.\n' "$state"
      printf 'Find older evidence with python3 %s/government/history.py search TERM or show records/PATH.\n' "$town"
      printf 'Check unfinished work and current evidence; do not redo completed work.\n'
      printf 'Check durable receipts before repeating external actions.\n'
    } > "$tmp"
    mv -f "$tmp" "$dir/$key.md"
    printf '%s\t%s\t%s\t%s\n' "$(date -u +%FT%TZ)" "$key" "$old" "$new" >> "$dir/rotations.log"
    ;;
  show)
    [ "$#" -eq 3 ] && valid_id "$2" && valid_id "$3" || exit 0
    note=$dir/$2.md
    [ -s "$note" ] || exit 0
    [ "$(sed -n 's/^successor: //p' "$note" | head -n 1)" = "$3" ] || exit 0
    prompts=$(antonina agent status --id "$3" --json 2>/dev/null | jq -r '.prompts // empty' 2>/dev/null) || exit 0
    [ "$prompts" = 0 ] || exit 0
    printf '\n=== HANDOVER NOTE (fresh session) ===\n'
    sed '1,/^---$/d' "$note"
    printf '=== END HANDOVER NOTE ===\n'
    ;;
  *)
    echo 'usage: appointments.sh handover due ID | write KEY OLD NEW | show KEY ID' >&2
    exit 2
    ;;
esac
); exit $?;;
terminal-evidence) shift; (
# Durable per-ID terminal evidence before any appointment replacement.
# Never modify the old agent or worktree. Caller serializes normal mutations.
set -eu
[ "$#" -eq 3 ] || { echo 'Usage: appointments.sh terminal-evidence KEY ID CWD' >&2; exit 2; }
key=$1 id=$2 cwd=$3
case "$key:$id" in *[!a-zA-Z0-9_:-]*|'') echo 'Invalid terminal appointment key' >&2; exit 2;; esac
umask 077
root=${VICHE_STATE_ROOT:-/var/lib/lubko/wd/viche-state}/appointments
mkdir -p "$root/terminal-evidence"
dest=$root/terminal-evidence/$id
index=$root/terminal-events.jsonl

if [ ! -d "$dest" ]; then
    tmp=$(mktemp -d "$root/.terminal-XXXXXXXX") || exit 1
    trap 'rm -rf "$tmp"' EXIT HUP INT TERM
    cat > "$tmp/status.json"
    jq -e 'type=="object" and (.state | type=="string")' "$tmp/status.json" >/dev/null ||
      { echo 'Malformed terminal appointment evidence' >&2; exit 1; }
    state=$(jq -r '.state' "$tmp/status.json")
    case "$state" in
      failed|killed|stopped|unreadable) : ;;
      *) echo "Refusing to log nonterminal state: $state" >&2; exit 1 ;;
    esac

    # Diagnostic capture is best-effort, but failure is explicitly recorded.
    log_ok=false
    log_truncated=false
    if timeout 10 antonina agent log --id "$id" --lines 80 > "$tmp/log-tail.txt" 2> "$tmp/log-error.txt"; then
        log_ok=true
    fi
    log_bytes=$(wc -c < "$tmp/log-tail.txt")
    if [ "$log_bytes" -gt 131072 ]; then
        head -c 131072 "$tmp/log-tail.txt" > "$tmp/log-limited.txt"
        mv "$tmp/log-limited.txt" "$tmp/log-tail.txt"
        log_truncated=true
    fi
    head_ok=false
    if timeout 10 git -C "$cwd" rev-parse HEAD > "$tmp/worktree-head.txt" 2> "$tmp/head-error.txt"; then
        head_ok=true
    else
        printf 'unavailable\n' > "$tmp/worktree-head.txt"
    fi
    worktree_ok=false
    if timeout 10 git -C "$cwd" status --short > "$tmp/worktree-status.txt" 2> "$tmp/worktree-error.txt"; then
        worktree_ok=true
    else
        printf 'UNAVAILABLE: unable to establish worktree status\n' > "$tmp/worktree-status.txt"
    fi

    jq -cn --arg key "$key" --arg id "$id" --arg cwd "$cwd" \
      --arg at "$(date -u +%FT%TZ)" --argjson log_ok "$log_ok" \
      --argjson log_truncated "$log_truncated" --argjson head_ok "$head_ok" \
      --argjson worktree_ok "$worktree_ok" --slurpfile m "$tmp/status.json" \
      '{at:$at, office:$key, agent_id:$id, cwd:$cwd, state:$m[0].state,
        finished_at:($m[0].finished_at//null), prompts:($m[0].prompts//null),
        failure_class:($m[0].backend_error.classification//null),
        transient:$m[0].backend_error.transient,
        automatic_retry_safe:$m[0].backend_error.automatic_retry_safe,
        log_captured:$log_ok, log_truncated:$log_truncated,
        worktree_head_captured:$head_ok, worktree_status_captured:$worktree_ok,
        evidence:("terminal-evidence/" + $id)}' > "$tmp/event.json"
    mv "$tmp" "$dest"
    trap - EXIT HUP INT TERM
fi

# An earlier process may crash after moving the evidence dir but before indexing.
# The appointment lock serializes these calls; repair the missing index row.
[ -s "$dest/event.json" ] ||
  { echo "Incomplete terminal snapshot for $id" >&2; exit 1; }
if ! { [ -f "$index" ] && grep -Fq "\"agent_id\":\"$id\"" "$index"; }; then
    cat "$dest/event.json" >> "$index" ||
      { echo "Could not index terminal evidence for $id" >&2; exit 1; }
fi
echo "Viche: retained terminal appointment $id before replacement" >&2
); exit $?;;
restart-orphan) shift; (
# Recognize a known container-restart orphan, NOT a failed model call.
# Reads one Antonina agent-status JSON object from stdin.
# No old session, invocation or prompt is ever resumed here.
set -eu
[ "$#" -eq 0 ] || exit 2
birth=$(stat -c %Y /proc/1) || exit 1
case "$birth" in ''|*[!0-9]*) exit 1;; esac
# Hermetic regression fixture only. Production cannot override PID1 birth.
if [ "${VICHE_TEST_NO_SYNC:-0}" = 1 ] &&
   [ -n "${VICHE_TEST_PID1_BIRTH:-}" ]; then
  birth=$VICHE_TEST_PID1_BIRTH
fi
case "$birth" in ''|*[!0-9]*) exit 1;; esac
jq -e --argjson birth "$birth" '
  .state == "failed"
  and .alive == false
  and .backend_error == null
  and .exit_code == null and .exit_signal == null
  and .last_error == "runner/model process disappeared without a captured exit status"
  and ((.steers_pending // 0) == 0)
  and .next_steer == null
  and ((.steer_preempting // false) == false)
  and (.started_at | type == "number" and . < $birth)
  and (.finished_at | type == "number"
       and . >= ($birth - 2) and . <= ($birth + 120))
' >/dev/null
); exit $?;;
policy-sync) shift; (
# Keep an appointee's instruction file consistent with canonical Viche policy.
# Never touch unrelated work or silently overwrite the agent's own edits.
set -eu
usage() { echo 'Usage: appointments.sh policy-sync WORKTREE [--contributor "Name <email>"]' >&2; exit 2; }
contributor=
cwd=
while [ "$#" -gt 0 ]; do
    case "$1" in
        --contributor) [ "$#" -ge 2 ] || usage; contributor=$2; shift 2 ;;
        -*) usage ;;
        *) [ -z "$cwd" ] || usage; cwd=$1; shift ;;
    esac
done
[ -n "$cwd" ] || usage
verifier_dir=$(CDPATH= cd "$(dirname "$0")" && pwd -P)
town=${VICHE_TOWN_ROOT:-/var/lib/lubko/wd/viche}
state=${VICHE_STATE_ROOT:-/var/lib/lubko/wd/viche-state}
case "$cwd" in /*) : ;; *) echo 'Worktree must have an absolute path' >&2; exit 2 ;; esac
[ -s "$town/AGENTS.md" ] && [ -d "$cwd" ] || exit 1

# No Git operations in the already-consistent fast path.
if cmp -s "$town/AGENTS.md" "$cwd/AGENTS.md"; then exit 0; fi

# Prevent mutations of unrelated paths and unmanaged clones.
git -C "$town" worktree list --porcelain |
    grep -Fxq "worktree $cwd" ||
    { echo "Unregistered Viche worktree: $cwd" >&2; exit 1; }
[ -f "$cwd/AGENTS.md" ] ||
    { echo "Missing tracked AGENTS.md in $cwd" >&2; exit 1; }
[ -z "$(git -C "$cwd" status --porcelain -- AGENTS.md)" ] ||
    { echo "Locally modified AGENTS.md in $cwd; refuse overwrite" >&2; exit 1; }

# Signed commit on Billy: the linked worktree can be arbitrarily old, but
# no other source change, index entry or branch history may be discarded.
umask 077
tmp=$(mktemp "$cwd/.viche-policy.XXXXXXXX")
trap 'rm -f "$tmp"' EXIT HUP INT TERM
cat "$town/AGENTS.md" > "$tmp"
chmod 0644 "$tmp"
mv -f "$tmp" "$cwd/AGENTS.md"
set -- commit --repo "$cwd" --subject 'Sync current Viche operating instructions'
[ -z "$contributor" ] || set -- "$@" --contributor "$contributor"
set -- "$@" -- --only -- AGENTS.md
if ! python3 "$verifier_dir/git-workflow.py" "$@"; then
    git -C "$cwd" restore --source=HEAD --staged --worktree -- AGENTS.md
    echo "Policy update could not be committed in $cwd" >&2
    exit 1
fi
mkdir -p "$state"
printf '%s\t%s\t%s\n' "$(date -u +%FT%TZ)" "$cwd" \
    "$(git -C "$cwd" rev-parse --short HEAD)" >> "$state/policy-sync.log"
); exit $?;;
esac

{ [ "$#" -eq 2 ] || { [ "$#" -eq 6 ] && [ "$1" = replace ]; }; } ||
  { echo 'Usage: appointments.sh ensure|resolve KEY | replace KEY EXPECTED_ID CALLER TRIGGER REASON' >&2; exit 2; }
action=$1 key=$2
expected=${3:-}
caller=${4:-}
trigger=${5:-}
reason=${6:-}
case "$expected" in ''|*[!a-zA-Z0-9_-]*) [ -z "$expected" ] || exit 2;; esac
case "$action" in ensure|resolve|replace) :;; *) exit 2;; esac
case "$key" in ''|*[!a-zA-Z0-9_-]*) exit 2;; esac
if [ "$action" = replace ]; then
  case "$expected" in '') echo 'replacement requires expected prior ID' >&2; exit 2;; esac
  case "$caller" in ''|*[!a-zA-Z0-9_.-]*) echo 'replacement requires explicit caller identity' >&2; exit 2;; esac
  case "$trigger" in ''|*[!a-zA-Z0-9_.-]*) echo 'replacement requires explicit trigger' >&2; exit 2;; esac
  case "$reason" in '') echo 'replacement requires explicit reason' >&2; exit 2;; esac
  case "$reason" in *'	'*|*'\n'*) echo 'invalid replacement reason' >&2; exit 2;; esac
fi
town=${VICHE_TOWN_ROOT:-/var/lib/lubko/wd/viche}
seats=${VICHE_SEATS_ROOT:-/var/lib/lubko/wd/viche-seats}
root=${VICHE_STATE_ROOT:-/var/lib/lubko/wd/viche-state}/appointments
live=${VICHE_STATE_ROOT:-/var/lib/lubko/wd/viche-state}/liveness
# Act 35 §6(4): consult the shared registry. A valid or fail-safe hold still
# blocks rotation/orphan replacement; a void or expired administrative hold
# does not. Source from this script's own tree when possible.
_appt_self=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
if [ -f "$_appt_self/office-continuity.sh" ]; then
  . "$_appt_self/office-continuity.sh"
elif [ -f "$town/government/office-continuity.sh" ]; then
  . "$town/government/office-continuity.sh"
fi
hold_ok=true
if type hold_clear >/dev/null 2>&1; then
  hold_clear "$key" "$live" >/dev/null 2>&1 || hold_ok=false
elif [ -s "$live/unsafe-holds/$key" ]; then
  hold_ok=false
fi
# Defense in depth: no direct caller can bypass the enacted-charter +
# time-limited activation gate to manufacture a knowledge appointment.
case "$key" in
  statistics|foresight|strategy|spying)
    if [ "$action" != resolve ]; then
      grep -Eq '^## Act [0-9]+ — Institutional Knowledge and Communications Act \(enacted ' "$town/government/LAWS.md" || {
        echo "Knowledge appointment forbidden before lawful enactment" >&2; exit 1;
      }
      /bin/sh "$town/government/knowledge-activation-verify.sh" "$key" || {
        echo "Knowledge appointment forbidden without valid, office-specific, unexpired authorization" >&2; exit 1;
      }
    fi ;;
esac
mkdir -p "$root"
umask 077
tab=$(printf '\t')
title=
cwd=
while IFS="$tab" read -r seat_id seat_title focus; do
  if [ "$key" = "$seat_id" ]; then title=$seat_title; cwd=$seats/$key; break; fi
done < "$town/government/seats.tsv"
if [ -z "$cwd" ]; then
  case "$key" in
    executive) title=Executive;;
    judiciary) title=Judiciary;;
    innovation-centre)
      title='Legislative Innovation Centre'
      if grep -Eq '^## Act [0-9]+ — Executive Innovation Office Act \((re-)?enacted ' "$town/government/LAWS.md"; then
        title='Executive Innovation Office'
      fi ;;
    recovery-steward) title='Institutional Recovery Steward';;
    economy) title='Ministry of Economy';;
    statistics) title='Statistics Bureau';;
    foresight) title='Foresight Institute';;
    strategy) title='Ministry of Strategic Development';;
    spying) title='Ministry of Spying';;
    *) echo "unknown seat or office $key" >&2; exit 2;;
  esac
  cwd=$seats/branches/$key
  # Act 25: the stable appointment key remains innovation-centre, but the
  # active worktree is the clean Executive office once it exists. The
  # historical legislative worktree is evidence only, never an appointment,
  # policy-sync or recovery target.
  if [ "$key" = innovation-centre ] &&
     { [ -f "$seats/branches/innovation-office/.git" ] ||
       [ -d "$seats/branches/innovation-office/.git" ]; }; then
    cwd=$seats/branches/innovation-office
  fi
fi
[ -d "$cwd" ] || { echo "missing worktree $cwd" >&2; exit 1; }
registry=$root/appointments.tsv
if [ "$action" != resolve ]; then
  tries=0
  until mkdir "$root/lock" 2>/dev/null; do
    tries=$((tries+1))
    [ "$tries" -lt 20 ] || { echo 'appointment lock busy' >&2; exit 1; }
    sleep 1
  done
  # A signal must terminate the holder; releasing in a signal handler and
  # then continuing lets a successor acquire the lock before our EXIT trap
  # removes it again. Keep the legacy mkdir protocol across worktrees.
  trap 'rc=$?; trap - 0; rmdir "$root/lock" || exit 1; exit "$rc"' 0
  trap 'exit 130' HUP INT TERM
fi
old=
if [ -f "$registry" ]; then
  old=$(awk -F '\t' -v k="$key" '$1==k {n++; print $2} END {if(n>1) exit 9}' "$registry") ||
    { echo 'duplicate appointment record' >&2; exit 1; }
fi
live=false
if [ -n "$old" ]; then
  case "$old" in *[!a-zA-Z0-9_-]*|'') echo 'invalid stored ID' >&2; exit 1;; esac
  if ! meta=$(antonina agent status --id "$old" --json 2>/dev/null); then
    # A transient status-query failure is NOT evidence of a dead agent.
    # Replacing it could create a second live agent on the same worktree.
    echo "Viche: status of appointed agent $old is unreadable; refuse replacement until a terminal status is proven" >&2
    exit 1
  fi
  status=$(printf '%s\n' "$meta" | jq -er '.state') || exit 1
  # One "unknown" sample is a transient runtime observation, not a terminal
  # state: re-probe a bounded number of times before deciding. A persistent
  # unknown still fails closed for mutations below.
  probe=0
  while [ "$status" = unknown ] && [ "$probe" -lt 3 ]; do
    probe=$((probe + 1))
    sleep 1
    if meta=$(antonina agent status --id "$old" --json 2>/dev/null); then
      status=$(printf '%s\n' "$meta" | jq -er '.state' 2>/dev/null) || status=unknown
    else
      status=unknown
    fi
  done
  case "$status" in
    running|idle|clearexit) live=true;;
    failed|stopped|killed) :;;
    *)
      # A transient or unrecognized status (e.g. Antonina reporting "unknown"
      # while a session transitions or recovers) is not evidence of a dead
      # agent. Identity resolution must not fail for it, or a single transient
      # sample breaks every caller (sitting, liveness, oversight). Mutations
      # still require a positively identified terminal state.
      if [ "$action" = resolve ]; then live=unknown
      else echo "Viche: appointed agent $old still reports '$status' after $probe re-probe(s); refuse $action until a terminal state is proven" >&2; exit 1
      fi;;
  esac
fi
if [ "$action" = replace ] && [ -n "$expected" ] && [ "$old" != "$expected" ]; then
  echo "Viche: stale recovery appointment $expected for $key; actual is $old" >&2
  exit 1
fi
# Never register two live workers for the same worktree. A threshold reset of
# an oscillating, currently running agent must quiesce it first.
if [ "$action" = replace ] && [ "${status:-}" = running ]; then
  echo "Viche: running appointee $old must be stopped before replacement" >&2
  exit 1
fi
if [ "$action" = resolve ]; then
  [ -n "$old" ] || { echo "no appointment for $key" >&2; exit 1; }
  printf '%s\n' "$old"
  exit 0
fi
# Constitution VIII requires continuity after the box restarts. A runner
# physically lost during a positively identified PID1 restart is NOT an
# Antonina-model transient-error reset under Act19 §3.1. Replace its dead
# *appointment*, never resume the interrupted prompt or old session.
# Do not bypass any unsafe prompt hold; those require an independent review.
restart_orphan=no
if [ "$action" = ensure ] && [ -n "$old" ] && [ "${status:-}" = failed ] &&
   [ "$hold_ok" = true ] &&
   printf '%s\n' "$meta" | /bin/sh "$0" restart-orphan; then
  restart_orphan=yes
  expected=$old
  caller=appointments.ensure
  trigger=restart_orphan
  reason='confirmed PID1 restart orphan; no prompt replay'
  action=replace
fi
# Founder directive 2026-11-24: every completed government turn gets a
# fresh appointment with no old model conversation. Existing running turns
# are not interrupted; unsafe/failed sessions remain under recovery rules.
# The normal ensure path is shared by all parliamentary and office callers.
rotation=no
if [ "$action" = ensure ] && [ -n "$old" ] && [ "$live" = true ] &&
   { [ "${status:-}" = idle ] || [ "${status:-}" = clearexit ]; } &&
   [ "$hold_ok" = true ] &&
   [ "${VICHE_SESSION_ROTATION:-on}" != off ] &&
   [ -f "$town/government/appointments.sh" ] &&
   /bin/sh "$town/government/appointments.sh" handover due "$old"; then
  rotation=yes
  expected=$old
  caller=appointments.ensure
  trigger=session_rotation
  reason='completed government turn; fresh context and durable record pointers'
  action=replace
fi
if [ "$action" = ensure ] && [ -n "$old" ]; then
  # Backend failures remain assigned until lawful Act19 recovery or explicit
  # review. An uncertain process disappearance outside the restart signature
  # is NOT evidence of a safe automatic retry.
  printf '%s\n' "$old"
  exit 0
fi
if [ "$action" = replace ] && [ "$old" != "$expected" ]; then
  echo "Viche: stale recovery appointment $expected for $key; actual is $old" >&2
  exit 1
fi
# The Act 19 supervisors need evidence of real failed invocations. Historically
# 'ensure' replaced a failed appointee BEFORE they could observe it. Capture
# exact terminal status, last log and worktree identity BEFORE replacement.
# Record at most once per disposable agent ID, even across repeated cycles.
# This does not authorize replay of an unsafe failed prompt or claim that a
# first-failure replacement met Act 19's reset threshold.
if [ -n "$old" ] && [ "$live" != true ]; then
  observed=${meta:-'{"state":"unreadable"}'}
  printf '%s\n' "$observed" |
    /bin/sh "$(CDPATH= cd "$(dirname "$0")" && pwd -P)/appointments.sh" terminal-evidence "$key" "$old" "$cwd" ||
      { echo "Cannot preserve evidence of departing agent $old" >&2; exit 1; }
fi
# An old Git branch may carry a retired model or scope restriction.
# Refresh only idle appointees, not worktrees of currently running agents.
if [ -s "$town/AGENTS.md" ] && { [ -f "$cwd/.git" ] || [ -d "$cwd/.git" ]; } &&
   { [ "$live" != true ] || [ "$status" != running ]; }; then
  /bin/sh "$0" policy-sync "$cwd" \
    --contributor "Viche $key <$key@viche.local>" ||
    { echo "Cannot dispatch $key: stale instructions could not be repaired" >&2; exit 1; }
fi
if [ "$live" = true ] && [ "$action" = ensure ]; then
  printf '%s\n' "$old"
  exit 0
fi
new=
transaction=
if [ "$action" = replace ] && [ -d "$root/replacement-intents" ]; then
  for candidate_intent in "$root"/replacement-intents/*.json; do
    [ -f "$candidate_intent" ] || continue
    if jq -e --arg office "$key" --arg prior "$old" --arg caller "$caller" \
      --arg trigger "$trigger" --arg reason "$reason" \
      '.state=="prepared" and .office==$office and .expected_prior_id==$prior and
       .caller==$caller and .trigger==$trigger and .reason==$reason' \
      "$candidate_intent" >/dev/null 2>&1; then
      candidate=$(jq -r '.proposed_successor' "$candidate_intent")
      if candidate_meta=$(antonina agent status --id "$candidate" --json 2>/dev/null) &&
         [ "$(printf '%s\n' "$candidate_meta" | jq -r '.state')" = idle ]; then
        new=$candidate
        transaction=$(jq -r '.transaction' "$candidate_intent")
        intent=$candidate_intent
        break
      fi
    fi
  done
fi
if [ -z "$new" ]; then
  new=$(antonina agent new --cwd "$cwd" --title "Viche: $title") || exit 1
fi
case "$new" in ''|*[!a-zA-Z0-9_-]*) echo 'malformed new agent ID' >&2; exit 1;; esac
[ "$new" != "$old" ] || { echo 'new agent reused old ID' >&2; exit 1; }
meta=$(antonina agent status --id "$new" --json) || exit 1
[ "$(printf '%s\n' "$meta" | jq -r '.state')" = idle ] || exit 1
if [ "$rotation" = yes ]; then
  # Written before the registry swap; a missing note never blocks the office.
  /bin/sh "$town/government/appointments.sh" handover write "$key" "$old" "$new" ||
    echo "Viche: handover note for $key could not be written" >&2
fi
if [ -z "$transaction" ]; then transaction=$(date -u +%Y%m%dT%H%M%SZ)-$$-$key-$new; fi
tmp=$(mktemp "$root/roster.XXXXXXXX")
if [ -f "$registry" ]; then awk -F '\t' -v k="$key" '$1!=k {print}' "$registry" > "$tmp"; fi
printf '%s\t%s\n' "$key" "$new" >> "$tmp"
if [ "$action" = replace ]; then
  if [ -z "${intent:-}" ]; then
    prepared=$(mktemp "$root/replacement-intent.XXXXXXXX")
    jq -cn --arg transaction "$transaction" --arg at "$(date -u +%FT%TZ)" --arg office "$key" \
      --arg previous "$old" --arg successor "$new" --arg caller "$caller" \
      --arg trigger "$trigger" --arg reason "$reason" \
      '{transaction:$transaction,at:$at,state:"prepared",office:$office,
        expected_prior_id:$previous,proposed_successor:$successor,caller:$caller,
        trigger:$trigger,reason:$reason}' > "$prepared"
    mkdir -p "$root/replacement-intents"
    intent=$root/replacement-intents/$transaction.json
    mv -f "$prepared" "$intent"
  fi
fi
if [ "${VICHE_TEST_FAIL_REGISTRY_SWAP:-}" = yes ]; then
  rm -f "$tmp"
  echo 'injected registry swap failure' >&2
  exit 1
fi
if ! mv -f "$tmp" "$registry"; then
  rm -f "$tmp"
  echo 'appointment registry swap failed; prior registry remains authoritative' >&2
  exit 1
fi
# Registry plus the durable prepared intent is the commit/reconciliation
# evidence. Failure to install the committed provenance row leaves the intent
# prepared and cannot turn an already-committed replacement into a failed call.
if [ "$action" = replace ]; then
  provenance=$root/replacement-provenance.jsonl
  provenance_tmp=$(mktemp "$root/replacement-provenance.XXXXXXXX")
  copied=true
  if [ -f "$provenance" ]; then
    cp "$provenance" "$provenance_tmp" 2>/dev/null || copied=false
  fi
  if [ "$copied" = true ] && jq -c --arg at "$(date -u +%FT%TZ)" \
      '. + {state:"committed",completed_at:$at,successor:.proposed_successor}' "$intent" \
      >> "$provenance_tmp" 2>/dev/null; then
    if [ "${VICHE_TEST_FAIL_PROVENANCE_RENAME:-}" != yes ] &&
       mv -f "$provenance_tmp" "$provenance" 2>/dev/null; then
      rm -f "$intent" 2>/dev/null || :
    else
      rm -f "$provenance_tmp" 2>/dev/null || :
    fi
  else
    rm -f "$provenance_tmp" 2>/dev/null || :
  fi
fi
printf '%s\t%s\t%s\t%s\n' "$(date -u +%FT%TZ)" "$key" "${old:--}" "$new" >> "$root/appointments.log" 2>/dev/null || :
if [ "$restart_orphan" = yes ]; then
  # A discrete audited incarnation handoff, not an Act19 transient reset.
  # The terminal evidence directory was persisted before the new appointment.
  jq -cn --arg at "$(date -u +%FT%TZ)" --arg office "$key" \
    --arg previous "$old" --arg successor "$new" \
    --arg evidence "terminal-evidence/$old" \
    '{at:$at,kind:"container_restart_orphan_new_appointment_no_prompt_replay",
      office:$office,previous:$previous,successor:$successor,
       evidence:$evidence}' >> "$root/restart-renewals.jsonl" 2>/dev/null || :
fi
printf '%s\n' "$new"
