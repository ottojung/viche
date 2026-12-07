#!/bin/sh
# Act 32 H adversarial black-box tests: host busy CPU is a conservative
# upper bound, NOT per-session attribution; reset/unreadable must fail closed.
set -eu
cd "$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)"
TOOL=$(pwd -P)/government/knowledge-budget-tool.py
ENGINE=$(pwd -P)/government/knowledge-budget.sh
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/state/knowledge/budget/reservations" "$d/town/government"
cp government/knowledge-budget.conf "$d/town/government/"
export VICHE_TOWN_ROOT="$d/town" VICHE_STATE_ROOT="$d/state" VICHE_BUDGET_TOOL="$TOOL"

fail() { echo "FAIL: $*" >&2; exit 1; }
no() { if "$@" >/dev/null 2>&1; then fail "$* unexpectedly succeeded"; fi; }
ok() { "$@" >/dev/null || fail "$* failed"; }

DB=$d/meter.db
python3 - "$DB" <<'PY'
import sqlite3,sys
c=sqlite3.connect(sys.argv[1])
c.execute("create table session_v2 (id text primary key,tokens_input int,tokens_output int,tokens_reasoning int,tokens_cache_read int,tokens_cache_write int,cost real,time_updated int)")
c.execute("insert into session_v2 values ('sid',100,20,3,40,5,0.0,1795197102261)")
c.commit()
PY
python3 - "$d/town/government/knowledge-budget.conf" "$DB" <<'PY'
import json,sys
p=sys.argv[1]; c=json.load(open(p)); c['metering']['opencode_db']=sys.argv[2]
for x in c['offices'].values():
    x['enabled']=False
    x['caps']={'tokens_total':400000,'cpu_seconds':1800,'wall_seconds':3600}
    x.pop('per_run_caps',None)
c['aggregate']['caps']={'tokens_total':1600000,'cpu_seconds':7200,'wall_seconds':14400}
json.dump(c,open(p,'w'))
PY

# A disabled test office must deny admission. Production activation is lawful
# mutable state, not a permanent expectation of the test suite.
no /bin/sh "$ENGINE" guard statistics
no /bin/sh "$ENGINE" reserve statistics test-agent
python3 - "$d/town/government/knowledge-budget.conf" <<'PYENABLE'
import json,sys
p=sys.argv[1];c=json.load(open(p))
for x in c['offices'].values(): x['enabled']=True
json.dump(c,open(p,'w'))
PYENABLE

# Valid token telemetry plus host-wide busy CPU accounting admits a
# PRELAUNCH reservation with durable CPU baseline before any agent exists.
ok /bin/sh "$ENGINE" guard statistics
rid=$(/bin/sh "$ENGINE" reserve statistics test-agent) || fail 'reservation denied'
[ -n "$rid" ] && [ -s "$d/state/knowledge/budget/reservations/$rid.json" ] ||
  fail 'prelaunch reservation missing'
jq -e '.cpu_baseline.cpu_available==true and
       .cpu_baseline.cpu_source=="proc-stat-host-busy-upper-bound-v1" and
       (.cpu_baseline.cpu_boot_id|length)>20 and
       .cpu_accounting=="whole-host-busy-upper-bound-not-per-office"' \
    "$d/state/knowledge/budget/reservations/$rid.json" >/dev/null ||
    fail 'prelaunch CPU upper-bound baseline missing'
no /bin/sh "$ENGINE" reserve statistics second-agent
# The test fixture has no launched agent, so its reservation may be removed.
rm "$d/state/knowledge/budget/reservations/$rid.json" "$d/state/knowledge/budget/aggregate.json"
ok /bin/sh "$ENGINE" guard statistics
no /bin/sh "$ENGINE" reserve statistics

# The production cycle still blocks before appointment or detached launch
# whenever token telemetry is absent. Verify the real caller ordering using
# an isolated town fixture and a recording Antonina stub.
mkdir -p "$d/cycle-town/government" "$d/cycle-town/records/knowledge" "$d/cycle-state" "$d/cycle-bin"
cp government/knowledge-budget.conf government/knowledge-budget.sh government/knowledge-budget-tool.py \
  government/knowledge-office-cycle.sh "$d/cycle-town/government/"
printf '#!/bin/sh\nexit 0\n' > "$d/cycle-town/government/knowledge-activation-verify.sh"
printf '## Act 32 — Institutional Knowledge and Communications Act (enacted test)\n' > "$d/cycle-town/government/LAWS.md"
printf 'baseline\n' > "$d/cycle-town/records/knowledge/baseline-20261119.json"
cp "$DB" "$d/cycle-meter.db"
python3 - "$d/cycle-town/government/knowledge-budget.conf" "$d/cycle-meter.db" <<'PY'
import json,sys
p=sys.argv[1]; c=json.load(open(p)); c['metering']['opencode_db']=sys.argv[2]+'.missing'; c['offices']['statistics']['enabled']=True; json.dump(c,open(p,'w'))
PY
cat > "$d/cycle-bin/antonina" <<'SH'
#!/bin/sh
echo "$*" >> "$CYCLE_LOG"
exit 0
SH
chmod +x "$d/cycle-bin/antonina"
: > "$d/cycle.log"
export CYCLE_LOG="$d/cycle.log" PATH="$d/cycle-bin:$PATH"
env VICHE_TOWN_ROOT="$d/cycle-town" VICHE_STATE_ROOT="$d/cycle-state" \
  VICHE_BUDGET_TOOL="$d/cycle-town/government/knowledge-budget-tool.py" \
  VICHE_BUDGET_DB="$d/cycle-meter.db" VICHE_CONSTITUTION=/missing \
  /bin/sh "$d/cycle-town/government/knowledge-office-cycle.sh" statistics >/dev/null 2>&1 ||
  fail 'cycle budget denial returned an error instead of safe no-dispatch'
[ ! -s "$d/cycle.log" ] || fail 'cycle reached Antonina after CPU budget guard denied activation'

# Missing SID is an error, not a successful zero-token observation.
no python3 "$TOOL" snapshot "$DB" absent-session "$$"

# Session reuse must produce a monotone delta; changed SID and counter reset fail.
BASE=$(python3 "$TOOL" snapshot "$DB" sid "$$")
python3 - "$DB" <<'PY'
import sqlite3,sys
c=sqlite3.connect(sys.argv[1]); c.execute('update session_v2 set tokens_input=125'); c.commit()
PY
CUR=$(python3 "$TOOL" snapshot "$DB" sid "$$")
DELTA=$(python3 "$TOOL" delta "$BASE" "$CUR")
[ "$(printf '%s\n' "$DELTA" | jq -r '.tokens.delta_total')" -eq 25 ] || fail 'cumulative usage delta wrong'
no python3 "$TOOL" delta "$BASE" "$(printf '%s\n' "$CUR" | jq '.session_id="other"')"
python3 - "$DB" <<'PY'
import sqlite3,sys
c=sqlite3.connect(sys.argv[1]); c.execute('update session_v2 set tokens_input=1'); c.commit()
PY
RESET=$(python3 "$TOOL" snapshot "$DB" sid "$$")
no python3 "$TOOL" delta "$CUR" "$RESET"

# Authoritative time_updated is explicitly milliseconds, never interpreted as
# seconds or as a fabricated CPU signal.
printf '%s\n' "$CUR" | jq -e '.time_updated_ms==1795197102261 and .cpu_available==true and
    .cpu_source=="proc-stat-host-busy-upper-bound-v1" and
    .cpu_attribution=="conservative-whole-host-upper-bound" and
    .cpu_seconds>0 and (.cpu_boot_id|length)>20' >/dev/null ||
  fail 'meter units/provenance are ambiguous'

# Any malformed/unknown reservation is a hard aggregate error, not skipped.
printf 'CORRUPT' > "$d/state/knowledge/budget/reservations/unknown.json"
no python3 "$TOOL" aggregate "$d/state/knowledge/budget/reservations" 3888000 "$(date +%s)"
no /bin/sh "$ENGINE" guard statistics
rm "$d/state/knowledge/budget/reservations/unknown.json"

# Unknown state and malformed committed records fail closed.
cat > "$d/state/knowledge/budget/reservations/unknown.json" <<'JSON'
{"schema":"viche-knowledge-budget-reservation-v1","id":"unknown","office":"statistics","state":"mystery","created_at":1,"caps":{"tokens_total":5,"cpu_seconds":5,"wall_seconds":5}}
JSON
no python3 "$TOOL" aggregate "$d/state/knowledge/budget/reservations" 3888000 "$(date +%s)"
rm "$d/state/knowledge/budget/reservations/unknown.json"

# Crash after durable dispatch-intent but before session binding is held at the
# full reservation; age alone must never release it. An aged reservation with
# no dispatch intent is provably prelaunch (intent is fsynced before launcher)
# and may be rolled back.
mkdir -p "$d/bin"
cat > "$d/bin/antonina" <<'SH'
#!/bin/sh
case "$1 $2" in
  'agent status') printf '{"state":"running","native_session_id":"sid"}\n' ;;
  'agent kill'|'agent stop') exit 0 ;;
  *) exit 5 ;;
esac
SH
chmod +x "$d/bin/antonina"
export PATH="$d/bin:$PATH"
NOW=$(date +%s)
jq -n --argjson now "$NOW" '{schema:"viche-knowledge-budget-reservation-v1",id:"ambiguous",office:"statistics",state:"reserved",created_at:($now-1000),caps:{tokens_total:100,cpu_seconds:10,wall_seconds:60},accounting_window_seconds:3888000,monitor_interval_seconds:1,overrun_action:"kill",meter_db:"none",agent_id:"agent-1",dispatch_attempted:true,history:[]}' > "$d/state/knowledge/budget/reservations/ambiguous.json"
ok /bin/sh "$ENGINE" reconcile
[ "$(jq -r '.state' "$d/state/knowledge/budget/reservations/ambiguous.json")" = held ] || fail 'ambiguous launch intent was released after age'
[ "$(jq -r '.charge.tokens_total' "$d/state/knowledge/budget/reservations/ambiguous.json")" -eq 100 ] || fail 'ambiguous launch lacks pessimistic charge'
no /bin/sh "$ENGINE" guard statistics
rm "$d/state/knowledge/budget/reservations/ambiguous.json"

# A refused dispatch is not a real liability. When Antonina proves the agent
# never started (idle, no session/runner/start time), reconcile rolls the
# reservation back rather than stranding the office behind a permanent hold.
cat > "$d/bin/antonina" <<'SH'
#!/bin/sh
case "$1 $2" in
  'agent status') printf '{"state":"idle","alive":false,"native_session_id":null,"started_at":null,"runner_pid":null}\n' ;;
  *) exit 5 ;;
esac
SH
chmod +x "$d/bin/antonina"
jq -n --argjson now "$NOW" '{schema:"viche-knowledge-budget-reservation-v1",id:"refused",office:"statistics",state:"reserved",created_at:($now-1000),caps:{tokens_total:100,cpu_seconds:10,wall_seconds:60},accounting_window_seconds:3888000,monitor_interval_seconds:1,overrun_action:"kill",meter_db:"none",agent_id:"agent-1",dispatch_attempted:true,history:[]}' > "$d/state/knowledge/budget/reservations/refused.json"
ok /bin/sh "$ENGINE" reconcile
[ "$(jq -r '.state' "$d/state/knowledge/budget/reservations/refused.json")" = rolled_back ] || fail 'provably refused dispatch was not rolled back'
rm "$d/state/knowledge/budget/reservations/refused.json"

# A reservation created moments ago by a dispatch that already returned
# failure is deliberately younger than reconcile's anti-race threshold, so
# reconcile skips it and the office would stay blocked for a whole cycle.
# `abandon` uses the same never-started proof and may release it immediately.
jq -n --argjson now "$NOW" '{schema:"viche-knowledge-budget-reservation-v1",id:"fresh-refused",office:"statistics",state:"reserved",created_at:$now,caps:{tokens_total:100,cpu_seconds:10,wall_seconds:60},accounting_window_seconds:3888000,monitor_interval_seconds:20,overrun_action:"kill",meter_db:"none",agent_id:"agent-1",dispatch_attempted:true,history:[]}' > "$d/state/knowledge/budget/reservations/fresh-refused.json"
ok /bin/sh "$ENGINE" reconcile
[ "$(jq -r '.state' "$d/state/knowledge/budget/reservations/fresh-refused.json")" = reserved ] || fail 'young reservation bypassed the anti-race age threshold'
ok /bin/sh "$ENGINE" abandon fresh-refused
[ "$(jq -r '.state' "$d/state/knowledge/budget/reservations/fresh-refused.json")" = rolled_back ] || fail 'failed-dispatch reservation was not abandoned immediately'
rm "$d/state/knowledge/budget/reservations/fresh-refused.json"

# The same command must keep a reservation whose agent might really be running.
cat > "$d/bin/antonina" <<'SH'
#!/bin/sh
case "$1 $2" in
  'agent status') printf '{"state":"running","alive":true,"native_session_id":"sid","started_at":100,"runner_pid":42}\n' ;;
  *) exit 5 ;;
esac
SH
chmod +x "$d/bin/antonina"
jq -n --argjson now "$NOW" '{schema:"viche-knowledge-budget-reservation-v1",id:"fresh-running",office:"statistics",state:"reserved",created_at:$now,caps:{tokens_total:100,cpu_seconds:10,wall_seconds:60},accounting_window_seconds:3888000,monitor_interval_seconds:20,overrun_action:"kill",meter_db:"none",agent_id:"agent-1",dispatch_attempted:true,history:[]}' > "$d/state/knowledge/budget/reservations/fresh-running.json"
ok /bin/sh "$ENGINE" abandon fresh-running
[ "$(jq -r '.state' "$d/state/knowledge/budget/reservations/fresh-running.json")" = reserved ] || fail 'abandon released a reservation whose agent may have started'
rm "$d/state/knowledge/budget/reservations/fresh-running.json"
cat > "$d/bin/antonina" <<'SH'
#!/bin/sh
case "$1 $2" in
  'agent status') printf '{"state":"idle","alive":false,"native_session_id":null,"started_at":null,"runner_pid":null}\n' ;;
  *) exit 5 ;;
esac
SH
chmod +x "$d/bin/antonina"

# The same proof releases an already-held refused dispatch, but a held debt
# whose agent has a session (a killed run) must stay held.
jq -n --argjson now "$NOW" '{schema:"viche-knowledge-budget-reservation-v1",id:"held-refused",office:"statistics",state:"held",held_reason:"dispatch_attempted_without_meter_registration",created_at:($now-1000),caps:{tokens_total:100,cpu_seconds:10,wall_seconds:60},accounting_window_seconds:3888000,monitor_interval_seconds:1,overrun_action:"kill",meter_db:"none",agent_id:"agent-1",native_session_id:null,runner_pid:null,charge:{tokens_total:100,cpu_seconds:10,wall_seconds:60},history:[]}' > "$d/state/knowledge/budget/reservations/held-refused.json"
ok /bin/sh "$ENGINE" reconcile
[ "$(jq -r '.state' "$d/state/knowledge/budget/reservations/held-refused.json")" = rolled_back ] || fail 'held refused dispatch was not rolled back'
rm "$d/state/knowledge/budget/reservations/held-refused.json"
cat > "$d/bin/antonina" <<'SH'
#!/bin/sh
case "$1 $2" in
  'agent status') printf '{"state":"killed","alive":false,"native_session_id":"sid","started_at":100}\n' ;;
  *) exit 5 ;;
esac
SH
chmod +x "$d/bin/antonina"
jq -n --argjson now "$NOW" '{schema:"viche-knowledge-budget-reservation-v1",id:"held-session",office:"statistics",state:"held",held_reason:"dispatch_attempted_without_meter_registration",created_at:($now-1000),caps:{tokens_total:100,cpu_seconds:10,wall_seconds:60},accounting_window_seconds:3888000,monitor_interval_seconds:1,overrun_action:"kill",meter_db:"none",agent_id:"agent-1",native_session_id:"sid",runner_pid:null,charge:{tokens_total:100,cpu_seconds:10,wall_seconds:60},history:[]}' > "$d/state/knowledge/budget/reservations/held-session.json"
ok /bin/sh "$ENGINE" reconcile
[ "$(jq -r '.state' "$d/state/knowledge/budget/reservations/held-session.json")" = held ] || fail 'held debt with a session was wrongly released'
rm "$d/state/knowledge/budget/reservations/held-session.json"

# A dispatch that crashed before binding a native session must still be
# settleable by the explicit operator resolution: the exact recorded agent id
# supplies the session identity, and the pessimistic charge remains the floor.
SNAPCPU=$(python3 "$TOOL" snapshot "$DB" sid "$$")
jq -n --argjson now "$NOW" --arg db "$DB" --argjson snap "$SNAPCPU" '{schema:"viche-knowledge-budget-reservation-v1",id:"held-nosid",office:"statistics",state:"held",held_reason:"dispatch_attempted_without_meter_registration",created_at:($now-1000),caps:{tokens_total:100,cpu_seconds:10,wall_seconds:60},accounting_window_seconds:3888000,monitor_interval_seconds:1,overrun_action:"kill",meter_db:$db,agent_id:"agent-1",native_session_id:null,runner_pid:null,cpu_baseline:($snap|{cpu_attribution,cpu_available,cpu_boot_id,cpu_source,cpu_seconds:(.cpu_seconds-100)}),charge:{tokens_total:100,cpu_seconds:10,wall_seconds:60},history:[]}' > "$d/state/knowledge/budget/reservations/held-nosid.json"
ok /bin/sh "$ENGINE" resolve held-nosid 'regression: adopt exact-agent session for unbound held debt'
[ "$(jq -r '.state' "$d/state/knowledge/budget/reservations/held-nosid.json")" = closed ] || fail 'unbound held debt could not be resolved from its exact agent session'
[ "$(jq -r '.resolved_by' "$d/state/knowledge/budget/reservations/held-nosid.json")" = operator ] || fail 'resolution did not record the operator decision'
[ "$(jq -r '.meter.session_id' "$d/state/knowledge/budget/reservations/held-nosid.json")" = sid ] || fail 'resolution did not read the adopted session meter'
rm "$d/state/knowledge/budget/reservations/held-nosid.json"

# If neither the reservation nor the exact agent status exposes a session, the
# explicit resolution must fail closed and keep the debt held: an unbound
# identity is never guessed closed.
cat > "$d/bin/antonina" <<'SH'
#!/bin/sh
case "$1 $2" in
  'agent status') printf '{"state":"killed","alive":false,"native_session_id":"","started_at":100}\n' ;;
  *) exit 5 ;;
esac
SH
chmod +x "$d/bin/antonina"
jq -n --argjson now "$NOW" --arg db "$DB" '{schema:"viche-knowledge-budget-reservation-v1",id:"held-nosid2",office:"statistics",state:"held",held_reason:"dispatch_attempted_without_meter_registration",created_at:($now-1000),caps:{tokens_total:100,cpu_seconds:10,wall_seconds:60},accounting_window_seconds:3888000,monitor_interval_seconds:1,overrun_action:"kill",meter_db:$db,agent_id:"agent-1",native_session_id:null,runner_pid:null,charge:{tokens_total:100,cpu_seconds:10,wall_seconds:60},history:[]}' > "$d/state/knowledge/budget/reservations/held-nosid2.json"
ok /bin/sh "$ENGINE" resolve held-nosid2 'regression: unresolved identity must fail closed'
[ "$(jq -r '.state' "$d/state/knowledge/budget/reservations/held-nosid2.json")" = held ] || fail 'debt closed without any session identity'
rm "$d/state/knowledge/budget/reservations/held-nosid2.json"

# An in-band supervisor stop records its exact cause beside the held
# reservation, so continuity can distinguish it from an out-of-band kill.
# The short wall cap bounds the pre-lock binding wait in this fixture.
jq -n --argjson now "$NOW" --arg db "$DB" '{schema:"viche-knowledge-budget-reservation-v1",id:"held-cause",office:"statistics",state:"reserved",created_at:$now,caps:{tokens_total:100,cpu_seconds:10,wall_seconds:3},accounting_window_seconds:3888000,monitor_interval_seconds:1,overrun_action:"kill",meter_db:$db,agent_id:"agent-1",dispatch_attempted:true,history:[]}' > "$d/state/knowledge/budget/reservations/held-cause.json"
if /bin/sh "$ENGINE" start held-cause agent-1 >/dev/null 2>&1; then fail 'unbound launch unexpectedly started'; fi
[ "$(jq -r '.state' "$d/state/knowledge/budget/reservations/held-cause.json")" = held ] || fail 'unbound launch was not held'
[ -s "$d/state/liveness/terminal-causes/agent-1" ] || fail 'in-band stop left no positive cause record'
grep -Fq 'budget_supervisor_hold:meter_or_session_binding_unknown_after_launch' "$d/state/liveness/terminal-causes/agent-1" || fail 'cause record does not name the supervisor reason'
rm -f "$d/state/knowledge/budget/reservations/held-cause.json" "$d/state/liveness/terminal-causes/agent-1"

jq -n --argjson now "$NOW" '{schema:"viche-knowledge-budget-reservation-v1",id:"prelaunch",office:"statistics",state:"reserved",created_at:($now-1000),caps:{tokens_total:100,cpu_seconds:10,wall_seconds:60},accounting_window_seconds:3888000,monitor_interval_seconds:1,overrun_action:"kill",meter_db:"none",agent_id:"agent-1",dispatch_attempted:false,history:[]}' > "$d/state/knowledge/budget/reservations/prelaunch.json"
ok /bin/sh "$ENGINE" reconcile
[ "$(jq -r '.state' "$d/state/knowledge/budget/reservations/prelaunch.json")" = rolled_back ] || fail 'provably prelaunch stale reservation not rolled back'
rm "$d/state/knowledge/budget/reservations/prelaunch.json"

# An aggregate record that is corrupt or diverges from source reservations
# prevents activation. This remains true even when there are no reservations.
printf 'not-json\n' > "$d/state/knowledge/budget/aggregate.json"
no /bin/sh "$ENGINE" guard statistics

# Missing/corrupt meter schema fails closed and never creates a reservation.
printf 'not a database' > "$d/bad.db"
python3 - "$d/town/government/knowledge-budget.conf" "$d/bad.db" <<'PY'
import json,sys
p=sys.argv[1]; c=json.load(open(p)); c['metering']['opencode_db']=sys.argv[2]; json.dump(c,open(p,'w'))
PY
no /bin/sh "$ENGINE" reserve statistics test-agent

# Durable write uses file fsync + atomic replace + parent-directory fsync.
python3 "$TOOL" durable-mkdir "$d/durable/a/b" >/dev/null
printf 'old' | python3 "$TOOL" durable-write "$d/durable/a/file" >/dev/null
printf 'new' | python3 "$TOOL" durable-write "$d/durable/a/file" >/dev/null
[ "$(cat "$d/durable/a/file")" = new ] || fail 'durable replacement mismatch'

# Config activation validates before replacing; rollback restores exact bytes.
rm -f "$d/state/knowledge/budget/aggregate.json"
ok /bin/sh "$ENGINE" config activate
H1=$(sha256sum "$d/state/knowledge/budget/config.active.json" | awk '{print $1}')
python3 - "$d/town/government/knowledge-budget.conf" <<'PY'
import json,sys
p=sys.argv[1]; c=json.load(open(p)); c['aggregate']['caps']['tokens_total']+=1; json.dump(c,open(p,'w'))
PY
ok /bin/sh "$ENGINE" config activate
ok /bin/sh "$ENGINE" config rollback
H2=$(sha256sum "$d/state/knowledge/budget/config.active.json" | awk '{print $1}')
[ "$H1" = "$H2" ] || fail 'rollback was not byte-exact'

echo 'knowledge budget: disabled defaults; host CPU reservations, missing SID, corruption, cumulative deltas, durability and rollback verified'
