#!/bin/sh
# Deterministic regressions for terminal budget accounting. No live agent, no
# provider, no real state: antonina is a recording stub and all budgets/ledgers
# live in a private temp directory.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
tool=$repo/government/knowledge-budget-tool.py
engine=$repo/government/knowledge-budget.sh
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM

fail() { echo "FAIL: $*" >&2; exit 1; }
ok() { "$@" >/dev/null 2>&1 || fail "$* failed"; }

town=$tmp/town
mkdir -p "$town/government" "$tmp/bin"
cp "$repo/government/knowledge-budget.conf" "$town/government/config.template"

# Per-case authoritative meter with the exact session_v2 schema the tool reads.
mkdb() { # path, token count, [reported cost | null for an unreported cost]
  python3 - "$1" "$2" "${3:-0.0}" <<'PY'
import sqlite3,sys
c=sqlite3.connect(sys.argv[1])
c.execute('create table session_v2 (id text primary key,tokens_input int,tokens_output int,tokens_reasoning int,tokens_cache_read int,tokens_cache_write int,cost real,time_updated int)')
cost=None if sys.argv[3]=='null' else float(sys.argv[3])
c.execute("insert into session_v2 values ('sid',?,0,0,0,0,?,1795279700000)",
          (int(sys.argv[2]),cost))
c.commit()
PY
}

mkcfg() { # case state root, db, token cap
  cp "$town/government/config.template" "$town/government/knowledge-budget.conf"
  python3 - "$town/government/knowledge-budget.conf" "$2" "$3" <<'PY'
import json,sys
p,db,cap=sys.argv[1:]
c=json.load(open(p))
c['metering']['opencode_db']=db
c['monitor_interval_seconds']=300
c['offices']['statistics']['enabled']=True
c['offices']['statistics']['caps']['tokens_total']=int(cap)
c['offices']['statistics'].pop('per_run_caps',None)
json.dump(c,open(p,'w'))
PY
  mkdir -p "$1/knowledge/budget/reservations"
}

cat > "$tmp/mkactive.py" <<'PY'
import json,subprocess,sys,time
path,tool,db,sid,agent,tokens,delta=sys.argv[1:]
a=json.load(open(path))
snap=json.loads(subprocess.check_output(['python3',tool,'snapshot',db,sid,'123']))
adj=json.loads(subprocess.check_output(['python3',tool,'cpu-delta',
    json.dumps(a['cpu_baseline']),json.dumps(snap)]))
now=int(time.time())
a.update(state='active',agent_id=agent,native_session_id=sid,runner_pid='123',
         started_at=now-100,expires_at=now+int(delta),meter=adj)
json.dump(a,open(path,'w'))
PY

cat > "$tmp/mkheld.py" <<'PY'
import json,subprocess,sys,time
path,tool,db,sid,agent,observed=sys.argv[1:]
a=json.load(open(path))
snap=json.loads(subprocess.check_output(['python3',tool,'snapshot',db,sid,'123']))
adj=json.loads(subprocess.check_output(['python3',tool,'cpu-delta',
    json.dumps(a['cpu_baseline']),json.dumps(snap)]))
adj['tokens']['total']=int(observed)
adj['tokens']['delta_total']=int(observed)
now=int(time.time())
a.update(state='held',agent_id=agent,native_session_id=sid,runner_pid='123',
         started_at=now-100,expires_at=now+3600,meter=adj,
         charge=dict(a['caps']),held_at=now,
         held_reason='agent_still_active_or_unknown_after_stop')
json.dump(a,open(path,'w'))
PY

# The stub is the ONLY antonina any case can see. It never dispatches anything.
cat > "$tmp/bin/antonina" <<'SH'
#!/bin/sh
case "$1 $2" in
  'agent status')
    case "${TEST_MODE:-}" in
      identity_change)
        printf '{"state":"running","native_session_id":"other-session"}\n'
        ;;
      still_running)
        printf '{"state":"running","native_session_id":"sid"}\n'
        ;;
      *) cat "$TEST_AGENT_STATE" ;;
    esac
    ;;
  'agent kill'|'agent stop')
    printf '%s\n' "$*" >> "$TEST_AGENT_KILLS"
    case "${TEST_MODE:-}" in
      late_commit)
        python3 - "$TEST_DB" <<'PY'
import sqlite3,sys
c=sqlite3.connect(sys.argv[1])
c.execute("update session_v2 set tokens_input=180,time_updated=1795279800000 where id='sid'")
c.commit()
PY
        ;;
      unreadable_after_stop)
        mv "$TEST_DB" "$TEST_DB.moved"
        ;;
      wall_marker)
        sleep 2
        date +%s > "$TEST_WALL_MARK"
        ;;
    esac
    if [ "${TEST_MODE:-}" != still_running ]; then
      printf '{"state":"clearexit","native_session_id":"sid"}\n' > "$TEST_AGENT_STATE"
    fi
    ;;
  *) exit 17 ;;
esac
SH
chmod +x "$tmp/bin/antonina"
export PATH="$tmp/bin:$PATH"
export VICHE_TOWN_ROOT="$town" VICHE_BUDGET_TOOL="$tool" TEST_AGENT_STATE="$tmp/agent.json"
export TEST_AGENT_KILLS="$tmp/kills.log"
printf '{"state":"running","native_session_id":"sid"}\n' > "$TEST_AGENT_STATE"

echo '--- T1: usage committed after the stop is charged, not lost ---'
s1=$tmp/s1; db1=$tmp/m1.db
mkdb "$db1" 100; mkcfg "$s1" "$db1" 1000
export VICHE_STATE_ROOT="$s1" TEST_DB="$db1" TEST_MODE=late_commit
rid=$(/bin/sh "$engine" reserve statistics late-agent)
python3 "$tmp/mkactive.py" "$s1/knowledge/budget/reservations/$rid.json" "$tool" "$db1" sid late-agent 100 -1
/bin/sh "$engine" reconcile >/dev/null
jq -e '.state=="closed" and .usage.tokens_total>=180 and .closed_reason=="expiry"' \
  "$s1/knowledge/budget/reservations/$rid.json" >/dev/null ||
  fail 'late post-stop commit was not charged'
echo 'T1 ok'

echo '--- T2: meter unreadable after stop holds at full cap ---'
s2=$tmp/s2; db2=$tmp/m2.db
mkdb "$db2" 100; mkcfg "$s2" "$db2" 1000
export VICHE_STATE_ROOT="$s2" TEST_DB="$db2" TEST_MODE=unreadable_after_stop
rid=$(/bin/sh "$engine" reserve statistics unreadable-agent)
python3 "$tmp/mkactive.py" "$s2/knowledge/budget/reservations/$rid.json" "$tool" "$db2" sid unreadable-agent 100 -1
/bin/sh "$engine" reconcile >/dev/null
jq -e '.state=="held" and .charge.tokens_total==1000 and
        .held_reason=="meter_unreadable_after_stop"' \
  "$s2/knowledge/budget/reservations/$rid.json" >/dev/null ||
  fail 'unreadable post-stop meter released an optimistic charge'
echo 'T2 ok'

echo '--- T3: a replaced/reset session row cannot erase observed liability ---'
s3=$tmp/s3; db3=$tmp/m3.db
mkdb "$db3" 100; mkcfg "$s3" "$db3" 1000
export VICHE_STATE_ROOT="$s3" TEST_DB="$db3" TEST_MODE=terminal
rid=$(/bin/sh "$engine" reserve statistics changed-session-agent)
python3 "$tmp/mkactive.py" "$s3/knowledge/budget/reservations/$rid.json" "$tool" "$db3" sid changed-session-agent 100 -1
# The monitor had already observed 185 tokens in this session; a later read of
# the pinned row shows only 100. The observed debt must still be charged.
python3 - "$s3/knowledge/budget/reservations/$rid.json" <<'PY'
import json,sys
p=sys.argv[1]; a=json.load(open(p))
a['meter']['tokens']['total']=185
a['meter']['tokens']['delta_total']=185
json.dump(a,open(p,'w'))
PY
/bin/sh "$engine" reconcile >/dev/null
jq -e '.state=="closed" and .usage.tokens_total>=185' \
  "$s3/knowledge/budget/reservations/$rid.json" >/dev/null ||
  fail 'stale/changed session row reduced a previously observed charge'
echo 'T3 ok'

echo '--- T4: held overrun cannot be released below its observed meter ---'
s4=$tmp/s4; db4=$tmp/m4.db
mkdb "$db4" 100; mkcfg "$s4" "$db4" 150
export VICHE_STATE_ROOT="$s4" TEST_DB="$db4" TEST_MODE=terminal
rid=$(/bin/sh "$engine" reserve statistics held-agent)
python3 "$tmp/mkheld.py" "$s4/knowledge/budget/reservations/$rid.json" "$tool" "$db4" sid held-agent 185
/bin/sh "$engine" reconcile >/dev/null
jq -e '.state=="closed" and .usage.tokens_total>=185 and
        (.closed_reason|startswith("reconciled_terminal"))' \
  "$s4/knowledge/budget/reservations/$rid.json" >/dev/null ||
  fail 'reconciliation released a held overrun below observed usage'
echo 'T4 ok'

echo '--- T5: missing native session identity at finalize stays a full-cap hold ---'
s5=$tmp/s5; db5=$tmp/m5.db
mkdb "$db5" 100; mkcfg "$s5" "$db5" 1000
export VICHE_STATE_ROOT="$s5" TEST_DB="$db5" TEST_MODE=terminal
rid=$(/bin/sh "$engine" reserve statistics missing-session-agent)
python3 "$tmp/mkactive.py" "$s5/knowledge/budget/reservations/$rid.json" "$tool" "$db5" sid missing-session-agent 100 -1
jq '.native_session_id="absent-session"' "$s5/knowledge/budget/reservations/$rid.json" > "$tmp/r5.json"
mv "$tmp/r5.json" "$s5/knowledge/budget/reservations/$rid.json"
/bin/sh "$engine" reconcile >/dev/null
jq -e '.state=="held" and .charge.tokens_total==1000 and
        .held_reason=="meter_unreadable_at_finalize"' \
  "$s5/knowledge/budget/reservations/$rid.json" >/dev/null ||
  fail 'missing session identity was not held at full cap'
echo 'T5 ok'

echo '--- T6: cross-metric maxima survive token-winner selection ---'
s6=$tmp/s6; db6=$tmp/m6.db
mkdb "$db6" 100 7.0; mkcfg "$s6" "$db6" 1000
export VICHE_STATE_ROOT="$s6" TEST_DB="$db6" TEST_MODE=late_commit
rid=$(/bin/sh "$engine" reserve statistics cross-metric-agent)
python3 "$tmp/mkactive.py" "$s6/knowledge/budget/reservations/$rid.json" "$tool" "$db6" sid cross-metric-agent 100 -1
# The previously observed meter wins TOKENS (500 vs 180), while the current
# post-stop snapshot wins CPU (via a zeroed baseline) and reported cost (7.0).
# Selecting the token winner first would drop the other input's CPU and cost.
host_cpu=$(python3 "$tool" snapshot "$db6" sid 123 | jq -r '.cpu_seconds')
python3 - "$s6/knowledge/budget/reservations/$rid.json" <<'PY'
import json,sys
p=sys.argv[1]; a=json.load(open(p))
a['cpu_baseline']['cpu_seconds']=0.0
a['meter']['tokens']['total']=500
a['meter']['tokens']['delta_total']=500
a['meter']['cpu_seconds']=0.5
a['meter']['cost']=0.0
json.dump(a,open(p,'w'))
PY
/bin/sh "$engine" reconcile >/dev/null
jq -e --argjson h "$host_cpu" '.state=="closed" and .usage.tokens_total>=500 and
        .meter.cpu_seconds>=($h - 2) and .meter.cost>=7' \
  "$s6/knowledge/budget/reservations/$rid.json" >/dev/null ||
  fail 'token-winner selection lost the other input CPU/cost maxima'
echo 'T6 ok'

echo '--- T7: changed native_session_id at verified stop holds conservatively ---'
s7=$tmp/s7; db7=$tmp/m7.db
mkdb "$db7" 100; mkcfg "$s7" "$db7" 1000
export VICHE_STATE_ROOT="$s7" TEST_DB="$db7" TEST_MODE=identity_change
rid=$(/bin/sh "$engine" reserve statistics changed-stop-agent)
python3 "$tmp/mkactive.py" "$s7/knowledge/budget/reservations/$rid.json" "$tool" "$db7" sid changed-stop-agent 100 -1
/bin/sh "$engine" reconcile >/dev/null
jq -e '.state=="held" and .held_reason=="native_session_identity_changed_at_stop" and
        .charge.tokens_total>=100' \
  "$s7/knowledge/budget/reservations/$rid.json" >/dev/null ||
  fail 'changed identity at stop released or merged across sessions'
echo 'T7 ok'

echo '--- T8: changed native_session_id on reconcile holds conservatively ---'
s8=$tmp/s8; db8=$tmp/m8.db
mkdb "$db8" 100; mkcfg "$s8" "$db8" 1000
export VICHE_STATE_ROOT="$s8" TEST_DB="$db8" TEST_MODE=identity_change
rid=$(/bin/sh "$engine" reserve statistics changed-reconcile-agent)
python3 "$tmp/mkactive.py" "$s8/knowledge/budget/reservations/$rid.json" "$tool" "$db8" sid changed-reconcile-agent 100 3600
/bin/sh "$engine" reconcile >/dev/null
jq -e '.state=="held" and .held_reason=="native_session_identity_changed_on_reconcile" and
        .charge.tokens_total>=100' \
  "$s8/knowledge/budget/reservations/$rid.json" >/dev/null ||
  fail 'changed identity on reconcile did not hold'
echo 'T8 ok'

echo '--- T9: changed native_session_id on monitor holds conservatively ---'
s9=$tmp/s9; db9=$tmp/m9.db
mkdb "$db9" 100; mkcfg "$s9" "$db9" 1000
export VICHE_STATE_ROOT="$s9" TEST_DB="$db9" TEST_MODE=identity_change
rid=$(/bin/sh "$engine" reserve statistics changed-monitor-agent)
python3 "$tmp/mkactive.py" "$s9/knowledge/budget/reservations/$rid.json" "$tool" "$db9" sid changed-monitor-agent 100 3600
jq '.monitor_interval_seconds=1' "$s9/knowledge/budget/reservations/$rid.json" > "$tmp/r9.json"
mv "$tmp/r9.json" "$s9/knowledge/budget/reservations/$rid.json"
/bin/sh "$engine" monitor "$rid" >/dev/null 2>&1 &
held=no
for attempt in 1 2 3 4 5 6 7 8; do
  if [ "$(jq -r '.state' "$s9/knowledge/budget/reservations/$rid.json")" = held ]; then held=yes; break; fi
  sleep 1
done
[ "$held" = yes ] || fail 'monitor did not hold on changed session identity'
jq -e '.held_reason=="native_session_identity_changed_on_monitor" and .charge.tokens_total>=100' \
  "$s9/knowledge/budget/reservations/$rid.json" >/dev/null ||
  fail 'monitor hold did not retain observed liability'
echo 'T9 ok'

echo '--- T10: held overrun is not released against a different session ---'
s10=$tmp/s10; db10=$tmp/m10.db
mkdb "$db10" 100; mkcfg "$s10" "$db10" 150
export VICHE_STATE_ROOT="$s10" TEST_DB="$db10" TEST_MODE=identity_change
rid=$(/bin/sh "$engine" reserve statistics held-identity-agent)
python3 "$tmp/mkheld.py" "$s10/knowledge/budget/reservations/$rid.json" "$tool" "$db10" sid held-identity-agent 185
/bin/sh "$engine" reconcile >/dev/null
jq -e '.state=="held" and .charge.tokens_total>=185 and
        .held_reason=="agent_still_active_or_unknown_after_stop"' \
  "$s10/knowledge/budget/reservations/$rid.json" >/dev/null ||
  fail 'held overrun was released against a changed session'
echo 'T10 ok'

echo '--- T11: an overrun snapshot not yet persisted survives entry to held ---'
s11=$tmp/s11; db11=$tmp/m11.db
mkdb "$db11" 1800; mkcfg "$s11" "$db11" 1000
export VICHE_STATE_ROOT="$s11" TEST_DB="$db11" TEST_MODE=still_running
rid=$(/bin/sh "$engine" reserve statistics unpersisted-overrun-agent)
python3 "$tmp/mkactive.py" "$s11/knowledge/budget/reservations/$rid.json" "$tool" "$db11" sid unpersisted-overrun-agent 100 -1
/bin/sh "$engine" reconcile >/dev/null
jq -e '.state=="held" and .charge.tokens_total>=1800 and .meter.tokens.total>=1800' \
  "$s11/knowledge/budget/reservations/$rid.json" >/dev/null ||
  fail 'entering held erased an unpersisted overrun observation'
echo 'T11 ok'

echo '--- T12: wall time is measured through the verified stop ---'
s12=$tmp/s12; db12=$tmp/m12.db
mkdb "$db12" 100; mkcfg "$s12" "$db12" 1000
export VICHE_STATE_ROOT="$s12" TEST_DB="$db12" TEST_MODE=wall_marker TEST_WALL_MARK="$tmp/wall.mark"
rid=$(/bin/sh "$engine" reserve statistics wall-agent)
python3 "$tmp/mkactive.py" "$s12/knowledge/budget/reservations/$rid.json" "$tool" "$db12" sid wall-agent 100 -1
/bin/sh "$engine" reconcile >/dev/null
mark=$(cat "$TEST_WALL_MARK")
started=$(jq -r '.started_at' "$s12/knowledge/budget/reservations/$rid.json")
min_wall=$((mark - started))
jq -e --argjson w "$min_wall" '.state=="closed" and .usage.wall_seconds>=$w' \
  "$s12/knowledge/budget/reservations/$rid.json" >/dev/null ||
  fail 'wall liability stopped at snapshot time instead of the verified stop'
echo 'T12 ok'

echo '--- T13: ordinary update merges maxima from a stale meter row ---'
s13=$tmp/s13; db13=$tmp/m13.db
# NULL cost -> cost_reported=false on the fresh read; the prior meter reported 5.
mkdb "$db13" 100 null; mkcfg "$s13" "$db13" 1000
export VICHE_STATE_ROOT="$s13" TEST_DB="$db13" TEST_MODE=still_running
rid=$(/bin/sh "$engine" reserve statistics stale-update-agent)
python3 "$tmp/mkactive.py" "$s13/knowledge/budget/reservations/$rid.json" "$tool" "$db13" sid stale-update-agent 100 3600
host_cpu=$(python3 "$tool" snapshot "$db13" sid 123 | jq -r '.cpu_seconds')
python3 - "$s13/knowledge/budget/reservations/$rid.json" <<'PY'
import json,sys
p=sys.argv[1]; a=json.load(open(p))
a['monitor_interval_seconds']=1
a['meter']['tokens']['total']=180
a['meter']['tokens']['delta_total']=180
a['meter']['cost']=5.0
a['meter']['cost_reported']=True
json.dump(a,open(p,'w'))
PY
/bin/sh "$engine" monitor "$rid" >/dev/null 2>&1 & mopid=$!
updated=no
for attempt in 1 2 3 4 5 6 7 8; do
  if [ -n "$(jq -r '.usage // empty' "$s13/knowledge/budget/reservations/$rid.json")" ]; then
    updated=yes; break
  fi
  sleep 1
done
kill "$mopid" 2>/dev/null || :
[ "$updated" = yes ] || fail 'monitor never committed an ordinary update'
jq -e --argjson h "$host_cpu" '.state=="active" and .meter.tokens.total>=180 and .usage.tokens_total>=180 and
        .meter.cost>=5 and .meter.cost_reported==true and
        .meter.cpu_host_seconds>=($h - 2)' \
  "$s13/knowledge/budget/reservations/$rid.json" >/dev/null ||
  fail 'stale update lost observed tokens, cost identity or host counter'
echo 'T13 ok'

echo '--- T14: reconcile never lowers an existing held charge floor ---'
s14=$tmp/s14; db14=$tmp/m14.db
mkdb "$db14" 100; mkcfg "$s14" "$db14" 150
export VICHE_STATE_ROOT="$s14" TEST_DB="$db14" TEST_MODE=still_running
rid=$(/bin/sh "$engine" reserve statistics held-floor-agent)
python3 "$tmp/mkheld.py" "$s14/knowledge/budget/reservations/$rid.json" "$tool" "$db14" sid held-floor-agent 185
python3 - "$s14/knowledge/budget/reservations/$rid.json" <<'PY'
import json,sys
p=sys.argv[1]; a=json.load(open(p))
a['charge']={'tokens_total':500,'cpu_seconds':9000,'wall_seconds':5000}
json.dump(a,open(p,'w'))
PY
/bin/sh "$engine" reconcile >/dev/null
jq -e '.state=="held" and .charge.tokens_total>=500 and
        .charge.cpu_seconds>=9000 and .charge.wall_seconds>=5000' \
  "$s14/knowledge/budget/reservations/$rid.json" >/dev/null ||
  fail 'reconcile lowered an existing held charge floor'
echo 'T14 ok'

echo '--- T15: entering held never lowers an existing charge floor ---'
s15=$tmp/s15; db15=$tmp/m15.db
mkdb "$db15" 100; mkcfg "$s15" "$db15" 1000
export VICHE_STATE_ROOT="$s15" TEST_DB="$db15" TEST_MODE=still_running
rid=$(/bin/sh "$engine" reserve statistics active-floor-agent)
python3 "$tmp/mkactive.py" "$s15/knowledge/budget/reservations/$rid.json" "$tool" "$db15" sid active-floor-agent 100 -1
python3 - "$s15/knowledge/budget/reservations/$rid.json" <<'PY'
import json,sys
p=sys.argv[1]; a=json.load(open(p))
a['charge']={'tokens_total':700,'cpu_seconds':9000,'wall_seconds':5000}
json.dump(a,open(p,'w'))
PY
/bin/sh "$engine" reconcile >/dev/null
jq -e '.state=="held" and .charge.tokens_total>=700 and
        .charge.cpu_seconds>=9000 and .charge.wall_seconds>=5000' \
  "$s15/knowledge/budget/reservations/$rid.json" >/dev/null ||
  fail 'entering held lowered an existing charge floor'
echo 'T15 ok'

echo '--- T16: manual resolution while running retains a pessimistic hold ---'
s16=$tmp/s16; db16=$tmp/m16.db
mkdb "$db16" 100; mkcfg "$s16" "$db16" 150
export VICHE_STATE_ROOT="$s16" TEST_DB="$db16" TEST_MODE=still_running
rid=$(/bin/sh "$engine" reserve statistics manual-running-agent)
python3 "$tmp/mkheld.py" "$s16/knowledge/budget/reservations/$rid.json" "$tool" "$db16" sid manual-running-agent 185
/bin/sh "$engine" resolve "$rid" 'operator asked while still active' >/dev/null
jq -e '.state=="held" and .held_reason=="operator_resolution_agent_not_terminal" and
        .charge.tokens_total>=185 and .usage.cost_reported==false and
        .usage.source=="unmetered_pessimistic_charge"' \
  "$s16/knowledge/budget/reservations/$rid.json" >/dev/null ||
  fail 'manual resolution closed a still-running agent or claimed a measurement'
echo 'T16 ok'

echo '--- T17: manual resolution with unresolved identity retains the hold ---'
s17=$tmp/s17; db17=$tmp/m17.db
mkdb "$db17" 100; mkcfg "$s17" "$db17" 150
export VICHE_STATE_ROOT="$s17" TEST_DB="$db17" TEST_MODE=identity_change
rid=$(/bin/sh "$engine" reserve statistics manual-identity-agent)
python3 "$tmp/mkheld.py" "$s17/knowledge/budget/reservations/$rid.json" "$tool" "$db17" sid manual-identity-agent 185
/bin/sh "$engine" resolve "$rid" 'operator asked after recovery' >/dev/null
jq -e '.state=="held" and .held_reason=="operator_resolution_identity_unresolved" and
        .charge.tokens_total>=185 and .usage.cost_reported==false and
        .usage.source=="unmetered_pessimistic_charge"' \
  "$s17/knowledge/budget/reservations/$rid.json" >/dev/null ||
  fail 'manual resolution released a hold on an unresolved session identity'
echo 'T17 ok'

echo '--- T18: terminal manual resolution uses the CPU-adjusted final snapshot ---'
s18=$tmp/s18; db18=$tmp/m18.db
mkdb "$db18" 120; mkcfg "$s18" "$db18" 1000
export VICHE_STATE_ROOT="$s18" TEST_DB="$db18" TEST_MODE=terminal
rid=$(/bin/sh "$engine" reserve statistics manual-terminal-agent)
python3 "$tmp/mkheld.py" "$s18/knowledge/budget/reservations/$rid.json" "$tool" "$db18" sid manual-terminal-agent 100
host_cpu=$(python3 "$tool" snapshot "$db18" sid 123 | jq -r '.cpu_seconds')
python3 - "$s18/knowledge/budget/reservations/$rid.json" <<'PY'
import json,sys
p=sys.argv[1]; a=json.load(open(p))
a['cpu_baseline']['cpu_seconds']=0.0
json.dump(a,open(p,'w'))
PY
/bin/sh "$engine" resolve "$rid" 'operator confirmed terminal' >/dev/null
jq -e --argjson h "$host_cpu" '.state=="closed" and .charge==null and
        .usage.tokens_total>=120 and .usage.tokens_total<1000 and
        .meter.cpu_upper_bound==true and .meter.cpu_seconds>=($h - 2) and
        .usage.cpu_seconds>=($h - 2)' \
  "$s18/knowledge/budget/reservations/$rid.json" >/dev/null ||
  fail 'terminal resolution used a raw host CPU reading or lost the adjusted bound'
echo 'T18 ok'

echo '--- T19: terminal manual and automatic release retain the complete overrun ---'
for method in resolve reconcile; do
  s19=$tmp/s19-$method; db19=$tmp/m19-$method.db
  mkdb "$db19" 90; mkcfg "$s19" "$db19" 100
  export VICHE_STATE_ROOT="$s19" TEST_DB="$db19" TEST_MODE=terminal
  printf '{"state":"clearexit","native_session_id":"sid"}\n' > "$TEST_AGENT_STATE"
  rid=$(/bin/sh "$engine" reserve statistics floor-terminal-agent)
  f=$s19/knowledge/budget/reservations/$rid.json
  python3 "$tmp/mkheld.py" "$f" "$tool" "$db19" sid floor-terminal-agent 90
  jq '.charge.tokens_total=150 | .charge.cpu_seconds=(.caps.cpu_seconds+100) |
      .charge.wall_seconds=(.caps.wall_seconds+100)' "$f" > "$f.tmp"
  mv "$f.tmp" "$f"
  if [ "$method" = resolve ]; then
    /bin/sh "$engine" resolve "$rid" 'terminal confirmation' >/dev/null
  else
    /bin/sh "$engine" reconcile >/dev/null
  fi
  jq -e '.state=="closed" and .usage.tokens_total==150 and
    .usage.cpu_seconds>=.caps.cpu_seconds+100 and
    .usage.wall_seconds>=.caps.wall_seconds+100' "$f" >/dev/null ||
    fail "$method lost a previously observed overrun"
done
echo 'T19 ok'

echo '--- T20: unmetered held row settles at constant liability and is retained ---'
s20=$tmp/s20; db20=$tmp/m20.db
mkdb "$db20" 100; mkcfg "$s20" "$db20" 150
export VICHE_STATE_ROOT="$s20" TEST_DB="$db20" TEST_MODE=
printf '{"state":"killed","alive":false,"native_session_id":"sid","runner_pid":""}\n' > "$TEST_AGENT_STATE"
rid=$(/bin/sh "$engine" reserve statistics unmetered-agent)
f=$s20/knowledge/budget/reservations/$rid.json
python3 - "$f" <<'PY'
import json,sys,time
p=sys.argv[1]; a=json.load(open(p)); now=int(time.time())
a.update(state='held',agent_id='unmetered-agent',native_session_id=None,runner_pid=None,
         meter=None,usage=None,charge=dict(a['caps']),held_at=now,
         held_reason='dispatch_attempted_without_meter_registration')
json.dump(a,open(p,'w'))
PY
window=$(jq -r '.accounting_window_seconds' "$f")
now=$(date +%s)
before=$(python3 "$tool" aggregate "$s20/knowledge/budget/reservations" "$window" "$now")
/bin/sh "$engine" settle-unmetered "$rid" 'terminal unmetered dispatch'
after=$(python3 "$tool" aggregate "$s20/knowledge/budget/reservations" "$window" "$now")
for k in tokens_total cpu_seconds wall_seconds; do
  [ "$(printf '%s\n' "$before" | jq -r ".$k")" = "$(printf '%s\n' "$after" | jq -r ".$k")" ] ||
    fail "settle-unmetered changed aggregate $k"
done
jq -e '.state=="closed" and .liability_retained==true and
       .usage.tokens_total==.caps.tokens_total and .usage.cpu_seconds==.caps.cpu_seconds and
       .usage.wall_seconds==.caps.wall_seconds and .usage.cost_reported==false and
       .usage.source=="unmetered_pessimistic_charge" and
       (.closed_reason|startswith("operator_resolved_unmetered:")) and
       (.history|map(.event)|index("operator_resolved_unmetered")!=null)' "$f" >/dev/null ||
  fail 'settle-unmetered did not preserve liability and provenance'
if guard_err=$(/bin/sh "$engine" guard statistics 2>&1); then :; fi
printf '%s' "$guard_err" | grep -q "$rid" && fail 'settled row still blocks guard'
echo 'T20 ok'

echo '--- T21: settle-unmetered refuses a row that carries identity ---'
s21=$tmp/s21; db21=$tmp/m21.db
mkdb "$db21" 100; mkcfg "$s21" "$db21" 150
export VICHE_STATE_ROOT="$s21" TEST_DB="$db21" TEST_MODE=terminal
rid=$(/bin/sh "$engine" reserve statistics identified-agent)
python3 "$tmp/mkheld.py" "$s21/knowledge/budget/reservations/$rid.json" "$tool" "$db21" sid identified-agent 100
if /bin/sh "$engine" settle-unmetered "$rid" 'should refuse' >/dev/null 2>&1; then
  fail 'settle-unmetered closed a row with a native session identity'
fi
jq -e '.state=="held"' "$s21/knowledge/budget/reservations/$rid.json" >/dev/null ||
  fail 'settle-unmetered changed a row it should have refused'
echo 'T21 ok'

echo '--- T22: settle-unmetered refuses a live agent ---'
s22=$tmp/s22; db22=$tmp/m22.db
mkdb "$db22" 100; mkcfg "$s22" "$db22" 150
export VICHE_STATE_ROOT="$s22" TEST_DB="$db22" TEST_MODE=
printf '{"state":"running","alive":true,"native_session_id":"sid","runner_pid":""}\n' > "$TEST_AGENT_STATE"
rid=$(/bin/sh "$engine" reserve statistics live-agent)
f=$s22/knowledge/budget/reservations/$rid.json
python3 - "$f" <<'PY'
import json,sys,time
p=sys.argv[1]; a=json.load(open(p)); now=int(time.time())
a.update(state='held',agent_id='live-agent',native_session_id=None,runner_pid=None,
         charge=dict(a['caps']),held_at=now,held_reason='dispatch_attempted_without_meter_registration')
json.dump(a,open(p,'w'))
PY
if /bin/sh "$engine" settle-unmetered "$rid" 'should refuse' >/dev/null 2>&1; then
  fail 'settle-unmetered closed a row whose agent is alive'
fi
jq -e '.state=="held"' "$f" >/dev/null || fail 'settle-unmetered changed a live row'
echo 'T22 ok'

echo '--- T23: liability_retained survives the closed-row accounting window ---'
s23=$tmp/s23; mkdir -p "$s23/res"
python3 - "$s23/res" <<'PY'
import json,sys,time,os
d=sys.argv[1]; old=int(time.time())-4000000
caps={"tokens_total":10,"cpu_seconds":1.0,"wall_seconds":5}
base={"schema":"viche-knowledge-budget-reservation-v1","office":"statistics","caps":caps,
      "state":"closed","created_at":old,"charge":None}
for name,usage,retain in (("plain",{"tokens_total":10,"cpu_seconds":1.0,"wall_seconds":5},False),
                         ("retained",{"tokens_total":7,"cpu_seconds":0.5,"wall_seconds":3},True)):
    row=dict(base,id=name,usage=usage)
    if retain: row["liability_retained"]=True
    json.dump(row,open(os.path.join(d,name+".json"),"w"))
PY
agg=$(python3 "$tool" aggregate "$s23/res" 3888000 "$(date +%s)")
[ "$(printf '%s\n' "$agg" | jq -r '.tokens_total')" = 7 ] ||
  fail 'closed-row window did not skip the plain row or skipped the retained row'
printf '%s\n' "$agg" | jq -e '.counted==["retained"]' >/dev/null ||
  fail 'retained liability was not counted across the window'
echo 'T23 ok'

echo 'PASS: terminal accounting, held floors, manual resolution, adjusted final snapshots and unmetered settlement verified'
