#!/bin/sh
# Skip a model dispatch when nothing the office reads has changed (Founder
# directive 2026-11-16, item 4). Measured cost of not having this: the
# Executive ran 222 times in 18 hours at about 105K tokens a pass, and 175 of
# 223 reports opened with the same recovery note.
#
#   dispatch-gate.sh check KEY [MAX_AGE_SECONDS] < normalized-inputs
#       exit 0   dispatch (stdout says why: first_pass, inputs_changed,
#                heartbeat or gate_off)
#       exit 10  skip: inputs are byte-identical to the last dispatched pass
#                and that pass is younger than MAX_AGE_SECONDS (default 21600)
#   dispatch-gate.sh commit KEY
#       record the fingerprint from the last `check` as dispatched. Call it
#       only after the dispatch was accepted; if it is not called the next
#       cycle dispatches again, so a failed launch never silences an office.
#   dispatch-gate.sh board-signature ISSUE...
#       print "<issue> <updatedAt> <latest-message-id>" per issue; a cheap
#       stable summary of Founder/agent activity. Exits 1 if any lookup fails
#       so callers can fail open (a broken probe must never suppress work).
#   dispatch-gate.sh incident-signature FILE
#       print a stable, actionable summary of an incident file: first_seen,
#       id and the sorted set of signal KINDS. Audit health snapshots carry
#       hundreds of findings whose evidence_ref prose is rewritten every
#       cycle; hashing that prose woke every office every audit cycle even
#       though nothing actionable had changed (Act 30 s.8). A genuinely new
#       signal kind or incident id still changes the fingerprint. A broken
#       probe emits the raw file so the office is not silenced.
#   dispatch-gate.sh clerk-signature TOWN
#       print the Clerk's substantive tree signature: the exact Git objects of
#       the trees a Clerk sitting reads. A raw HEAD woke the Clerk on every
#       integration commit anywhere, including its own continuity records,
#       which then advanced HEAD again; records-only churn is not an input.
#       A failure emits the current time so a broken probe still wakes it.
#   dispatch-gate.sh stats [SINCE_EPOCH]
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
_gate_self=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
if [ -f "$_gate_self/office-continuity.sh" ]; then
  . "$_gate_self/office-continuity.sh"
fi
cmd=${1:-}
[ -n "$cmd" ] || { echo 'usage: dispatch-gate.sh check|commit|board-signature|stats ...' >&2; exit 2; }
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
