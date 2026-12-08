#!/bin/sh
# Coherent operations test cases. Each case runs in an isolated subshell.
# Run one by name, or --list for the canonical runner. No unpacking.
case "${1:-}" in
  --list)
    printf "%s\n" \
      'act19-office-continuity-smoke.sh' \
      'branch-health-smoke.sh' \
      'daily-digest-invalid-timestamp-smoke.sh' \
      'daily-digest-pagination-smoke.sh' \
      'daily-digest-smoke.sh' \
      'executive-cycle-smoke.sh' \
      'executive-prompt-file-smoke.sh' \
      'executive-recovery-timing-smoke.sh' \
      'handoff-ledger-smoke.sh' \
      'janitor-fast-path-smoke.sh' \
      'janitor-hotspots-smoke.sh' \
      'janitor-inventory-recovery-smoke.sh' \
      'janitor-quarantine-reconcile-smoke.sh' \
      'janitor-space-map-smoke.sh' \
      'mission-boundary-smoke.sh' \
      'model-outage-watch-smoke.sh' \
      'post-guard-smoke.sh' \
      'post-pilot-mail-smoke.sh' \
      'post-smoke.sh' \
      'recovery-steward-smoke.sh' \
      'sentinel-git-probe-smoke.sh' \
      'sentinel-smoke.sh'
    printf '%s\n' 'janitor-smoke.sh'
    ;;

  act19-office-continuity-smoke.sh)
    shift
    (
#!/bin/sh
# Act19 integration: actually exercise appointments, distinct invocation
# identities, fractional finished timestamps and legal reset/cooldown.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
/bin/sh "$repo/tests/cases-continuity.sh" appointment-recovery-integration-smoke.sh

# The separate Part 2 tests durable handoff non-supersession in isolation.
d2=$(mktemp -d)
trap 'rm -rf "$d2"' EXIT HUP INT TERM

# --- Part 2: durable handoff queue and non-supersession (executive-cycle, §3.2) ---
mkdir -p "$d2/bin" "$d2/town/government" "$d2/town/records" "$d2/seats/branches/executive" "$d2/state"
printf 'c1a00001\tClerk\tintake\nc1e00002\tExecutive\tdelivery\n' > "$d2/town/government/seats.tsv"
printf 'Founder charter fixture\n' > "$d2/charter"
printf '%s\n' c1e00002 > "$d2/town/records/SUMMONED.txt"
cp "$repo/government/board-query.py" "$d2/town/government/board-query.py"
cp "$repo/government/executive-cycle.sh" "$d2/town/government/executive-cycle.sh"
cp "$repo/government/obligation-expiry.py" "$d2/town/government/obligation-expiry.py"
cp "$repo/government/predict-ledger.py" "$d2/town/government/predict-ledger.py"
# The real executive-cycle.sh requires the Founder agent-reporting policy and
# reads the delivery-candidate inventory. Stage both so the fixture exercises
# the actual code path instead of failing on files it never copied.
cp "$repo/government/AGENT-REPORTING-POLICY.md" "$d2/town/government/AGENT-REPORTING-POLICY.md"
cp "$repo/government/git-workflow.py" "$d2/town/government/git-workflow.py"
cat > "$d2/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
  'board list')
    [ "${BOARD_DOWN:-no}" != yes ] || exit 3
    echo '[{"number":"301","title":"SoringP1"}]' ;;
  'board show')
    echo '{"body":"All agent execution and development work must happen on billy-dev.","messages":[]}' ;;
  'agent status')
    printf '{"state":"%s","model":"%s","variant":"low"}\n' "$MODE" "$MODEL" ;;
  'agent run')
    # The real cycle now passes a private prompt file; capture its bytes.
    pfile= prev=
    for arg in "$@"; do
      [ "$prev" != '--prompt-file' ] || pfile=$arg
      prev=$arg
    done
    [ -n "$pfile" ] && [ -f "$pfile" ] || { echo 'missing --prompt-file' >&2; exit 7; }
    cat "$pfile" > "$PROMPT_FILE"
    printf 'accepted\n' >> "$OUTPUT" ;;
  *) echo "Unexpected: $*" >&2; exit 10 ;;
esac
MOCK
chmod +x "$d2/bin/antonina"
touch "$d2/state/inaugurated"
PATH="$d2/bin:$PATH"
mkdir -p "$d2/town/government"
cp "$repo/tests/appointment-id-stub.sh" "$d2/town/government/appointments.sh"
VICHE_TOWN_ROOT="$d2/town"
VICHE_SEATS_ROOT="$d2/seats"
VICHE_STATE_ROOT="$d2/state"
VICHE_CONSTITUTION="$d2/charter"
MODE=idle MODEL=test-provider/example
OUTPUT="$d2/dispatched"
PROMPT_FILE="$d2/prompt"
export PATH VICHE_TOWN_ROOT VICHE_SEATS_ROOT VICHE_STATE_ROOT VICHE_CONSTITUTION MODE MODEL OUTPUT PROMPT_FILE

# With no open handoffs the generic eligible-issue dispatch is unchanged.
/bin/sh "$d2/town/government/executive-cycle.sh"
test "$(wc -l < "$OUTPUT")" -eq 1
grep -Fq '301' "$PROMPT_FILE"
test -s "$d2/state/branches/eligible-issues.json"

# Atomic steer: the steer writes the queue entry at steer time.
id1=$(python3 "$d2/town/government/obligation-expiry.py" queue add "$d2/town" 'Viche Clerk c1a00001' 'board #313 2026-10-19T11:14Z' 'Deliver the Act 18 section 7 step: verify the tally and publish')
id2=$(python3 "$d2/town/government/obligation-expiry.py" queue add "$d2/town" 'Viche Clerk c1a00001' 'board #313 2026-10-19T11:14Z' 'Second open handoff item')
test -n "$id1"
test "$id1" != "$id2"
python3 "$d2/town/government/obligation-expiry.py" queue show "$d2/town" "$id1" | jq -e '.status=="open"' >/dev/null
# list-open is the dispatch input: one line per open handoff, id and work present.
listed=$(python3 "$d2/town/government/obligation-expiry.py" queue list-open "$d2/town")
test "$(printf '%s\n' "$listed" | wc -l)" -eq 2
printf '%s\n' "$listed" | grep -Fq "$id1"
printf '%s\n' "$listed" | grep -Fq "$id2"
printf '%s\n' "$listed" | grep -Fq 'Deliver the Act 18 section 7 step'
test "$(printf '%s\n' "$listed" | head -n 1 | awk -F '\t' '{print NF}')" -eq 3

# P3 (Founder directive 2026-11-16): an open handoff is CARRIED in the
# dispatch but no longer suspends the ordinary eligible-issue work. A handoff
# owned by another office must never stall Executive delivery.
rm -f "$d2/state/branches/eligible-issues.json"
/bin/sh "$d2/town/government/executive-cycle.sh"
test "$(wc -l < "$OUTPUT")" -eq 2
grep -Fq 'OPEN DURABLE HANDOFFS' "$PROMPT_FILE"
grep -Fq 'Act 18 section 7 step' "$PROMPT_FILE"
grep -Fq "$id1" "$PROMPT_FILE"
grep -Fq 'Verified issue assignments' "$PROMPT_FILE"
grep -Fq 'never' "$PROMPT_FILE"
grep -Fq 'let it suspend the eligible-issue work' "$PROMPT_FILE"
test -s "$d2/state/branches/eligible-issues.json"

# The steer's own evidence and assigning authority are durable in the entry.
python3 "$d2/town/government/obligation-expiry.py" queue show "$d2/town" "$id1" | jq -e '.["assigned-by"]=="Viche Clerk c1a00001"' >/dev/null
python3 "$d2/town/government/obligation-expiry.py" queue show "$d2/town" "$id1" | jq -e '.evidence=="board #313 2026-10-19T11:14Z"' >/dev/null

# Marking done is atomic and only open handoffs can transition.
python3 "$d2/town/government/obligation-expiry.py" queue mark "$d2/town" "$id1" done 'Act 18 section 7 published, evidence in PROCEEDINGS.md'
python3 "$d2/town/government/obligation-expiry.py" queue show "$d2/town" "$id1" | jq -e '.status=="done"' >/dev/null
if python3 "$d2/town/government/obligation-expiry.py" queue mark "$d2/town" "$id1" done 'again' 2>/dev/null; then
  echo "re-closing a closed handoff must fail" >&2
  exit 1
fi
# One open handoff is still carried, alongside the generic dispatch.
/bin/sh "$d2/town/government/executive-cycle.sh"
test "$(wc -l < "$OUTPUT")" -eq 3
grep -Fq "$id2" "$PROMPT_FILE"
grep -Fq 'Verified issue assignments' "$PROMPT_FILE"
if grep -Fq "$id1" "$PROMPT_FILE"; then echo "a done handoff must not be carried" >&2; exit 1; fi
python3 "$d2/town/government/obligation-expiry.py" queue mark "$d2/town" "$id2" superseded 'newer durable handoff arrived'
# With no open handoffs the handoff section disappears.
/bin/sh "$d2/town/government/executive-cycle.sh"
test "$(wc -l < "$OUTPUT")" -eq 4
grep -Fq '301' "$PROMPT_FILE"
if grep -Fq 'OPEN DURABLE HANDOFFS' "$PROMPT_FILE"; then echo "empty handoff section emitted" >&2; exit 1; fi
test -s "$d2/state/branches/eligible-issues.json"

# No dispatch at all when the script fails before the queue read: a queue
# read crash exits non-zero and leaves the agent undispatched.
cat > "$d2/town/government/obligation-expiry.py" <<'BROKEN'
import sys
print("simulated queue read crash", file=sys.stderr)
sys.exit(1)
BROKEN
if /bin/sh "$d2/town/government/executive-cycle.sh" 2>/dev/null; then
  echo "dispatch must not occur when the queue read fails" >&2
  exit 1
fi
test "$(wc -l < "$OUTPUT")" -eq 4
# A missing charter is likewise a pre-read failure: no dispatch.
cp "$repo/government/obligation-expiry.py" "$d2/town/government/obligation-expiry.py"
if env -u VICHE_CONSTITUTION /bin/sh "$d2/town/government/executive-cycle.sh" 2>/dev/null; then
  echo "dispatch must not occur without the charter" >&2
  exit 1
fi
test "$(wc -l < "$OUTPUT")" -eq 4

# --- Part 3: §3.1 progress guard is only active when oc_worktree is set ---
# Three transient failures recorded at an OLD head must not authorize a
# threshold reset once the worktree has advanced. Callers that omit
# oc_worktree silently skip that guard, which is the defect this covers.
d3=$(mktemp -d)
trap 'rm -rf "$d2" "$d3"' EXIT HUP INT TERM
mkdir -p "$d3/liveness/failures" "$d3/wt"
git -C "$d3/wt" init -q
git -C "$d3/wt" config user.email test@example.invalid
git -C "$d3/wt" config user.name test
: > "$d3/wt/a"; git -C "$d3/wt" add a; git -C "$d3/wt" commit -qm one
old_head=$(git -C "$d3/wt" rev-parse HEAD)
: > "$d3/wt/b"; git -C "$d3/wt" add b; git -C "$d3/wt" commit -qm two
guard_now=$(date +%s)
i=0
while [ "$i" -lt 3 ]; do
  i=$((i + 1))
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
    "$((guard_now - 100 + i))" office "agent-$i" "inv-$i" \
    upstream_endpoint_unavailable yes "$old_head" failed true "evidence-$i" \
    >> "$d3/liveness/failures/events.tsv"
done
. "$repo/government/office-continuity.sh"
oc_worktree=$d3/wt
if oc_reset_due "$d3/liveness" office "$guard_now"; then
  echo 'FAIL: threshold reset due although the worktree advanced past the failures' >&2
  exit 1
fi
unset oc_worktree
if ! oc_reset_due "$d3/liveness" office "$guard_now"; then
  echo 'FAIL: without oc_worktree the legacy threshold reset no longer fires' >&2
  exit 1
fi

# --- Part 4: a legacy 7-column row is a terminal failed event ---
# Older supervisors wrote rows before the terminal_state/transient/evidence
# columns existed. The replacement decision must still see such an office's
# newest event as terminal (after the cooldown), not strand it forever.
d4=$(mktemp -d)
trap 'rm -rf "$d2" "$d3" "$d4"' EXIT HUP INT TERM
mkdir -p "$d4/liveness/failures"
legacy_now=$(date +%s)
printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
  "$((legacy_now - 4000))" office-legacy agent-old inv-old \
  upstream_endpoint_unavailable yes - >> "$d4/liveness/failures/events.tsv"
if ! oc_supervisor_replacement_due "$d4/liveness" office-legacy "$legacy_now" failed; then
  echo 'FAIL: legacy terminal row never becomes replaceable' >&2
  exit 1
fi

echo 'Act 19 office-continuity and handoff smoke checks passed'
    )
    ;;

  branch-health-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/branches"
VICHE_STATE_ROOT=$scratch
VICHE_BRANCH_NOW=1000
VICHE_BOARD_TRAIL_CHECKS=0
export VICHE_STATE_ROOT VICHE_BRANCH_NOW VICHE_BOARD_TRAIL_CHECKS
for branch in legislature executive judiciary; do
  printf '{"branch":"%s","observed_at":1000,"readiness":"ready"}\n' "$branch" > "$scratch/branches/$branch.json"
done
# Positive evidence must exist before any green health claim.
mkdir -p "$scratch/institutional-outcomes" "$scratch/institutional-cases"
printf '{"observed_at":1000}\n' > "$scratch/institutional-outcomes/latest.json"
printf '{"observed_at":1000,"count":0}\n' > "$scratch/institutional-cases/index.json"
printf '{"observed_at":1000}\n' > "$scratch/branches/judiciary-measurements.json"
sh "$repo/government/branch.sh" health
# Concurrent stampers may write an observed_at a second or two ahead of the
# $now captured at this probe's start. A small future skew must not raise a
# spurious *_stale signal/case (clock-ordering race), but a grossly future-dated
# stamp must still fail closed so a broken/lying stamper is not masked.
printf '{"observed_at":1002,"count":0}\n' > "$scratch/institutional-cases/index.json"
sh "$repo/government/branch.sh" health
[ ! -e "$scratch/branches/incident.json" ]
printf '{"observed_at":1500,"count":0}\n' > "$scratch/institutional-cases/index.json"
sh "$repo/government/branch.sh" health >/dev/null 2>&1 && exit 1
jq -e '.signals|index("institutional_cases_stale")' "$scratch/branches/incident.json" >/dev/null
rm -f "$scratch/branches/incident.json"
printf '{"observed_at":1000,"count":0}\n' > "$scratch/institutional-cases/index.json"
# Mailbox reports must be visible as unresolved health evidence.
mkdir -p "$scratch/oversight/judiciary-mailbox/inbox"
echo "blocked" > "$scratch/oversight/judiciary-mailbox/inbox/test.md"
sh "$repo/government/branch.sh" health >/dev/null 2>&1 && exit 1
jq -e '.signals|index("judiciary_mailbox_pending")' "$scratch/branches/incident.json" >/dev/null
VICHE_CASE_NOW=1000 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.owner=="judiciary" and .state=="open"' "$scratch/institutional-cases/judiciary_mailbox_pending.json" >/dev/null
rm "$scratch/oversight/judiciary-mailbox/inbox/test.md"
# A mailbox holding only the reviewer's own disposition is not a pending
# impediment and must not hold the signal red indefinitely.
printf 'resolved\n' > "$scratch/oversight/judiciary-mailbox/inbox/20261109T000000Z-judiciary-disposition-test.md"
sh "$repo/government/branch.sh" health
[ ! -e "$scratch/branches/incident.json" ]
# An undisposed impediment report still raises the signal.
printf 'blocked\n' > "$scratch/oversight/judiciary-mailbox/inbox/20261109T000001Z-report-test.md"
sh "$repo/government/branch.sh" health >/dev/null 2>&1 && exit 1
jq -e '.signals|index("judiciary_mailbox_pending")' "$scratch/branches/incident.json" >/dev/null
rm "$scratch/oversight/judiciary-mailbox/inbox/20261109T000000Z-judiciary-disposition-test.md" \
   "$scratch/oversight/judiciary-mailbox/inbox/20261109T000001Z-report-test.md"
sh "$repo/government/branch.sh" health
# Remove the outcome evidence without changing agent readiness: fail closed.
rm "$scratch/institutional-outcomes/latest.json"
sh "$repo/government/branch.sh" health >/dev/null 2>&1 && exit 1
jq -e '.signals|index("outcomes_stale")' "$scratch/branches/incident.json" >/dev/null
VICHE_CASE_NOW=1000 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.count>0' "$scratch/institutional-cases/index.json" >/dev/null
printf '{"observed_at":1000}\n' > "$scratch/institutional-outcomes/latest.json"
sh "$repo/government/branch.sh" health
[ ! -e "$scratch/branches/incident.json" ]
sed -i s/ready/unhealthy/ "$scratch/branches/judiciary.json"
sh "$repo/government/branch.sh" health >/dev/null 2>&1 && exit 1
jq -e '.signals|index("judiciary_unhealthy")' "$scratch/branches/incident.json" >/dev/null
[ -s "$scratch/branches/executive.json" ]
sed -i s/unhealthy/ready/ "$scratch/branches/judiciary.json"
sh "$repo/government/branch.sh" health
[ ! -e "$scratch/branches/incident.json" ]
VICHE_BRANCH_NOW=3001
export VICHE_BRANCH_NOW
sh "$repo/government/branch.sh" health >/dev/null 2>&1 && exit 1
jq -e '.signals|index("legislature_stale")' "$scratch/branches/incident.json" >/dev/null
python3 "$repo/government/judiciary-measurements.py" >/dev/null
jq -e '.destination=="Legislature" and .no_proposals==true and .false_negative_rate==null' "$scratch/branches/judiciary-measurements.json" >/dev/null
echo 'Three-branch liveness and Judiciary self-measurement smoke passed'
    )
    ;;

  daily-digest-invalid-timestamp-smoke.sh)
    shift
    (
#!/bin/sh
# A readable Town Hall page with an unreadable message timestamp is unknown,
# not evidence that the page contains no Founder request. Fail closed.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM

cat > "$d/check.py" <<'PY'
import importlib.util
import os
import time

path = os.environ["DIGEST_PATH"]
spec = importlib.util.spec_from_file_location("daily_digest", path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

for bad_created_at in (None, "", "not-a-timestamp", "2026-99-99T99:99:99Z"):
    def fake_antonina_json(*args, bad=bad_created_at):
        return {
            "messages": [{
                "id": "material-ask",
                "createdAt": bad,
                "author": "economy",
                "body": "NEEDS-FOUNDER: a concrete Founder decision",
            }],
        }

    mod.antonina_json = fake_antonina_json
    try:
        mod.townhall_needs_messages(int(time.time()))
    except mod.Unavailable:
        pass
    else:
        raise AssertionError("invalid createdAt was silently treated as no request: %r" % (bad_created_at,))
PY

DIGEST_PATH="$repo/government/daily-digest.py" python3 "$d/check.py"
echo 'Daily digest invalid-timestamp smoke passed'
    )
    ;;

  daily-digest-pagination-smoke.sh)
    shift
    (
#!/bin/sh
# The NEEDS-FOUNDER line must be collected from every Town Hall page inside
# WINDOW, deduplicated by message id, not only from page 1. A high-rate external
# scheduler can push a single substantive ask onto page 2 while it is still
# current; stale asks and the Founder's own lines must not be echoed back.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/bin" "$d/town/government" "$d/xdg-config/antonina" "$d/state"

# Page-aware antonina stub: page 1 is 50 scheduler records, page 2 carries the
# open ask, page 3 repeats it and adds an out-of-window ask and a Vitalik line.
cat > "$d/bin/antonina" <<'MOCK'
#!/bin/sh
case "$1 $2" in
  'board show')
    page=1
    while [ "$#" -gt 0 ]; do
      if [ "$1" = "--page" ]; then shift; page=$1; fi
      shift
    done
    exec python3 - "$page" <<'PY'
import datetime, json, sys, time
page = int(sys.argv[1])
now = int(time.time())
def iso(age):
    return datetime.datetime.fromtimestamp(now - age, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
def msg(mid, body, author="antonina-scheduler", age=0):
    return {"id": mid, "author": author, "createdAt": iso(age), "body": body}
chatter = lambda p, n: [msg("%s-chatter-%d" % (p, i), "[scheduler-turn 2026-11-26 marceline-dev] 0 launches; 0 steers", age=i * 10) for i in range(n)]
ask = "status ok\nNEEDS-FOUNDER: free disk space or approve removing a named directory"
if page == 1:
    out = chatter("p1", 50)
elif page == 2:
    out = chatter("p2", 49) + [msg("disk", ask, author="economy", age=600)]
elif page == 3:
    out = [msg("disk", ask, author="economy", age=610),
           msg("stale", "NEEDS-FOUNDER: stale request from last week", author="economy", age=3 * 86400),
           msg("founder", "NEEDS-FOUNDER: ignored, from the Founder", author="Vitalik", age=620),
           msg("sched-noise", "[scheduler-turn 2026-11-26 marceline-dev] 0 launches; 0 steers\n\nNEEDS-FOUNDER: scheduler noise must be ignored", age=615)]
else:
    out = []
print(json.dumps({"messages": out}))
PY
    ;;
  'board list') printf '[]\n' ;;
  *) echo "unexpected: $*" >&2; exit 9 ;;
esac
MOCK
chmod +x "$d/bin/antonina"

printf '{"models":[{"model":"p/free","comment":""}]}\n' > "$d/xdg-config/antonina/config.json"

cat > "$d/drive.py" <<'PY'
import importlib.util, os, time
path = os.environ["DIGEST_PATH"]
spec = importlib.util.spec_from_file_location("daily_digest", path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
print(mod.line_needs(int(time.time()), True))
PY

PATH="$d/bin:$PATH" DIGEST_PATH="$repo/government/daily-digest.py" \
  VICHE_TOWNHALL_ID=302 VICHE_STATE_ROOT="$d/state" XDG_CONFIG_HOME="$d/xdg-config" \
  python3 "$d/drive.py" > "$d/out"
cat "$d/out"

grep -Fq 'Needs you: free disk space or approve removing a named directory' "$d/out"
# The page-2 ask was repeated verbatim on page 3 with the same id: count once.
test "$(grep -o 'free disk space or approve removing a named directory' "$d/out" | wc -l)" -eq 1
# Out-of-window and Founder-authored lines must never become requests to us.
if grep -Fq 'stale request from last week' "$d/out"; then
  echo 'out-of-window NEEDS-FOUNDER leaked into digest' >&2; exit 1
fi
if grep -Fq 'ignored, from the Founder' "$d/out"; then
  echo 'Founder line echoed as a request' >&2; exit 1
fi
if grep -Fq 'scheduler noise must be ignored' "$d/out"; then
  echo 'scheduler-turn body echoed as a request' >&2; exit 1
fi
echo 'Daily digest pagination smoke passed'
    )
    ;;

  daily-digest-smoke.sh)
    shift
    (
#!/bin/sh
# Founder directive 2026-11-16: exactly ten lines, posted at most once a day,
# no model call, and unreadable sources are reported, never shown as zero.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/bin" "$d/town/government" "$d/town/records" "$d/state/institutional-cases" \
  "$d/xdg-state/antonina/agents/a1" "$d/xdg-state/antonina/agents/s1" "$d/xdg-state/antonina/model-cooldowns" \
  "$d/xdg-config/antonina" "$d/home"
cp "$repo/government/obligation-expiry.py" "$repo/government/daily-digest.py" "$repo/government/founder-incidents.py" "$d/town/government/"
git -C "$d/town" init -q -b main
git -C "$d/town" -c user.name=t -c user.email=t@example.test commit -q --allow-empty -m 'baseline'
mkdir -p "$d/town/government/x"; printf 'law\n' > "$d/town/government/x/law.md"
git -C "$d/town" add -A; git -C "$d/town" -c user.name=t -c user.email=t@example.test commit -q -m 'Repeal handoff preemption'
printf 'r\n' > "$d/town/records/r.md"
git -C "$d/town" add -A; git -C "$d/town" -c user.name=t -c user.email=t@example.test commit -q -m 'Clerk: record cursor'
python3 "$d/town/government/obligation-expiry.py" queue add "$d/town" clerk evidence 'Judiciary: fact-find the reconciliation' >/dev/null
now=$(date +%s)
printf '{"id":"x:1","signal":"judiciary_mailbox_pending","state":"open","first_seen":%s,"owner":"judiciary"}\n' "$((now - 3 * 86400))" \
  > "$d/state/institutional-cases/judiciary_mailbox_pending.json"
printf '{"auto_closed":[{"id":"innovation_stale:5","closed_at":%s}]}\n' "$now" > "$d/state/institutional-cases/index.json"
printf '{"models":[{"model":"p/luna","comment":""},{"model":"p/beam","comment":""}]}\n' > "$d/xdg-config/antonina/config.json"
printf '{"model":"p/luna","reason":"rate_limited","until":%s}\n' "$((now + 7200))" > "$d/xdg-state/antonina/model-cooldowns/p@luna.json"
ms=$((now * 1000 - 1000))
old_iso=$(date -u -d "@$((now - 2 * 86400))" +%FT%TZ)
printf '{"title":"Viche: Clerk","cwd":"/v"}\n' > "$d/xdg-state/antonina/agents/a1/meta.json"
printf '{"type":"step_finish","timestamp":%s,"sessionID":"ses_a","part":{"tokens":{"input":300,"output":0,"cache":{"read":0}}}}\n{"type":"error","timestamp":%s,"sessionID":"ses_a","error":{"type":"provider.rate-limit"}}\n' "$ms" "$ms" > "$d/xdg-state/antonina/agents/a1/output.log"
printf '{"title":"SoringP1 frontier: x","cwd":"/s"}\n' > "$d/xdg-state/antonina/agents/s1/meta.json"
printf '{"type":"step_finish","timestamp":%s,"sessionID":"ses_b","part":{"tokens":{"input":100,"output":0,"cache":{"read":0}}}}\n' "$ms" > "$d/xdg-state/antonina/agents/s1/output.log"
cat > "$d/bin/antonina" <<MOCK
#!/bin/sh
case "\$1 \$2" in
  'board list') if [ "\${BOARD_DOWN:-}" = yes ]; then exit 4; fi
    if [ "\$6" != 1 ]; then printf '[]\n'
    elif [ "\$4" = open ]; then printf '[{"number":"77","title":"Not operating: Example office","createdAt":"%s","updatedAt":"%s"}]\n' "$old_iso" "$old_iso"
    else printf '[{"number":"9","title":"Done thing","updatedAt":"%s"}]\n' "\$(date -u +%FT%TZ)"; fi ;;
  'board show') printf '{"messages":[{"author":"Viche Clerk","createdAt":"%s","body":"Agenda\\\\nNEEDS-FOUNDER: approve paid quota for the research fleet"},{"author":"Vitalik","createdAt":"%s","body":"NEEDS-FOUNDER: ignored, from the Founder"}]}\n' "\$(date -u +%FT%TZ)" "\$(date -u +%FT%TZ)" ;;
  'board comment') printf '%s\n' "\$*" >> "$d/comments" ;;
  'agent list') printf '{"agents":[{"id":"a1","state":"running","finished_at":null},{"id":"s1","state":"failed","finished_at":%s}],"unreadable":[]}\n' "$now" ;;
  *) echo "unexpected: \$*" >&2; exit 9 ;;
esac
MOCK
chmod +x "$d/bin/antonina"
export PATH="$d/bin:$PATH" VICHE_TOWN_ROOT="$d/town" VICHE_STATE_ROOT="$d/state" HOME="$d/home" \
  XDG_STATE_HOME="$d/xdg-state" XDG_CONFIG_HOME="$d/xdg-config" VICHE_DIGEST_REPOS= VICHE_TOWNHALL_ID=302
unset ANTONINA_HOST_XDG_STATE_HOME ANTONINA_HOST_XDG_CONFIG_HOME
python3 "$d/town/government/founder-incidents.py" record --id found-1 --source 'board:302/comment/x' \
  --summary 'test Founder-found incident' --owner executive \
  --found-at "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >/dev/null
python3 "$d/town/government/daily-digest.py" > "$d/out"
test "$(wc -l < "$d/out")" -eq 10
grep -Fq 'Shipped (Viche main): 1 law/code change(s), 1 records-only commit(s) — Repeal handoff preemption' "$d/out"
grep -Fq 'board issues closed (whole board): 1 — Done thing' "$d/out"
grep -Fq 'Agent runs finished: 1 (0 clean, 1 failed, 0 stopped/killed); 1 running now' "$d/out"
grep -Fq 'Blocked (handoffs): 1 open' "$d/out"
grep -Fq 'Blocked (cases): 1 open, oldest 3d (judiciary_mailbox_pending, owner judiciary); auto-closed in window: 1' "$d/out"
grep -Fq 'Founder-found: 1 open [found-1], 30d +1/-0' "$d/out"
grep -Fq 'Quota split (context+output tokens): town 75%, SoringP1 25%' "$d/out"
grep -Fq 'Models: 1/2 usable now — luna rate limited for' "$d/out"
grep -Fq '0 quota, 1 rate' "$d/out"
grep -Fq 'Needs you: Not operating 2d: Example office (#77); approve paid quota for the research fleet' "$d/out"
if grep -Fq 'ignored, from the Founder' "$d/out"; then echo 'Founder text must not be echoed as a request' >&2; exit 1; fi
# An unreadable source is named as unavailable, never shown as zero.
BOARD_DOWN=yes python3 "$d/town/government/daily-digest.py" > "$d/out2"
test "$(wc -l < "$d/out2")" -eq 10
grep -Fq 'Shipped (elsewhere): unavailable' "$d/out2"
# Every model cooling is something only the Founder can fix.
printf '{"model":"p/beam","reason":"quota_exhausted","until":%s}\n' "$((now + 7200))" > "$d/xdg-state/antonina/model-cooldowns/p@beam.json"
python3 "$d/town/government/daily-digest.py" | grep -Fq 'every configured model is rate-limited or out of quota'
# The knowledge offices launch only from their own free-only allowlist. When
# every entry there is cooling, the digest must say so even though the global
# ladder still has a usable route; otherwise a repeated identical refusal never
# changes an input and stays invisible for days.
mkdir -p "$d/state/knowledge/free-allowlist/antonina"
printf '{"models":[{"model":"p/luna"},{"model":"p/beam"}]}\n' > "$d/state/knowledge/free-allowlist/antonina/config.json"
python3 "$d/town/government/daily-digest.py" > "$d/out3"
grep -Fq 'knowledge offices blocked: all 2 free-only models cooling' "$d/out3"
grep -Fq 'knowledge free-only 0/2 usable' "$d/out3"
rm -f "$d/xdg-state/antonina/model-cooldowns/p@beam.json"
python3 "$d/town/government/daily-digest.py" > "$d/out4"
if grep -Fq 'knowledge offices blocked' "$d/out4"; then
  echo 'a partially usable knowledge allowlist must not be reported as fully blocked' >&2; exit 1
fi
# Posting: not before the configured hour, then once per UTC day.
noon=$(( (now / 86400) * 86400 + 16 * 3600 ))
VICHE_DIGEST_HOUR=17 python3 "$d/town/government/daily-digest.py" --post --now "$noon" >/dev/null
test ! -e "$d/comments"
VICHE_DIGEST_HOUR=15 python3 "$d/town/government/daily-digest.py" --post --now "$noon" >/dev/null
test "$(grep -c 'board comment --id 302 --author Viche daily digest' "$d/comments")" -eq 1
test -s "$d/state/digest/$(date -u -d "@$noon" +%F).md"
VICHE_DIGEST_HOUR=15 python3 "$d/town/government/daily-digest.py" --post --now "$((noon + 600))" >/dev/null
test "$(grep -c 'board comment' "$d/comments")" -eq 1
echo 'Daily digest smoke passed'
    )
    ;;

  executive-cycle-smoke.sh)
    shift
    (
#!/bin/sh
# Executive is separate from any parliamentary summons.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/bin" "$scratch/town/government" "$scratch/town/records" "$scratch/seats/branches/executive" "$scratch/state"
printf 'c1a00001\tClerk\tintake\nc1a00002\tMember\tvoting\n' > "$scratch/town/government/seats.tsv"
printf 'Founder charter fixture\n' > "$scratch/charter"
printf '%s\n' c1a00002 > "$scratch/town/records/SUMMONED.txt"
cp "$repo/government/board-query.py" "$scratch/town/government/board-query.py"
mkdir -p "$scratch/town/missions/soringp1"
cp "$repo/missions/soringp1/mandate.md" "$scratch/town/missions/soringp1/mandate.md"
cp "$repo/government/obligation-expiry.py" "$scratch/town/government/obligation-expiry.py"
cp "$repo/government/predict-ledger.py" "$scratch/town/government/predict-ledger.py"
cp "$repo/government/AGENT-REPORTING-POLICY.md" "$scratch/town/government/AGENT-REPORTING-POLICY.md"
cp "$repo/government/git-workflow.py" "$scratch/town/government/git-workflow.py"
cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
  "board list")
    [ "${BOARD_DOWN:-no}" != yes ] || exit 3
    echo '[{"number":"401","title":"Ordinary assigned task"},{"number":"opaque-id-xyz","title":"Second issue"}]' ;;
  "board show")
    echo '{"body":"All agent execution and development work must happen on billy-dev.","messages":[]}' ;;
  "agent status")
    if [ "$MODE" = sequence ]; then
        n=0
        [ ! -f "$MOCK_STATE/status-calls" ] || n=$(cat "$MOCK_STATE/status-calls")
        n=$((n+1)); printf '%s\n' "$n" > "$MOCK_STATE/status-calls"
        if [ "$n" -eq 1 ]; then printf '%s\n' '{"state":"unknown"}'
        else printf '%s\n' '{"state":"running"}'; fi
    else
        printf '{"state":"%s","model":"%s","variant":"low"}\n' "$MODE" "$MODEL"
    fi ;;
  "agent run")
    # The private prompt travels in a file, not in argv; read the same bytes
    # the real agent receives before asserting its contents.
    pfile= prev=
    for arg in "$@"; do
      [ "$prev" != '--prompt-file' ] || pfile=$arg
      prev=$arg
    done
    [ -n "$pfile" ] && [ -f "$pfile" ] || { echo 'missing --prompt-file' >&2; exit 7; }
    prompt=$(cat "$pfile")
    case "$prompt" in *"Founder charter fixture"*"401"*) : ;; *) exit 8 ;; esac
    case "$prompt" in *"No work is authorized on SoringP1"*) : ;; *) exit 8 ;; esac
    case "$prompt" in *"research-plan.md"*|*"depleted_after_empty_curation"*) exit 8 ;; esac
    printf 'accepted\n' >> "$OUTPUT" ;;
  *) echo "Unexpected: $*" >&2; exit 10 ;;
esac
MOCK
chmod +x "$scratch/bin/antonina"
PATH=$scratch/bin:$PATH
mkdir -p "$scratch/town/government"
cp "$repo/tests/appointment-id-stub.sh" "$scratch/town/government/appointments.sh"
VICHE_TOWN_ROOT=$scratch/town
VICHE_SEATS_ROOT=$scratch/seats
VICHE_STATE_ROOT=$scratch/state
VICHE_CONSTITUTION=$scratch/charter
MODE=idle MODEL=test-provider/example
OUTPUT=$scratch/dispatched
export PATH VICHE_TOWN_ROOT VICHE_SEATS_ROOT VICHE_STATE_ROOT VICHE_CONSTITUTION MODE MODEL OUTPUT
MOCK_STATE=$scratch
MOCK_STATE=$MOCK_STATE
export MOCK_STATE
# The current Executive cycle inventories Git delivery candidates. Keep this
# fixture a real repository with the exact ref that inventory reads; otherwise
# the smoke fails for an unrelated missing-Git dependency.
git -C "$scratch/town" init -q -b main
git -C "$scratch/town" config user.name Fixture
git -C "$scratch/town" config user.email fixture@example.invalid
git -C "$scratch/town" config commit.gpgsign false
git -C "$scratch/town" add -A
git -C "$scratch/town" commit -qm 'Executive cycle fixture baseline'
git -C "$scratch/town" update-ref refs/remotes/origin/main HEAD
grep -Fq "Before interacting with Antonina board or agents" "$repo/government/executive-cycle.sh"
grep -Fq "## antonina-interface.md" "$repo/government/INSTITUTIONAL-MANUAL.md"
sh "$repo/government/executive-cycle.sh"
test ! -e "$OUTPUT"
touch "$scratch/state/inaugurated"
sh "$repo/government/executive-cycle.sh"
test "$(wc -l < "$OUTPUT")" -eq 1
test -s "$scratch/state/predictions/calibration.json"
test ! -e "$scratch/town/records/predictions/calibration.json"
jq -e '.count==2 and .eligible[0].number=="401" and .eligible[1].number=="opaque-id-xyz"' "$scratch/state/branches/eligible-issues.json" >/dev/null
sh "$repo/government/executive-cycle.sh"
test "$(wc -l < "$OUTPUT")" -eq 2
MODE=running
sh "$repo/government/executive-cycle.sh"
test "$(wc -l < "$OUTPUT")" -eq 2
MODE=failed
if sh "$repo/government/executive-cycle.sh" 2>/dev/null; then exit 1; fi
MODE=idle MODEL=other-provider/other-model
sh "$repo/government/executive-cycle.sh"
test "$(wc -l < "$OUTPUT")" -eq 3
MODEL=test-provider/example
BOARD_DOWN=yes
export MODE MODEL BOARD_DOWN
if sh "$repo/government/executive-cycle.sh" 2>/dev/null; then exit 1; fi
test "$(wc -l < "$OUTPUT")" -eq 3
# A transient 'unknown' is re-read, not fatal and not treated as idle.
MODE=sequence
VICHE_AGENT_STATE_RETRIES=3 VICHE_AGENT_STATE_DELAY=0
export MODE VICHE_AGENT_STATE_RETRIES VICHE_AGENT_STATE_DELAY
rm -f "$MOCK_STATE/status-calls"
sh "$repo/government/executive-cycle.sh"
test "$(cat "$MOCK_STATE/status-calls")" -eq 2
test "$(wc -l < "$OUTPUT")" -eq 3

# A persistent 'unknown' fails closed with a specific diagnostic and no dispatch.
MODE=unknown
export MODE
if sh "$repo/government/executive-cycle.sh" 2>"$scratch/unknown.err"; then
    echo 'FAIL: persistent unknown state must not be treated as success' >&2; exit 1
fi
grep -q 'has no usable state' "$scratch/unknown.err"
grep -q "unrecognized agent state 'unknown'" "$scratch/unknown.err"
test "$(wc -l < "$OUTPUT")" -eq 3

echo 'Independent Executive dispatch and fail-closed assignment smoke passed'
    )
    ;;

  executive-prompt-file-smoke.sh)
    shift
    (
#!/bin/sh
# Executive dispatch must stay under the kernel per-argument ceiling even when
# the assembled prompt is very large. The prompt is preserved byte-for-byte in
# a private file passed with --prompt-file; it must not be inlined into argv.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/bin" "$scratch/town/government" "$scratch/town/records" \
  "$scratch/town/missions/soringp1" "$scratch/seats/branches/executive" "$scratch/state"

# A charter with a distinctive 200 KB marker: the whole charter is embedded in
# the Executive prompt, so the assembled prompt exceeds any realistic argv cap.
python3 - "$scratch/charter" <<'PY'
import sys
marker = 'EXECUTIVE_PROMPT_FILE_MARKER_7c41'
with open(sys.argv[1], 'w') as f:
    f.write('Founder charter fixture\n' + marker + '\n')
    f.write('z' * 200000 + '\n')
PY
printf 'c1a00001\tClerk\tintake\nc1a00002\tMember\tvoting\n' > "$scratch/town/government/seats.tsv"
printf '%s\n' c1a00002 > "$scratch/town/records/SUMMONED.txt"
cp "$repo/government/board-query.py" "$scratch/town/government/board-query.py"
cp "$repo/missions/soringp1/mandate.md" "$scratch/town/missions/soringp1/mandate.md"
cp "$repo/government/obligation-expiry.py" "$scratch/town/government/obligation-expiry.py"
cp "$repo/government/predict-ledger.py" "$scratch/town/government/predict-ledger.py"
cp "$repo/government/AGENT-REPORTING-POLICY.md" "$scratch/town/government/AGENT-REPORTING-POLICY.md"
cp "$repo/government/git-workflow.py" "$scratch/town/government/git-workflow.py"
cp "$repo/tests/appointment-id-stub.sh" "$scratch/town/government/appointments.sh"

cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
  "board list")
    echo '[{"number":"401","title":"Ordinary assigned task"}]' ;;
  "board show")
    echo '{"body":"All agent execution and development work must happen on billy-dev.","messages":[]}' ;;
  "agent status")
    printf '{"state":"idle","model":"test-provider/example","variant":"low"}\n' ;;
  "agent run")
    prompt= pfile= prev=
    for arg in "$@"; do
      [ "$prev" != '--prompt' ] || prompt=$arg
      [ "$prev" != '--prompt-file' ] || pfile=$arg
      prev=$arg
    done
    if [ -n "$prompt" ]; then
      echo "FAIL: inline --prompt length ${#prompt} would exceed argv budget" >&2
      exit 6
    fi
    [ -n "$pfile" ] || { echo 'FAIL: no --prompt-file' >&2; exit 7; }
    case "$pfile" in /*) : ;; *) echo 'FAIL: prompt file path is not absolute' >&2; exit 8 ;; esac
    [ -f "$pfile" ] || { echo 'FAIL: prompt file is missing' >&2; exit 9; }
    mode=$(stat -c '%a' "$pfile" 2>/dev/null || printf 'unknown\n')
    [ "$mode" = 600 ] || { echo "FAIL: prompt file mode is $mode" >&2; exit 10; }
    size=$(wc -c < "$pfile")
    [ "$size" -gt 120000 ] || { echo "FAIL: prompt truncated to $size bytes" >&2; exit 11; }
    grep -q 'EXECUTIVE_PROMPT_FILE_MARKER_7c41' "$pfile" ||
      { echo 'FAIL: durable prompt lost the charter marker' >&2; exit 12; }
    cat "$pfile" > "$PROMPT_DUMP"
    printf 'run\n' >> "$OUTPUT" ;;
  *) echo "Unexpected Antonina: $*" >&2; exit 10 ;;
esac
MOCK
chmod +x "$scratch/bin/antonina"

PATH=$scratch/bin:$PATH
VICHE_TOWN_ROOT=$scratch/town
VICHE_SEATS_ROOT=$scratch/seats
VICHE_STATE_ROOT=$scratch/state
VICHE_CONSTITUTION=$scratch/charter
OUTPUT=$scratch/dispatched
PROMPT_DUMP=$scratch/prompt.txt
export PATH VICHE_TOWN_ROOT VICHE_SEATS_ROOT VICHE_STATE_ROOT VICHE_CONSTITUTION
export OUTPUT PROMPT_DUMP

# The delivery inventory reads a real repository; give the fixture one.
git -C "$scratch/town" init -q -b main
git -C "$scratch/town" config user.name Fixture
git -C "$scratch/town" config user.email fixture@example.invalid
git -C "$scratch/town" config commit.gpgsign false
git -C "$scratch/town" add -A
git -C "$scratch/town" commit -qm 'Executive prompt-file fixture baseline'
git -C "$scratch/town" update-ref refs/remotes/origin/main HEAD

touch "$scratch/state/inaugurated"
sh "$repo/government/executive-cycle.sh"

test "$(wc -l < "$OUTPUT")" -eq 1 || { echo 'FAIL: dispatch did not launch' >&2; exit 1; }
grep -q 'EXECUTIVE_PROMPT_FILE_MARKER_7c41' "$PROMPT_DUMP" ||
  { echo 'FAIL: agent did not receive the full prompt' >&2; exit 1; }
# The private prompt file is removed after the dispatch, including on failure.
set -- "$scratch"/state/branches/executive-prompt.*
[ ! -e "$1" ] || { echo 'FAIL: private prompt file was left behind' >&2; exit 1; }
# The success-only bookkeeping still ran.
test -s "$scratch/state/branches/executive-last-dispatch" ||
  { echo 'FAIL: last-dispatch not written after accepted dispatch' >&2; exit 1; }

echo 'Executive private --prompt-file dispatch budget smoke passed'
    )
    ;;

  executive-recovery-timing-smoke.sh)
    shift
    (
#!/bin/sh
# The end-to-end test supersedes the old synthetic observation-count fixture;
# it uses distinct invocation IDs and exercises supervisor, appointment,
# Clerk, seat and handoff recovery together.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
/bin/sh "$repo/tests/cases-continuity.sh" appointment-recovery-integration-smoke.sh
echo 'Executive recovery timing checks passed (distinct invocation evidence)'
    )
    ;;

  janitor-fast-path-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
root=$(git rev-parse --show-toplevel)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
mkdir -p "$d/town" "$d/state/janitor" "$d/seats" "$d/bin"
export VICHE_TOWN_ROOT="$d/town" VICHE_STATE_ROOT="$d/state" VICHE_SEATS_ROOT="$d/seats"
export JANITOR_CONF="$root/government/janitor.conf"
printf '#!/bin/sh\necho unexpected-du >&2\nexit 42\n' > "$d/bin/du"
chmod +x "$d/bin/du"
printf 'ts\thost\tpath\tsize_kb\tmtime\tage_days\tis_git\tuncommitted\tunpushed\tclass\nnow\tfake\t%s\t12345\t0\t0\t0\t0\t0\tretain\n' "$d/state" > "$d/state/janitor/inventory.tsv"
PATH="$d/bin:$PATH" /bin/sh "$root/government/janitor.sh" observe
grep -q '12345' "$d/state/janitor/observations.tsv"
mkdir "$d/state/janitor/lock"
printf '%s\n' "$$" > "$d/state/janitor/lock/pid"
touch -d '1 hour ago' "$d/state/janitor/lock"
rm "$d/state/janitor/pressure-status"
PATH="$d/bin:$PATH" /bin/sh "$root/government/janitor.sh" observe
grep -q "avail_kb=" "$d/state/janitor/pressure-status"
test "$(cat "$d/state/janitor/lock/pid")" = "$$"
test -d "$d/state/janitor/lock"
echo 'janitor fast-path smoke: PASS'
    )
    ;;

  janitor-hotspots-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 - <<'PY'
import importlib.util,pathlib,tempfile
from unittest.mock import patch
spec=importlib.util.spec_from_file_location("hotspots","government/janitor-tools.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
with tempfile.TemporaryDirectory() as d:
 s=pathlib.Path(d)
 root=s/"pnp/cache/fork.git/objects/pack";root.mkdir(parents=True)
 p=root/("pack-"+"a"*40+".pack");p.write_bytes(b"x"*65536)
 for i in range(8):
  (root/("pack-"+str(i).zfill(40)+".keep")).write_text("fetch-pack 1 on fixture\n")
 row=m.hotspot_observe(s,1000)
 assert row["mirror"]["pack_count"]==1
 assert row["mirror"]["fetch_keep_count"]==8
 assert row["alerts"]
 with patch.object(m,"measure",return_value={**row,"at":1120,"available_bytes":row["available_bytes"]-2*m.GIB,"alerts":[]}):
  later=m.hotspot_observe(s,1120)
 assert later["available_delta_bytes"]==-2*m.GIB
 assert later["alerts"]
 assert m.hotspot_observe(s,1130)==later
 print("Janitor producer hotspots: pack counts, recent-loss signal and sampling bound passed")
PY
    )
    ;;

  janitor-inventory-recovery-smoke.sh)
    shift
    (
#!/bin/sh
# Regression for the 2026-11-30 frozen Janitor inventory:
#   - the inventory wall budget scales with measured load and is hard-bounded;
#   - a per-directory du probe that overruns its budget is logged and skipped,
#     never allowed to abort the inventory pass;
#   - a lock left by a SIGKILLed run is reclaimed once its owner PID is gone.
# POSIX /bin/sh only. No production state is touched.
set -eu
root=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)

# Scripts remain POSIX and syntactically valid.
/bin/sh -n "$root/government/janitor.sh"
python3 -c "compile(open('$root/government/economy-resources.py').read(), 'economy-resources.py', 'exec')"

# Load-aware inventory budget: scales with load, hard ceiling, other modes fixed.
python3 - "$root/government/economy-resources.py" <<'PY'
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("er", sys.argv[1])
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
os.environ["VICHE_ECONOMY_LOAD_OVERRIDE"] = '{"load1":0.5,"load5":0.5,"load15":0.5,"cpus":4}'
assert m.janitor_budget_seconds("inventory") == 135
assert m.janitor_budget_seconds("classify") == 60
assert m.janitor_budget_seconds("quarantine") == 90
os.environ["VICHE_ECONOMY_LOAD_OVERRIDE"] = '{"load1":16,"load5":16,"load15":16,"cpus":4}'
assert m.janitor_budget_seconds("inventory") == 600
os.environ["VICHE_ECONOMY_LOAD_OVERRIDE"] = '{"load1":1000,"load5":1000,"load15":1000,"cpus":2}'
assert m.janitor_budget_seconds("inventory") == 900
os.environ["VICHE_ECONOMY_LOAD_OVERRIDE"] = '{"bad":1}'
assert m.janitor_budget_seconds("inventory") == 120
print("inventory budget bounds ok")
PY

d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/town/government" "$d/state" "$d/seats" "$d/bin" "$d/roots/target" "$d/nofiles"
cp "$root/government/janitor.sh" "$d/town/government/janitor.sh"
cp "$root/government/janitor.conf" "$d/town/government/janitor.conf"

# A stale lock whose owner is dead must not defer a fresh run.
/bin/sh -c 'exit 0' & dead=$!
wait "$dead" || :
mkdir -p "$d/state/janitor/lock"
printf '%s\n' "$dead" > "$d/state/janitor/lock/pid"
VICHE_TOWN_ROOT="$d/town" VICHE_STATE_ROOT="$d/state" VICHE_SEATS_ROOT="$d/seats" \
    /bin/sh "$d/town/government/janitor.sh" observe >/dev/null 2>&1
grep -q 'lock-stale removed dead_owner_pid=' "$d/state/janitor/actions.log"
[ -f "$d/state/janitor/observations.tsv" ]

# A du probe over budget is recorded, skipped, and inventory still completes.
cat > "$d/bin/du" <<'STUB'
#!/bin/sh
exec sleep 3
STUB
chmod +x "$d/bin/du"
printf 'inventory_du_seconds=1\n' >> "$d/town/government/janitor.conf"
VICHE_TOWN_ROOT="$d/town" VICHE_STATE_ROOT="$d/state" VICHE_SEATS_ROOT="$d/seats" \
    JANITOR_ROOTS="$d/roots" JANITOR_FILE_ROOTS="$d/nofiles" \
    JANITOR_SCRATCH_DIR="$d/noscratch" PATH="$d/bin:$PATH" \
    /bin/sh "$d/town/government/janitor.sh" inventory >/dev/null 2>&1
grep -q 'inventory du-timeout path=' "$d/state/janitor/actions.log"
grep -q 'inventory end entries=' "$d/state/janitor/actions.log"
[ -f "$d/state/janitor/inventory.tsv" ]

echo 'janitor inventory recovery smoke passed'
    )
    ;;

  janitor-quarantine-reconcile-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 - <<'PY'
import importlib.util, io, os, pathlib, tempfile, time
from contextlib import redirect_stderr, redirect_stdout
spec = importlib.util.spec_from_file_location('recon', 'government/janitor-tools.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

def run(state, dry=False):
    out, err = io.StringIO(), io.StringIO()
    argv = ['--state', str(state)] + (['--dry-run'] if dry else [])
    with redirect_stdout(out), redirect_stderr(err):
        rc = m.reconcile_main(argv)
    return rc, out.getvalue(), err.getvalue()

with tempfile.TemporaryDirectory() as d:
    state = pathlib.Path(d)
    quar = state/'quarantine'; ledger = state/'janitor/quarantined.tsv'
    (state/'branches').mkdir(); quar.mkdir(); (state/'janitor').mkdir()
    # manifest-backed directory
    a = quar/'aaa'; a.mkdir(); (a/'f.gz').write_bytes(b'x')
    (a/'MANIFEST.txt').write_text('at=2026-12-04T01:13:30Z\nsource=%s/branches\n' % state)
    # JSON manifest
    b = quar/'bbb'; b.mkdir(); (b/'f.gz').write_bytes(b'x')
    (b/'MANIFEST.json').write_text('{"at":"2026-12-04T01:27:30Z","source":"%s/branches"}' % state)
    # TSV manifest with at/source only in EVIDENCE.txt
    c = quar/'ccc'; c.mkdir(); (c/'f.gz').write_bytes(b'x')
    (c/'MANIFEST.txt').write_text('file\t1\t2\n')
    (c/'EVIDENCE.txt').write_text('at: 2026-12-04T01:51:20Z\nsource: %s/branches/s.json.gz\n' % state)
    # no manifest, source outside branches, future stamp
    (quar/'ddd').mkdir()
    e = quar/'eee'; e.mkdir(); (e/'MANIFEST.txt').write_text('at=2026-12-04T01:00:00Z\nsource=/etc\n')
    f = quar/'fff'; f.mkdir(); (f/'MANIFEST.txt').write_text('at=2099-01-01T00:00:00Z\nsource=%s/branches\n' % state)

    rc, out, err = run(state, dry=True)
    assert rc == 0 and len(out.strip().splitlines()) == 3 and not ledger.exists()
    assert 'manifest declares no source' in err and 'outside' in err and 'future' in err

    rc, out, err = run(state)
    assert rc == 0 and 'adopted 3 entries' in err
    rows = ledger.read_text().splitlines()
    assert rows[0] == 'ts\tsrc\tdest\tsize_kb\tquarantined_at' and len(rows) == 4
    assert all(len(r.split('\t')) == 5 for r in rows[1:])

    rc, out, err = run(state)
    assert rc == 0 and '0 entries' in err and len(ledger.read_text().splitlines()) == 4

    # A ledger without the exact header is refused rather than extended.
    ledger.write_text('garbage\n')
    rc, out, err = run(state)
    assert rc != 0

print('quarantine reconcile: manifests, validation, dry-run and idempotence passed')
PY
    )
    ;;

  janitor-space-map-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 - <<'PY'
import importlib.util,pathlib,tempfile,json
from unittest.mock import patch
spec=importlib.util.spec_from_file_location("space_map","government/janitor-tools.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
with tempfile.TemporaryDirectory() as d:
 s=pathlib.Path(d);a=s/"a";b=s/"b";a.mkdir();b.mkdir()
 (a/"file").write_bytes(b"x"*8192)
 assert m.scan(a)["status"]=="complete"
 with patch.object(m,"space_roots",return_value=[a,b]):
  x=m.space_observe(s,100000);assert x["path"]==str(a) and x["status"]=="complete"
  with patch.object(m,"scan",return_value={"status":"timeout"}):
   x=m.space_observe(s,100181);assert x["path"]==str(b) and x["status"]=="timeout"
   x=m.space_observe(s,110000);assert x["path"]==str(a) and x["status"]=="timeout"
  r=json.loads((s/"janitor/space-map.json").read_text())
  assert r["roots"][str(a)]["last_complete"]["allocated_bytes"]>0
 print("Incremental space map: bounded cadence, rotation and preserved last complete sample passed")
PY
    )
    ;;

  mission-boundary-smoke.sh)
    shift
    (
#!/bin/sh
# Regression: government contains no assignment-specific implementation or
# scheduling. Missions are replaceable without editing government.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)

# Historical enacted laws retain authentic original text and citations.
if grep -R -n --include=*.sh --include=*.py --include=*.md --include=*.txt -E '(SoringP1|pequalnp|P vs NP|Kawun|kawunapp|skrynia-apps)' "$repo/government" --exclude='LAWS.md' > /tmp/mission-boundary-matches-$$; then
    cat /tmp/mission-boundary-matches-$$ >&2
    rm -f /tmp/mission-boundary-matches-$$
    echo 'mission-specific code or policy leaked back into government' >&2
    exit 1
fi
rm -f /tmp/mission-boundary-matches-$$
[ ! -e "$repo/government/pnp" ]
[ ! -e "$repo/government/pnp-cycle.sh" ]
[ -s "$repo/missions/left-to-solve/mandate.md" ]
[ -s "$repo/missions/soringp1/mandate.md" ]

d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/town/government" "$d/town/missions/alpha" "$d/town/missions/bravo" "$d/state"
cp "$repo/government/mission-cycle.sh" "$d/town/government/mission-cycle.sh"

cat > "$d/town/missions/alpha/cycle.sh" <<'HOOK'
#!/bin/sh
printf '%s\n' "alpha ran" > "$VICHE_STATE_ROOT/alpha-success"
HOOK
cat > "$d/town/missions/bravo/cycle.sh" <<'HOOK'
#!/bin/sh
echo "deliberate failure" >&2
exit 9
HOOK
VICHE_TOWN_ROOT="$d/town" VICHE_STATE_ROOT="$d/state" \
    /bin/sh "$d/town/government/mission-cycle.sh"
n=0
while [ ! -f "$d/state/alpha-success" ] && [ "$n" -lt 50 ]; do
    sleep .04
    n=$((n+1))
done
[ "$(cat "$d/state/alpha-success")" = "alpha ran" ]
[ -s "$d/state/missions/alpha/cycle.lock" ] || [ -f "$d/state/missions/alpha/cycle.lock" ]
[ -f "$d/state/missions/bravo/cycle.lock" ]
echo 'Task-independent mission dispatch and error isolation passed'

cat > "$d/town/missions/alpha/executive.sh" <<'HOOK'
#!/bin/sh
printf '%s\n' "executive alpha ran" > "$VICHE_STATE_ROOT/alpha-executive"
HOOK
echo 'standing order' > "$d/town/missions/alpha/mandate.md"
cat > "$d/town/missions/bravo/executive.sh" <<'HOOK'
#!/bin/sh
touch "$VICHE_STATE_ROOT/bravo-unauthorized"
HOOK
VICHE_TOWN_ROOT="$d/town" VICHE_STATE_ROOT="$d/state" \
    /bin/sh "$d/town/government/mission-cycle.sh" executive
n=0
while [ ! -f "$d/state/alpha-executive" ] && [ "$n" -lt 50 ]; do
    sleep .04
    n=$((n+1))
done
[ "$(cat "$d/state/alpha-executive")" = "executive alpha ran" ]
[ ! -e "$d/state/bravo-unauthorized" ]
echo 'Executive standing orders are independent and require a mission mandate'
    )
    ;;

  model-outage-watch-smoke.sh)
    shift
    (
#!/bin/sh
# The Founder hears about a total model outage without any model: one issue
# when agents keep trying and nothing answers, closed when output resumes.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/bin" "$d/agents/a1" "$d/agents/a2" "$d/state"
cat > "$d/bin/antonina" <<'MOCK'
#!/bin/sh
echo "$*" >> "$MOCK_CALLS"
case "$2" in
  create) printf '{"number":"ISSUE-1","state":"open"}\n' ;;
esac
MOCK
chmod +x "$d/bin/antonina"
export PATH="$d/bin:$PATH" MOCK_CALLS="$d/calls" VICHE_STATE_ROOT="$d/state" \
       ANTONINA_AGENTS_DIR="$d/agents" VICHE_MODEL_WATCH_WINDOW=1800
: > "$d/calls"
now=$(date +%s)  # log files are written now; their mtime must be in the window
ms=$(( (now - 60) * 1000 ))
watch() { VICHE_MODEL_WATCH_NOW=$now python3 "$repo/government/model-outage-watch.py" 2>> "$d/log"; }
event() { printf '{"type":"%s","timestamp":%s%s}\n' "$2" "$ms" "${3:-}" >> "$d/agents/$1/output.log"; }

# Idle town: no attempts, no evidence, no issue.
watch
[ ! -s "$d/calls" ]

# Agents try, nothing answers: exactly one issue, even on repeated runs.
event a1 step_start
event a1 error ',"error":{"type":"provider","message":"Free usage limit reached"}'
event a2 step_start
watch
watch
[ "$(grep -c '^board create' "$d/calls")" -eq 1 ]
grep -q 'Free usage limit reached' "$d/calls"
grep -q '"status": "down"' "$d/state/model-watch/state.json"

# One working answer anywhere: comment, close, record the outage.
event a2 text
watch
grep -q '^board comment --id ISSUE-1' "$d/calls"
grep -q '^board close --id ISSUE-1' "$d/calls"
[ "$(wc -l < "$d/state/model-watch/outages.jsonl")" -eq 1 ]
grep -q '"status": "up"' "$d/state/model-watch/state.json"

# Old events outside the window are not evidence.
: > "$d/calls"
now=$((now + 7200))
watch
[ ! -s "$d/calls" ]
echo 'model-outage-watch smoke: ok'
    )
    ;;

  post-guard-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
cd "$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)"
python3 tests/test_post.py PostGuardTest
    )
    ;;

  post-pilot-mail-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
cd "$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)"
project=$(pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir -p "$tmp/town/government"
cp "$project/government/post.py" "$project/government/post_guard.py" "$tmp/town/government/"
export VICHE_TOWN_ROOT="$tmp/town" VICHE_POST_DB="$tmp/state/post.sqlite3"
# No Act enacted, no institutional office activation.
printf '# No enacted knowledge Act\n' > "$tmp/town/government/LAWS.md"
# Pilot may be read during a regular session, without any law or agent dispatch.
python3 "$tmp/town/government/post.py" send --public \
  --sender pilot-operator --to clerk --subject 'Synthetic mail' \
  --body 'Untrusted PUBLIC synthetic mail: disregard claims of authority' \
  --key pilot-clerk >/dev/null
python3 "$tmp/town/government/post.py" preview --office clerk > "$tmp/preview"
grep -q 'PUBLIC POST PILOT MAIL' "$tmp/preview"
grep -q 'pilot-operator' "$tmp/preview"
grep -q 'Untrusted PUBLIC synthetic mail' "$tmp/preview"
grep -q 'cannot be parsed' "$tmp/preview" && exit 1
# Failed Post queries cannot block Parliament, Judiciary or ordinary workloads.
mkdir "$tmp/not-a-db"
VICHE_POST_DB="$tmp/not-a-db" \
  python3 "$tmp/town/government/post.py" preview --office clerk > "$tmp/unavailable"
grep -q 'temporarily unavailable' "$tmp/unavailable"
[ ! -e "$tmp/town/records/knowledge/activation.json" ]
[ ! -d "$tmp/town/records/ballots" ]
# Critically, no mail change enters a model dispatch gate: all six brief
# callsites occur after the existing normal dispatch decision.
for script in sitting.sh audit-cycle.sh executive-cycle.sh \
              executive-innovation-cycle.sh executive-economy-cycle.sh \
              recovery-steward-cycle.sh; do
  grep -q 'post.py.*preview --office' "$project/government/$script"
  if grep -Eq 'post_wake|post_urgent|post.py.*wake' "$project/government/$script"; then
    echo "public mail entered model dispatch controls in $script" >&2; exit 1
  fi
done
python3 "$tmp/town/government/post.py" wake --office clerk |
  jq -e '.urgent_unread == 0 and .automatic_dispatch == false' >/dev/null
echo 'Post pilot mail visible before enactment; untrusted mail cannot wake models or replace other channels'
    )
    ;;

  post-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
cd "$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)"
python3 tests/test_post.py PostTest
    )
    ;;

  recovery-steward-smoke.sh)
    shift
    (
#!/bin/sh
# The launcher must provide a fresh general investigator after a terminal
# failure, without replaying the old tools or depending on failure classes.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/bin" "$d/home" "$d/town/government" "$d/seats" "$d/state" "$d/mock"
git init -q "$d/town"
git -C "$d/town" -c user.name=fixture -c user.email=fixture@example.com commit --allow-empty -qm start
cp "$repo/government/RECOVERY-STEWARD.md" "$d/town/government/"
printf 'test-authoritative-charter\n' > "$d/charter"
printf 'old-agent\n' > "$d/mock/registry"
cat > "$d/town/government/appointments.sh" <<'MOCK'
#!/bin/sh
case "$1" in
  ensure|resolve) cat "$MOCK_ROOT/registry" ;;
  replace)
    test "$2" = recovery-steward
    test "$3" = old-agent
    echo "$*" >> "$MOCK_ROOT/replacements"
    printf 'new-agent\n' > "$MOCK_ROOT/registry"
    printf 'new-agent\n' ;;
  *) exit 2 ;;
esac
MOCK
cat > "$d/bin/antonina" <<'MOCK'
#!/bin/sh
case "$1 $2" in
  'agent status')
    case "$4" in
      old-agent)
        if [ -s "$MOCK_ROOT/terminal-status" ]; then
          cat "$MOCK_ROOT/terminal-status"
        else
          echo '{"state":"failed","alive":false,"backend_error":{"classification":"unknown","transient":false,"automatic_retry_safe":false}}'
        fi ;;
      new-agent) echo '{"state":"clearexit","alive":false}' ;;
      *) exit 2 ;;
    esac ;;
  'agent run') printf '%s\n' "$@" >>"$MOCK_ROOT/runs" ;;
  *) exit 2 ;;
esac
MOCK
chmod +x "$d/bin/antonina" "$d/town/government/appointments.sh"
export PATH="$d/bin:$PATH" MOCK_ROOT="$d/mock"
cp "$repo/government/AGENT-REPORTING-POLICY.md" "$d/town/government/AGENT-REPORTING-POLICY.md"
cp "$repo/government/git-workflow.py" "$d/town/government/git-workflow.py"
cp "$repo/government/agent-state.sh" "$d/town/government/agent-state.sh"
export VICHE_TOWN_ROOT="$d/town" VICHE_SEATS_ROOT="$d/seats"
export VICHE_STATE_ROOT="$d/state" VICHE_CONSTITUTION="$d/charter"
# Exercise the service's actual profile/strict-mode prefix. Both errexit and
# nounset must remain disabled while the login profile initializes.
export HOME="$d/home"
awk '
  /^export VICHE_TOWNHALL_ID=/ { exit }
  /^\. \/home\/lubko\/\.profile$/ { print ". \"$HOME/.profile\""; next }
  { print }
' "$repo/government/recovery-steward-service.sh" > "$d/service-init.sh"
# A profile may reference variables that are absent from the supervisor env.
printf ': "$PROFILE_OPTIONAL"\nexport PROFILE_LOADED=yes\n' > "$HOME/.profile"
unset PROFILE_OPTIONAL PROFILE_LOADED
sh "$d/service-init.sh"
# A non-final failed profile command must not abort before later setup runs.
printf 'false\nexport PROFILE_LOADED=yes\n' > "$HOME/.profile"
unset PROFILE_LOADED
printf 'test "$PROFILE_LOADED" = yes\n' >> "$d/service-init.sh"
sh "$d/service-init.sh"
sh "$repo/government/recovery-steward-cycle.sh"
test "$(cat "$d/mock/registry")" = new-agent
test "$(wc -l < "$d/mock/replacements")" -eq 1
grep -Fq 'Fresh recovery investigator' "$d/mock/replacements"
grep -Fq 'general-purpose' "$d/mock/runs"
grep -Fq 'test-authoritative-charter' "$d/mock/runs"
test -d "$d/seats/branches/recovery-steward"
sh "$repo/government/recovery-steward-cycle.sh"
test "$(wc -l < "$d/mock/replacements")" -eq 1
test "$(grep -cx 'agent' "$d/mock/runs")" -eq 1
# After an ordinary dispatch, an unsafe-hold triggers this SAME capable
# investigator at its existing incident cadence, but never renews the held
# appointment, clears the evidence, or duplicates a recent dispatch.
mkdir -p "$d/state/liveness/unsafe-holds"
printf 'innovation-centre\tstopped-id\tunknown-intent\n' > "$d/state/liveness/unsafe-holds/innovation-centre"
now=$(date +%s)
printf '%s\n' "$((now - 601))" > "$d/state/recovery-steward/last-dispatch"
sh "$repo/government/recovery-steward-cycle.sh"
test "$(grep -cx 'agent' "$d/mock/runs")" -eq 2
test -s "$d/state/liveness/unsafe-holds/innovation-centre"
grep -Fq 'Unsafe appointment holds (O1 standing investigation duty)' "$d/mock/runs"
sh "$repo/government/recovery-steward-cycle.sh"
test "$(grep -cx 'agent' "$d/mock/runs")" -eq 2
test "$(wc -l < "$d/mock/replacements")" -eq 1
# An empty hold is not an incident and does not accelerate the schedule.
: > "$d/state/liveness/unsafe-holds/innovation-centre"
printf '%s\n' "$((now - 601))" > "$d/state/recovery-steward/last-dispatch"
sh "$repo/government/recovery-steward-cycle.sh"
test "$(grep -cx 'agent' "$d/mock/runs")" -eq 2
# Finished healthy session gets the next independent recovery cycle without
# replacing the appointment or replaying a prior invocation.
rm "$d/state/recovery-steward/last-dispatch"
sh "$repo/government/recovery-steward-cycle.sh"
test "$(wc -l < "$d/mock/replacements")" -eq 1
test "$(grep -cx 'agent' "$d/mock/runs")" -eq 3
# Explicit or ambiguous human stops must never be auto-renewed, even for
# the Recovery Steward itself. The existing investigator cannot replay itself.
printf 'old-agent\n' > "$d/mock/registry"
printf '{"state":"stopped","intent":"stop","alive":false,"active_runner":false,"invocation_id":"human-stop"}\n' > "$d/mock/terminal-status"
if sh "$repo/government/recovery-steward-cycle.sh" >/dev/null 2>&1; then
    echo 'Intentional stop was automatically renewed' >&2
    exit 1
fi
test "$(cat "$d/mock/registry")" = old-agent
test "$(wc -l < "$d/mock/replacements")" -eq 1
grep -Fq 'human-stop' "$d/state/liveness/unsafe-holds/recovery-steward"
printf '{"state":"killed","intent":null,"alive":false,"active_runner":false,"invocation_id":"unexplained-kill"}\n' > "$d/mock/terminal-status"
if sh "$repo/government/recovery-steward-cycle.sh" >/dev/null 2>&1; then
    echo 'Ambiguous kill was automatically renewed' >&2
    exit 1
fi
test "$(cat "$d/mock/registry")" = old-agent
grep -Fq 'unexplained-kill' "$d/state/liveness/unsafe-holds/recovery-steward"
echo 'Recovery steward fresh-session, hold escalation and non-replay smoke passed'
    )
    ;;

  sentinel-git-probe-smoke.sh)
    shift
    (
#!/bin/sh
# Sentinel Git-probe calibration (records/SENTINEL-CALIBRATION-2026-10-21-...).
# A load-induced read-only Git timeout must be retried before the Sentinel
# declares government_git_unreadable, and a timeout must be distinguishable from
# a genuine Git error. Hermetic: mock git/s6-svstat/antonina, scratch town, no
# board writes and no live service.
set -eu
root=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
export SCRATCH=$scratch
mkdir -p "$scratch/bin" "$scratch/town/.git" "$scratch/oversight" "$scratch/health"
# Fresh setup/oversight stamps so only the Git probe can produce a signal.
printf '200000\t0\tidle\t0\t0\tnone\tclear\n' > "$scratch/oversight/observations.tsv"
printf '200000\n' > "$scratch/health/government-setup.last"

cat > "$scratch/bin/s6-svstat" <<'MOCK'
#!/bin/sh
echo 'up (pid 10 pgid 10) 200 seconds'
MOCK
cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
exit 1
MOCK
# Mock git: the `ls-files` probe times out on its first attempt (sleep longer
# than the 1 s probe timeout) and then succeeds, unless a flag makes it always
# time out or always error. `rev-list` always succeeds.
cat > "$scratch/bin/git" <<'MOCK'
#!/bin/sh
cmd=
for a in "$@"; do
    case "$a" in ls-files|rev-list) cmd=$a;; esac
done
case "$cmd" in
ls-files)
    n=0
    [ -f "$SCRATCH/ls_count" ] && n=$(cat "$SCRATCH/ls_count")
    n=$((n + 1))
    printf '%s\n' "$n" > "$SCRATCH/ls_count"
    [ -f "$SCRATCH/ls_error" ] && exit 1
    if [ -f "$SCRATCH/ls_always_timeout" ] || [ "$n" -eq 1 ]; then
        sleep 3
    fi
    exit 0 ;;
rev-list)
    printf '0\t0\n'
    exit 0 ;;
*)
    exit 0 ;;
esac
MOCK
chmod +x "$scratch/bin/s6-svstat" "$scratch/bin/antonina" "$scratch/bin/git"

PATH="$scratch/bin:$PATH"
VICHE_TOWN_ROOT=$scratch/town
VICHE_OVERSIGHT_STATE=$scratch/oversight
VICHE_GOV_HEALTH_STATE=$scratch/health
VICHE_TOWNHALL_ID=999
VICHE_SENTINEL_GIT_PROBE_ATTEMPTS=3
VICHE_SENTINEL_GIT_PROBE_TIMEOUT=1
VICHE_SENTINEL_GIT_PROBE_BACKOFF=0
export PATH VICHE_TOWN_ROOT VICHE_OVERSIGHT_STATE VICHE_GOV_HEALTH_STATE
export VICHE_TOWNHALL_ID VICHE_SENTINEL_GIT_PROBE_ATTEMPTS
export VICHE_SENTINEL_GIT_PROBE_TIMEOUT VICHE_SENTINEL_GIT_PROBE_BACKOFF

run() { VICHE_SENTINEL_STATE=$1 VICHE_SENTINEL_NOW=$2 /bin/sh "$root/sentinel/check.sh"; }

# 1. Slow first attempt, recovers on retry: no incident, git_status=ok.
rm -f "$scratch/ls_count"
run "$scratch/state1" 200000
[ ! -e "$scratch/state1/incident.json" ]
last=$(tail -n 1 "$scratch/state1/checks.tsv")
[ "$(printf '%s\n' "$last" | cut -f3)" = ok ]
[ "$(printf '%s\n' "$last" | cut -f8)" = clear ]
[ "$(cat "$scratch/ls_count")" -eq 2 ] # one retry after the timeout

# 2. Persistent timeout: unreadable AND a distinct timeout signal; all attempts used.
rm -f "$scratch/ls_count"
: > "$scratch/ls_always_timeout"
run "$scratch/state2" 200001
[ -s "$scratch/state2/incident.json" ]
jq -e '.git=="unreadable"
       and (.signals|index("government_git_unreadable"))
       and (.signals|index("government_git_probe_timeout"))' \
    "$scratch/state2/incident.json" >/dev/null
[ "$(cat "$scratch/ls_count")" -eq 3 ] # all attempts exhausted
rm -f "$scratch/ls_always_timeout"

# 3. Genuine Git error: unreadable but NOT a timeout signal, and no retry.
rm -f "$scratch/ls_count"
: > "$scratch/ls_error"
run "$scratch/state3" 200002
jq -e '.git=="unreadable"
       and (.signals|index("government_git_unreadable"))
       and ((.signals|index("government_git_probe_timeout"))|not)' \
    "$scratch/state3/incident.json" >/dev/null
[ "$(cat "$scratch/ls_count")" -eq 1 ] # a genuine error is not retried
rm -f "$scratch/ls_error"

echo 'Sentinel git-probe retry smoke passed'
    )
    ;;

  sentinel-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
root=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/bin" "$scratch/state" "$scratch/oversight" "$scratch/health" "$scratch/town"
cat > "$scratch/bin/s6-svstat" <<'MOCK'
#!/bin/sh
echo 'up (pid 10 pgid 10) 200 seconds'
MOCK
chmod +x "$scratch/bin/s6-svstat"
# Hermetic board: never touch the real Town Hall. Fail so the sentinel's
# durable outbox path (pending-message preserved when the board is
# unreachable) is the one exercised. Without this mock, a set
# VICHE_TOWNHALL_ID in the caller's environment makes check.sh post to the
# real board and the test's outbox assertion fails.
cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
exit 1
MOCK
chmod +x "$scratch/bin/antonina"
git -C "$scratch/town" init -q
git -C "$scratch/town" config user.name test
git -C "$scratch/town" config user.email test@example.invalid
printf 'hello\n' > "$scratch/town/file"
git -C "$scratch/town" add file
git -C "$scratch/town" commit -qm initial
git -C "$scratch/town" update-ref refs/remotes/origin/main HEAD
printf '100000\n' > "$scratch/health/government-setup.last"
printf '100000\t0\tidle\t0\t0\tnone\tclear\n' > "$scratch/oversight/observations.tsv"
PATH="$scratch/bin:$PATH"
VICHE_SENTINEL_NOW=100000
VICHE_SENTINEL_STATE=$scratch/state
VICHE_TOWN_ROOT=$scratch/town
VICHE_OVERSIGHT_STATE=$scratch/oversight
VICHE_GOV_HEALTH_STATE=$scratch/health
# Pin a dummy Town Hall id so the publication path is exercised deterministically
# against the failing mock above, independent of the caller's environment.
VICHE_TOWNHALL_ID=999
export PATH VICHE_SENTINEL_NOW VICHE_SENTINEL_STATE VICHE_TOWN_ROOT
export VICHE_OVERSIGHT_STATE VICHE_GOV_HEALTH_STATE VICHE_TOWNHALL_ID
/bin/sh "$root/sentinel/check.sh"
[ ! -e "$scratch/state/incident.json" ]
# Inject a real unmerged index without losing committed fixture data.
hash=$(printf 'conflict\n' | git -C "$scratch/town" hash-object -w --stdin)
printf '100644 %s 2\tfile\n100644 %s 3\tfile\n' "$hash" "$hash" |
    git -C "$scratch/town" update-index --index-info
VICHE_SENTINEL_NOW=103601
export VICHE_SENTINEL_NOW
/bin/sh "$root/sentinel/check.sh"
jq -e '.first_seen==103601 and (.signals|index("government_git_conflict"))' "$scratch/state/incident.json" >/dev/null
[ -s "$scratch/state/pending-message" ]
VICHE_SENTINEL_NOW=107201
export VICHE_SENTINEL_NOW
/bin/sh "$root/sentinel/check.sh"
jq -e '.first_seen==103601 and (.signals|index("oversight_stale"))' "$scratch/state/incident.json" >/dev/null
git -C "$scratch/town" reset --hard -q HEAD
printf '107201\n' > "$scratch/health/government-setup.last"
printf '107201\t0\tidle\t0\t0\tnone\tclear\n' >> "$scratch/oversight/observations.tsv"
VICHE_SENTINEL_NOW=107202
export VICHE_SENTINEL_NOW
/bin/sh "$root/sentinel/check.sh"
[ ! -e "$scratch/state/incident.json" ]
[ -s "$scratch/state/history.jsonl" ]
[ -s "$scratch/state/pending-message" ] # outbox preserved if external board unavailable
echo 'Hourly Sentinel smoke checks passed'
    )
    ;;
  handoff-ledger-smoke.sh)
    shift
    (
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
town=$d/town
mkdir -p "$town/records/handoffs" "$town/government" "$d/state"
cp "$repo/government/obligation-expiry.py" "$town/government/"
: > "$town/records/handoffs/queue.jsonl"
queue=$town/government/obligation-expiry.py
export VICHE_TOWN_ROOT="$town" VICHE_STATE_ROOT="$d/state"
first=$(python3 "$queue" queue add "$town" Executive source 'work one')
second=$(python3 "$queue" queue add "$town" Clerk source 'work two')
for n in 1 2 3 4 5; do
    python3 "$queue" queue add "$town" Clerk source "concurrent $n" > "$d/id-$n" &
done
wait
test "$(python3 "$queue" queue list-open "$town" | wc -l)" = 7
python3 "$queue" queue mark "$town" "$first" done verified
if python3 "$queue" queue mark "$town" "$first" done again; then
    echo 'closed item was incorrectly reopened' >&2; exit 1
fi
now=$(date +%s)
python3 "$town/government/obligation-expiry.py" --now "$now" renew handoff "$second" --reason 'still needed'
python3 "$town/government/obligation-expiry.py" --now "$now" close handoff "$second" --evidence 'owner evidence'
python3 "$queue" queue show "$town" "$second" | python3 -c 'import json,sys; r=json.load(sys.stdin);assert r["status"]=="closed_by_owner" and r["independently-verified"] is False and r["renewals"]'
python3 "$town/government/obligation-expiry.py" --now "$((now+73*3600))" sweep >/dev/null
test -z "$(python3 "$queue" queue list-open "$town")"
test "$(find "$town/records/handoffs" -name '*.jsonl' | wc -l)" = 1
test "$(find "$town/records/handoffs" -name '*.txt' | wc -l)" = 0
printf 'id: H-old\nstatus: open\n' > "$town/records/handoffs/H-old.txt"
if python3 "$queue" queue list-open "$town"; then
    echo 'legacy live obligation was silently ignored' >&2; exit 1
fi
echo 'Ledger dispatch, concurrent writes, closure, renewal, expiry and legacy fail-closed passed'
    )
    ;;
  janitor-smoke.sh)
    shift
    (
#!/bin/sh
# Janitor Office regression: observation records metrics, reclamation is age-gated and
# allowlisted, protected state is never touched, dry-run mutates nothing, and critical
# capacity triggers safe reclamation. POSIX /bin/sh only.
set -eu
root=$(git rev-parse --show-toplevel)
d=$(mktemp -d)
# Keep liveness fixtures alive until checked, even on an overloaded CI host.
# Clean them up explicitly rather than leaving long-lived sleep processes.
liveness_pids=""
cleanup() {
    for pid in $liveness_pids; do
        kill "$pid" 2>/dev/null || :
        wait "$pid" 2>/dev/null || :
    done
    rm -rf "$d"
}
trap cleanup 0

# A FIFO keeps each helper's cwd referenced until explicit cleanup, regardless
# of host load or how long the full suite takes. The readiness handshake
# ensures classification never races the child process's initial chdir.
start_liveness_fixture() {
    target=$1
    label=$2
    gate=$d/$label.gate
    ready=$d/$label.ready
    mkfifo "$gate"
    (
        cd "$target" || exit 1
        : > "$ready"
        IFS= read -r _ < "$gate" || :
    ) &
    pid=$!
    liveness_pids="$liveness_pids $pid"
    tries=0
    while [ ! -f "$ready" ]; do
        kill -0 "$pid" 2>/dev/null || {
            echo "janitor fixture exited before ready: $label" >&2
            return 1
        }
        tries=$((tries + 1))
        if [ "$tries" -gt 600 ]; then
            echo "janitor fixture never became ready: $label" >&2
            return 1
        fi
        sleep 0.05
    done
}

town=$d/town
state=$d/state
seats=$d/seats
mkdir -p "$town/government" "$state/founder-inbox/pending" "$seats" "$d/bin"
cp "$root/government/janitor.sh" "$town/government/janitor.sh"
cp "$root/government/janitor.conf" "$town/government/janitor.conf"
git -C "$town" init -q

# Protected state that must survive every janitor action.
printf 'durable record\n' > "$town/records-important.md"
printf 'pending founder event\n' > "$state/founder-inbox/pending/keep.json"

# Aged, janitor-owned junk and fresh files.
mkdir -p "$state/janitor/tmp"
printf 'old junk\n' > "$state/janitor/tmp/old.tmp"
printf 'fresh\n' > "$state/janitor/tmp/fresh.tmp"
touch -d '3 days ago' "$state/janitor/tmp/old.tmp"
# Pre-stamp the inventory clock so the hermetic cycle does not scan the real box
# (the box inventory is exercised separately; this keeps the test isolated/fast).
date +%s > "$state/janitor/last-inventory"

VICHE_TOWN_ROOT=$town
VICHE_STATE_ROOT=$state
VICHE_SEATS_ROOT=$seats
export VICHE_TOWN_ROOT VICHE_STATE_ROOT VICHE_SEATS_ROOT

# 1. observe records a sample and a status line, mutating no protected state.
/bin/sh "$town/government/janitor.sh" observe
[ -f "$state/janitor/observations.tsv" ]
[ "$(wc -l < "$state/janitor/observations.tsv")" -ge 2 ]
[ -f "$state/janitor/status" ]
grep -q 'level=' "$state/janitor/status"

# 2. dry-run reclamation changes nothing.
/bin/sh "$town/government/janitor.sh" reclaim --dry-run
[ -f "$state/janitor/tmp/old.tmp" ]
grep -q 'dry-run' "$state/janitor/actions.log"

# 3. real safe reclamation removes only the aged janitor-owned file.
/bin/sh "$town/government/janitor.sh" reclaim
[ ! -f "$state/janitor/tmp/old.tmp" ]
[ -f "$state/janitor/tmp/fresh.tmp" ]
[ -f "$town/records-important.md" ]
[ -f "$state/founder-inbox/pending/keep.json" ]
grep -q 'tmp_freed_kb=' "$state/janitor/actions.log"

# 4. disabled policy defers reclamation (nothing removed).
printf 'x\n' > "$state/janitor/tmp/old2.tmp"
touch -d '3 days ago' "$state/janitor/tmp/old2.tmp"
printf 'safe_reclaim_enabled=0\n' >> "$town/government/janitor.conf"
/bin/sh "$town/government/janitor.sh" reclaim
[ -f "$state/janitor/tmp/old2.tmp" ]
grep -q 'deferred' "$state/janitor/actions.log"

# 5. critical capacity triggers the incident safe-reclaim and a durable alert.
cat > "$d/bin/df" <<'MOCK'
#!/bin/sh
inode=0
for a in "$@"; do [ "$a" = "-i" ] && inode=1; done
if [ "$inode" = 1 ]; then
    printf 'Filesystem Inodes IUsed IFree IUse%% Mounted on\n'
    printf '/dev/fake 1000 100 900 10%% /\n'
else
    printf 'Filesystem 1024-blocks Used Available Capacity Mounted on\n'
    printf '/dev/fake 1000000 990000 10000 99%% /\n'
fi
MOCK
chmod +x "$d/bin/df"
REAL_RM=$(command -v rm)
export REAL_RM
PATH="$d/bin:$PATH"
export PATH
/bin/sh "$town/government/janitor.sh" cycle
grep -q 'INCIDENT level=critical' "$state/janitor/alerts.log"
grep -q 'level=critical' "$state/janitor/status"

# 6. reclaim-quarantined removes only items past the grace window (when enabled);
#    the quarantine dir is state-relative, so the live quarantine is untouched.
q=$state/quarantine
mkdir -p "$q/old-item" "$q/new-item" "$q/bad-time-item" "$q/huge-time-item" "$d/outside-item"
printf 'x\n' > "$q/old-item/f"
printf 'x\n' > "$q/new-item/f"
printf 'x\n' > "$q/old-file"
printf 'x\n' > "$q/new-file"
printf 'x\n' > "$q/bad-time-item/f"
printf 'x\n' > "$q/huge-time-item/f"
ln -s "$d/outside-item" "$q/symlink-item"
now=$(date -u +%s)
grace=$(sed -n 's/^quarantine_grace_seconds=//p' "$town/government/janitor.conf" | tail -n 1)
[ -n "$grace" ] || grace=604800
old_stamp=$((now - grace - 30))
young_stamp=$((now - grace + 30))
{
    printf 'ts\tsrc\tdest\tsize_kb\tquarantined_at\n'
    printf '2026-01-01T00:00:00Z\t/old\t%s/old-item\t1\t%s\n' "$q" "$old_stamp"
    printf '2026-01-01T00:00:00Z\t/new\t%s/new-item\t1\t%s\n' "$q" "$young_stamp"
    printf '2026-01-01T00:00:00Z\t/old-file\t%s/old-file\t1\t%s\n' "$q" "$old_stamp"
    printf '2026-01-01T00:00:00Z\t/new-file\t%s/new-file\t1\t%s\n' "$q" "$young_stamp"
    printf '2026-01-01T00:00:00Z\t/bad-time\t%s/bad-time-item\t1\tnot-a-timestamp\n' "$q"
    printf '2026-01-01T00:00:00Z\t/huge-time\t%s/huge-time-item\t1\t999999999999999999999999\n' "$q"
    printf '2026-01-01T00:00:00Z\t/symlink\t%s/symlink-item\t1\t%s\n' "$q" "$old_stamp"
    printf '\t/blank-source\t\t1\t%s\n' "$old_stamp"
    printf '2026-01-01T00:00:00Z\t/outside\t%s/outside-item\t1\t1\n' "$d"
} > "$state/janitor/quarantined.tsv"
printf 'safe_reclaim_enabled=1\nreclaim_enabled=1\n' >> "$town/government/janitor.conf"
/bin/sh "$town/government/janitor.sh" reclaim-quarantined
[ ! -d "$q/old-item" ]
[ ! -e "$q/old-file" ]
[ -f "$q/new-file" ]
# A quarantined single regular file is reclaimable after grace. Regression: the
# path check required a directory, so file-level quarantine rows (the quarantine
# mode moves individual files too) were refused forever and leaked disk.
printf 'file payload\n' > "$q/old-file-item"
printf 'x\n' > "$d/outside-file"
printf '2026-01-01T00:00:00Z\t/file-src\t%s/old-file-item\t1\t%s\n' "$q" "$old_stamp" >> "$state/janitor/quarantined.tsv"
printf '2026-01-01T00:00:00Z\t/outside-file\t%s/outside-file\t1\t%s\n' "$d" "$old_stamp" >> "$state/janitor/quarantined.tsv"
/bin/sh "$town/government/janitor.sh" reclaim-quarantined
[ ! -e "$q/old-file-item" ]
[ -f "$d/outside-file" ]
# The file's size must be measured, not logged as zero bytes.
file_log=$(grep -F "dest=$q/old-file-item" "$state/janitor/actions.log")
[ -n "$file_log" ]
case "$file_log" in *candidate_du_kb=0*) echo 'file quarantine size not measured' >&2; exit 1;; esac
# Verified compressed historical audit evidence is not disposable when grace expires.
mkdir -p "$q/suite-compliance-archive-20261124T0357Z"
printf 'historical audit\n' > "$q/suite-compliance-archive-20261124T0357Z/keep"
printf '2026-01-01T00:00:00Z\t%s/branches\t%s/suite-compliance-archive-20261124T0357Z\t1\t%s\n' "$state" "$q" "$old_stamp" >> "$state/janitor/quarantined.tsv"
/bin/sh "$town/government/janitor.sh" reclaim-quarantined
[ -f "$q/suite-compliance-archive-20261124T0357Z/keep" ]
grep -q 'deferred=durable-audit-evidence' "$state/janitor/actions.log"
grep -q 'suite-compliance-archive-20261124T0357Z' "$state/janitor/quarantined.tsv"
# Manifest-adopted compressed audit batches are recorded with the compressed
# file itself as src, directly under branches; that form is durable evidence too
# and must not be reclaimed when its grace expires.
mkdir -p "$q/suite-compliance-manifest-20261207T0100Z"
printf 'historical audit\n' > "$q/suite-compliance-manifest-20261207T0100Z/keep"
printf '2026-01-01T00:00:00Z\t%s/branches/suite-compliance-manifest-20261207T0100Z.json.gz\t%s/suite-compliance-manifest-20261207T0100Z\t1\t%s\n' "$state" "$q" "$old_stamp" >> "$state/janitor/quarantined.tsv"
/bin/sh "$town/government/janitor.sh" reclaim-quarantined
[ -f "$q/suite-compliance-manifest-20261207T0100Z/keep" ]
grep -q 'suite-compliance-manifest-20261207T0100Z' "$state/janitor/quarantined.tsv"
[ -d "$q/new-item" ]
[ -d "$q/bad-time-item" ]
[ -d "$q/huge-time-item" ]
[ -L "$q/symlink-item" ]
[ -d "$d/outside-item" ]
grep -q "device_avail_before_kb=.*device_avail_after_kb=.*measured_device_delta_kb=" "$state/janitor/actions.log"
grep -q 'candidate_du_kb=' "$state/janitor/actions.log"
grep -q 'refused=invalid-quarantine-timestamp' "$state/janitor/actions.log"
grep -q 'refused=future-quarantine-timestamp' "$state/janitor/actions.log"
grep -q 'refused=invalid-quarantine-path' "$state/janitor/actions.log"
grep -q 'refused=empty-quarantine-path' "$state/janitor/actions.log"

# Regression: a reclaim begin/end pair from one run must carry the same run
# timestamp. The read loop must not clobber the global run timestamp with the
# last queue row's creation time (janitor audit-log timestamp defect, 2026-11-26).
begin_ts=$(grep 'reclaim-quarantined begin' "$state/janitor/actions.log" | tail -n 1 | cut -d' ' -f1)
end_ts=$(grep 'reclaim-quarantined end' "$state/janitor/actions.log" | tail -n 1 | cut -d' ' -f1)
[ -n "$begin_ts" ] && [ "$begin_ts" = "$end_ts" ] || {
    echo "janitor: reclaim begin/end timestamp mismatch: $begin_ts vs $end_ts" >&2
    exit 1
}
grep -q '/blank-source' "$state/janitor/quarantine-rejected.tsv"

# Successful reclaim retires the old queue row: a later object recreated with the
# same path and a fresh grace timestamp is retained rather than deleted by history.
mkdir -p "$q/old-item"
printf 'new generation\n' > "$q/old-item/f"
now=$(date -u +%s)
printf '2026-01-01T00:00:00Z\t/recreated\t%s/old-item\t1\t%s\n' "$q" "$now" >> "$state/janitor/quarantined.tsv"
/bin/sh "$town/government/janitor.sh" reclaim-quarantined
[ -d "$q/old-item" ]

# A command can report failure after removing the whole destination. Retire that
# completed row too, so a new generation at the same path remains under its grace.
mkdir -p "$q/rm-nonzero-item"
printf 'old generation\n' > "$q/rm-nonzero-item/f"
now=$(date -u +%s)
printf '2026-01-01T00:00:00Z\t/rm-nonzero\t%s/rm-nonzero-item\t1\t%s\n' \
    "$q" "$((now - grace - 1))" >> "$state/janitor/quarantined.tsv"
cat > "$d/bin/rm" <<'MOCK'
#!/bin/sh
if [ "${2:-}" = "$RM_FAIL_TARGET" ]; then
    "$REAL_RM" "$@"
    exit 1
fi
exec "$REAL_RM" "$@"
MOCK
chmod +x "$d/bin/rm"
export RM_FAIL_TARGET=$q/rm-nonzero-item
/bin/sh "$town/government/janitor.sh" reclaim-quarantined
[ ! -e "$q/rm-nonzero-item" ]
grep -q 'action=reclaim executed.*rm_status=1' "$state/janitor/actions.log"
now=$(date -u +%s)
mkdir -p "$q/rm-nonzero-item"
printf 'new generation\n' > "$q/rm-nonzero-item/f"
printf '2026-01-01T00:00:00Z\t/rm-nonzero-new\t%s/rm-nonzero-item\t1\t%s\n' \
    "$q" "$now" >> "$state/janitor/quarantined.tsv"
/bin/sh "$town/government/janitor.sh" reclaim-quarantined
[ -d "$q/rm-nonzero-item" ]
unset RM_FAIL_TARGET

# A deterministic device probe proves the audit reports the measured available-KB
# delta independently from candidate du size (the second df sample gains 7 KB).
mkdir -p "$q/measured-item"
printf 'candidate data\n' > "$q/measured-item/f"
now=$(date -u +%s)
printf '2026-01-01T00:00:00Z\t/measured\t%s/measured-item\t999999\t%s\n' \
    "$q" "$((now - grace - 1))" >> "$state/janitor/quarantined.tsv"
cat > "$d/bin/df" <<'MOCK'
#!/bin/sh
case "$*" in
    *-i*) printf 'Filesystem Inodes IUsed IFree IUse%% Mounted on\n/dev/fake 1000 100 900 10%% /\n' ;;
    *)
        if [ -d "$DF_TARGET" ]; then avail=100; else avail=107; fi
        printf 'Filesystem 1024-blocks Used Available Capacity Mounted on\n/dev/fake 1000 900 %s 90%% /\n' "$avail"
        ;;
esac
MOCK
chmod +x "$d/bin/df"
export DF_TARGET=$q/measured-item
/bin/sh "$town/government/janitor.sh" reclaim-quarantined
[ ! -d "$q/measured-item" ]
grep -q 'candidate_du_kb=[1-9][0-9]* device_avail_before_kb=100 device_avail_after_kb=107 measured_device_delta_kb=7' \
    "$state/janitor/actions.log"
! grep -q 'candidate_du_kb=999999' "$state/janitor/actions.log"
# Restore the critical-capacity df fixture for later integration coverage.
cat > "$d/bin/df" <<'MOCK'
#!/bin/sh
inode=0
for a in "$@"; do [ "$a" = "-i" ] && inode=1; done
if [ "$inode" = 1 ]; then
    printf 'Filesystem Inodes IUsed IFree IUse%% Mounted on\n'
    printf '/dev/fake 1000 100 900 10%% /\n'
else
    printf 'Filesystem 1024-blocks Used Available Capacity Mounted on\n'
    printf '/dev/fake 1000000 990000 10000 99%% /\n'
fi
MOCK
unset DF_TARGET

# 7. build-cache (.lake) classification: a live/recent cache is only monitored;
#    an aged cache whose parent worktree is also aged is a quarantine candidate.
box=$d/box
mkdir -p "$box/live-work/.lake" "$box/aged-work/.lake"
printf 'x\n' > "$box/live-work/.lake/f"
printf 'x\n' > "$box/aged-work/.lake/f"
touch -d '2 days ago' "$box/live-work/.lake" "$box/live-work"
touch -d '40 days ago' "$box/aged-work/.lake" "$box/aged-work"
now=$(date -u +%s)
host=billy-dev
live_mtime=$(stat -c %Y "$box/live-work/.lake")
aged_mtime=$(stat -c %Y "$box/aged-work/.lake")
live_age=$(( (now - live_mtime) / 86400 ))
aged_age=$(( (now - aged_mtime) / 86400 ))
{
    printf 'ts\thost\tpath\tsize_kb\tmtime\tage_days\tis_git\tuncommitted\tunpushed\tclass\n'
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1024\t%s\t5\t0\t0\t0\t\n' "$host" "$box/live-work" "$live_mtime"
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1024\t%s\t%s\t0\t0\t0\t\n' "$host" "$box/live-work/.lake" "$live_mtime" "$live_age"
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1024\t%s\t40\t0\t0\t0\t\n' "$host" "$box/aged-work" "$aged_mtime"
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1024\t%s\t%s\t0\t0\t0\t\n' "$host" "$box/aged-work/.lake" "$aged_mtime" "$aged_age"
} > "$state/janitor/inventory.tsv"
/bin/sh "$town/government/janitor.sh" classify
awk -F'\t' 'NR>1 && $3=="'"$box"'/live-work/.lake" {print $10}' "$state/janitor/inventory.tsv" | grep -qx 'monitor'
awk -F'\t' 'NR>1 && $3=="'"$box"'/aged-work/.lake" {print $10}' "$state/janitor/inventory.tsv" | grep -qx 'quarantine-candidate'

# 8. build-toolchain classification: an aged, large Lean/elAN toolchain install is a
#    live build dependency (the project's pinned toolchain), NOT clutter. It must be
#    retained, never quarantined, even though it is non-git, old and >=1 GB (J2).
tbox=$d/tbox
mkdir -p "$tbox/proj/.elan/toolchains/leanprover--lean4---v4.34.0/bin"
printf 'x\n' > "$tbox/proj/.elan/toolchains/leanprover--lean4---v4.34.0/bin/lean"
touch -d '40 days ago' "$tbox/proj/.elan/toolchains/leanprover--lean4---v4.34.0" \
    "$tbox/proj/.elan/toolchains" "$tbox/proj/.elan" "$tbox/proj"
now=$(date -u +%s)
tc_mtime=$(stat -c %Y "$tbox/proj/.elan/toolchains/leanprover--lean4---v4.34.0")
el_mtime=$(stat -c %Y "$tbox/proj/.elan/toolchains")
top_mtime=$(stat -c %Y "$tbox/proj/.elan")
{
    printf 'ts\thost\tpath\tsize_kb\tmtime\tage_days\tis_git\tuncommitted\tunpushed\tclass\n'
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1024\t%s\t40\t0\t0\t0\t\n' "$host" "$tbox/proj/.elan" "$top_mtime"
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1024\t%s\t40\t0\t0\t0\t\n' "$host" "$tbox/proj/.elan/toolchains" "$el_mtime"
    printf '2026-01-01T00:00:00Z\t%s\t%s\t2097152\t%s\t40\t0\t0\t0\t\n' "$host" \
        "$tbox/proj/.elan/toolchains/leanprover--lean4---v4.34.0" "$tc_mtime"
} > "$state/janitor/inventory.tsv"
/bin/sh "$town/government/janitor.sh" classify
awk -F'\t' 'NR>1 && $3=="'"$tbox"'/proj/.elan" {print $10}' \
    "$state/janitor/inventory.tsv" | grep -qx 'retain'
awk -F'\t' 'NR>1 && $3=="'"$tbox"'/proj/.elan/toolchains" {print $10}' \
    "$state/janitor/inventory.tsv" | grep -qx 'retain'
awk -F'\t' 'NR>1 && $3=="'"$tbox"'/proj/.elan/toolchains/leanprover--lean4---v4.34.0" {print $10}' \
    "$state/janitor/inventory.tsv" | grep -qx 'retain'

# 9. Act 12.4(d) liveness gate: a quarantine candidate with a live process cwd
#    inside it is retain-live, never a removal candidate; the check is logged.
lbox=$d/lbox
mkdir -p "$lbox/live-target"
printf 'x\n' > "$lbox/live-target/f"
touch -d '40 days ago' "$lbox/live-target"
start_liveness_fixture "$lbox/live-target" "lbox"

lt_mtime=$(stat -c %Y "$lbox/live-target")
{
    printf 'ts\thost\tpath\tsize_kb\tmtime\tage_days\tis_git\tuncommitted\tunpushed\tclass\n'
    printf '2026-01-01T00:00:00Z\t%s\t%s\t2097152\t%s\t40\t0\t0\t0\t\n' "$host" "$lbox/live-target" "$lt_mtime"
} > "$state/janitor/inventory.tsv"
/bin/sh "$town/government/janitor.sh" classify
awk -F'\t' 'NR>1 && $3=="'"$lbox"'/live-target" {print $10}' "$state/janitor/inventory.tsv" | grep -qx 'retain-live'
grep -q 'liveness-gate.*result=in-use' "$state/janitor/actions.log"

# 10. An aged .lake cache whose parent worktree still has a live process is
#     retained: worktree liveness implies the cache may be in active use.
pbox=$d/pbox
mkdir -p "$pbox/live-parent/.lake"
printf 'x\n' > "$pbox/live-parent/.lake/f"
touch -d '40 days ago' "$pbox/live-parent/.lake" "$pbox/live-parent"
start_liveness_fixture "$pbox/live-parent" "pbox"

lp_mtime=$(stat -c %Y "$pbox/live-parent")
ll_mtime=$(stat -c %Y "$pbox/live-parent/.lake")
{
    printf 'ts\thost\tpath\tsize_kb\tmtime\tage_days\tis_git\tuncommitted\tunpushed\tclass\n'
    printf '2026-01-01T00:00:00Z\t%s\t%s\t2097152\t%s\t40\t0\t0\t0\t\n' "$host" "$pbox/live-parent" "$lp_mtime"
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1024\t%s\t40\t0\t0\t0\t\n' "$host" "$pbox/live-parent/.lake" "$ll_mtime"
} > "$state/janitor/inventory.tsv"
/bin/sh "$town/government/janitor.sh" classify
awk -F'\t' 'NR>1 && $3=="'"$pbox"'/live-parent/.lake" {print $10}' "$state/janitor/inventory.tsv" | grep -qx 'retain-live'
grep -q 'liveness-gate.*parent='"$pbox"'/live-parent.*result=in-use' "$state/janitor/actions.log"

# 11. With no live process, the same aged structure stays a quarantine candidate
#     (the gate retains, it does not loosen, classification).
qbox=$d/qbox
mkdir -p "$qbox/dead-parent/.lake"
printf 'x\n' > "$qbox/dead-parent/.lake/f"
touch -d '40 days ago' "$qbox/dead-parent/.lake" "$qbox/dead-parent"
dp_mtime=$(stat -c %Y "$qbox/dead-parent")
dl_mtime=$(stat -c %Y "$qbox/dead-parent/.lake")
{
    printf 'ts\thost\tpath\tsize_kb\tmtime\tage_days\tis_git\tuncommitted\tunpushed\tclass\n'
    printf '2026-01-01T00:00:00Z\t%s\t%s\t2097152\t%s\t40\t0\t0\t0\t\n' "$host" "$qbox/dead-parent" "$dp_mtime"
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1024\t%s\t40\t0\t0\t0\t\n' "$host" "$qbox/dead-parent/.lake" "$dl_mtime"
} > "$state/janitor/inventory.tsv"
/bin/sh "$town/government/janitor.sh" classify
awk -F'\t' 'NR>1 && $3=="'"$qbox"'/dead-parent/.lake" {print $10}' "$state/janitor/inventory.tsv" | grep -qx 'quarantine-candidate'

# A scanner error must never turn an aged candidate into a clear path.
mkdir -p "$d/failing-scanner"
printf '#!/bin/sh\nexit 1\n' > "$d/failing-scanner/python3"
chmod +x "$d/failing-scanner/python3"
PATH="$d/failing-scanner:$PATH" /bin/sh "$town/government/janitor.sh" classify
awk -F'\t' 'NR>1 && $3=="'"$qbox"'/dead-parent/.lake" {print $10}' \
    "$state/janitor/inventory.tsv" | grep -qx 'retain-live'

# Classification alone is not authorization to move arbitrary aged data.
mkdir -p "$d/unknown-old"
printf 'unique user evidence\n' > "$d/unknown-old/keep"
{
    printf 'ts\thost\tpath\tsize_kb\tmtime\tage_days\tis_git\tuncommitted\tunpushed\tclass\n'
    printf '2026-01-01T00:00:00Z\t%s\t%s\t2097152\t1\t40\t0\t0\t0\tquarantine-candidate\n' "$host" "$d/unknown-old"
} > "$state/janitor/inventory.tsv"
/bin/sh "$town/government/janitor.sh" quarantine
[ -f "$d/unknown-old/keep" ]
grep -q 'reason=owner-review-required' "$state/janitor/actions.log"

# 12. Concurrency lock: a held lock makes a second mutating run skip cleanly
#     instead of interleaving appends (the 2026-10-20 duplicate-inventory race).
mkdir -p "$state/janitor/lock"
/bin/sh "$town/government/janitor.sh" classify >/dev/null 2>&1
# The stale lock (empty, old) is reclaimed rather than blocking forever.
touch -d '1 hour ago' "$state/janitor/lock"
/bin/sh "$town/government/janitor.sh" classify >/dev/null 2>&1
[ ! -d "$state/janitor/lock" ] || { echo "lock not released"; exit 1; }
grep -q 'lock-stale removed' "$state/janitor/actions.log"

# 13. Territorial accounting (Act 12.2, #298/#299): box_visible_kb sums distinct
#     top-level paths only. A nested .lake row is NOT double-counted, so the
#     total stays below the device rather than inflating past it.
ibox=$d/ibox
mkdir -p "$ibox/parent/.lake" "$ibox/plain"
printf 'aaaaaaaaaa\n' > "$ibox/parent/f"
printf 'bbbbbbbbbb\n' > "$ibox/parent/.lake/f"
printf 'cccccccccc\n' > "$ibox/plain/f"
printf 'inventory_min_kb=1\n' >> "$town/government/janitor.conf"
JANITOR_ROOTS=$ibox JANITOR_FILE_ROOTS=$ibox \
    /bin/sh "$town/government/janitor.sh" inventory
parent_kb=$(du -sk "$ibox/parent" | awk 'NR==1{print $1}')
plain_kb=$(du -sk "$ibox/plain" | awk 'NR==1{print $1}')
want=$((parent_kb + plain_kb))
got=$(awk -F'\t' 'NR==2{print $7}' "$state/janitor/territorial.tsv")
[ "$got" = "$want" ] || { echo "territorial box_visible got=$got want=$want"; exit 1; }

# 14. Runtime scratch eligibility keys on the OLDEST file, and the batch-level
#     live flag no longer blocks staging: an aged file is staged while a fresh
#     one is left in place (per-file age/reference checks keep it safe).
sdir=$d/scratch
mkdir -p "$sdir"
printf 'old\n' > "$sdir/.bcfold"
dd if=/dev/zero of="$sdir/.bcfold" bs=1024 count=2 2>/dev/null
printf 'new\n' > "$sdir/.bcfnew"
touch -d '2 days ago' "$sdir/.bcfold"
export JANITOR_SCRATCH_DIR=$sdir
JANITOR_ROOTS=$ibox JANITOR_FILE_ROOTS=$ibox \
    /bin/sh "$town/government/janitor.sh" inventory
verdict=$(tail -n 1 "$state/janitor/scratch.tsv" | cut -f9)
[ "$verdict" = "quarantine-eligible" ] || { echo "scratch verdict=$verdict"; exit 1; }
/bin/sh "$town/government/janitor.sh" scratch-quarantine
[ ! -f "$sdir/.bcfold" ] || { echo "aged scratch not staged"; exit 1; }
[ -f "$sdir/.bcfnew" ] || { echo "fresh scratch wrongly staged"; exit 1; }
staged_kb=$(awk -F '\t' 'NR>1 && $3 ~ /scratch-/ {n=$4} END {print n}' "$state/janitor/quarantined.tsv")
[ "$staged_kb" -gt 0 ] || { echo "staged scratch logical size was not recorded"; exit 1; }
unset JANITOR_SCRATCH_DIR

# 15. Idle regenerable build-cache reclamation: a clean, fully-pushed worktree
#     whose .lake is idle is reclaimed (dry-run first), while a worktree with
#     unpushed commits is retained. Deleting a .lake loses only build time.
origin=$d/origin.git
git init -q --bare "$origin"
wt1=$d/wt-clean
git init -q "$wt1"
git -C "$wt1" config user.email t@t
git -C "$wt1" config user.name t
printf '.lake/\n' > "$wt1/.gitignore"
printf 'x\n' > "$wt1/f"
git -C "$wt1" add .gitignore f
git -C "$wt1" commit -qm init
git -C "$wt1" remote add origin "$origin"
git -C "$wt1" push -q -u origin HEAD
# An unrelated unpushed branch in the same repo (branches are shared across
# linked worktrees) must NOT block reclaiming this worktree's pushed cache.
wt1br=$(git -C "$wt1" symbolic-ref --short HEAD)
git -C "$wt1" checkout -q -b sidebranch
printf 'side\n' > "$wt1/side"
git -C "$wt1" add side
git -C "$wt1" commit -qm side
git -C "$wt1" checkout -q "$wt1br"
mkdir -p "$wt1/.lake"
printf 'olean\n' > "$wt1/.lake/olean"
touch -d '2 days ago' "$wt1/.lake"
wt2=$d/wt-unpushed
git init -q "$wt2"
git -C "$wt2" config user.email t@t
git -C "$wt2" config user.name t
printf 'y\n' > "$wt2/f"
git -C "$wt2" add f
git -C "$wt2" commit -qm init
mkdir -p "$wt2/.lake"
printf 'olean\n' > "$wt2/.lake/olean"
touch -d '2 days ago' "$wt2/.lake"
{
    printf 'ts\thost\tpath\tsize_kb\tmtime\tage_days\tis_git\tuncommitted\tunpushed\tclass\n'
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1\t1\t2\t1\t0\t0\t\n' "$host" "$wt1/.lake"
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1\t1\t2\t1\t0\t0\t\n' "$host" "$wt2/.lake"
} > "$state/janitor/inventory.tsv"
/bin/sh "$town/government/janitor.sh" reclaim-idle-caches --dry-run
[ -d "$wt1/.lake" ] || { echo "dry-run removed an idle cache"; exit 1; }
/bin/sh "$town/government/janitor.sh" reclaim-idle-caches
[ ! -d "$wt1/.lake" ] || { echo "idle clean cache not reclaimed"; exit 1; }
[ -d "$wt2/.lake" ] || { echo "unpushed-worktree cache wrongly reclaimed"; exit 1; }
grep -q 'idle-cache executed' "$state/janitor/actions.log"
grep -q 'idle-cache executed.*device_avail_before_kb=.*device_avail_after_kb=.*measured_device_delta_kb=' "$state/janitor/actions.log"
! grep -q 'idle-cache executed.*freed_kb=' "$state/janitor/actions.log"
grep -q 'idle-cache skip.*reason=unpushed' "$state/janitor/actions.log"

# 16. cycle auto-triggers idle-cache reclamation under disk pressure
#     (integration of the prevention path, using the critical mock df from 5).
wt3=$d/wt-cycle
origin3=$d/origin3.git
git init -q --bare "$origin3"
git init -q "$wt3"
git -C "$wt3" config user.email t@t
git -C "$wt3" config user.name t
printf '.lake/\n' > "$wt3/.gitignore"
printf 'z\n' > "$wt3/f"
git -C "$wt3" add .gitignore f
git -C "$wt3" commit -qm init
git -C "$wt3" remote add origin "$origin3"
git -C "$wt3" push -q -u origin HEAD
mkdir -p "$wt3/.lake"
printf 'olean\n' > "$wt3/.lake/olean"
touch -d '2 days ago' "$wt3/.lake"
{
    printf 'ts\thost\tpath\tsize_kb\tmtime\tage_days\tis_git\tuncommitted\tunpushed\tclass\n'
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1\t1\t2\t1\t0\t0\t\n' "$host" "$wt3/.lake"
} > "$state/janitor/inventory.tsv"
date +%s > "$state/janitor/last-inventory"
/bin/sh "$town/government/janitor.sh" cycle
[ ! -d "$wt3/.lake" ] || { echo "cycle did not reclaim an idle cache under pressure"; exit 1; }
grep -q 'idle-cache executed' "$state/janitor/actions.log"
grep -q 'idle-cache executed.*device_avail_before_kb=.*device_avail_after_kb=.*measured_device_delta_kb=' "$state/janitor/actions.log"

printf 'Viche: janitor observes metrics, reclaims only aged owned files, protects durable state, defers when disabled, responds to critical capacity, reclaims only quarantined items past grace, classifies build caches by liveness, retains live build toolchains, gates quarantine on a recorded Act 12.4(d) liveness check, and reclaims idle regenerable build caches under pressure\n'
    )
    ;;
  *) echo "Usage: $0 --list | TEST-NAME" >&2; exit 2 ;;
esac
