#!/bin/sh
# Enacted offices only. Ordinary-law appointments; no new constitutional branch.
set -eu
office=${1:-}
case "$office" in
  statistics) title='Statistics Bureau'; interval=21600 ;;
  foresight) title='Foresight Institute'; interval=43200 ;;
  strategy) title='Ministry of Strategic Development'; interval=43200 ;;
  spying) title='Ministry of Spying'; interval=43200 ;;
  *) echo "usage: knowledge-office-cycle.sh statistics|foresight|strategy|spying" >&2; exit 2 ;;
esac
town=${VICHE_TOWN_ROOT:-/var/lib/lubko/wd/viche}
state=${VICHE_STATE_ROOT:-/var/lib/lubko/wd/viche-state}
seats=${VICHE_SEATS_ROOT:-/var/lib/lubko/wd/viche-seats}
# Installing a program is not creating an institution. Parliament must enact it.
grep -Eq '^## Act [0-9]+ — Institutional Knowledge and Communications Act \(enacted ' \
    "$town/government/LAWS.md" || exit 0
# An enacted Act alone does not mass-dispatch four new agents. Require a
# separate, audited activation record per office, proven to name THIS enacted
# Act and THIS office, with a bounded hard expiry. The shared fail-closed
# verifier is the same code boot.sh and appointments.sh use, so the three agree.
/bin/sh "$town/government/knowledge-activation-verify.sh" "$office" || exit 0
# The founder rejected an automated metrics bundle as the Statistics Bureau.
# A deterministic-v1 manifest is NOT an authorized model-driven office mode;
# the shared activation verifier fails it closed. Do not launch a fixed script
# or mark Statistics operational instead of conducting adaptive inquiries.
# Act 32 H: fail-closed metered budget guard. When the budget engine is not
# installed (legacy fixtures) there is no budget subsystem to gate on; when it
# is installed, a missing/corrupt config, absent token meter, exhausted cap or
# held office blocks dispatch instead of assuming a budget.
budget=$town/government/knowledge-budget.sh
if [ -s "$budget" ]; then
  /bin/sh "$budget" guard "$office" || {
    echo "Viche $office: budget guard refused activation" >&2
    exit 0
  }
fi
[ -s "$town/records/knowledge/baseline-20261119.json" ] || {
  echo "Knowledge: cannot activate without frozen prelaunch baseline" >&2
  exit 1
}
# Act 32 clause 4 / amendment F: Spying may not dispatch on unvalidated
# sources. The independent, fail-closed preflight denies unless every source in
# the recorded source-scope bundle is pinned and authoritatively resolved. This
# gate never activates an office; an absent/invalid source-scope record keeps
# Spying disabled like the other offices pending lawful staged gates.
if [ "$office" = spying ]; then
  python3 "$town/government/spying_source_allowlist.py" launch "$town" || {
    echo 'Viche spying: source allowlist preflight failed closed; no dispatch' >&2
    exit 1
  }
fi
# Statistics-only readiness preflight. Additive and fail-closed: the office
# cannot dispatch until a source-attested comparator, a metered Economy cost
# with a hard cap, a signed Executive order and an independent Judiciary
# determination are all green. Other offices are unaffected.
if [ "$office" = statistics ]; then
  if grep -Eq '^## Act 34 — Rapid Full Institutional Activation and Continuous Improvement Act \(enacted ' "$town/government/LAWS.md"; then
      # Shared Act34 activation verifier already checked signed Executive
      # permit and independent after-start Judiciary decision. We do NOT
      # mistake the legacy fixed Stats report as the Bureau.
      :
  else
      [ -f "$town/government/statistics-preflight.sh" ] || exit 0
      /bin/sh "$town/government/statistics-preflight.sh" "$office" || exit 0
  fi
fi
# In the broad Act34 activation period, ALL FOUR adaptive offices may
# investigate in parallel with no serial predecessor approval; each appointed
# agent still gets an independent Economy reservation and monitored dispatch.
if grep -Eq '^## Act 34 — Rapid Full Institutional Activation and Continuous Improvement Act \(enacted ' "$town/government/LAWS.md"; then
    interval=3600
fi
root=$state/knowledge/offices/$office
cwd=$seats/branches/$office
charter=${VICHE_CONSTITUTION:-${VICHE_CHARTER_PATH:-}}
[ -n "$charter" ] && [ -s "$charter" ] || exit 1
mkdir -p "$root"
if [ ! -e "$cwd/.git" ]; then
  [ ! -e "$cwd" ] || { echo "Occupied non-Git office worktree $cwd" >&2; exit 1; }
  git -C "$town" worktree add --detach "$cwd" HEAD || exit 1
fi
/bin/sh "$town/government/branch.sh" bootstrap "$office" > "$root/bootstrap.log" 2>&1 || exit 1
id=$(/bin/sh "$town/government/appointments.sh" ensure "$office") || exit 1
status=$(antonina agent status --id "$id" --json) || exit 1
mode=$(printf '%s\n' "$status" | jq -r '.state // "unknown"')
case "$mode" in
  running) exit 0 ;;
  idle|clearexit) : ;;
  failed|stopped|killed)
    # Terminal appointments must go through continuity rather than being
    # retried forever behind a permanent hold. Continuity preserves the old
    # session/evidence and only reconciles a positively identified cause;
    # an ambiguous kill still records a hold and exits non-zero here.
    if /bin/sh "$town/government/terminal-continuity.sh" recover "$office"; then
      echo "Viche $office: terminal appointment reconciled; next cycle dispatches" >&2
      exit 0
    fi
    echo "Viche $office: agent state $mode requires recovery; no replay" >&2
    exit 1 ;;
  *) echo "Viche $office: agent state $mode requires recovery; no replay" >&2; exit 1 ;;
esac
# Gazette is opt-in by the recipient agent; no scripted subscription graph.
# Publications have no dispatch authority.
post="$town/government/post.py"
# Post is an OPTIONAL evidence channel. A locked/corrupt/unavailable database
# must never prevent Statistics, Foresight, Strategy or Spying from doing their
# independent statutory work. The bounded helper disclaims sender authority.
mail='Public Post preview unavailable; continue other authorized work.'
if [ -f "$town/government/post.py" ]; then
  mail=$(timeout 12 python3 "$town/government/post.py" preview --office "$office") || {
    echo "Viche $office: Post preview failed; independent work proceeds" >&2
    mail='Public Post preview unavailable; continue other authorized work.'
  }
fi
# Research ledger provides context, NOT a command or list of legal metrics.
# A damaged inquiry file must not freeze the entire Town: the agent can repair
# it in its own worktree, and the runner never treats this index as authority.
inquiry_brief=
if [ "$office" = statistics ]; then
    # Include both delivered inquiries and unfinished local work; otherwise a
    # stale seat could keep reopening the same question during Act31 review.
    canonical=$(timeout 12 python3 "$town/government/statistics-inquiry.py" agenda --root "$town" 2>&1 | head -c 8000) ||
        canonical='Canonical inquiry index invalid: investigate independently.'
    local_work=$(timeout 12 python3 "$town/government/statistics-inquiry.py" agenda --root "$cwd" 2>&1 | head -c 8000) ||
        local_work='Agent inquiry index invalid: investigate independently.'
    inquiry_brief=$(printf 'Delivered inquiries:
%s
Unmerged worktree:
%s
'          "$canonical" "$local_work")
fi
last=0
[ ! -s "$root/last-dispatch" ] || last=$(cat "$root/last-dispatch")
case "$last" in ''|*[!0-9]*) last=0;; esac
now=$(date +%s)
[ $((now-last)) -ge "$interval" ] || exit 0
# A failed dispatch is retried by the next boot tick (about once a minute).
# While the model pool is exhausted or the launch path is broken that is pure
# churn: the same reservation is created and rolled back, and the repeated
# lines hide a real change. Back off briefly after a failure; a success clears
# the marker. This changes no authorization: the next attempt still runs every
# ordinary gate.
backoff=0
[ ! -s "$root/dispatch-backoff-until" ] || backoff=$(cat "$root/dispatch-backoff-until")
case "$backoff" in ''|*[!0-9]*) backoff=0;; esac
[ "$now" -ge "$backoff" ] || exit 0
recovery=$(/bin/sh "$town/government/terminal-continuity.sh" instruction "$office") || exit 1
if [ -s "$town/government/office-continuity.sh" ]; then
  if ! { printf '%s\n' "$recovery"; python3 "$town/government/history.py" policy knowledge --root "$town"; } |
        /bin/sh "$town/government/office-continuity.sh" check "$office" "$interval" > "$root/gate.log"; then
    exit 0
  fi
fi
prompt=$(cat <<EOF
You are the $title of Viche, an appointed ordinary-law institution, not a
parliamentary voter. No office other than Parliament may originate/enact laws.
=== FOUNDER CONSTITUTION ===
$(cat "$charter")
=== END CONSTITUTION ===
Read the current, canonical $town/government/LAWS.md, the governing
Knowledge Offices section in $town/government/INSTITUTIONAL-MANUAL.md, and AGENTS.md before acting.
Follow that file's section for $office. Never count secondhand reports as
independent evidence, chase Founder's complaints as preferences, reward
trivial forecasts, or make false counterfactual verification claims.
Work within Founder-approved scope on billy-dev; never invent external missions.
Your appointment identity is $office (agent $id). Your worktree is $cwd.
Post program: python3 $post . Your institutional mailbox is $office.
Read/triage your mail, using the program's inbox/read/ack/resolve commands;
ack is NOT a verified fix. Post is not authority to spend or enact law.
Gazette reports may be consulted via feed, and subscriptions are opt-in.
A publication is not evidence of substantive progress.
=== INCOMING MAIL (new, up to 25) ===
$mail
=== END MAIL ===
=== EXISTING STATISTICS INQUIRIES (for Statistics only; not a fixed metric catalog) ===
$inquiry_brief
=== END INQUIRIES ===
$recovery
You may send specific, actionable correspondence and publish only
substantively new information. Prefer direct primary sources. Record
provenance, counterarguments and a feasible falsification criterion.
If you are Statistics: YOU must choose what matters to measure NOW. Propose
a genuinely question-specific observation if the environment warrants
one; revise/retire old questions if evidence no longer supports them. Do not
simply repeat predefined resource/outcome/commit counts. Use primary sources
and independently verifiable methods; no result is verified by saying it is.
If nothing useful changed, finish quickly without publishing filler.
EOF
)
if reporting_policy=$(python3 "$town/government/history.py" policy reporting --root "$town" 2>/dev/null); then
  prompt=$(printf '%s\n\n%s\n' "$prompt" "$reporting_policy")
fi
# Reserve the hard cap BEFORE the session exists. A refused reservation means
# no dispatch at all; the live detached agent is then monitored and stopped on
# overrun/expiry by the budget engine (never by the launcher timeout alone).
[ -x "$town/government/knowledge-free-dispatch.sh" ] || {
  echo "Viche $office: mandatory free-only dispatch wrapper unavailable; refusing dispatch" >&2
  exit 1
}
reservation=
if [ -s "$budget" ]; then
  reservation=$(/bin/sh "$budget" reserve "$office" "$id") || {
    echo "Viche $office: budget reservation refused; no dispatch" >&2
    exit 0
  }
fi
if [ -n "$reservation" ]; then
  /bin/sh "$budget" mark-dispatched "$reservation" || {
    echo "Viche $office: cannot record dispatch intent; no session launched" >&2
    exit 1
  }
fi
/bin/sh "$town/government/knowledge-free-dispatch.sh" run --id "$id" --cwd "$cwd" --prompt "$prompt" --detach > "$root/dispatch.log" 2>&1 || {
  # The dispatch command has returned failure, so this reservation cannot
  # still be starting. Release it at once when the agent provably never
  # started; otherwise reconcile keeps the conservative hold.
  [ -z "$reservation" ] || /bin/sh "$budget" abandon "$reservation" >/dev/null 2>&1 || :
  [ -z "$reservation" ] || /bin/sh "$budget" reconcile >/dev/null 2>&1 || :
  printf '%s\n' "$((now+300))" > "$root/dispatch-backoff-until"
  exit 1
}
if [ -n "$reservation" ]; then
  /bin/sh "$budget" start "$reservation" "$id" || {
    echo "Viche $office: could not meter session; session stopped" >&2
    exit 1
  }
fi
rm -f "$root/dispatch-backoff-until"
printf '%s\n' "$now" > "$root/last-dispatch"
[ ! -f "$town/government/office-continuity.sh" ] ||
  /bin/sh "$town/government/office-continuity.sh" commit "$office"
printf '{"office":"%s","status":"dispatched","agent_id":"%s","at":%s,"verification":"not_established"}\n' \
  "$office" "$id" "$now" > "$root/health.json"
