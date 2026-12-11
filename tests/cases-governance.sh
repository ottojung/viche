#!/bin/sh
# Institutional regression cases: one isolated subshell per named case.
case "${1:-}" in
  --appointment-stub)
    cat <<'APPOINTMENT_STUB'
#!/bin/sh
# Other smoke fixtures control the runtime themselves; this stub supplies only
# a predictable logical-key lookup. Generated-ID behavior is tested separately
# by appointments-smoke.sh with a stateful mock Antonina backend.
set -eu
[ "$#" -eq 2 ] || exit 2
case "$2" in
  executive) id=c1e00002;;
  judiciary) id=c1e00008;;
  innovation-centre) id=c1e00011;;
  c1a*|c1e*) id=$2;;
  *) exit 2;;
esac
case "$1" in
  ensure|resolve) printf '%s\n' "$id";;
  replace)
    if [ -n "${MOCK_ROOT:-}" ]; then
      # Two audit events preserve the preexisting tests' expected count,
      # without calling Antonina delete or asking it to reuse an ID.
      printf 'replacement-requested\nreplacement-recorded\n' >> "$MOCK_ROOT/recovery"
      printf 'replacement-requested\nreplacement-recorded\n' >> "$MOCK_ROOT/actions"
      if [ -f "$MOCK_ROOT/status.json" ]; then
        printf '{"state":"idle","model":"test-provider/example","variant":"low"}\n' > "$MOCK_ROOT/status.json"
      fi
      if [ -f "$MOCK_ROOT/status" ]; then
        printf '{"state":"idle"}\n' > "$MOCK_ROOT/status"
      fi
    fi
    printf '%s\n' "$id"
    ;;
  *) exit 2;;
esac
APPOINTMENT_STUB
    ;;
  ballot-integrity.sh)
    shift
    (
#!/bin/sh
# Durable ballot-record integrity guard (POSIX /bin/sh, no network).
# Every non-quarantined records/ballots/<bill>.tsv must bind to an existing
# records/bills/<bill>.md by exact SHA-256 digest, name only seats that were
# valid at the time of enactment (or are currently valid), cast only
# yes/no/abstain, and not duplicate a seat.
# Guards the durable vote record against stale, forged, mismatched or orphaned
# ballots -- a record-integrity defect class not covered by records-smoke.sh.
set -eu
root=$(git rev-parse --show-toplevel)
roster=$root/government/seats.tsv
bills=$root/records/bills
ballots=$root/records/ballots
tab=$(printf '\t')
failed=0

[ -s "$roster" ] || { echo "Missing seat roster" >&2; exit 1; }

# Build set of all seats that have ever been in the roster (historical + current).
historical_seats=$(git log --all --format=%H -- government/seats.tsv | while read -r commit; do
    git show "$commit:government/seats.tsv" 2>/dev/null || true
done | cut -f1 | sort -u)

for f in "$ballots"/*.tsv; do
    [ -f "$f" ] || continue
    case "$f" in "$ballots"/quarantine/*) continue ;; esac
    id=$(basename "$f" .tsv)
    bill=$bills/$id.md
    if [ ! -s "$bill" ]; then
        echo "Orphan ballot file without a bill: $f" >&2
        failed=1
        continue
    fi
    digest=$(sha256sum "$bill" | cut -d ' ' -f1)
    awk -F "$tab" -v digest="$digest" -v file="$f" -v hist="$historical_seats" '
        BEGIN {
            n = split(hist, arr, "\n")
            for (i = 1; i <= n; i++) if (arr[i]) seats[arr[i]] = 1
        }
        NF != 3 { print "Malformed ballot line in " file ": " $0; bad = 1; next }
        !($1 in seats) { print "Unknown seat in " file ": " $1; bad = 1 }
        voted[$1]++ { print "Duplicate seat in " file ": " $1; bad = 1 }
        $3 != digest { print "Digest mismatch in " file ": " $0; bad = 1 }
        ($2 != "yes" && $2 != "no" && $2 != "abstain") {
            print "Invalid vote value in " file ": " $2; bad = 1
        }
        END { if (bad) exit 1 }
    ' "$f" || failed=1
done

if [ "$failed" -ne 0 ]; then
    echo "Ballot integrity check FAILED" >&2
    exit 1
fi
if [ -e "$root/records/bills/ledger.jsonl" ] || [ -L "$root/records/bills/ledger.jsonl" ] || [ -f "$root/records/bills/enacted.jsonl" ]; then
    VICHE_TOWN_ROOT="$root" python3 "$root/government/bills.py" verify-archive
fi
echo "Viche: durable ballot files bind to their bills and use only roster seats"
    )
    ;;
  --list)
    printf '%s\n' 'commit-identity-smoke.sh' 'delivery-bridge-smoke.sh' 'delivery-candidates-parallel-smoke.sh' 'integrator-descendant-priority-smoke.sh' 'integrator-fetch-retry-smoke.sh' 'integrator-lock-smoke.sh' 'integrator-slot-consumption-smoke.sh' 'integrator-smoke.sh' 'integrator-suite-bound-default-smoke.sh' 'integrator-suite-safety-smoke.sh' 'integrator-suite-timeout-smoke.sh' 'janitor-suite-archive-smoke.sh' 'policy-sync-smoke.sh' 'reviewed-merge-smoke.sh' 'suite-compliance-act26-record-smoke.sh' 'suite-status-smoke.sh' 'suite-compliance-smoke.sh' 'act19-office-continuity-smoke.sh' 'branch-health-smoke.sh' 'daily-digest-invalid-timestamp-smoke.sh' 'daily-digest-pagination-smoke.sh' 'daily-digest-smoke.sh' 'executive-cycle-smoke.sh' 'executive-prompt-file-smoke.sh' 'executive-recovery-timing-smoke.sh' 'handoff-ledger-smoke.sh' 'janitor-fast-path-smoke.sh' 'janitor-hotspots-smoke.sh' 'janitor-inventory-recovery-smoke.sh' 'janitor-quarantine-reconcile-smoke.sh' 'janitor-space-map-smoke.sh' 'mission-boundary-smoke.sh' 'model-outage-watch-smoke.sh' 'post-guard-smoke.sh' 'post-pilot-mail-smoke.sh' 'post-smoke.sh' 'recovery-steward-smoke.sh' 'sentinel-git-probe-smoke.sh' 'sentinel-smoke.sh' 'janitor-smoke.sh' 'audit-prompt-budget-smoke.sh' 'board-trail-board-error-smoke.sh' 'board-trail-index-smoke.sh' 'board-trail-opaque-id-smoke.sh' 'board-trail-pagination-cap-smoke.sh' 'board-trail-refresh-smoke.sh' 'board-trail-smoke.sh' 'board-trail-terminal-agreement-smoke.sh' 'founder-incidents-smoke.sh' 'outcome-metrics-smoke.sh' 'oversight-release-signal-smoke.sh' 'randomized-audit-smoke.sh'
    printf "%s\n" \
      'act19-head-streak-smoke.sh' \
      'act22-act24-due-resolution-smoke.sh' \
      'agent-state-helper-smoke.sh' \
      'board-signature-parallel-smoke.sh' \
      'boot-independent-smoke.sh' \
      'canonical-reconcile-smoke.sh' \
      'digest-needs-supersession-smoke.sh' \
      'dispatch-gate-smoke.sh' \
      'eligible-work-hyphen-host-smoke.sh' \
      'eligible-work-parallel-fetch-smoke.sh' \
      'eligible-work-retry-smoke.sh' \
      'handover-smoke.sh' \
      'hold-registry-smoke.sh' \
      'host-ci-policy-smoke.sh' \
      'innovation-centre-smoke.sh' \
      'institution-registry-reconcile-smoke.sh' \
      'obligation-expiry-smoke.sh' \
      'research-frontier-status-smoke.sh' \
      'sample-metrics-smoke.sh' \
      'unknown-status-transient-smoke.sh' \
      'boot-smoke.sh' \
      'resource-safety-smoke.sh' \
      'appointment-recovery-integration-smoke.sh' \
      'appointments-smoke.sh' \
      'audit-correction-smoke.sh' \
      'audit-cycle-identity-smoke.sh' \
      'continuity-incidents-smoke.sh' \
      'institutional-recovery-smoke.sh' \
      'intake-smoke.sh' \
      'office-failure-recorder-integration-smoke.sh' \
      'oversight-smoke.sh' \
      'terminal-continuity-o1-smoke.sh' \
      'cold-recovery-floor-smoke.sh' \
      'appointment-lock-signal-smoke.sh' \
      'ballot-completeness-smoke.sh' \
      'bills-smoke.sh' \
      'clerk-liveness-smoke.sh' \
      'clerk-sitting-prompt-budget-smoke.sh' \
      'daily-sitting-smoke.sh' \
      'innovation-legislature-dialogue-smoke.sh' \
      'predict-clock-production-smoke.sh' \
      'predict-due-coverage-smoke.sh' \
      'predict-due-smoke.sh' \
      'predict-smoke.sh' \
      'predict-worktree-isolation-smoke.sh' \
      'proceed-by-default-smoke.sh' \
      'seat-liveness-smoke.sh' \
      'summons-smoke.sh' \
      'tally-smoke.sh'
    ;;
# Former suite: tests/cases-governance.sh


  act19-head-streak-smoke.sh)
    shift
    (
#!/bin/sh
# Act 19 §3.1: worktree progress permanently breaks the earlier failure streak,
# even if the office later checks out a previously used commit.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/work" "$d/state"
git -C "$d/work" init -q
git -C "$d/work" -c user.name=test -c user.email=test@example.test commit --allow-empty -qm head-A
head_a=$(git -C "$d/work" rev-parse HEAD)
. "$repo/government/office-continuity.sh"
oc_worktree=$d/work
base=$(date +%s)
now=$((base+10))

# Two failures at A are below threshold.
oc_record_failure "$d/state" executive agent-A run-A1 upstream_endpoint_unavailable "$((base+1))" yes "$now" "$d/work"
oc_record_failure "$d/state" executive agent-A run-A2 upstream_endpoint_unavailable "$((base+2))" yes "$now" "$d/work"
if oc_reset_due "$d/state" executive "$now"; then
  echo 'two failures must not reset' >&2; exit 1
fi

# A durable commit starts a new streak. One failure on B is only one failure.
git -C "$d/work" -c user.name=test -c user.email=test@example.test commit --allow-empty -qm head-B
head_b=$(git -C "$d/work" rev-parse HEAD)
oc_record_failure "$d/state" executive agent-B run-B1 upstream_endpoint_unavailable "$((base+3))" yes "$now" "$d/work"
if oc_reset_due "$d/state" executive "$now"; then
  echo 'progress must break the A-head streak' >&2; exit 1
fi

# Returning to A must not resurrect run-A1/run-A2. The first new A-head failure
# begins a fresh streak; two more distinct invocations then reach the threshold.
git -C "$d/work" checkout -q --detach "$head_a"
oc_record_failure "$d/state" executive agent-A2 run-A3 upstream_endpoint_unavailable "$((base+4))" yes "$now" "$d/work"
if oc_reset_due "$d/state" executive "$now"; then
  echo 'returning to an old HEAD resurrected its earlier failure streak' >&2; exit 1
fi
oc_record_failure "$d/state" executive agent-A2 run-A4 upstream_endpoint_unavailable "$((base+5))" yes "$now" "$d/work"
oc_record_failure "$d/state" executive agent-A2 run-A5 upstream_endpoint_unavailable "$((base+6))" yes "$now" "$d/work"
oc_reset_due "$d/state" executive "$now"

# The successful reset records an append-only sequence boundary.
oc_clear_failures "$d/state" executive
test "$(cat "$d/state/reset-sequence-executive")" -eq "$(wc -l < "$d/state/failures/events.tsv")"
if oc_reset_due "$d/state" executive "$now"; then
  echo 'a completed reset left its old events eligible' >&2; exit 1
fi
test "$head_b" != "$head_a"
echo 'Act 19 progress epoch survives return to an earlier Git HEAD'
    )
    ;;

  act22-act24-due-resolution-smoke.sh)
    shift
    (
#!/bin/sh
# Act 22 regression: the four DUE Act 24 (WITHDRAWN bill) registrations must be
# independently resolved as `unresolved` by the Audit fallback resolver c1a0000b,
# with specific failed-evidence paths, and must never be silently scored from the
# distinct Act 25 re-enactment. Read-only against the committed ledger.
set -eu
root=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd -P)
ledger=$root/records/predictions/ledger.json
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM

VICHE_PREDICT_LEDGER=$ledger python3 "$root/government/predict-ledger.py" verify >/dev/null

python3 - "$ledger" <<'PY'
import json, sys
from datetime import date, datetime, time, timezone
d = json.load(open(sys.argv[1]))
ids = [
    "act24-validation-and-record-correction-act-registration-1",
    "act24-validation-and-record-correction-act-registration-2",
    "act24-validation-and-record-correction-act-registration-3",
    "act24-validation-and-record-correction-act-registration-4",
]
# Registration content hashes are immutable (Act 22 section 3.5); these are the
# hashes computed at registration, before the bill was withdrawn. Editing a
# registration to change its outcome narrative must be detected.
hashes = {
    ids[0]: "sha256:19559ac0a3c49709f6b57aff182bf59fc6979cc34eb547f1de1f6293cfc289f4",
    ids[1]: "sha256:ba96b5c74cd2402cf7459933d751bd64508c45638cb297997ab0a7112d68779b",
    ids[2]: "sha256:8331c04b2f199da1774e261c3ef01d26f430760b9b9f2b58d35c1b9dbac8b942",
    ids[3]: "sha256:cd9fc12ff1095de651a9cda5e7823c44d8d01cc9acfe3884e3ce2826c6252984",
}
reg = {e["id"]: e for e in d["entries"] if e.get("kind") == "registration"}
for i in ids:
    assert i in reg, "missing registration " + i
    assert reg[i]["author"] == "c1a00001", "author changed for " + i
    assert reg[i]["content_hash"] == hashes[i], "registration edited for " + i

res = {}
for r in d["resolutions"]:
    res.setdefault(r["id"], []).append(r)
for i in ids:
    rows = res.get(i, [])
    assert len(rows) == 1, "expected exactly one resolution for %s, got %d" % (i, len(rows))
    r = rows[0]
    assert r["outcome"] == "unresolved", "not unresolved: " + i
    assert r["resolver"] == "c1a0000b", "wrong resolver: " + i
    assert r["resolver"] != reg[i]["author"], "author resolved own prediction: " + i
    assert r.get("evidence_at") is None, "unresolved event was scored with evidence time: " + i
    assert (r.get("evidence_citation") or "").strip(), "missing evidence citation: " + i
    assert (r.get("reason") or "").strip(), "missing reason: " + i
    due = datetime.combine(date.fromisoformat(reg[i]["resolution_date"]), time.min, tzinfo=timezone.utc)
    assert int(r["resolved_at"]) >= int(due.timestamp()), "resolved before due date: " + i
    assert "withdraw" in r["reason"].lower() or "withdraw" in r["evidence_citation"].lower(), \
        "reason/citation does not name the withdrawal: " + i
    assert "act25" in (r["reason"] + r["evidence_citation"]).lower() or \
        "Act 25" in (r["reason"] + r["evidence_citation"]), \
        "citation does not guard against Act 25 substitution: " + i
PY

VICHE_PREDICT_LEDGER=$ledger \
VICHE_PREDICT_CALIBRATION=$tmp/calibration.json \
    python3 "$root/government/predict-ledger.py" score >/dev/null
python3 - "$tmp/calibration.json" <<'PY'
import json, sys
x = json.load(open(sys.argv[1]))
assert x["integrity"]["clean"] is True
scored = {r["id"] for r in x["brier"]["per_prediction"]}
ids = {
    "act24-validation-and-record-correction-act-registration-1",
    "act24-validation-and-record-correction-act-registration-2",
    "act24-validation-and-record-correction-act-registration-3",
    "act24-validation-and-record-correction-act-registration-4",
}
assert not (scored & ids), "unresolved Act 24 forecasts leaked into Brier score"
assert x["counts"]["unresolved"] >= 4, "unresolved resolutions not counted in coverage"
PY

echo 'act22-act24-due-resolution-smoke: passed'
    )
    ;;

  agent-state-helper-smoke.sh)
    shift
    (
#!/bin/sh
# Shared agent-state probe: a transient "unknown" is retried boundedly, a
# persistent one is reported with a reason, and a failed dispatch log is
# surfaced instead of hidden. Unit test of government/office-continuity.sh.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/bin"
cat > "$d/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
  "agent status")
    n=$(cat "$MOCK_ROOT/unknown_left" 2>/dev/null || echo 0)
    if [ "$n" -gt 0 ]; then
      printf '%s\n' $((n - 1)) > "$MOCK_ROOT/unknown_left"
      case "${MOCK_SHAPE:-state}" in
        empty) printf '{}\n' ;;
        fail) exit 3 ;;
        *) printf '{"state":"unknown","model":"m","variant":"low"}\n' ;;
      esac
    else
      printf '{"state":"%s","last_activity_at":123,"model":"m","variant":"low"}\n' \
        "$(cat "$MOCK_ROOT/mode")"
    fi ;;
  "agent run") exit "${MOCK_RUN_RC:-0}" ;;
  *) echo "unexpected: $*" >&2; exit 9 ;;
esac
MOCK
chmod +x "$d/bin/antonina"
export PATH="$d/bin:$PATH" MOCK_ROOT="$d/mock"
mkdir -p "$d/mock"
printf 'idle\n' > "$d/mock/mode"
. "$repo/government/office-continuity.sh"

# 1. One transient sample, then a recognized state.
printf '1\n' > "$d/mock/unknown_left"
agent_state_probe probe-agent 3 0
[ "$AGENT_STATE" = idle ]
[ "$AGENT_STATE_ATTEMPTS" -eq 2 ]

# 2. Persistent unknown: reported, not invented as idle.
printf '9\n' > "$d/mock/unknown_left"
agent_state_probe probe-agent 3 0
[ "$AGENT_STATE" = unknown ]
[ "$AGENT_STATE_ATTEMPTS" -eq 3 ]
printf '%s' "$AGENT_STATE_REASON" | grep -Fq "unknown"

# 3. A status payload without .state is unknown, not a crash.
printf '9\n' > "$d/mock/unknown_left"
MOCK_SHAPE=empty agent_state_probe probe-agent 2 0
[ "$AGENT_STATE" = unknown ]
[ "$AGENT_STATE_ATTEMPTS" -eq 2 ]

# 4. A failing status query is unknown with a reason.
printf '9\n' > "$d/mock/unknown_left"
MOCK_SHAPE=fail agent_state_probe probe-agent 2 0
[ "$AGENT_STATE" = unknown ]
printf '%s' "$AGENT_STATE_REASON" | grep -Fq "status query failed"

# 5. Dispatch failure surfaces the log tail, not an anonymous error.
: > "$d/log"
i=1
while [ "$i" -le 8 ]; do printf 'line%s\n' "$i" >> "$d/log"; i=$((i + 1)); done
dispatch_failure_log "$d/log" 2> "$d/err"
grep -Fq "line8" "$d/err"
grep -Fq "line4" "$d/err"
if grep -Fq "line3" "$d/err"; then exit 1; fi
echo 'Agent-state probe and dispatch-log transparency smoke passed'
    )
    ;;

  board-signature-parallel-smoke.sh)
    shift
    (
#!/bin/sh
# Bounded parallel board-signature fetch: identical input-order output, any
# lookup failure still fails open, and concurrency never exceeds the knob.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/bin"

cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
[ "$1 $2" = 'board show' ] || exit 9
id=$4
case "$id" in
  bad*) exit 3 ;;
esac
s=${MOCK_STATE:?}
exec 9>"$s/lock"
flock 9
cur=0
[ ! -f "$s/active" ] || cur=$(cat "$s/active")
cur=$((cur + 1))
printf '%s\n' "$cur" > "$s/active"
max=0
[ ! -f "$s/max" ] || max=$(cat "$s/max")
if [ "$cur" -gt "$max" ]; then printf '%s\n' "$cur" > "$s/max"; fi
flock -u 9
sleep 0.3
flock 9
cur=$(cat "$s/active")
cur=$((cur - 1))
printf '%s\n' "$cur" > "$s/active"
flock -u 9
printf '{"updatedAt":"2026-11-25T10:00:00Z","messages":[{"id":"sha256:%s"}]}\n' "$id"
MOCK
chmod +x "$scratch/bin/antonina"

PATH="$scratch/bin:$PATH"
MOCK_STATE="$scratch"
VICHE_BOARD_SIGNATURE_WORKERS=4
export PATH MOCK_STATE VICHE_BOARD_SIGNATURE_WORKERS

out=$(python3 "$repo/government/board-query.py" signature 302 301 303 304 305 306 307 308)
expected='302 2026-11-25T10:00:00Z sha256:302
301 2026-11-25T10:00:00Z sha256:301
303 2026-11-25T10:00:00Z sha256:303
304 2026-11-25T10:00:00Z sha256:304
305 2026-11-25T10:00:00Z sha256:305
306 2026-11-25T10:00:00Z sha256:306
307 2026-11-25T10:00:00Z sha256:307
308 2026-11-25T10:00:00Z sha256:308'
test "$out" = "$expected" || { echo 'FAIL: signature output or order changed' >&2; exit 1; }
max=$(cat "$scratch/max")
test "$max" -ge 2 || { echo 'FAIL: no concurrent fetches observed' >&2; exit 1; }
test "$max" -le 4 || { echo "FAIL: concurrency $max exceeded bound 4" >&2; exit 1; }
active=$(cat "$scratch/active")
test "$active" -eq 0 || { echo 'FAIL: leaked active fetches' >&2; exit 1; }

# A failed lookup still exits non-zero so the gate fails open.
rc=0
python3 "$repo/government/board-query.py" signature 302 bad1 >/dev/null 2>&1 || rc=$?
test "$rc" -eq 1 || { echo 'FAIL: failed lookup must exit 1' >&2; exit 1; }

# Bad issue id is a usage error (2), never a silent empty signature.
rc=0
python3 "$repo/government/board-query.py" signature 'a b' >/dev/null 2>&1 || rc=$?
test "$rc" -eq 2 || { echo 'FAIL: bad issue id must exit 2' >&2; exit 1; }

# Bound of 1 reproduces the historical serial behaviour.
rm -f "$scratch/max" "$scratch/active"
VICHE_BOARD_SIGNATURE_WORKERS=1
python3 "$repo/government/board-query.py" signature 302 301 >/dev/null 2>&1
test "$(cat "$scratch/max")" -eq 1 || { echo 'FAIL: bound=1 must be serial' >&2; exit 1; }

# Hostile worker values cannot create unbounded parallelism.
VICHE_BOARD_SIGNATURE_WORKERS=99999
python3 -c 'import importlib.util; spec=importlib.util.spec_from_file_location("bs","'"$repo"'/government/board-query.py"); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); assert m.WORKERS == 16'

echo 'Board-signature bounded parallel fetch smoke passed'
    )
    ;;

  boot-independent-smoke.sh)
    shift
    (
#!/bin/sh
# A stalled Executive/Judiciary must not delay the constitutional seat dispatcher.
set -eu
cd "$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)"
python3 - "$(pwd -P)" <<'PY'
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

project=Path(sys.argv[1])
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    town=root/"town"
    government=town/"government"
    seats=root/"seats"
    state=root/"state"
    # Boot needs an Antonina CLI in production, but CI must not depend on
    # one being installed on the runner. Supply an isolated fixture.
    bin_dir=root/"bin"
    bin_dir.mkdir()
    antonina=bin_dir/"antonina"
    antonina.write_text("#!/bin/sh\nexit 0\n")
    antonina.chmod(0o755)
    government.mkdir(parents=True)
    (seats/"c1a00001").mkdir(parents=True)
    (seats/"c1a00001"/".git").touch()
    (state/"inaugurated").touch() if state.exists() else state.mkdir()
    (town/"government/LAWS.md").write_text(
        "## Act 32 — Institutional Knowledge and Communications Act (enacted fixture)\n")
    (town/"government/seats.tsv").write_text("c1a00001\tClerk\tFounding seat\n")
    (government/"boot.sh").write_bytes((project/"government/boot.sh").read_bytes())
    (government/"branch.sh").write_text(
        "#!/bin/sh\n"
        "if [ \"$1\" != liveness ] || [ \"$2\" = legislature ]; then exit 0; fi\n"
        "sleep 8\nexit 7\n")
    (government/"board-trail.sh").write_text("#!/bin/sh\nsleep 8\nexit 9\n")
    # Both budget and activation/dispatch can hang; none may delay the
    # constitutional seat dispatcher or another office.
    (government/"knowledge-budget.sh").write_text("#!/bin/sh\nsleep 8\nexit 7\n")
    (government/"knowledge-office-cycle.sh").write_text("#!/bin/sh\nsleep 8\nexit 8\n")
    (government/"knowledge-activation-verify.sh").write_text("#!/bin/sh\nsleep 8\nexit 9\n")
    subprocess.run(["git","init","-q",str(town)],check=True)
    env=dict(os.environ,VICHE_TOWN_ROOT=str(town),
             VICHE_SEATS_ROOT=str(seats),VICHE_STATE_ROOT=str(state),
             PATH=str(bin_dir)+os.pathsep+os.environ.get("PATH", ""))
    start=time.monotonic()
    run=subprocess.run(["/bin/sh",str(government/"boot.sh")],
        env=env,capture_output=True,text=True,timeout=4)
    elapsed=time.monotonic()-start
    assert run.returncode==0,(run.returncode,run.stderr)
    assert elapsed<3,(elapsed,run.stderr)
    assert (state/"health/government-setup.last").exists(),run.stderr
    # Child processes are no longer on boot's critical path. The expected
    # per-office lock names also prevent duplicate supervisor invocations.
    for name in ("executive","judiciary","oversight","knowledge-budget",
                 "knowledge-statistics","knowledge-foresight","knowledge-strategy","knowledge-spying"):
        for _ in range(30):
            if (state/"boot-independent"/(name+".lock")).exists():
                break
            time.sleep(.01)
        assert (state/"boot-independent"/(name+".lock")).exists(),name
    print(f"non-parliamentary and knowledge-office hangs do not block seats: boot returned in {elapsed:.3f}s")
PY
    )
    ;;

  canonical-reconcile-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic regression for canonical/main fast-forward reconciliation (Act 31).
# Recurrence on 2026-11-25 blocked every approved delivery twice; the old
# per-incident manual push was a workaround, this proves the shared runtime
# now propagates a strict fast-forward and refuses a real divergence.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
remote=$tmp/origin.git
town=$tmp/town
state=$tmp/state
mkdir -p "$town" "$state"
git init --bare -q -b main "$remote"
git -C "$town" init -q -b main
git -C "$town" config user.name Fixture
git -C "$town" config user.email fixture@example.invalid
git -C "$town" config commit.gpgsign false
git -C "$town" remote add origin "$remote"
printf 'base\n' > "$town/f"
git -C "$town" add -A
git -C "$town" commit -qm baseline
git -C "$town" push -q -u origin main

# 1. Equal HEAD/base: no action, no note.
VICHE_TOWN_ROOT="$town" VICHE_STATE_ROOT="$state" VICHE_GOV="$repo/government" python3 - <<'PY'
import os, sys
sys.path.insert(0, os.environ["VICHE_GOV"])
import integrator
town = os.environ["VICHE_TOWN_ROOT"]
base = integrator.git("rev-parse", "refs/remotes/origin/main", cwd=town)
nb, note = integrator.reconcile_canonical(base)
assert nb == base and note is None, (nb, note)
PY

# 2. Founder commits straight into canonical main: strict fast-forward is
#    propagated to origin with a non-force push and the new base is returned.
printf 'founder\n' >> "$town/f"
git -C "$town" commit -qam 'Founder (via Claude): direct canonical commit'
canonical=$(git -C "$town" rev-parse HEAD)
VICHE_TOWN_ROOT="$town" VICHE_STATE_ROOT="$state" VICHE_GOV="$repo/government" python3 - <<'PY'
import os, sys
sys.path.insert(0, os.environ["VICHE_GOV"])
import integrator
town = os.environ["VICHE_TOWN_ROOT"]
base = integrator.git("rev-parse", "refs/remotes/origin/main", cwd=town)
canonical = integrator.git("rev-parse", "HEAD", cwd=town)
assert canonical != base, "fixture did not advance canonical main"
nb, note = integrator.reconcile_canonical(base)
assert note == "reconciled", (nb, note)
assert nb == canonical, (nb, canonical)
origin = integrator.git("rev-parse", "refs/remotes/origin/main", cwd=town)
assert origin == canonical, (origin, canonical)
PY

# 3. A real divergence (origin has a commit canonical lacks) must NOT be
#    auto-published; it is escalated for an agent/Judiciary to resolve.
other=$tmp/other
git clone -q "$remote" "$other"
git -C "$other" config user.name Fixture
git -C "$other" config user.email fixture@example.invalid
printf 'other\n' > "$other/g"
git -C "$other" add -A
git -C "$other" commit -qm 'independent writer'
git -C "$other" push -q origin main
VICHE_TOWN_ROOT="$town" VICHE_STATE_ROOT="$state" VICHE_GOV="$repo/government" python3 - <<'PY'
import os, sys
sys.path.insert(0, os.environ["VICHE_GOV"])
import integrator
town = os.environ["VICHE_TOWN_ROOT"]
integrator.git("fetch", "-q", "origin", "+refs/heads/main:refs/remotes/origin/main", cwd=town)
base = integrator.git("rev-parse", "refs/remotes/origin/main", cwd=town)
nb, note = integrator.reconcile_canonical(base)
assert nb == base and note == "diverged", (nb, note)
PY

echo 'Canonical reconcile smoke passed'
    )
    ;;

  digest-needs-supersession-smoke.sh)
    shift
    (
#!/bin/sh
# Founder-facing "Needs you" line: newest-per-volatile-topic supersession,
# word-boundary clipping and machine-needs-first ordering must not regress.
# Hermetic: no board, agent, model or state files are read.
set -eu
here=$(CDPATH= cd "$(dirname "$0")" && pwd -P)
exec python3 "$here/test_governance.py" digest-needs-supersession
    )
    ;;

  dispatch-gate-smoke.sh)
    shift
    (
#!/bin/sh
# Act 30 §5: skip a model dispatch when every input is identical to the last
# dispatched pass; a heartbeat, a change, a failed launch or a broken probe
# always lets work through.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/state" "$d/bin"
export VICHE_STATE_ROOT="$d/state" PATH="$d/bin:$PATH"
gate="/bin/sh $repo/government/office-continuity.sh"

check() { # key max_age input -> sets rc, prints reason
  rc=0
  out=$(printf '%s' "$3" | $gate check "$1" "$2") || rc=$?
}

# First pass dispatches. Not committed yet, so the next pass dispatches again:
# a failed or ambiguous launch never silences an office.
check exec 7200 'inputs A'; test "$rc" -eq 0; test "$out" = first_pass
check exec 7200 'inputs A'; test "$rc" -eq 0; test "$out" = first_pass
$gate commit exec
jq -e '.total_dispatches == 1 and .skips_since_dispatch == 0' "$d/state/dispatch-gate/exec.json" >/dev/null

# Identical inputs now skip (exit 10) and are counted.
check exec 7200 'inputs A'; test "$rc" -eq 10
check exec 7200 'inputs A'; test "$rc" -eq 10
jq -e '.skips_since_dispatch == 2 and .total_skips == 2 and .total_dispatches == 1' "$d/state/dispatch-gate/exec.json" >/dev/null

# An unresolved owned safety hold is actionable even when every ordinary
# input is unchanged; it must not be suppressed by the idle-pass optimization.
mkdir -p "$d/state/liveness/holds/exec"
hold_now=$(date +%s)
cat > "$d/state/liveness/holds/exec/h1.hold" <<EOF
office=exec
owner=exec
reason=hold requires owner action
start=$hold_now
expiry=$((hold_now + 3600))
enforcement=dispatch-gate.sh
EOF
check exec 7200 'inputs A'; test "$rc" -eq 0; test "$out" = unresolved_hold
$gate commit exec
check exec 7200 'inputs A'; test "$rc" -eq 0; test "$out" = unresolved_hold
rm "$d/state/liveness/holds/exec/h1.hold"
check exec 7200 'inputs A'; test "$rc" -eq 10
# Act 35 §6(4) negative acceptance test: a legacy 3-field hold is void and
# must not be treated as an active hold by the gate.
mkdir -p "$d/state/liveness/unsafe-holds"
printf 'exec\told-id\tunsafe\n' > "$d/state/liveness/unsafe-holds/exec"
check exec 7200 'inputs A'; test "$rc" -eq 10
rm "$d/state/liveness/unsafe-holds/exec"

# A skip does not move the fingerprint; a change dispatches and is reported as such.
check exec 7200 'inputs B'; test "$rc" -eq 0; test "$out" = inputs_changed
$gate commit exec
jq -e '.total_dispatches == 3 and .skips_since_dispatch == 0 and .total_skips == 4' "$d/state/dispatch-gate/exec.json" >/dev/null
check exec 7200 'inputs B'; test "$rc" -eq 10
check exec 7200 'inputs A'; test "$rc" -eq 0; test "$out" = inputs_changed   # going back is a change too
$gate commit exec

# Heartbeat: unchanged inputs still dispatch once the last dispatch is older than MAX_AGE.
old=$(( $(date +%s) - 8000 ))
jq --argjson t "$old" '.last_dispatch_at = $t' "$d/state/dispatch-gate/exec.json" > "$d/tmp.json"
mv "$d/tmp.json" "$d/state/dispatch-gate/exec.json"
check exec 7200 'inputs A'; test "$rc" -eq 0; test "$out" = heartbeat
check exec 86400 'inputs A'; test "$rc" -eq 10                                # a longer window still skips

# Keys are independent.
check clerk 7200 'inputs A'; test "$rc" -eq 0; test "$out" = first_pass

# The switch turns skipping off but still records.
$gate commit clerk
check clerk 7200 'inputs A'; test "$rc" -eq 10
rc=0; out=$(printf 'inputs A' | VICHE_DISPATCH_GATE=off $gate check clerk 7200) || rc=$?
test "$rc" -eq 0; test "$out" = gate_off

# Bad arguments are refused, not guessed.
rc=0; printf x | $gate check 'bad key!' 2>/dev/null || rc=$?; test "$rc" -eq 2
rc=0; $gate bogus 2>/dev/null || rc=$?; test "$rc" -eq 2

# Event log and stats feed the digest.
$gate stats 0 | awk -F '\t' '$1=="exec" && $2==4 && $3==6 {ok=1} END {exit !ok}'
since=$(( $(date +%s) + 3600 ))
test -z "$($gate stats "$since")"

# board-signature: one stable line per issue; any lookup failure exits 1 so callers fail open.
cat > "$d/bin/antonina" <<'MOCK'
#!/bin/sh
[ "$1 $2" = 'board show' ] || exit 9
case "$4" in
  302) printf '{"updatedAt":"2026-11-16T10:00:00Z","messages":[{"id":"sha256:m302"},{"id":"older"}]}\n' ;;
  301) printf '{"updatedAt":"2026-11-15T10:00:00Z","messages":[]}\n' ;;
  *) exit 3 ;;
esac
MOCK
chmod +x "$d/bin/antonina"
sig=$($gate board-signature 302 301)
test "$sig" = '302 2026-11-16T10:00:00Z sha256:m302
301 2026-11-15T10:00:00Z -'
rc=0; $gate board-signature 302 999 >/dev/null 2>&1 || rc=$?; test "$rc" -eq 1
rc=0; $gate board-signature 'a b' >/dev/null 2>&1 || rc=$?; test "$rc" -eq 2

# clerk-signature: records-only churn is not an input of a Clerk sitting, but
# a government/law change is. A raw HEAD used to wake the Clerk on every
# integration commit (including its own continuity records).
mkdir -p "$d/town/government" "$d/town/records/continuity"
printf a > "$d/town/government/x"
printf a > "$d/town/records/continuity/x"
git -C "$d/town" init -q
git -C "$d/town" add -A
git -C "$d/town" -c user.name=t -c user.email=t@t commit -qm one
sig_a=$($gate clerk-signature "$d/town")
printf b > "$d/town/records/continuity/x"
git -C "$d/town" -c user.name=t -c user.email=t@t commit -qam two
test "$sig_a" = "$($gate clerk-signature "$d/town")"          # records-only churn is stable
printf b > "$d/town/government/x"
git -C "$d/town" -c user.name=t -c user.email=t@t commit -qam three
test "$sig_a" != "$($gate clerk-signature "$d/town")"          # a government change wakes it
rc=0; $gate clerk-signature "$d/not-a-repo" >/dev/null 2>&1 || rc=$?
test "$rc" -eq 0                                              # a broken probe fails open

# Act 31 own-delivery projection: only actionable delivery changes wake an
# office. Volatile prose in "reason" (a stuck delivery's "waiting:..." message
# flipping to null on each integrator pass) must not re-dispatch, while a real
# status change still must (Act 29 s.7 / P-1795832443-b5a4).
mkdir -p "$d/state/delivery/office"
cat > "$d/state/delivery/office/wake.json" <<'JSON'
[{"branch":"delivery/x","head":"aaa","status":"approved","reason":"waiting: untracked canonical file"}]
JSON
check wake 86400 'stable inputs'; test "$rc" -eq 0; test "$out" = first_pass
$gate commit wake
# Reason-only drift: status/branch/head unchanged -> unchanged, so skip.
cat > "$d/state/delivery/office/wake.json" <<'JSON'
[{"branch":"delivery/x","head":"aaa","status":"approved","reason":null}]
JSON
check wake 86400 'stable inputs'; test "$rc" -eq 10
# A genuine status change (approved -> rejected) must wake the office.
cat > "$d/state/delivery/office/wake.json" <<'JSON'
[{"branch":"delivery/x","head":"aaa","status":"rejected","reason":null}]
JSON
check wake 86400 'stable inputs'; test "$rc" -eq 0; test "$out" = inputs_changed

# Incident health snapshots: audit-accountability.py rewrites evidence_ref
# prose (fresh cycle ids and timestamps) every cycle. Only a new signal kind
# or incident identity is actionable (Act 30 s.8); prose churn must not wake
# every office. A broken probe still fails open to the raw file.
inc="$d/state/incident.json"
cat > "$inc" <<'JSON'
{"first_seen":null,"id":null,"at":1000,"signals":[{"type":"unresolved_finding","case_id":"abc","evidence_ref":"Cycle one. prose A"}]}
JSON
sig_a=$($gate incident-signature "$inc")
cat > "$inc" <<'JSON'
{"first_seen":null,"id":null,"at":2000,"signals":[{"type":"unresolved_finding","case_id":"xyz","evidence_ref":"Cycle two. prose B"}]}
JSON
test "$sig_a" = "$($gate incident-signature "$inc")"          # prose/case churn is stable
cat > "$inc" <<'JSON'
{"first_seen":11,"id":"i1","signals":["executive_inactive","telemetry_unavailable"]}
JSON
sig_str=$($gate incident-signature "$inc")
printf '%s' "$sig_str" | jq -e '.first_seen == 11 and .signals == ["executive_inactive","telemetry_unavailable"]' >/dev/null
cat > "$inc" <<'JSON'
{"first_seen":11,"id":"i1","signals":["executive_inactive","telemetry_unavailable","agent_failed"]}
JSON
test "$sig_str" != "$($gate incident-signature "$inc")"        # a new kind is a change
printf 'not json' > "$inc"
test "$(cat "$inc")" = "$($gate incident-signature "$inc")"    # malformed fails open

cat > "$inc" <<'JSON'
{"first_seen":null,"id":null,"signals":[{"type":"unresolved_finding","case_id":"abc","evidence_ref":"prose A"}]}
JSON
feed=$($gate incident-signature "$inc")
check wakeinc 86400 "$feed"; test "$rc" -eq 0; test "$out" = first_pass
$gate commit wakeinc
cat > "$inc" <<'JSON'
{"first_seen":null,"id":null,"signals":[{"type":"unresolved_finding","case_id":"zzz","evidence_ref":"fresh prose"}]}
JSON
feed=$($gate incident-signature "$inc")
check wakeinc 86400 "$feed"; test "$rc" -eq 10                  # prose churn alone skips
cat > "$inc" <<'JSON'
{"first_seen":null,"id":null,"signals":[{"type":"repeated_finding","case_id":"zzz","evidence_ref":"fresh prose"}]}
JSON
feed=$($gate incident-signature "$inc")
check wakeinc 86400 "$feed"; test "$rc" -eq 0; test "$out" = inputs_changed

echo 'dispatch gate smoke passed'
    )
    ;;

  eligible-work-hyphen-host-smoke.sh)
    shift
    (
#!/bin/sh
# Regression: explicit() and _eligible_item accept hyphenated Execution-Host form.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
python3 - <<'PY' "$repo"
import importlib.util, sys
spec = importlib.util.spec_from_file_location('ew', sys.argv[1] + '/government/board-query.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
# hyphenated Execution-Host in issue body (explicit)
assert m.explicit('Execution-Host: billy-dev')
assert m.explicit('execution-host: billy-dev')
assert m.explicit('Execution Target: billy-dev')
# _eligible_item: Founder comment with hyphenated execution-host prefix
issue = {'body': '', 'messages': [{'author': 'Vitalik', 'body': 'Execution-Host: billy-dev\nPlease proceed.'}]}
row = {'number': 'X1', 'title': 'T'}
item = m._eligible_item(row, issue)
assert item and item['number'] == 'X1', item
# hyphenated in body
issue2 = {'body': 'Execution-Host: billy-dev', 'messages': []}
item2 = m._eligible_item({'number': 'X2', 'title': 'T2'}, issue2)
assert item2 and item2['number'] == 'X2', item2
# negative control
assert not m.explicit('Execution-Host: somewhere-else')
print('eligible-work hyphen host smoke passed')
PY
    )
    ;;

  eligible-work-parallel-fetch-smoke.sh)
    shift
    (
#!/bin/sh
# Bounded concurrent issue fetching keeps the executive discovery inside its
# 300s cycle budget without changing eligibility decisions or output order.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/bin" "$scratch/state"

cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
s=${MOCK_STATE:?}
if [ "$1 $2" = "board list" ]; then
    printf '%s\n' '[{"number":"1","title":"one"},{"number":"2","title":"two"},{"number":"3","title":"three"},{"number":"4","title":"four"},{"number":"5","title":"five"},{"number":"6","title":"six"},{"number":"7","title":"seven"},{"number":"8","title":"eight"}]'
    exit 0
fi
if [ "$1 $2" = "board show" ]; then
    # Atomically track active concurrent board-show calls and the high-water mark.
    exec 9>"$s/lock"
    flock 9
    cur=0
    [ ! -f "$s/active" ] || cur=$(cat "$s/active")
    cur=$((cur + 1))
    printf '%s\n' "$cur" > "$s/active"
    max=0
    [ ! -f "$s/max" ] || max=$(cat "$s/max")
    if [ "$cur" -gt "$max" ]; then printf '%s\n' "$cur" > "$s/max"; fi
    flock -u 9
    sleep 0.3
    flock 9
    cur=$(cat "$s/active")
    cur=$((cur - 1))
    printf '%s\n' "$cur" > "$s/active"
    flock -u 9
    echo '{"body":"All agent execution and development work must happen on billy-dev.","messages":[]}'
    exit 0
fi
echo "unexpected antonina invocation: $*" >&2
exit 9
MOCK
chmod +x "$scratch/bin/antonina"

PATH="$scratch/bin:$PATH"
VICHE_STATE_ROOT="$scratch/state"
VICHE_BOARD_FETCH_WORKERS=4
MOCK_STATE="$scratch"
export PATH VICHE_STATE_ROOT VICHE_BOARD_FETCH_WORKERS MOCK_STATE

# Four workers over eight issues: several fetches must overlap, but never more
# than the configured bound. Eligibility and emitted order stay identical.
python3 "$repo/government/board-query.py" eligible > "$scratch/out.json" 2> "$scratch/err.txt"
max=$(cat "$scratch/max")
test "$max" -ge 2 || { echo 'FAIL: no concurrent fetches observed' >&2; exit 1; }
test "$max" -le 4 || { echo "FAIL: concurrency $max exceeded bound 4" >&2; exit 1; }
active=$(cat "$scratch/active")
test "$active" -eq 0 || { echo 'FAIL: leaked active fetches' >&2; exit 1; }
jq -e '.complete == true and .count == 8 and
        (.eligible | map(.number) == ["1","2","3","4","5","6","7","8"])' \
    "$scratch/state/branches/eligible-issues.json" >/dev/null

# A bound of 1 reproduces the historical serial behaviour exactly.
rm -f "$scratch/max" "$scratch/active"
VICHE_BOARD_FETCH_WORKERS=1
export VICHE_BOARD_FETCH_WORKERS
python3 "$repo/government/board-query.py" eligible > "$scratch/out2.json" 2> "$scratch/err2.txt"
test "$(cat "$scratch/max")" -eq 1 || { echo 'FAIL: bound=1 must be serial' >&2; exit 1; }
jq -e '.count == 8' "$scratch/state/branches/eligible-issues.json" >/dev/null

# Hostile worker values cannot create unbounded parallelism.
VICHE_BOARD_FETCH_WORKERS=99999
python3 -c 'import importlib.util,sys; spec=importlib.util.spec_from_file_location("ew","'"$repo"'/government/board-query.py"); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); assert m.FETCH_WORKERS == 16'

echo 'Eligible-work bounded parallel fetch smoke passed'
    )
    ;;

  eligible-work-retry-smoke.sh)
    shift
    (
#!/bin/sh
# Bounded board-fetch retry and durable full-stderr telemetry (executive recurrence).
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/bin" "$scratch/state"

cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
calls="$MOCK_STATE/list-calls"
if [ "$1 $2" = "board list" ]; then
    n=0
    [ ! -f "$calls" ] || n=$(cat "$calls")
    n=$((n+1)); printf '%s\n' "$n" > "$calls"
    if [ "$n" -le "${FAIL_CALLS:-0}" ]; then
        # Long, uniquely identifiable stderr (>180 chars) proves durable
        # telemetry stores the complete payload, not the wrapper's 180-char tail.
        awk 'BEGIN{for(i=0;i<12;i++) printf "VERYLONGPREFIX-%03d-01234567890123456789012345678901234567890123456789\n", i}' >&2
        exit 7
    fi
    echo '[{"number":"301","title":"Assigned issue"}]'
    exit 0
fi
if [ "$1 $2" = "board show" ]; then
    echo '{"body":"All agent execution and development work must happen on billy-dev.","messages":[]}'
    exit 0
fi
echo "unexpected antonina invocation: $*" >&2
exit 9
MOCK
chmod +x "$scratch/bin/antonina"

PATH="$scratch/bin:$PATH"
VICHE_STATE_ROOT="$scratch/state"
VICHE_BOARD_RETRIES=3
VICHE_BOARD_RETRY_DELAY=0
MOCK_STATE="$scratch"
export PATH VICHE_STATE_ROOT VICHE_BOARD_RETRIES VICHE_BOARD_RETRY_DELAY MOCK_STATE

# Case 1: two transient fetch failures, then success. No failure telemetry,
# because the failure was absorbed before exhaustion.
: > "$scratch/list-calls"
FAIL_CALLS=2
export FAIL_CALLS
python3 "$repo/government/board-query.py" eligible > "$scratch/out.json" 2> "$scratch/err.txt"
test "$(cat "$scratch/list-calls")" -eq 3
jq -e '.complete == true and .count == 1 and .eligible[0].number == "301"' \
    "$scratch/state/branches/eligible-issues.json" >/dev/null
test ! -e "$scratch/state/oversight/eligibility-board-errors.jsonl"

# Case 2: every attempt fails. Bounded exit, no partial issue list, and the
# complete raw stderr is preserved in the append-only telemetry file.
: > "$scratch/list-calls"
FAIL_CALLS=99
rm -f "$scratch/state/branches/eligible-issues.json"
if python3 "$repo/government/board-query.py" eligible > "$scratch/out2.json" 2> "$scratch/err2.txt"; then
    echo 'FAIL: exhausted board fetch must exit nonzero' >&2; exit 1
fi
grep -q 'ELIGIBILITY_DISCOVERY_UNAVAILABLE: board command unavailable:' "$scratch/err2.txt"
test "$(cat "$scratch/list-calls")" -eq 3
test ! -e "$scratch/state/branches/eligible-issues.json"

LOG="$scratch/state/oversight/eligibility-board-errors.jsonl"
test -s "$LOG"
test "$(wc -l < "$LOG")" -eq 1
jq -e '.exit == 7 and .attempts == 3 and .stderr_bytes > 180 and
       (.command | join(" ") | contains("board list"))' "$LOG" >/dev/null
FULL=$(jq -r '.stderr_b64' "$LOG" | base64 -d)
printf '%s' "$FULL" | grep -q 'VERYLONGPREFIX-000'
printf '%s' "$FULL" | grep -q 'VERYLONGPREFIX-011'
test "$(printf '%s' "$FULL" | wc -c)" -gt 180

# Case 3: knobs are bounded, so a hostile value cannot create unbounded work.
VICHE_BOARD_RETRIES=99999
export VICHE_BOARD_RETRIES
python3 -c 'import importlib.util,sys; spec=importlib.util.spec_from_file_location("ew","'"$repo"'/government/board-query.py"); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); assert m.RETRIES == 10'

echo 'Eligible-work bounded retry and durable full-stderr telemetry smoke passed'
    )
    ;;

  handover-smoke.sh)
    shift
    (
#!/bin/sh
# Every completed government turn uses a fresh context and durable pointers.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/bin" "$d/mock" "$d/town/government" "$d/seats/c1a00001" "$d/state"
printf 'c1a00001\tClerk\tintake\n' > "$d/town/government/seats.tsv"
cp "$repo/government/appointments.sh" "$d/town/government/"
cat > "$d/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
  'agent status') [ -s "$MOCK_ROOT/$4.json" ] || exit 3; cat "$MOCK_ROOT/$4.json" ;;
  'agent log') [ ! -f "$MOCK_ROOT/$4.log" ] || cat "$MOCK_ROOT/$4.log" ;;
  'agent new')
    n=0; [ ! -s "$MOCK_ROOT/next" ] || n=$(cat "$MOCK_ROOT/next")
    n=$((n+1)); printf '%s\n' "$n" > "$MOCK_ROOT/next"
    printf '{"state":"idle","prompts":0}\n' > "$MOCK_ROOT/fresh-$n.json"
    printf 'fresh-%s\n' "$n" ;;
  *) echo "unexpected Antonina call: $*" >&2; exit 9 ;;
esac
MOCK
chmod +x "$d/bin/antonina"
export PATH="$d/bin:$PATH" MOCK_ROOT="$d/mock" VICHE_TOWN_ROOT="$d/town" \
  VICHE_SEATS_ROOT="$d/seats" VICHE_STATE_ROOT="$d/state"
mkdir -p "$d/state/appointments"
printf 'c1a00001\told-clerk\n' > "$d/state/appointments/appointments.tsv"
step() { # step INPUT_TOKENS -> one OpenCode step_finish line
  printf '{"type":"step_finish","timestamp":1,"sessionID":"ses_a","part":{"tokens":{"input":%s,"output":10,"cache":{"read":0,"write":0}}}}\n' "$1"
}
say() { printf '{"type":"text","timestamp":1,"sessionID":"ses_a","part":{"text":"%s"}}\n' "$1"; }
ensure() { /bin/sh "$d/town/government/appointments.sh" ensure c1a00001; }

# A never-used idle appointment is not rotated.
printf '{"state":"idle","prompts":0}\n' > "$d/mock/old-clerk.json"
test "$(ensure)" = old-clerk
test ! -e "$d/state/handover/c1a00001.md"

# A large conversation while RUNNING is never rotated.
{ step 9000; step 450000; } > "$d/mock/old-clerk.log"
printf '{"state":"running","prompts":12}\n' > "$d/mock/old-clerk.json"
test "$(ensure)" = old-clerk
# ...nor while failed (that is Act 19 recovery's business).
printf '{"state":"failed","prompts":12}\n' > "$d/mock/old-clerk.json"
test "$(/bin/sh "$d/town/government/appointments.sh" resolve c1a00001)" = old-clerk
# The switch turns rotation off.
printf '{"state":"clearexit","prompts":12}\n' > "$d/mock/old-clerk.json"
test "$(VICHE_SESSION_ROTATION=off ensure)" = old-clerk

# Even a small completed turn rotates, with a pointer note and provenance.
{ say 'report one'; say 'report two'; say 'report three'; say 'Cursor advanced to sha256:abc; review of 67be6d0 is blocked'; step 2000; } > "$d/mock/old-clerk.log"
printf '{"state":"clearexit","prompts":1}\n' > "$d/mock/old-clerk.json"
new=$(ensure)
test "$new" = fresh-1
test "$(/bin/sh "$d/town/government/appointments.sh" resolve c1a00001)" = fresh-1
note=$d/state/handover/c1a00001.md
grep -Fxq 'successor: fresh-1' "$note"
grep -Fxq 'predecessor: old-clerk' "$note"
grep -Fq 'durable records' "$note"
if grep -Eq 'Cursor advanced|report (one|two|three)' "$note"; then
  echo 'predecessor conversation must not be injected' >&2; exit 1
fi
jq -e 'select(.trigger=="session_rotation" and .expected_prior_id=="old-clerk" and .successor=="fresh-1")' \
  "$d/state/appointments/replacement-provenance.jsonl" >/dev/null
test "$(wc -l < "$d/state/handover/rotations.log")" -eq 1

# Shown exactly while the successor has received no prompt.
shown=$(/bin/sh "$d/town/government/appointments.sh" handover show c1a00001 fresh-1)
printf '%s\n' "$shown" | grep -Fq 'HANDOVER NOTE (fresh session)'
printf '%s\n' "$shown" | grep -Fq 'NOT authority'
if printf '%s\n' "$shown" | grep -Fq 'successor:'; then echo 'note header leaked into prompt' >&2; exit 1; fi
test -z "$(/bin/sh "$d/town/government/appointments.sh" handover show c1a00001 old-clerk)"
printf '{"state":"running","prompts":1}\n' > "$d/mock/fresh-1.json"
test -z "$(/bin/sh "$d/town/government/appointments.sh" handover show c1a00001 fresh-1)"

# A single short completed turn is enough to rotate.
printf '{"state":"clearexit","prompts":1}\n' > "$d/mock/fresh-1.json"
step 30000 > "$d/mock/fresh-1.log"
test "$(ensure)" = fresh-2
# Unused successor is kept; idle with a native session rotates too.
test "$(ensure)" = fresh-2
printf '{"state":"idle","prompts":0,"native_session_id":"ses_old"}\n' > "$d/mock/fresh-2.json"
test "$(ensure)" = fresh-3
printf '{"state":"running","prompts":1}\n' > "$d/mock/fresh-3.json"
test "$(ensure)" = fresh-3
printf '{"state":"failed","prompts":1}\n' > "$d/mock/fresh-3.json"
test "$(ensure)" = fresh-3
echo 'Fresh government turns and durable-only handover passed'
    )
    ;;

  hold-registry-smoke.sh)
    shift
    (
#!/bin/sh
# Act 35 §6(4): the shared durable hold registry.
# Negative acceptance test: a void hold does not block dispatch. Positive
# control: a valid hold does. A malformed registry fails safe (blocks).
set -u
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
. "$repo/government/office-continuity.sh"

BASE=$(mktemp -d "${TMPDIR:-/tmp}/hold-registry-XXXXXX") || exit 1
trap 'rm -rf "$BASE"' EXIT PIPE HUP INT TERM

pass=0; fail=0
now=$(date +%s)
future=$((now + 3600))
past=$((now - 3600))

mk() { # mk LIVENESS OFFICE ID, record lines on stdin
  mkdir -p "$1/holds/$2"
  cat > "$1/holds/$2/$3.hold"
}

check() { # check NAME EXPECTED_EXIT EXPECTED_SUBSTRING OFFICE LIVENESS
  _name=$1; _want=$2; _sub=$3; _office=$4; _live=$5
  _rc=0
  _out=$(hold_blocks "$_office" "$_live") || _rc=$?
  if [ -z "$_sub" ]; then _match=yes; elif printf '%s' "$_out" | grep -q -- "$_sub"; then _match=yes; else _match=no; fi
  if [ "$_rc" = "$_want" ] && [ "$_match" = yes ]; then
    pass=$((pass + 1)); printf 'PASS %s (exit %s)\n' "$_name" "$_rc"
  else
    fail=$((fail + 1)); printf 'FAIL %s: want exit %s and %s, got exit %s: %s\n' \
      "$_name" "$_want" "$_sub" "$_rc" "$_out"
  fi
}

L=$BASE/liveness
mkdir -p "$L"

# 1. positive control: a complete, unexpired hold blocks.
mk "$L" statistics h1 <<EOF
office=statistics
owner=statistics-owner
reason=migration
start=$now
expiry=$future
enforcement=appointments.sh
EOF
check "valid hold blocks (positive control)" 0 HOLD-BLOCK statistics "$L"

# 2/3. void records: missing owner or expiry does not block, but is reported.
mk "$L" foresight h1 <<EOF
office=foresight
reason=migration
start=$now
expiry=$future
enforcement=appointments.sh
EOF
check "missing owner is void, not blocking" 1 HOLD-VOID foresight "$L"
mk "$L" strategy h1 <<EOF
office=strategy
owner=strategy-owner
reason=migration
start=$now
enforcement=appointments.sh
EOF
check "missing expiry is void, not blocking" 1 HOLD-VOID strategy "$L"

# 4. expired administrative hold does not block.
mk "$L" spying h1 <<EOF
office=spying
owner=spying-owner
reason=migration
start=$past
expiry=$past
enforcement=dispatch-gate.sh
EOF
check "expired administrative hold does not block" 1 HOLD-EXPIRED spying "$L"

# 5. expired PROTECTED control with a competent recorded determination blocks.
mk "$L" treasury h1 <<EOF
office=treasury
owner=judiciary
reason=court-order
start=$past
expiry=$past
enforcement=sitting.sh
protected=1
protected_by=judiciary
EOF
# The enforcing office is treasury, so the Judiciary's recorded
# determination is competent and the expired control still blocks.
check "protected control blocks past expiry" 0 'protected-by=judiciary' treasury "$L"

# 6a. self-declared protection (enforcer names itself) is only administrative:
# unexpired it still blocks, but it is not reported as protected.
mk "$L" executive h1 <<EOF
office=executive
owner=executive
reason=self-review
start=$now
expiry=$future
enforcement=dispatch-gate.sh
protected=1
protected_by=executive
EOF
check "self-declared protection is not final" 0 'HOLD-BLOCK.*owner=executive' executive "$L"
_rc=0; _out=$(hold_blocks executive "$L") || _rc=$?
if [ "$_rc" = 0 ] && ! printf '%s' "$_out" | grep -q 'protected-by'; then
  pass=$((pass + 1)); echo "PASS self-declared protection is administrative"
else
  fail=$((fail + 1)); echo "FAIL self-declared protection: $_out"
fi
# 6b. the same self-declared protection past expiry does not block.
mk "$L" commerce h1 <<EOF
office=commerce
owner=commerce
reason=self-review
start=$past
expiry=$past
enforcement=dispatch-gate.sh
protected=1
protected_by=commerce
EOF
check "self-declared protection expires as administrative" 1 HOLD-EXPIRED commerce "$L"

# 7. malformed registry fails safe: non-numeric expiry must block (exit 2).
mk "$L" clerk h1 <<EOF
office=clerk
owner=clerk
reason=migration
start=$now
expiry=soon
enforcement=clerk-liveness.sh
EOF
check "malformed record fails safe" 2 HOLD-CORRUPT clerk "$L"

# 8. legacy 3-field line: preserved, surfaced as void, never blocks silently.
mkdir -p "$L/unsafe-holds"
printf 'innovation-centre\t8M844sEr4uLxHnzzv3o90y-growled\t1796605671.193\n' \
  > "$L/unsafe-holds/innovation-centre"
check "legacy 3-field hold is void-with-reason" 1 HOLD-VOID-LEGACY innovation-centre "$L"
[ -s "$L/unsafe-holds/innovation-centre" ] || { fail=$((fail + 1)); echo "FAIL legacy bytes removed"; }

# 9. cleared hold does not block, and its original bytes remain.
mk "$L" economy h1 <<EOF
office=economy
owner=economy
reason=resolved
start=$past
expiry=$future
enforcement=appointments.sh
status=cleared
EOF
check "cleared hold does not block" 1 '' economy "$L"
[ -s "$L/holds/economy/h1.hold" ] || { fail=$((fail + 1)); echo "FAIL cleared bytes removed"; }

# 9b. a clear event retires the named active hold append-only, retires no
# other hold, and is not duplicated by a repeated clear.
mk "$L" education-e2 h1 <<EOF
office=education-e2
id=h1
owner=owner
reason=open
start=$now
expiry=$future
enforcement=dispatch-gate.sh
EOF
mk "$L" education-e2 h2 <<EOF
office=education-e2
id=h2
owner=owner
reason=open
start=$now
expiry=$future
enforcement=dispatch-gate.sh
EOF
check "two active holds block" 0 HOLD-BLOCK education-e2 "$L"
oc_clear_hold "$L" education-e2 h1 education-e2 resolved
check "clear event retires only the named hold" 0 HOLD-BLOCK education-e2 "$L"
oc_clear_hold "$L" education-e2 h2 education-e2 resolved
check "clear events retire both holds" 1 '' education-e2 "$L"
[ -s "$L/holds/education-e2/h1.hold" ] || { fail=$((fail + 1)); echo "FAIL clear deleted original bytes"; }
cleared=$(ls "$L/holds/education-e2" | grep -c 'cleared')
[ "$cleared" = 2 ] || { fail=$((fail + 1)); echo "FAIL expected 2 clear events, got $cleared"; }
oc_clear_hold "$L" education-e2 h1 education-e2 repeated
cleared=$(ls "$L/holds/education-e2" | grep -c 'cleared')
[ "$cleared" = 2 ] || { fail=$((fail + 1)); echo "FAIL repeated clear was duplicated ($cleared)"; }

# 9c. Act 35 §6(5): a protected control is cleared only by the competent
# office named in protected_by. The enforcer and an unrelated office cannot.
mk "$L" courts h1 <<EOF
office=courts
id=h1
owner=courts
reason=court-order
start=$now
expiry=$future
enforcement=dispatch-gate.sh
protected=1
protected_by=judiciary
EOF
check "protected control blocks" 0 'protected-by=judiciary' courts "$L"
oc_clear_hold "$L" courts h1 courts self-clear
check "enforcer cannot clear a protected control" 0 'protected-by=judiciary' courts "$L"
oc_clear_hold "$L" courts h1 treasury unrelated-clear
check "unrelated office cannot clear a protected control" 0 'protected-by=judiciary' courts "$L"
# A hand-written clear event by an incompetent office is also ignored.
cat > "$L/holds/courts/h1.999.cleared.hold" <<EOF
office=courts
id=h1.999.cleared
owner=treasury
reason=forged
start=$now
expiry=$now
enforcement=hold_blocks
status=cleared
supersedes=h1
EOF
check "reader ignores an incompetent clear event" 0 'protected-by=judiciary' courts "$L"
[ -s "$L/holds/courts/h1.hold" ] || { fail=$((fail + 1)); echo "FAIL protected bytes removed"; }
oc_clear_hold "$L" courts h1 judiciary competent-clear
check "competent office clears the protected control" 1 '' courts "$L"

# 10. absence is not a defect.
check "no hold directory" 1 '' education "$L"

# 11. one valid among void holds still blocks.
mk "$L" pnp h1 <<EOF
office=pnp
owner=pnp
reason=valid
start=$now
expiry=$future
enforcement=dispatch-gate.sh
EOF
mk "$L" pnp h2 <<EOF
office=pnp
reason=no-owner
start=$now
expiry=$future
enforcement=dispatch-gate.sh
EOF
check "valid hold governs among void records" 0 HOLD-BLOCK pnp "$L"

# 12. registry path exists but is not a directory: fail safe.
mkdir -p "$BASE/notdir/holds"
: > "$BASE/notdir/holds/banking"
check "registry not a directory fails safe" 2 HOLD-FAIL-SAFE banking "$BASE/notdir"

# 13. population check: every office in a mixed population gets the decision
# its own record requires (5 valid, 2 void, 1 expired admin, 1 protected).
pop="$BASE/population"
mkdir -p "$pop"
i=1
while [ "$i" -le 5 ]; do
  mk "$pop" "office$i" h <<EOF
office=office$i
owner=owner$i
reason=population
start=$now
expiry=$future
enforcement=dispatch-gate.sh
EOF
  i=$((i + 1))
done
mk "$pop" void-owner h <<EOF
office=void-owner
reason=population
start=$now
expiry=$future
enforcement=dispatch-gate.sh
EOF
mk "$pop" void-expiry h <<EOF
office=void-expiry
owner=owner
reason=population
start=$now
enforcement=dispatch-gate.sh
EOF
mk "$pop" expired-admin h <<EOF
office=expired-admin
owner=owner
reason=population
start=$past
expiry=$past
enforcement=dispatch-gate.sh
EOF
mk "$pop" protected h <<EOF
office=protected
owner=judiciary
reason=court-order
start=$past
expiry=$past
enforcement=dispatch-gate.sh
protected=1
protected_by=judiciary
EOF
pop_expect='office1 0
office2 0
office3 0
office4 0
office5 0
void-owner 1
void-expiry 1
expired-admin 1
protected 0'
pop_got=$(
  for k in office1 office2 office3 office4 office5 void-owner void-expiry expired-admin protected; do
    rc=0; hold_blocks "$k" "$pop" >/dev/null 2>&1 || rc=$?
    printf '%s %s\n' "$k" "$rc"
  done
)
if [ "$pop_expect" = "$pop_got" ]; then
  pass=$((pass + 1)); echo "PASS population check"
else
  fail=$((fail + 1)); printf 'FAIL population check:\nwant:\n%s\ngot:\n%s\n' "$pop_expect" "$pop_got"
fi

# 14. integration: dispatch-gate consults the registry, not mere presence.
G=$BASE/gate
mkdir -p "$G/state"
gate="/bin/sh $repo/government/office-continuity.sh"
gate_rc=0; gate_out=$(printf x | VICHE_STATE_ROOT="$G/state" $gate check exec 7200) || gate_rc=$?
[ "$gate_rc" = 0 ] && [ "$gate_out" = first_pass ] || { fail=$((fail + 1)); echo "FAIL gate baseline: $gate_rc $gate_out"; }
mkdir -p "$G/state/liveness/holds/exec"
cat > "$G/state/liveness/holds/exec/h1.hold" <<EOF
office=exec
owner=exec
reason=integration
start=$now
expiry=$future
enforcement=dispatch-gate.sh
EOF
gate_rc=0; gate_out=$(printf x | VICHE_STATE_ROOT="$G/state" $gate check exec 7200) || gate_rc=$?
if [ "$gate_rc" = 0 ] && [ "$gate_out" = unresolved_hold ]; then
  pass=$((pass + 1)); echo "PASS dispatch-gate blocks a valid hold"
else
  fail=$((fail + 1)); echo "FAIL dispatch-gate valid hold: $gate_rc $gate_out"
fi
# Make it void: the negative acceptance test.
cat > "$G/state/liveness/holds/exec/h1.hold" <<EOF
office=exec
reason=integration
start=$now
expiry=$future
enforcement=dispatch-gate.sh
EOF
gate_rc=0; gate_out=$(printf x | VICHE_STATE_ROOT="$G/state" $gate check exec 7200) || gate_rc=$?
if [ "$gate_rc" = 0 ] && [ "$gate_out" != unresolved_hold ]; then
  pass=$((pass + 1)); echo "PASS dispatch-gate does not block a void hold"
else
  fail=$((fail + 1)); echo "FAIL dispatch-gate void hold: $gate_rc $gate_out"
fi

printf '\n%s passed, %s failed\n' "$pass" "$fail"
[ "$fail" = 0 ]
    )
    ;;

  host-ci-policy-smoke.sh)
    shift
    (
#!/bin/sh
# Ensure host assignment cannot silently be reinterpreted as a ban on CI.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
grep -Fq 'GitHub Actions may run CI' "$repo/government/INSTITUTIONAL-MANUAL.md"
grep -Fq 'Never delete or disable working workflows' "$repo/government/executive-cycle.sh"
grep -Fq 'GitHub-hosted CI builds, tests and Lean verification' "$repo/government/sitting.sh"
grep -Fq 'GitHub-hosted CI' "$repo/government/audit-cycle.sh"
grep -Fq 'CI on GitHub-hosted runners' "$repo/government/INSTITUTIONAL-MANUAL.md"
python3 "$repo/government/history.py" --root "$repo" read records/FOUNDER-CI-HOST-CLARIFICATION-2026-10-16.md | grep -Fq 'not restrict GitHub'
# The current policy reader extracts one section, never the whole manual or a
# historical fallback. Reject missing, duplicate, nested, or empty sections.
python3 - "$repo" <<'PYPOLICY'
import importlib.util,pathlib,tempfile,sys
repo=pathlib.Path(sys.argv[1])
spec=importlib.util.spec_from_file_location("policy",repo/"government/history.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
assert b"mailbox remains the operational path" in m.read_section(repo,"reporting")
assert b"GT2QzYsFG4t92DvJkE4Wuk-lodge" in m.read_section(repo,"dialogue")
for section in m.SECTIONS:
 assert m.read_section(repo,section).strip()
with tempfile.TemporaryDirectory() as d:
 root=pathlib.Path(d); (root/"government").mkdir()
 path=root/"government/INSTITUTIONAL-MANUAL.md"
 begin=b"<!-- viche-policy:reporting:begin -->\n"
 end=b"<!-- viche-policy:reporting:end -->\n"
 for raw in (b"", begin+end,begin+b"x\n"+end+begin+b"y\n"+end,
             begin+b"<!-- viche-policy:dialogue:begin -->\n"+end):
  path.write_bytes(raw)
  try:m.read_section(root,"reporting")
  except ValueError:pass
  else:raise AssertionError("malformed policy accepted")
 path.write_bytes(begin+b"fixture\n"+end)
 assert m.read_section(root,"reporting")==b"fixture\n"
print("Current policy section isolation and rejection tests passed")
PYPOLICY
echo 'Host assignment and GitHub Actions CI policy smoke checks passed'
    )
    ;;

  innovation-centre-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic: autonomous legislative office, cadence, model-neutrality, health inquiry.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/town/government" "$scratch/town/records" "$scratch/bin" "$scratch/state/branches"
printf 'c1a00001\tClerk\tlegislature\n' > "$scratch/town/government/seats.tsv"
printf '%s\n' c1e00011 > "$scratch/town/records/SUMMONED.txt"
printf 'Founder test constitution, model neutral\n' > "$scratch/constitution"
touch "$scratch/state/inaugurated"
cat > "$scratch/town/government/branch.sh" <<'BOOT'
#!/bin/sh
mkdir -p "$VICHE_SEATS_ROOT/branches/innovation-centre"
BOOT
chmod +x "$scratch/town/government/branch.sh"
cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
 "agent status")
  printf '{"state":"%s","model":"%s","variant":"%s","last_activity_at":%s}\n' "$MODE" "$MODEL" "$VARIANT" "$ACTIVITY" ;;
 "agent run")
  case "$*" in *"INNOVATION CENTRE"*"cannot originate or authorize external projects"*"Parliament alone"*) : ;;
   *) echo "Required scope/authority missing from prompt" >&2; exit 1;; esac
  case "$*" in *"seriously investigate EXISTING software"*"Do NOT assume existing software must be adopted"*) : ;;
   *) echo "Missing balanced existing-software evaluation guidance" >&2; exit 1;; esac
  case "$*" in *"HIGHEST EXPECTED MARGINAL RETURN ON INVESTMENT"* ) : ;;
   *) echo "Missing high-return Founder priority" >&2; exit 1;; esac
  case "$*" in *"Opportunity cost matters"* ) : ;;
   *) echo "Missing marginal-benefit baseline" >&2; exit 1;; esac
  printf 'sent\n' >> "$DISPATCHES" ;;
 *) echo "Unexpected mock: $*" >&2; exit 1 ;;
esac
MOCK
chmod +x "$scratch/bin/antonina"
PATH=$scratch/bin:$PATH
mkdir -p "$scratch/town/government"
dash "$repo/tests/cases-governance.sh" --appointment-stub > "$scratch/town/government/appointments.sh"
chmod +x "$scratch/town/government/appointments.sh"
cp "$repo/government/INSTITUTIONAL-MANUAL.md" "$repo/government/history.py" "$scratch/town/government/"
cp "$repo/government/git-workflow.py" "$scratch/town/government/git-workflow.py"
cp "$repo/government/office-continuity.sh" "$scratch/town/government/office-continuity.sh"
# Fixture law, deliberately WITHOUT the Executive Innovation Office heading.
# Four scripts grep LAWS.md for that heading to choose the office model; this
# fixture asserts the LEGISLATIVE path, so it supplies a minimal law that does
# not contain it. This is fixture data, not a claim about enacted law.
cat > "$scratch/town/government/LAWS.md" <<'LAWS'
# Laws of Viche (fixture)

## Act 1 — Parliament

Fixture law used only by this smoke test. It intentionally does not contain an
Executive Innovation Office enactment heading, because this test exercises the
legislative Innovation Centre path.
LAWS
VICHE_TOWN_ROOT=$scratch/town
VICHE_SEATS_ROOT=$scratch/seats
VICHE_STATE_ROOT=$scratch/state
VICHE_CONSTITUTION=$scratch/constitution
VICHE_INNOVATION_NOW=1000
MODE=idle MODEL=test-provider/example VARIANT=low ACTIVITY=1000
DISPATCHES=$scratch/runs
export PATH VICHE_TOWN_ROOT VICHE_SEATS_ROOT VICHE_STATE_ROOT VICHE_CONSTITUTION
export VICHE_INNOVATION_NOW MODE MODEL VARIANT ACTIVITY DISPATCHES
cp "$repo/government/INSTITUTIONAL-MANUAL.md" "$repo/government/history.py" "$scratch/town/government/"
# A pre-transfer fixture has no Executive Innovation Office Act enacted.
printf '# Historic Act 14 pilot; no Act 25\n' > "$scratch/town/government/LAWS.md"
mkdir -p "$scratch/state/institutional-outcomes" "$scratch/state/institutional-cases"
printf '{"observed_at":23000}\n' > "$scratch/state/institutional-outcomes/latest.json"
printf '{"observed_at":23000,"count":0}\n' > "$scratch/state/institutional-cases/index.json"
printf '{"observed_at":23000}\n' > "$scratch/state/branches/judiciary-measurements.json"
# Standing written mandate must agree with the dispatch prompt.
grep -Fq "Existing-software evaluation (Founder guidance)" "$scratch/town/government/INSTITUTIONAL-MANUAL.md"
grep -Fq "neither mandatory nor presumptively superior" "$scratch/town/government/INSTITUTIONAL-MANUAL.md"
grep -Fq "Highest-marginal-return focus (Founder guidance)" "$scratch/town/government/INSTITUTIONAL-MANUAL.md"
grep -Fq "opportunity cost" "$scratch/town/government/INSTITUTIONAL-MANUAL.md"
/bin/sh "$repo/government/innovation-centre-cycle.sh"
[ "$(wc -l < "$DISPATCHES")" -eq 1 ]
jq -e '.legislative_branch==true and .voting_seat==false and .separate_summons==true and .readiness=="dispatched"' "$scratch/state/legislature/innovation-centre/health.json" >/dev/null
# Even a summons listing this ID cannot block the independent office.
MODE=running
/bin/sh "$repo/government/innovation-centre-cycle.sh"
[ "$(wc -l < "$DISPATCHES")" -eq 1 ]
MODE=idle
VICHE_INNOVATION_NOW=1200
export MODE VICHE_INNOVATION_NOW
/bin/sh "$repo/government/innovation-centre-cycle.sh"
[ "$(wc -l < "$DISPATCHES")" -eq 1 ]
VICHE_INNOVATION_NOW=23000
export VICHE_INNOVATION_NOW
/bin/sh "$repo/government/innovation-centre-cycle.sh"
[ "$(wc -l < "$DISPATCHES")" -eq 2 ]
MODEL=other-provider/other-model
export MODEL
/bin/sh "$repo/government/innovation-centre-cycle.sh"
[ "$(wc -l < "$DISPATCHES")" -eq 2 ]
# Checks are mandatory after inauguration, and must not confuse this office
# with a fourth branch or parliamentary voting seat.
for branch in legislature executive judiciary; do
 printf '{"branch":"%s","readiness":"ready","observed_at":23000}\n' "$branch" > "$scratch/state/branches/$branch.json"
done
## branch-health.sh also requires fresh monitoring evidence, not just branches.
## Supply fixture evidence stamped at the same clock so only the innovation
## signal under test can fire.
mkdir -p "$scratch/state/institutional-outcomes" "$scratch/state/institutional-cases"
printf '{"observed_at":23000}\n' > "$scratch/state/institutional-outcomes/latest.json"
printf '{"observed_at":23000,"active":[]}\n' > "$scratch/state/institutional-cases/index.json"
printf '{"observed_at":23000}\n' > "$scratch/state/branches/judiciary-measurements.json"
VICHE_BRANCH_NOW=23000
export VICHE_BRANCH_NOW
/bin/sh "$repo/government/branch.sh" health
rm "$scratch/state/legislature/innovation-centre/health.json"
if /bin/sh "$repo/government/branch.sh" health 2>/dev/null; then exit 1; fi
jq -e '.signals | index("innovation_missing")' "$scratch/state/branches/incident.json" >/dev/null
echo 'Independent legislative Innovation Centre smoke checks passed'
    )
    ;;

  institution-registry-reconcile-smoke.sh)
    shift
    (
#!/bin/sh
# Act 35 §2(1): the Executive reconciles the institution registries against the
# activation records daily, writes a dated machine-readable artifact, and the
# digest reports any discrepancy. Observation only, no gate.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/town/government" "$d/town/records/knowledge" "$d/state"
printf 'c1a00001\tClerk\tFounder intake\n' > "$d/town/government/seats.tsv"
printf 'statistics\tc1e00013\tStatistics Bureau\n' > "$d/town/government/branch-officers.tsv"
cat > "$d/town/records/knowledge/activation.json" <<'JSON'
{"schema":"viche-knowledge-activation-v1","offices":{
 "statistics":{"enabled":true,"authorized_by":"act:34:statistics"},
 "foresight":{"enabled":false}}}
JSON
run() {
  VICHE_TOWN_ROOT="$d/town" VICHE_STATE_ROOT="$d/state" \
    python3 "$repo/government/institutional-cases.py" registry --print
}
# Consistent registries: no discrepancy, artifact written under the state root.
run > "$d/out.json"
python3 - "$d" <<'PY'
import glob, json, sys
d = sys.argv[1]
out = json.load(open(d + "/out.json"))
assert out["status"] == "consistent", out
assert out["discrepancies"] == [], out
assert out["counts"]["activation_enabled"] == 1, out
art = glob.glob(d + "/state/executive/registry-reconciliation/*.json")
assert len(art) == 1, art
assert json.load(open(art[0]))["status"] == "consistent"
PY
# An activated office with no registry row is a discrepancy, not clean.
: > "$d/town/government/branch-officers.tsv"
run > "$d/out2.json"
python3 - "$d" <<'PY'
import json, sys
out = json.load(open(sys.argv[1] + "/out2.json"))
assert out["status"] == "discrepant", out
kinds = [x["kind"] for x in out["discrepancies"]]
assert "activation-without-registry-row" in kinds, kinds
PY
# A duplicate registry row is a discrepancy too.
printf 'statistics\tc1e00013\tStatistics Bureau\nstatistics\tc1e00017\tDuplicate\n' \
  > "$d/town/government/branch-officers.tsv"
run > "$d/out3.json"
python3 - "$d" <<'PY'
import json, sys
out = json.load(open(sys.argv[1] + "/out3.json"))
kinds = [x["kind"] for x in out["discrepancies"]]
assert "duplicate-registry-row" in kinds, kinds
PY
# An unreadable registry is reported, never treated as clean or empty.
rm -f "$d/town/government/seats.tsv"
run > "$d/out4.json"
python3 - "$d" <<'PY'
import json, sys
out = json.load(open(sys.argv[1] + "/out4.json"))
kinds = [x["kind"] for x in out["discrepancies"]]
assert "unreadable-registry" in kinds, kinds
PY
echo 'institution-registry-reconcile-smoke: ok'
    )
    ;;

  obligation-expiry-smoke.sh)
    shift
    (
#!/bin/sh
# Act 30 §4: obligations the Town injects into prompts expire after a TTL unless
# renewed with a reason. Expiry archives, never deletes, and is "unverified".
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/town/government" "$d/town/records/handoffs" "$d/state/continuity" \
  "$d/state/oversight/judiciary-mailbox/inbox"
cp "$repo/government/obligation-expiry.py" "$repo/government/terminal-continuity.sh" "$d/town/government/"
export VICHE_TOWN_ROOT="$d/town" VICHE_STATE_ROOT="$d/state"
tool="python3 $d/town/government/obligation-expiry.py"
now=$(date -u -d '2026-11-16T12:00:00Z' +%s)
export VICHE_OBLIGATION_NOW=$now

receipt() { # office at -> awaiting_reconciliation receipt
  printf '{"state":"awaiting_reconciliation","office":"%s","previous_agent":"old-%s","successor_agent":"new-%s","classification":"x","at":"%s","terminal_evidence":"e","worktree_head":"h","old_session_preserved":true,"steers_pending":0,"next_steer":null}\n' \
    "$1" "$1" "$1" "$2" > "$d/state/continuity/reconciliation-$1.json"
}
receipt old-office 2026-11-05T15:53:12Z          # 11 days old
receipt fresh-office 2026-11-16T01:00:00Z        # 11 hours old
receipt borderline 2026-11-13T12:00:01Z          # 71h59m59s old: not yet
printf '{"state":"preparing","office":"mid","at":"2026-10-01T00:00:00Z"}\n' > "$d/state/continuity/reconciliation-mid.json"
printf '{"state":"awaiting_reconciliation","office":"backup"}\n' > "$d/state/continuity/reconciliation-backup.json.bak20260804"

handoff() { # id created status
  printf 'id: %s\nstatus: %s\nassigned-by: clerk\ncreated: %s\nevidence: e\nwork: do a thing\n' "$1" "$3" "$2" \
    > "$d/town/records/handoffs/$1.txt"
}
handoff H-1-aaaa 2026-11-08T00:00:00Z open       # 8 days
handoff H-2-bbbb 2026-11-16T10:00:00Z open       # 2 hours
handoff H-3-cccc 2026-11-01T00:00:00Z done       # old but already done

inbox=$d/state/oversight/judiciary-mailbox/inbox
printf 'old report\n' > "$inbox/20261102T202742Z-executive-old.md"
printf 'new report\n' > "$inbox/20261116T090000Z-executive-new.md"
printf 'no stamp\n' > "$inbox/undated.md"

out=$($tool sweep)
printf '%s\n' "$out" | jq -e '.receipts == ["old-office"] and .handoffs == ["H-1-aaaa"] and (.mailbox | length) == 1' >/dev/null

# Receipt: expired, unverified, original preserved, other receipts untouched.
r=$d/state/continuity/reconciliation-old-office.json
jq -e '.state == "expired" and .expired_unverified == true and .expiry_reason == "ttl_elapsed_without_renewal"' "$r" >/dev/null
jq -e '.previous_agent == "old-old-office"' "$r" >/dev/null
orig=$(jq -r '.original_preserved' "$r")
test -s "$d/state/$orig"
jq -e '.state == "awaiting_reconciliation"' "$d/state/$orig" >/dev/null
jq -e '.state == "awaiting_reconciliation"' "$d/state/continuity/reconciliation-fresh-office.json" >/dev/null
jq -e '.state == "awaiting_reconciliation"' "$d/state/continuity/reconciliation-borderline.json" >/dev/null
jq -e '.state == "preparing"' "$d/state/continuity/reconciliation-mid.json" >/dev/null
jq -e '.state == "awaiting_reconciliation"' "$d/state/continuity/reconciliation-backup.json.bak20260804" >/dev/null

# The expired receipt is no longer injected into prompts; a live one is, with its expiry.
test -z "$(/bin/sh "$d/town/government/terminal-continuity.sh" instruction old-office)"
live=$(/bin/sh "$d/town/government/terminal-continuity.sh" instruction fresh-office)
printf '%s\n' "$live" | grep -q 'MANDATORY RECOVERY'
printf '%s\n' "$live" | grep -q 'EXPIRES at 2026-11-19T01:00:00Z'
printf '%s\n' "$live" | grep -q 'obligation-expiry.py close receipt fresh-office'

# Handoffs: only the old open one expired; the queue no longer lists it.
grep -q '^status: expired$' "$d/town/records/handoffs/H-1-aaaa.txt"
grep -q 'expired unverified' "$d/town/records/handoffs/H-1-aaaa.txt"
grep -q '^status: open$' "$d/town/records/handoffs/H-2-bbbb.txt"
grep -q '^status: done$' "$d/town/records/handoffs/H-3-cccc.txt"
test "$(python3 "$d/town/government/obligation-expiry.py" queue list-open "$d/town" | cut -f2)" = H-2-bbbb

# Mailbox: stale report archived (not deleted), new and undated-fresh stay.
test ! -e "$inbox/20261102T202742Z-executive-old.md"
test -s "$d/state/oversight/judiciary-mailbox/expired/20261102T202742Z-executive-old.md"
test -s "$inbox/20261116T090000Z-executive-new.md"
test -s "$inbox/undated.md"

# Ledger and report.
test "$(wc -l < "$d/state/obligations/ledger.jsonl")" -eq 3
$tool report | jq -e '.expired_total == {"receipt":1,"handoff":1,"mailbox":1} and (.live.receipts|length) == 2 and (.live.handoffs|length) == 1 and .live.mailbox == 2' >/dev/null

# A second sweep is idempotent.
$tool sweep | jq -e '.receipts == [] and .handoffs == [] and .mailbox == []' >/dev/null

# Renewal needs a reason and restarts the clock; the receipt then survives 72h more.
if $tool renew receipt borderline --reason '' 2>/dev/null; then echo 'empty reason accepted' >&2; exit 1; fi
$tool renew receipt borderline --reason 'still reconciling the Git side'
jq -e '.renewals == 1 and .renewal_reason == "still reconciling the Git side"' "$d/state/continuity/reconciliation-borderline.json" >/dev/null
later=$((now + 3*3600 + 10))   # would have expired at 72h without the renewal
VICHE_OBLIGATION_NOW=$later $tool sweep | jq -e '.receipts == []' >/dev/null
$tool renew handoff H-2-bbbb --reason 'waiting on a CI result'
grep -q '^renewed: ' "$d/town/records/handoffs/H-2-bbbb.txt"
if $tool renew receipt old-office --reason x 2>/dev/null; then echo 'renewed an expired receipt' >&2; exit 1; fi

# The owner can close its own receipt alone, without a verifier.
$tool close receipt fresh-office --evidence 'checked Git and board: nothing was lost'
jq -e '.state == "closed_by_owner" and .independently_verified == false and .closed_by == "fresh-office"' \
  "$d/state/continuity/reconciliation-fresh-office.json" >/dev/null
test -z "$(/bin/sh "$d/town/government/terminal-continuity.sh" instruction fresh-office)"
if $tool close receipt fresh-office --evidence x 2>/dev/null; then echo 'double close accepted' >&2; exit 1; fi

# Minute-precision timestamps (used by durable handoffs) must not silently escape expiry.
handoff H-4-minute 2026-11-08T16:02Z open
$tool sweep | jq -e '.handoffs == ["H-4-minute"]' >/dev/null
grep -q '^status: expired$' "$d/town/records/handoffs/H-4-minute.txt"
grep -q 'expired unverified' "$d/town/records/handoffs/H-4-minute.txt"

# The owner can close its own open handoff alone, without a verifier.
handoff H-5-owner 2026-11-16T10:00:00Z open
$tool close handoff H-5-owner --evidence 'checked durable board: nothing pending'
grep -q '^status: closed_by_owner$' "$d/town/records/handoffs/H-5-owner.txt"
grep -q '^closure-evidence: checked durable board: nothing pending$' "$d/town/records/handoffs/H-5-owner.txt"
grep -q '^independently-verified: false$' "$d/town/records/handoffs/H-5-owner.txt"
if $tool close handoff H-5-owner --evidence x 2>/dev/null; then echo 'double handoff close accepted' >&2; exit 1; fi

# TTL 0 disables expiry entirely.
receipt eternal 2026-01-01T00:00:00Z
VICHE_OBLIGATION_TTL_HOURS=0 $tool sweep | jq -e '.receipts == []' >/dev/null
jq -e '.state == "awaiting_reconciliation"' "$d/state/continuity/reconciliation-eternal.json" >/dev/null
# A shorter TTL is honoured.
VICHE_OBLIGATION_TTL_HOURS=24 $tool sweep | jq -e '.receipts == ["eternal"]' >/dev/null

echo 'obligation expiry smoke passed'
    )
    ;;

  research-frontier-status-smoke.sh)
    shift
    (
#!/bin/sh
# Never mistake missing data or an empty curator result for research completion.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
script=$repo/missions/soringp1/frontier-status.py
SORING_FRONTIER_STATE=$d/missing.json python3 "$script" |
  jq -e '.status=="unavailable" and (.action|contains("do not infer zero work"))' >/dev/null
printf 'not-json\n' > "$d/frontier.json"
SORING_FRONTIER_STATE=$d/frontier.json python3 "$script" |
  jq -e '.status=="unavailable"' >/dev/null
cat > "$d/frontier.json" <<'JSON'
{"version":1,"curator":{"exit_state":"clearexit","added":0,"last_finished_at":1000},
 "fronts":[
 {"id":"first","status":"investigated","finding_unverified":"No new theorem"},
 {"id":"second","status":"blocked","finding_unverified":"No final text; audit needed"}
 ]}
JSON
SORING_FRONTIER_STATE=$d/frontier.json python3 "$script" |
 jq -e '.status=="depleted_after_empty_curation" and .fronts_total==2
        and .counts.investigated==1 and .counts.blocked==1
        and .blocked_without_final_finding==["second"]
        and (.action|contains("NEW research directions"))' >/dev/null
python3 - "$d/frontier.json" <<'PY'
import json,sys
p=sys.argv[1]
d=json.load(open(p));d['fronts'].append({'id':'third','status':'ready'})
open(p,'w').write(json.dumps(d))
PY
SORING_FRONTIER_STATE=$d/frontier.json python3 "$script" |
 jq -e '.status=="fronts_claimed_or_ready_not_verified" and .counts.ready==1' >/dev/null
# This tool is a diagnostic, never an action or a researcher dispatcher.
grep -Fq 'MISSION READ-ONLY DIAGNOSTICS' "$repo/government/executive-cycle.sh"
echo 'Viche research frontier exhaustion diagnostic smoke passed'
    )
    ;;

  sample-metrics-smoke.sh)
    shift
    (
#!/bin/sh
# The sampler must produce exactly one TSV data row even when pgrep reports 0
# matches with exit status 1 (and when it is unavailable).
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/bin"
cat > "$scratch/bin/pgrep" <<'SH'
#!/bin/sh
printf '0\n'
exit 1
SH
chmod +x "$scratch/bin/pgrep"
PATH=$scratch/bin:$PATH
VICHE_TOWN_ROOT=$repo
export PATH VICHE_TOWN_ROOT
python3 "$repo/government/measurements.py" sample no-running-agents > "$scratch/sample"
awk -F '\t' '
    NR == 1 { if (NF != 15) exit 1 }
    NR == 2 { if (NF != 15 || $6 != "0") exit 1 }
    END { if (NR != 2) exit 1 }
' "$scratch/sample"

cat > "$scratch/bin/pgrep" <<'SH'
#!/bin/sh
exit 127
SH
chmod +x "$scratch/bin/pgrep"
python3 "$repo/government/measurements.py" sample pgrep-unavailable > "$scratch/sample"
awk -F '\t' '
    NR == 1 { if (NF != 15) exit 1 }
    NR == 2 { if (NF != 15 || $6 != "0") exit 1 }
    END { if (NR != 2) exit 1 }
' "$scratch/sample"
expected=$(VICHE_TOWN_ROOT="$repo" python3 "$repo/government/bills.py" list --json | jq length)
awk -F '\t' -v n="$expected" 'NR==2 {exit ($10!=n)}' "$scratch/sample"
echo 'Sampler empty-process checks and logical bill count passed'
    )
    ;;

  unknown-status-transient-smoke.sh)
    shift
    (
#!/bin/sh
# A transient Antonina "unknown" status sample must not abort the Executive
# cycle or mark the branch unhealthy; a persistent unknown still fails closed
# with an actionable message and performs no dispatch.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/bin" "$d/town/government" "$d/town/records/handoffs" \
  "$d/seats/branches/executive" "$d/state" "$d/mock"
printf 'c1a00001\tClerk\tintake\n' > "$d/town/government/seats.tsv"
printf 'Founder charter fixture\n' > "$d/charter"
cp "$repo/government/appointments.sh" "$repo/government/branch.sh" "$repo/government/executive-cycle.sh" \
  "$repo/government/office-continuity.sh" "$repo/government/obligation-expiry.py" \
  "$repo/government/predict-ledger.py" "$repo/government/board-query.py" \
  "$repo/government/git-workflow.py" "$repo/government/INSTITUTIONAL-MANUAL.md" "$repo/government/history.py" \
  "$d/town/government/"
mkdir -p "$d/town/missions/soringp1"
cp "$repo/missions/soringp1/frontier-status.py" "$d/town/missions/soringp1/frontier-status.py"
cp "$repo/missions/soringp1/mandate.md" "$d/town/missions/soringp1/mandate.md"
cp "$repo/missions/soringp1/status.manual.sh" "$d/town/missions/soringp1/status.sh"
git -C "$d/town" init -q
git -C "$d/town" -c user.name=test -c user.email=test@example.test commit --allow-empty -qm town
git -C "$d/town" update-ref refs/remotes/origin/main HEAD
git -C "$d/seats/branches/executive" init -q
git -C "$d/seats/branches/executive" -c user.name=test -c user.email=test@example.test \
  commit --allow-empty -qm baseline
mkdir -p "$d/state/appointments"
printf 'executive\tid-exec\n' > "$d/state/appointments/appointments.tsv"
printf '{"fronts":[],"curator":{"exit_state":"clearexit","added":0,"last_finished_at":1000}}\n' \
  > "$d/frontier.json"
cat > "$d/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
  "board list") echo '[{"number":"301","title":"SoringP1"}]' ;;
  "board show") echo '{"body":"x","messages":[]}' ;;
  "agent status")
    n=$(cat "$MOCK_ROOT/unknown_left" 2>/dev/null || echo 0)
    if [ "$n" -gt 0 ]; then
      printf '%s\n' $((n - 1)) > "$MOCK_ROOT/unknown_left"
      printf '{"state":"unknown","model":"m","variant":"low"}\n'
    else
      printf '{"state":"%s","model":"m","variant":"low"}\n' "$(cat "$MOCK_ROOT/mode")"
    fi ;;
  "agent run") printf 'run\n' >> "$MOCK_ROOT/runs" ;;
  *) echo "unexpected Antonina call: $*" >&2; exit 9 ;;
esac
MOCK
chmod +x "$d/bin/antonina"
export PATH="$d/bin:$PATH" MOCK_ROOT="$d/mock" VICHE_TOWN_ROOT="$d/town" \
  VICHE_SEATS_ROOT="$d/seats" VICHE_STATE_ROOT="$d/state" \
  VICHE_CONSTITUTION="$d/charter" SORING_FRONTIER_STATE="$d/frontier.json"
mode_executive() { printf '%s\n' "$1" > "$d/mock/mode"; }
unknown_samples() { printf '%s\n' "$1" > "$d/mock/unknown_left"; }
runs() { wc -l < "$d/mock/runs" 2>/dev/null || echo 0; }
touch "$d/state/inaugurated"
cycle=$d/town/government/executive-cycle.sh

# 1. One transient unknown sample: the cycle must still dispatch, not abort.
mode_executive idle
unknown_samples 1
/bin/sh "$cycle"
test "$(runs)" -eq 1

# 2. Persistent unknown: fail closed, no dispatch, actionable message.
unknown_samples 99
if /bin/sh "$cycle" 2>"$d/err"; then
  echo "persistent unknown must not be treated as healthy" >&2
  exit 1
fi
test "$(runs)" -eq 1
grep -Fq "re-probe" "$d/err"

# 3. Transient unknown in the supervisor: readiness must not be unhealthy.
unknown_samples 1
out=$(/bin/sh "$d/town/government/branch.sh" liveness executive 2>&1) || {
  echo "$out" >&2
  echo "transient unknown marked the executive branch unhealthy" >&2
  exit 1
}
jq -e '.readiness=="ready" and .cycle_accepted==true' \
  "$d/state/branches/executive.json" >/dev/null

# 4. Persistent unknown in the supervisor: still unhealthy and no dispatch.
before=$(runs)
unknown_samples 99
if /bin/sh "$d/town/government/branch.sh" liveness executive >/dev/null 2>&1; then
  echo "persistent unknown must surface as unhealthy" >&2
  exit 1
fi
test "$(runs)" -eq "$before"
jq -e '.readiness=="unhealthy"' "$d/state/branches/executive.json" >/dev/null
echo 'Transient-versus-persistent unknown-status smoke passed'
    )
    ;;
  boot-smoke.sh)
    shift
    (
#!/bin/sh
# Mock the Antonina CLI to test S6 bootstrap using only POSIX /bin/sh.
set -eu
root=$(git rev-parse --show-toplevel)
scratch=$(mktemp -d)
town=$scratch/town
# Every fixture boot runs in its own Linux session. GNU timeout may create
# additional process groups inside that session, so killing one group is not
# sufficient. Reap only these fixture descendants before deleting the scratch
# tree; never match production processes by command line or script name.
run_boot() {
    python3 - "$scratch/boot-sessions" "$town/constitution/boot.sh" <<'PYBOOT'
import pathlib, subprocess, sys
proc = subprocess.Popen(["/bin/sh", sys.argv[2], "--once"], start_new_session=True)
with pathlib.Path(sys.argv[1]).open("a") as f:
    f.write(str(proc.pid) + "\n")
sys.exit(proc.wait())
PYBOOT
}
cleanup() {
    if [ -f "$scratch/boot-sessions" ]; then
        python3 - "$scratch/boot-sessions" <<'PYREAP'
import os, pathlib, signal, subprocess, sys, time
sessions = {int(line) for line in pathlib.Path(sys.argv[1]).read_text().splitlines()}
def members():
    rows = subprocess.check_output(["ps", "-e", "-o", "pid=,sid=,stat="], text=True)
    for row in rows.splitlines():
        pid, sid, status = row.split(maxsplit=2)
        if int(sid) in sessions and not status.startswith("Z"):
            yield int(pid)
for sig in (None, signal.SIGTERM, signal.SIGKILL):
    deadline = time.monotonic() + 3
    while True:
        pids = list(members())
        if not pids:
            sys.exit(0)
        if sig is not None:
            for pid in pids:
                try:
                    if os.getsid(pid) in sessions:
                        os.kill(pid, sig)
                except ProcessLookupError:
                    pass
        if time.monotonic() >= deadline:
            break
        time.sleep(0.05)
raise SystemExit("bootstrap fixture descendants did not terminate")
PYREAP
    fi
    if [ -d "$scratch/seats" ]; then
        for dir in "$scratch"/seats/*; do
            if [ -f "$dir/.git" ] || [ -d "$dir/.git" ]; then
                git -C "$town" worktree remove --force "$dir" >/dev/null 2>&1 || :
            fi
        done
    fi
    rm -rf "$scratch"
}
trap 'cleanup' 0
mkdir -p "$scratch/bin" "$scratch/seats" "$scratch/state" "$scratch/mock"

# government/boot.sh now runs independent office tasks (including the Executive)
# off the sitting critical path via nonblocking_office (the parliament-liveness
# change). The executive-ran marker is therefore written asynchronously. Wait a
# bounded time for it before asserting; the exact line-count assertions below
# are unchanged, so a genuinely missing Executive still fails the test.
wait_executive_ran() {
    _want=$1
    _i=0
    while [ "$_i" -lt 30 ]; do
        if [ -f "$scratch/mock/executive-ran" ]; then
            _n=$(wc -l < "$scratch/mock/executive-ran")
            if [ "$_n" -ge "$_want" ]; then return 0; fi
        fi
        _i=$((_i + 1))
        sleep 1
    done
    return 0
}

# Run against a hermetic town copy. The live records/SUMMONED.txt must not change
# what a routine sitting does, so clear the summons in the copy.
git clone --quiet --no-hardlinks "$root" "$town"
# A worktree at a detached PR commit may clone its default main instead of HEAD.
# Test the exact checked-out source commit inside this disposable clone.
git -C "$town" switch -C main "$(git -C "$root" rev-parse HEAD)" >/dev/null
: > "$town/records/SUMMONED.txt"

# Boot smoke verifies the *transport* of a measurement into an independent
# detail artifact. The costly full-history compliance scan has its own hermetic
# tests (tests/suite-compliance-smoke.sh). Do not make every boot test depend
# on production-sized Git history, process load, or the 60-second audit timeout.
cat > "$town/government/suite-compliance-check.sh" <<'COMPLIANCE_FIXTURE'
#!/bin/sh
printf '%s\n' '{"status":"measured","per_change":[{"commit":"fixture","status":"compliant"}],"changes_reaching_main_red":[],"red_chronology_unresolved_changes":[]}'
COMPLIANCE_FIXTURE

cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
if [ "$1" = board ] && [ "$2" = list ]; then echo "[]"; exit 0; fi
[ "$1" = agent ] || exit 91
action=$2
shift 2
id= prompt=
while [ "$#" -gt 0 ]; do
    case "$1" in
        --id) id=$2; shift 2 ;;
        --cwd|--title) shift 2 ;;
        --prompt) prompt=$2; shift 2 ;;
        --prompt-file) prompt=$(cat "$2"); shift 2 ;;
        --json|--detach) shift ;;
        *) echo "Unexpected Antonina argument $1" >&2; exit 92 ;;
    esac
done
[ "$action" = new ] || [ -n "$id" ] || exit 93
case "$action" in
    status)
        [ -f "$MOCK_STATE/$id" ] || exit 3
        printf '%s\n' '{"state":"idle","model":null,"variant":"low"}'
        ;;
    new)
        n=0
        [ ! -f "$MOCK_STATE/created" ] || n=$(wc -l < "$MOCK_STATE/created")
        id="generated-$((n+1))"
        [ ! -f "$MOCK_STATE/$id" ] || exit 4
        touch "$MOCK_STATE/$id"
        printf '%s\n' "$id" >> "$MOCK_STATE/created"
        printf '%s\n' "$id"
        ;;
    run)
        [ -f "$MOCK_STATE/$id" ] || exit 5
        # Assert against the marker the cycle actually emits and the real
        # reporting-policy text, not retired wording.
        # Two producers legitimately wrap the charter differently: the boot
        # sitting uses AUTHORITATIVE, the cycle scripts use FOUNDER.
        case "$prompt" in
            *"=== AUTHORITATIVE CONSTITUTION ==="*|*"=== FOUNDER CONSTITUTION ==="*) : ;;
            *) exit 6 ;;
        esac
        # Every newly launched Town agent must receive the Founder reporting rule.
        case "$prompt" in *"Standing Founder operational instructions — reporting and evidence"*) :;; *) exit 95;; esac
        printf '%s\n' "$id" >> "$MOCK_STATE/ran"
        case "$prompt" in *"This is independent executive delivery"*) printf '%s\n' "$id" >> "$MOCK_STATE/executive-ran";; esac
        ;;
    *) exit 94 ;;
esac
MOCK
chmod +x "$scratch/bin/antonina"

MOCK_STATE=$scratch/mock
PATH=$scratch/bin:$PATH
mkdir -p "$scratch/cgroup"
printf "max\n" > "$scratch/cgroup/memory.max"
RESOURCE_SAFETY_CGROUP_DIR=$scratch/cgroup
VICHE_AUDIT_CHECKS=0
VICHE_AUDIT_SELECTION=0
VICHE_BOARD_TRAIL_CHECKS=0
# Act 18 §7 index refresh is separately tested and needs the live board; suppress
# its board scan in bootstrap smoke so the cycle stays hermetic and fast.
VICHE_BOARD_TRAIL_REFRESH=0
export RESOURCE_SAFETY_CGROUP_DIR VICHE_AUDIT_CHECKS VICHE_AUDIT_SELECTION VICHE_BOARD_TRAIL_CHECKS VICHE_BOARD_TRAIL_REFRESH
VICHE_TOWN_ROOT=$town
VICHE_SEATS_ROOT=$scratch/seats
VICHE_STATE_ROOT=$scratch/state
VICHE_SENTINEL_STATE=$scratch/sentinel
VICHE_TEST_NO_SYNC=1
VICHE_TOWNHALL_ID=999
export MOCK_STATE PATH VICHE_TOWN_ROOT VICHE_SEATS_ROOT
export VICHE_STATE_ROOT VICHE_SENTINEL_STATE VICHE_TEST_NO_SYNC VICHE_TOWNHALL_ID
# The independent budget recovery smoke covers actual checkpoint restoration
# and conservative dispatch blocking. Keep this mocked bootstrap fixture
# independent of the production-sized checkpoint and its fsync workload.
VICHE_BUDGET_STATE=$scratch/state/knowledge/budget
export VICHE_BUDGET_STATE


# Periodic broad audit is separately tested. Suppress its timer in bootstrap smoke.
mkdir -p "$scratch/state/oversight"
date +%s > "$scratch/state/oversight/last-audit-dispatch"
# The box-wide janitor inventory (find+du over /workspace, /home/lubko, ...) is
# likewise separately tested and is not part of boot reconciliation; suppress
# its timers so the smoke is hermetic w.r.t. the host's disk layout.
mkdir -p "$scratch/state/janitor"
date +%s > "$scratch/state/janitor/last-observe"
date +%s > "$scratch/state/janitor/last-inventory"
# Monitoring snapshots exist in a correctly initialized town. A missing
# snapshot is now an incident rather than evidence of a healthy bootstrap.
now=$(date +%s)
mkdir -p "$scratch/state/institutional-outcomes" "$scratch/state/institutional-cases" "$scratch/state/branches"
printf '{"observed_at":%s}\n' "$now" > "$scratch/state/institutional-outcomes/latest.json"
printf '{"observed_at":%s,"count":0}\n' "$now" > "$scratch/state/institutional-cases/index.json"
printf '{"observed_at":%s}\n' "$now" > "$scratch/state/branches/judiciary-measurements.json"
seat_count=$(wc -l < "$town/government/seats.tsv")
[ "$seat_count" -ge 1 ]
run_boot
# The first boot schedules offices and measurements independently. The shell
# can return before those children publish their observations, particularly
# on a shared CI runner. Wait for the actual evidence, not a fixed sleep.
# Keep the exact launch-count and schema assertions below.
python3 - "$scratch" "$((seat_count+2))" <<'PYWAITBOOT'
import json, pathlib, sys, time
root = pathlib.Path(sys.argv[1])
expected = int(sys.argv[2])
deadline = time.monotonic() + 30
def lines(path):
    try: return len(path.read_text().splitlines())
    except FileNotFoundError: return 0
def data(path):
    try: return json.loads(path.read_text())
    except (FileNotFoundError, json.JSONDecodeError): return {}
while True:
    created = lines(root / "mock/created")
    ran = lines(root / "mock/ran")
    health = data(root / "state/executive/economy/health.json")
    measurement = data(root / "state/branches/judiciary-measurements.json")
    if (created >= expected and ran >= expected
            and health.get("office") == "economy"
            and "suite_compliance" in measurement):
        break
    if time.monotonic() >= deadline:
        raise SystemExit(f"boot observation deadline: created={created}, ran={ran}, expected={expected}, economy={health.get('office')}, suite_compliance={'suite_compliance' in measurement}")
    time.sleep(.1)
PYWAITBOOT
[ "$(wc -l < "$scratch/mock/created")" -ge $((seat_count+2)) ]
# Act 24 is enacted, so boot also runs the Executive Innovation Office cycle,
# which legitimately dispatches once in addition to the seats.
# Act 29 is enacted as well, so boot also runs the Ministry of Economy cycle: one more
# dispatch, with its own Executive-office health record.
[ "$(wc -l < "$scratch/mock/ran")" -eq $((seat_count+2)) ]
jq -e '.office == "economy" and .executive_office == true and .voting_seat == false' \
  "$scratch/state/executive/economy/health.json" >/dev/null
python3 - "$scratch/state/branches/judiciary-measurements.json" "$scratch/state/branches" <<'PY'
import gzip, hashlib, json, pathlib, sys
report=json.loads(pathlib.Path(sys.argv[1]).read_text())
block=report['suite_compliance']
assert 'per_change' not in block
# A missing detail record is a clean unreadable signal, never a crash.
# (Suite-compliance timeouts and check errors report this shape; the
# KeyError this used to raise hid the real cause behind a traceback.)
if block.get('details_ref') is None:
    assert block.get('status')=='unreadable', block
    assert block.get('reason'), block
    assert isinstance(block.get('wall_seconds'),(int,float)), block
else:
    detail=pathlib.Path(block['details_ref'])
    assert detail.is_file() and str(detail).startswith(sys.argv[2])
    blob=detail.read_bytes()
    assert hashlib.sha256(blob).hexdigest()==block['details_sha256']
    assert block.get('details_encoding')=='gzip'
    raw=gzip.decompress(blob)
    assert hashlib.sha256(raw).hexdigest()==block['details_content_sha256']
    detail_data=json.loads(raw)
    assert len(detail_data['per_change'])==block['per_change_count']
    assert len(detail_data['changes_reaching_main_red'])==block['red_change_count']
PY
run_boot
[ "$(wc -l < "$scratch/mock/created")" -ge $((seat_count+2)) ]
centre=$(awk -F '\t' '$1=="innovation-centre" {print $2}' "$scratch/state/appointments/appointments.tsv")
[ -n "$centre" ] && [ -f "$scratch/mock/$centre" ]
[ "$(wc -l < "$scratch/mock/ran")" -ge $((seat_count+2)) ]
wait_executive_ran 1
[ "$(wc -l < "$scratch/mock/executive-ran")" -eq 1 ]
# A summons wakes legislative seats and must NOT suppress the independent Executive.
summoned=$(sed -n '2p' "$town/government/seats.tsv" | cut -f1)
printf '%s\n' "$summoned" > "$town/records/SUMMONED.txt"
run_boot
[ "$(wc -l < "$scratch/mock/created")" -ge $((seat_count+2)) ]
[ "$(wc -l < "$scratch/mock/ran")" -ge $((seat_count+3)) ]
wait_executive_ran 2
[ "$(wc -l < "$scratch/mock/executive-ran")" -eq 2 ]
# A stray ballot checkout must not strand the government. Preserve its commit
# and recover even if fetching origin also fails transiently.
git -C "$town" switch -q -c ballot/bootstrap-smoke-drift
printf 'saved vote\n' > "$town/ballot-drift-sentinel"
git -C "$town" add ballot-drift-sentinel
git -C "$town" -c user.name='Bootstrap Smoke' -c user.email='bootstrap@example.invalid' commit -qm 'Test: preserved ballot on stray branch'
ballot_head=$(git -C "$town" rev-parse HEAD)
origin_url=$(git -C "$town" remote get-url origin)
git -C "$town" remote set-url origin "$scratch/unavailable-origin"
VICHE_TEST_NO_SYNC=0 run_boot
[ "$(git -C "$town" branch --show-current)" = main ]
[ "$(git -C "$town" rev-parse refs/heads/ballot/bootstrap-smoke-drift)" = "$ballot_head" ]
[ ! -e "$town/ballot-drift-sentinel" ]
git -C "$town" remote set-url origin "$origin_url"
printf 'Viche: bootstrap recovered main from ballot drift without discarding the vote, despite origin outage\n'
printf 'Viche: %s seats initialized, charter injected, routine cycle runs Clerk+executive, while a parliamentary summons has precedence\n' "$seat_count"
    )
    ;;
  resource-safety-smoke.sh)
    shift
    (
#!/bin/sh
# Resource-safety guard regression: defers a fresh seat when cgroup headroom is
# below the floor, passes when headroom is adequate, treats "max" (no limit) and
# unreadable cgroup as no-constraint (fail open), and logs every deferral.
# Headroom is measured against UNRECLAIMABLE memory (anon+slab+kernel_stack+sock),
# not memory.current (which includes reclaimable page cache). POSIX /bin/sh only.
# Mocks the cgroup; never touches the live cgroup.
set -eu
root=$(git rev-parse --show-toplevel)
d=$(mktemp -d)
trap 'rm -rf "$d"' 0
town=$d/town
state=$d/state
cgroup=$d/cgroup
mkdir -p "$town/government" "$state" "$cgroup"
cp "$root/government/sitting.sh" "$town/government/sitting.sh"
cp "$root/government/seats.tsv" "$town/government/seats.tsv"
# sitting.sh requires the Founder reporting policy; stage it or the integration
# step fails with "mandatory Founder agent policy missing".
cp "$root/government/INSTITUTIONAL-MANUAL.md" "$root/government/history.py" "$town/government/"
# Disk admission uses the Economy instrument's existing disk policy.
cp "$root/government/economy.py" "$town/government/economy.py"

export VICHE_TOWN_ROOT=$town
export VICHE_STATE_ROOT=$state
export RESOURCE_SAFETY_CGROUP_DIR=$cgroup
# Deterministic disk readings: ample by default; section 8 lowers the override.
cat > "$d/fs-ok.json" <<'JSON'
{"state": {"total": 107374182400, "used": 75161927680, "avail": 32212254720, "files": 1000, "ffree": 900}}
JSON
export VICHE_ECONOMY_FS_OVERRIDE=$d/fs-ok.json

# set_cgroup MAX_BYTES ANON_BYTES: writes memory.max and a memory.stat whose
# unreclaimable total (anon) yields headroom = MAX - ANON.
set_cgroup() {
    printf '%s\n' "$1" > "$cgroup/memory.max"
    printf 'anon %s\nslab 0\nkernel_stack 0\nsock 0\nfile 0\n' "$2" > "$cgroup/memory.stat"
    # memory.current is present (realistic) but is NOT the headroom basis.
    printf '%s\n' "$2" > "$cgroup/memory.current"
}
MAX=8589934592

# 1. Adequate headroom (2 GiB) -> convene (exit 0), no deferral logged.
set_cgroup "$MAX" 6442450944            # headroom 2 GiB
/bin/sh "$town/government/sitting.sh" resource-check c1a00003
[ ! -f "$state/resource-safety/deferrals.log" ]

# 1b. Large reclaimable page cache does NOT defer (the bug being fixed).
printf 'anon 1073741824\nslab 0\nkernel_stack 0\nsock 0\nfile 6442450944\n' > "$cgroup/memory.stat"
printf '7516192768\n' > "$cgroup/memory.current"   # current shows only ~1 GiB free
/bin/sh "$town/government/sitting.sh" resource-check c1a00003   # must PASS (7 GiB unreclaimable-free)
[ ! -f "$state/resource-safety/deferrals.log" ]

# 2. Unreclaimable headroom below floor (1.5 GiB) -> defer (exit 1), low logged.
set_cgroup "$MAX" 6979321856            # headroom 1.5 GiB
if /bin/sh "$town/government/sitting.sh" resource-check c1a00003; then
    echo "Viche: FAIL - low headroom did not defer" >&2; exit 1
fi
[ -f "$state/resource-safety/deferrals.log" ]
grep -q 'seat=c1a00003' "$state/resource-safety/deferrals.log"
grep -q 'level=low' "$state/resource-safety/deferrals.log"

# 3. Headroom below critical (0.5 GiB) -> defer (exit 1), critical logged.
set_cgroup "$MAX" 8053063680            # headroom 0.5 GiB
if /bin/sh "$town/government/sitting.sh" resource-check c1a00003; then
    echo "Viche: FAIL - critical headroom did not defer" >&2; exit 1
fi
grep -q 'level=critical' "$state/resource-safety/deferrals.log"

# 4. No cgroup limit (memory.max = max) -> convene (exit 0), no new deferral.
before=$(wc -l < "$state/resource-safety/deferrals.log")
printf 'max\n' > "$cgroup/memory.max"
/bin/sh "$town/government/sitting.sh" resource-check c1a00003
[ "$(wc -l < "$state/resource-safety/deferrals.log")" -eq "$before" ]

# 5. Unreadable cgroup -> fail open (exit 0), no deferral.
rm -f "$cgroup/memory.max" "$cgroup/memory.current" "$cgroup/memory.stat"
/bin/sh "$town/government/sitting.sh" resource-check c1a00003
[ "$(wc -l < "$state/resource-safety/deferrals.log")" -eq "$before" ]

# 6. sitting.sh invokes the guard and defers on low headroom (integration).
# Under the real constitutional boot an appointed agent exists. Model that
# benign idle managed agent here so this test measures resource safety only.
mkdir -p "$d/bin"
cat > "$town/government/appointments.sh" <<'APPOINTMENT'
#!/bin/sh
printf 'fixture-agent\n'
APPOINTMENT
cat > "$d/bin/antonina" <<'ANTONINA'
#!/bin/sh
[ "$1" = agent ] && [ "$2" = status ] || exit 1
printf '{"state":"idle"}\n'
ANTONINA
chmod +x "$d/bin/antonina" "$town/government/appointments.sh"
PATH="$d/bin:$PATH"; export PATH
set_cgroup "$MAX" 6979321856            # headroom 1.5 GiB
if /bin/sh "$town/government/sitting.sh" c1a00003 >/dev/null 2>&1; then
    echo "Viche: FAIL - sitting.sh did not defer on low headroom" >&2; exit 1
fi
# 7. sitting.sh convenes (exit 0) when headroom is adequate.
set_cgroup "$MAX" 6442450944            # headroom 2 GiB
/bin/sh "$town/government/sitting.sh" c1a00003 >/dev/null 2>&1

# 8. Disk admission: a fresh seat is gated on measured headroom under the
#    Economy disk policy. Low headroom defers and is recorded; ample passes.
before=$(wc -l < "$state/resource-safety/deferrals.log")
cat > "$d/fs-low.json" <<'JSON'
{"state": {"total": 107374182400, "used": 105226698752, "avail": 2147483648, "files": 1000, "ffree": 900}}
JSON
if VICHE_ECONOMY_FS_OVERRIDE=$d/fs-low.json /bin/sh "$town/government/sitting.sh" resource-check c1a00003; then
    echo "Viche: FAIL - low disk headroom did not defer" >&2; exit 1
fi
[ "$(wc -l < "$state/resource-safety/deferrals.log")" -gt "$before" ]
grep -q 'level=disk' "$state/resource-safety/deferrals.log"
VICHE_ECONOMY_FS_OVERRIDE=$d/fs-ok.json /bin/sh "$town/government/sitting.sh" resource-check c1a00003
[ "$(wc -l < "$state/resource-safety/deferrals.log")" -eq "$((before + 1))" ]

printf 'Viche: resource-safety guard defers below floor, passes when adequate, fails open on unreadable cgroup, gates disk headroom, and sitting.sh enforces it\n'
    )
    ;;
# Former suite: tests/cases-governance.sh

  appointment-recovery-integration-smoke.sh)
    shift
    (
#!/bin/sh
# End-to-end Act 19 recovery through actual appointment and supervisor scripts.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/bin" "$d/town/government" "$d/seats/branches/executive" "$d/seats/c1a00001" "$d/state" "$d/mock"
printf 'c1a00001\tClerk\tintake\n' > "$d/town/government/seats.tsv"
cp "$repo/government/appointments.sh" "$repo/government/branch.sh" \
  "$repo/government/executive-cycle.sh" "$repo/government/office-continuity.sh" \
  "$repo/government/predict-ledger.py" \
  "$repo/government/git-workflow.py" "$repo/government/board-query.py" \
  "$repo/government/INSTITUTIONAL-MANUAL.md" "$repo/government/history.py" \
  "$d/town/government/"
git -C "$d/seats/branches/executive" init -q
git -C "$d/seats/branches/executive" -c user.name=test -c user.email=test@example.test commit --allow-empty -qm baseline
git -C "$d/seats/c1a00001" init -q
git -C "$d/seats/c1a00001" -c user.name=test -c user.email=test@example.test commit --allow-empty -qm clerk
cat > "$d/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
  'agent status')
    id=$4
    [ -s "$MOCK_ROOT/$id.json" ] || exit 3
    cat "$MOCK_ROOT/$id.json" ;;
  'agent new')
    n=0; [ ! -s "$MOCK_ROOT/next" ] || n=$(cat "$MOCK_ROOT/next")
    n=$((n+1)); printf '%s\n' "$n" > "$MOCK_ROOT/next"
    id="id-$n"
    printf '{"state":"idle","model":null,"variant":null}\n' > "$MOCK_ROOT/$id.json"
    printf '%s\n' "$id" ;;
  'agent log')
    # Oscillating agent may have restarted running after its terminal event
    # but before the threshold reset; quiesce it before replacing.
    id=$4
    if [ "${MOCK_REVIVE_ON_LOG:-}" = "$id" ] && [ -s "$MOCK_ROOT/$id.json" ] &&
       [ "$(jq -r .state "$MOCK_ROOT/$id.json")" = failed ]; then
      jq '.state="running"' "$MOCK_ROOT/$id.json" > "$MOCK_ROOT/$id.next"
      mv "$MOCK_ROOT/$id.next" "$MOCK_ROOT/$id.json"
    fi
    printf 'captured log\n' ;;
  'agent stop')
    id=$4
    printf '%s\n' "$id" >> "$MOCK_ROOT/stops"
    if [ "${MOCK_STOP_FAIL:-}" = yes ]; then exit 3; fi
    jq '.state="stopped"' "$MOCK_ROOT/$id.json" > "$MOCK_ROOT/$id.next"
    mv "$MOCK_ROOT/$id.next" "$MOCK_ROOT/$id.json" ;;
  'agent run')
    printf 'run\n' >> "$MOCK_ROOT/runs"
    # The prompt travels in a private file, not in argv; record its bytes.
    pfile= prev=
    for arg in "$@"; do
      [ "$prev" != '--prompt-file' ] || pfile=$arg
      prev=$arg
    done
    [ -n "$pfile" ] && [ -f "$pfile" ] || { echo 'missing --prompt-file' >&2; exit 7; }
    cat "$pfile" >> "$MOCK_ROOT/run-args" ;;
  # An empty board: the ordinary eligible-issue inventory now always runs
  # beside open handoffs (Founder directive 2026-11-16).
  'board list') printf '[]\n' ;;
  'board show') printf '{"body":"","messages":[]}\n' ;;
  *) echo "unexpected Antonina call: $*" >&2; exit 9 ;;
esac
MOCK
chmod +x "$d/bin/antonina"
export PATH="$d/bin:$PATH" MOCK_ROOT="$d/mock" VICHE_TOWN_ROOT="$d/town" \
  VICHE_SEATS_ROOT="$d/seats" VICHE_STATE_ROOT="$d/state" VICHE_BRANCH_NOW=2000000000
set_status() {
  printf '{"state":"%s","model":null,"variant":"arbitrary-antonina-variant","finished_at":"%s","invocation_id":"%s","backend_error":{"classification":"%s","transient":%s,"automatic_retry_safe":%s}}\n' \
    "$1" "$2" "$3" "$4" "$5" "$6" > "$MOCK_ROOT/$7.json"
}
office=executive
ledger=$VICHE_STATE_ROOT/liveness/failures/events.tsv
registry=$VICHE_STATE_ROOT/appointments/appointments.tsv
base=$(date +%s)
run_branch() { /bin/sh "$VICHE_TOWN_ROOT/government/branch.sh" bootstrap "$office"; }

# Real Antonina finished_at is a decimal UNIX second, not always an integer.
# This must be accepted and counted with an exact distinct invocation identity.
. "$repo/government/office-continuity.sh"
mkdir -p "$d/fractional"
oc_record_failure "$d/fractional" executive fixture-frac-id run-frac \
  upstream_endpoint_unavailable "$base.125" yes "$base" "$d/seats/branches/executive" ||
  { echo 'Act19 lost a legitimate fractional finished_at failure' >&2; exit 1; }
test -s "$d/fractional/failures/events.tsv"

# Failures are actually discovered by branch-bootstrap before the next ensure.
# Re-polling one failed invocation is idempotent; three identities across the
# original and replacement IDs trigger precisely one threshold reset.
mkdir -p "$VICHE_STATE_ROOT/appointments"
mkdir -p "$VICHE_SEATS_ROOT/branches/executive"
printf 'executive\texecutive-agent\n' > "$VICHE_STATE_ROOT/appointments/appointments.tsv"
id=executive-agent
set_status idle 99 initial idle false true "$id"
run_branch
# An unreadable status query may be a transient transport failure. It is NOT
# evidence that the incumbent stopped; never spawn a duplicate live appointee.
mv "$MOCK_ROOT/$id.json" "$MOCK_ROOT/$id.saved"
if /bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" ensure executive >/dev/null 2>&1; then
  echo 'Unsafe duplicate appointment on unreadable old status' >&2; exit 1
fi
test "$(awk -F '\t' '$1=="executive" {print $2}' "$registry")" = "$id"
mv "$MOCK_ROOT/$id.saved" "$MOCK_ROOT/$id.json"
set_status failed "$base" run-1 upstream_endpoint_unavailable true true "$id"
run_branch
test "$(wc -l < "$ledger")" -eq 1
id2=$(/bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" resolve "$office")
test "$id2" = "$id"
set_status failed "$((base+1))" run-2 upstream_endpoint_unavailable true true "$id2"
run_branch
id3=$(/bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" resolve "$office")
test "$id3" = "$id2"
set_status failed "$((base+2))" run-3 upstream_endpoint_unavailable true true "$id3"
MOCK_REVIVE_ON_LOG=$id3 run_branch
test "$(grep -c -Fx "$id3" "$MOCK_ROOT/stops")" -eq 1 ||
  { echo 'Running appointee was not stopped exactly once before reset' >&2; exit 1; }
id4=$(/bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" resolve "$office")
test "$id4" != "$id3"
# A concurrent supervisor still holding the old agent identity must NOT
# replace the new appointment after another observer won the reset.
if /bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" replace executive "$id3" concurrency-test stale_supervisor 'stale contender' >/dev/null 2>&1; then
  echo 'Stale supervisor overwrote newly recovered appointment' >&2; exit 1
fi
test "$(/bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" resolve executive)" = "$id4"
# The third distinct failure causes ONE replacement, not two. An earlier
# implementation called appointments.sh replace twice inside one supervisor.
test "$(cat "$MOCK_ROOT/next")" -eq 1 || { echo 'Multiple replacements for one Act19 threshold event' >&2; exit 1; }
test "$(wc -l < "$VICHE_STATE_ROOT/liveness/recoveries.log")" -eq 1
test "$(wc -l < "$ledger")" -eq 3
jq -e --arg prior "$id3" '.caller=="branch-bootstrap" and .trigger=="act19_failure_threshold" and .expected_prior_id==$prior and .reason!=""' \
  "$VICHE_STATE_ROOT/appointments/replacement-provenance.jsonl" >/dev/null
# A failed stop may not begin reset cooldown or replace a live appointee.
oc_quiesce_for_reset_test_id=$id4
set_status running "$((base+5))" run-running idle false true "$oc_quiesce_for_reset_test_id"
. "$repo/government/office-continuity.sh"
if MOCK_STOP_FAIL=yes oc_quiesce_for_reset "$oc_quiesce_for_reset_test_id"; then
  echo 'Failed quiescence incorrectly reported success' >&2; exit 1
fi
test "$(/bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" resolve executive)" = "$id4"
test "$(jq -r .state "$MOCK_ROOT/$id4.json")" = running
# Stop directly to restore a benign terminal state for subsequent fixtures.
oc_quiesce_for_reset "$oc_quiesce_for_reset_test_id"
test "$(jq -r .state "$MOCK_ROOT/$id4.json")" = stopped
test "$(awk -F '\t' '$1=="executive" {n++} END {print n+0}' "$registry")" -eq 1

# latest durable handoff and dirty worktree survive replacement; no duplicate
# IDs are registered or multiple replacements occur for a single event.
printf 'uncommitted handoff\n' > "$VICHE_SEATS_ROOT/branches/executive/handoff.txt"
git -C "$VICHE_SEATS_ROOT/branches/executive" status --short > "$d/dirty.status"
grep -Fq 'handoff.txt' "$d/dirty.status"
test "$(awk -F '\t' '$1=="executive" {n++} END {print n+0}' "$registry")" -eq 1

# Permanent authorization failure is surfaced and not entered in transient
# history; unsafe automatic retry gets a fresh appointment without replay.
set_status failed 103 run-auth invalid_api_key false false "$id4"
before=$(wc -l < "$registry")
run_branch
test "$(wc -l < "$registry")" -eq "$before"
grep -Fq 'permanent_failure classification=invalid_api_key' "$VICHE_STATE_ROOT/liveness/permanent-incidents.log"

set_status failed 104 run-unsafe upstream_endpoint_unavailable true false "$id4"
run_branch
id5=$(/bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" resolve "$office")
test "$id5" = "$id4"
test "$(wc -l < "$registry")" -eq 1
test -s "$VICHE_STATE_ROOT/liveness/unsafe-holds/executive"
printf 'founder charter fixture\n' > "$d/charter"
touch "$VICHE_STATE_ROOT/inaugurated"
export VICHE_CONSTITUTION="$d/charter"
if /bin/sh "$VICHE_TOWN_ROOT/government/executive-cycle.sh"; then
  echo 'unsafe terminal event must hold redispatch' >&2; exit 1
fi
test ! -s "$MOCK_ROOT/runs"

# A safe-to-retry failure remains held below threshold, but after the lawful
# reset a clean session resumes from the actual durable open handoff.
mkdir -p "$d/safe/town/government" "$d/safe/town/records" \
  "$d/safe/seats/branches/executive" "$d/safe/state/appointments"
cp "$repo/government/appointments.sh" "$repo/government/executive-cycle.sh" \
  "$repo/government/obligation-expiry.py" \
  "$repo/government/predict-ledger.py" \
  "$repo/government/git-workflow.py" "$repo/government/board-query.py" \
  "$repo/government/INSTITUTIONAL-MANUAL.md" "$repo/government/history.py" \
  "$d/safe/town/government/"
printf 'c1a00001\tClerk\tintake\n' > "$d/safe/town/government/seats.tsv"
printf 'executive\tsafe-id\n' > "$d/safe/state/appointments/appointments.tsv"
printf '{"state":"idle","model":null,"variant":null}\n' > "$MOCK_ROOT/safe-id.json"
printf 'charter\n' > "$d/safe/charter"
safe_id=$(python3 "$d/safe/town/government/obligation-expiry.py" queue add "$d/safe/town" test evidence 'resume this latest safe handoff')
mkdir -p "$d/safe/state"
touch "$d/safe/state/inaugurated"
export VICHE_TOWN_ROOT="$d/safe/town" VICHE_SEATS_ROOT="$d/safe/seats" \
  VICHE_STATE_ROOT="$d/safe/state" VICHE_CONSTITUTION="$d/safe/charter"
: > "$MOCK_ROOT/runs"
/bin/sh "$VICHE_TOWN_ROOT/government/executive-cycle.sh"
test "$(wc -l < "$MOCK_ROOT/runs")" -eq 1
grep -Fq 'resume this latest safe handoff' "$MOCK_ROOT/run-args"
grep -Fq "$safe_id" "$MOCK_ROOT/run-args"

# A *distinct, retry-safe* terminal invocation must admit a NEW explicit
# managed prompt (never automatic replay of a retry-unsafe side effect).
# Without this, no second or third real failure can occur and Act19's
# three-event threshold is unreachable despite the synthetic counter tests.
set_status failed 105 safe-run-2 upstream_endpoint_unavailable true true safe-id
: > "$MOCK_ROOT/runs"
/bin/sh "$VICHE_TOWN_ROOT/government/executive-cycle.sh"
test "$(wc -l < "$MOCK_ROOT/runs")" -eq 1 ||
  { echo 'retry-safe terminal agent cannot execute a distinct new prompt' >&2; exit 1; }

# The actual Clerk gate/liveness path exercises the same real appointment record.
export VICHE_TOWN_ROOT="$d/town" VICHE_SEATS_ROOT="$d/seats" VICHE_STATE_ROOT="$d/state"
clerk=$(/bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" ensure c1a00001)
set_status failed 105 clerk-run upstream_endpoint_unavailable true true "$clerk"
# A proven retry-safe transient Clerk may receive a NEW instruction.
# This ensures real repeated failures are possible before the threshold.
 /bin/sh "$VICHE_TOWN_ROOT/government/branch.sh" parliament clerk --gate
/bin/sh "$VICHE_TOWN_ROOT/government/branch.sh" parliament clerk
clerk2=$(/bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" resolve c1a00001)
test "$clerk2" = "$clerk"
test -s "$VICHE_STATE_ROOT/liveness/failures/events.tsv"
# Retry-unsafe Clerk must not re-dispatch, even before threshold/reset.
set_status failed 106 clerk-unsafe upstream_endpoint_unavailable true false "$clerk"
if /bin/sh "$VICHE_TOWN_ROOT/government/branch.sh" parliament clerk --gate; then
  echo 'retry-unsafe Clerk passed sitting gate' >&2; exit 1
fi

# A non-Clerk parliamentary seat has the SAME per-office three-distinct
# event rule, with one reset, not three observations of one failed prompt.
printf 'c1a00007\tContinuity member\tLegality\n' >> "$d/town/government/seats.tsv"
mkdir -p "$d/seats/c1a00007"
git -C "$d/seats/c1a00007" init -q
git -C "$d/seats/c1a00007" -c user.name=test -c user.email=test@example.test commit --allow-empty -qm baseline
seat=$(/bin/sh "$d/town/government/appointments.sh" ensure c1a00007)
for n in 1 2 3; do
  set_status failed "$((base+n))" "seat-invocation-$n" upstream_endpoint_unavailable true true "$seat"
  /bin/sh "$d/town/government/branch.sh" parliament seat c1a00007
done
seat_after=$(/bin/sh "$d/town/government/appointments.sh" resolve c1a00007)
[ "$seat_after" != "$seat" ] || { echo 'Parliamentary seat did not reset on three distinct failures' >&2; exit 1; }
[ "$(awk -F '\t' '$1=="c1a00007"{n++} END{print n+0}' "$d/state/appointments/appointments.tsv")" -eq 1 ]
test "$(grep -c 'seat=c1a00007 session_reset=' "$d/state/liveness/recoveries.log")" -eq 1
jq -e --arg prior "$seat" '.caller=="seat-liveness" and .trigger=="act19_failure_threshold" and .expected_prior_id==$prior and .reason!=""' \
  "$d/state/appointments/replacement-provenance.jsonl" >/dev/null

# A stopped or killed seat invocation is still a terminal event and must enter
# the single-source ledger with the correct columns. This branch used to sit
# after a generic "not failed" exit, so it was unreachable dead code.
seat_rows=$(wc -l < "$d/state/liveness/failures/events.tsv")
set_status stopped "$((base+11))" "seat-stopped-1" "" false false "$seat_after"
/bin/sh "$d/town/government/branch.sh" parliament seat c1a00007
test "$(wc -l < "$d/state/liveness/failures/events.tsv")" -eq "$((seat_rows+1))" ||
  { echo 'stopped seat event was not recorded' >&2; exit 1; }
awk -F '\t' -v seat="$seat_after" '
  $2=="c1a00007" && $4=="seat-stopped-1" {
    if ($3!=seat) exit 1
    if ($8!="stopped") exit 1
    if ($9!="false") exit 1
    if ($10=="") exit 1
    if ($10 ~ /seats/) exit 1
    found=1
  } END {exit !found}' "$d/state/liveness/failures/events.tsv" ||
  { echo 'stopped seat ledger row has wrong columns' >&2; exit 1; }
# A stopped/killed seat is not 'failed', but it is a terminal event and must
# still enter the single-source ledger. The terminal handling therefore has to
# precede the non-failed early exit; otherwise this row never exists.
printf 'c1a00008\tContinuity member\tLegality\n' >> "$d/town/government/seats.tsv"
mkdir -p "$d/seats/c1a00008"
git -C "$d/seats/c1a00008" init -q
git -C "$d/seats/c1a00008" -c user.name=test -c user.email=test@example.test commit --allow-empty -qm baseline
seat3=$(/bin/sh "$d/town/government/appointments.sh" ensure c1a00008)
set_status killed 108 seat-killed-invocation "" false false "$seat3"
/bin/sh "$d/town/government/branch.sh" parliament seat c1a00008
awk -F '\t' -v id="$seat3" '$3==id && $8=="killed"' "$VICHE_STATE_ROOT/liveness/failures/events.tsv" |
  grep -q . || { echo 'stopped/killed seat event was not recorded in the ledger' >&2; exit 1; }
echo 'appointment recovery integration tests passed'
    )
    ;;
  appointments-smoke.sh)
    shift
    (
#!/bin/sh
# Regression: a legal seat survives deletion and terminal failure of its appointee.
set -eu
town=${1:-$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir -p "$tmp/bin" "$tmp/town/government" "$tmp/seats/a1" "$tmp/seats/branches/executive" "$tmp/state" "$tmp/mock"
printf 'a1\tClerk\tFounder intake\n' > "$tmp/town/government/seats.tsv"
cat > "$tmp/bin/antonina" <<'EOF'
#!/bin/sh
set -eu
if [ "$1" = agent ] && [ "$2" = new ]; then
  num=0; [ ! -f "$MOCK/counter" ] || num=$(cat "$MOCK/counter")
  num=$((num+1)); printf '%s\n' "$num" > "$MOCK/counter"
  id="fresh-$num"; printf idle > "$MOCK/$id"
  printf '%s\n' "$id"
elif [ "$1" = agent ] && [ "$2" = status ]; then
  id=$4
  [ -f "$MOCK/$id" ] || exit 1
  status=$(cat "$MOCK/$id")
  if [ "$status" = failed ]; then
    printf '{"state":"failed","finished_at":1792775220.5,"prompts":2,"backend_error":{"classification":"upstream_endpoint_unavailable","transient":true,"automatic_retry_safe":false}}\n'
  elif [ "$status" = failed-permanent ]; then
    printf '{"state":"failed","finished_at":1792775230.25,"prompts":3,"backend_error":{"classification":"invalid_api_key","transient":false,"automatic_retry_safe":false}}\n'
  elif [ "$status" = failed-restart ]; then
    printf '{"state":"failed","alive":false,"started_at":1999999990,"finished_at":2000000000.5,"last_error":"runner/model process disappeared without a captured exit status","backend_error":null,"exit_code":null,"exit_signal":null,"steers_pending":0,"next_steer":null}\n'
  elif [ "$status" = failed-restart-late ]; then
    printf '{"state":"failed","alive":false,"started_at":2000000001,"finished_at":2000000002,"last_error":"runner/model process disappeared without a captured exit status","backend_error":null,"exit_code":null,"exit_signal":null}\n'
  elif [ "$status" = failed-restart-with-error ]; then
    printf '{"state":"failed","alive":false,"started_at":1999999990,"finished_at":2000000000.5,"last_error":"runner/model process disappeared without a captured exit status","backend_error":{"classification":"invalid_api_key","transient":false},"exit_code":null,"exit_signal":null}\n'
  elif [ "$status" = failed-restart-with-steer ]; then
    printf '{"state":"failed","alive":false,"started_at":1999999990,"finished_at":2000000000.5,"last_error":"runner/model process disappeared without a captured exit status","backend_error":null,"exit_code":null,"exit_signal":null,"steers_pending":1}\n'
  else
    printf '{"state":"%s","model":null,"variant":"low"}\n' "$status"
  fi
else
  echo 'unexpected mocked command' >&2; exit 7
fi
EOF
chmod +x "$tmp/bin/antonina"
export MOCK=$tmp/mock
export VICHE_TOWN_ROOT=$tmp/town
export VICHE_SEATS_ROOT=$tmp/seats
export VICHE_STATE_ROOT=$tmp/state
PATH=$tmp/bin:$PATH; export PATH
# PID1 birth override is only honored inside test-only government fixtures.
VICHE_TEST_NO_SYNC=1 VICHE_TEST_PID1_BIRTH=2000000000
export VICHE_TEST_NO_SYNC VICHE_TEST_PID1_BIRTH
script=$town/government/appointments.sh
a=$(/bin/sh "$script" ensure a1)
[ "$a" = fresh-1 ] || exit 1
b=$(/bin/sh "$script" ensure a1)
[ "$a" = "$b" ] || exit 1
r=$(/bin/sh "$script" resolve a1)
[ "$r" = "$a" ] || exit 1
# A clean exit is reusable, not an unknown state or a failed appointment.
printf clearexit > "$MOCK/$a"
[ "$(/bin/sh "$script" ensure a1)" = "$a" ]
[ "$(/bin/sh "$script" resolve a1)" = "$a" ]
# A transient/unrecognized status ("unknown" while a session transitions) must
# not break identity resolution; otherwise one sample flaps oversight incidents
# and liveness/sitting callers. Mutations still require a terminal state.
printf unknown > "$MOCK/$a"
[ "$(/bin/sh "$script" resolve a1)" = "$a" ] || { echo 'resolve failed on transient unknown status' >&2; exit 1; }
printf clearexit > "$MOCK/$a"
test "$(cat "$MOCK/counter")" -eq 1
rm "$MOCK/$a"
if /bin/sh "$script" resolve a1 >/dev/null 2>&1; then echo 'resolve invented missing agent' >&2; exit 1; fi
if /bin/sh "$script" ensure a1 >/dev/null 2>&1; then echo 'unreadable agent was replaced' >&2; exit 1; fi
[ ! -d "$tmp/state/appointments/terminal-evidence/fresh-1" ]
[ "$(awk -F '\t' '$1=="a1"{print $2}' "$tmp/state/appointments/appointments.tsv")" = fresh-1 ]
# Even confirmed stopped stays assigned until explicit supervisor replacement.
printf stopped > "$MOCK/$a"
[ "$(/bin/sh "$script" ensure a1)" = fresh-1 ]
if VICHE_TEST_FAIL_REGISTRY_SWAP=yes /bin/sh "$script" replace a1 "$a" appointments-smoke fixture 'injected failed swap'; then
  echo 'injected registry swap unexpectedly succeeded' >&2; exit 1
fi
[ "$(/bin/sh "$script" resolve a1)" = "$a" ] || { echo 'failed swap changed incumbent' >&2; exit 1; }
intent=$(printf '%s\n' "$tmp"/state/appointments/replacement-intents/*.json)
[ -s "$intent" ] || { echo 'failed swap lost prepared intent' >&2; exit 1; }
jq -e --arg prior "$a" '.state=="prepared" and .caller=="appointments-smoke" and
  .trigger=="fixture" and .expected_prior_id==$prior and .proposed_successor=="fresh-2" and
  .reason=="injected failed swap" and .transaction!=""' "$intent" >/dev/null
test "$(cat "$MOCK/counter")" -eq 2
if /bin/sh "$script" replace a1 "$a" >/dev/null 2>&1; then echo 'replacement accepted missing context' >&2; exit 1; fi
c=$(/bin/sh "$script" replace a1 "$a" appointments-smoke fixture 'injected failed swap')
[ "$c" = fresh-2 ] || exit 1
[ "$(cat "$MOCK/counter")" -eq 2 ] || { echo 'retry created a duplicate replacement agent' >&2; exit 1; }
[ "$(/bin/sh "$script" resolve a1)" = "$c" ]
jq -e --arg prior "$a" --arg successor "$c" '.state=="committed" and
  .expected_prior_id==$prior and .successor==$successor and .transaction!=""' \
  "$tmp/state/appointments/replacement-provenance.jsonl" >/dev/null
jq -e '.state=="stopped" and .agent_id=="fresh-1"' \
  "$tmp/state/appointments/terminal-evidence/fresh-1/event.json" >/dev/null
printf failed > "$MOCK/$c"
[ "$(/bin/sh "$script" ensure a1)" = fresh-2 ]
x=$(/bin/sh "$script" replace a1 "$c" appointments-smoke fixture 'confirmed failed fixture agent')
[ "$x" = fresh-3 ] || exit 1
# Preserve the real failed status, no duplicate observation of this invocation.
jq -e '.state=="failed" and .agent_id=="fresh-2" and .office=="a1" and
       .finished_at==1792775220.5 and .prompts==2 and
       .failure_class=="upstream_endpoint_unavailable" and
       .transient==true and .automatic_retry_safe==false' \
  "$tmp/state/appointments/terminal-evidence/fresh-2/event.json" >/dev/null
[ -s "$tmp/state/appointments/terminal-evidence/fresh-2/status.json" ]
# The mock has no 'agent log'; this MUST be explicitly marked unavailable,
# not masquerade as a successfully captured log. Worktree is not Git either.
jq -e '.log_captured==false and .worktree_status_captured==false and
       .worktree_head_captured==false' \
  "$tmp/state/appointments/terminal-evidence/fresh-2/event.json" >/dev/null
[ "$(wc -l < "$tmp/state/appointments/terminal-events.jsonl")" -eq 2 ]
# Recovery after a crash between primary evidence publication and index append:
sed -i '/"agent_id":"fresh-2"/d' "$tmp/state/appointments/terminal-events.jsonl"
[ "$(wc -l < "$tmp/state/appointments/terminal-events.jsonl")" -eq 1 ]
/bin/sh "$town/government/appointments.sh" terminal-evidence a1 fresh-2 "$tmp/seats/a1" </dev/null
[ "$(wc -l < "$tmp/state/appointments/terminal-events.jsonl")" -eq 2 ]
[ "$(/bin/sh "$script" ensure a1)" = fresh-3 ]
[ "$(wc -l < "$tmp/state/appointments/terminal-events.jsonl")" -eq 2 ]
y=$(/bin/sh "$script" replace a1 "$x" appointments-smoke fixture 'confirmed failed fixture agent')
[ "$y" = fresh-4 ] || exit 1
e=$(/bin/sh "$script" ensure executive)
[ "$e" = fresh-5 ] || exit 1
# A confirmed nontransient terminal failure must retain false, not be erased
# into null by jq's alternative operator (false // null is null).
printf failed-permanent > "$MOCK/$e"
[ "$(/bin/sh "$script" ensure executive)" = "$e" ]
f=$(/bin/sh "$script" replace executive "$e" appointments-smoke fixture 'permanent failure fixture')
[ "$f" = fresh-6 ] || exit 1
jq -e '.state=="failed" and .failure_class=="invalid_api_key" and
        .transient==false and .automatic_retry_safe==false and
        .prompts==3 and .finished_at==1792775230.25' \
  "$tmp/state/appointments/terminal-evidence/fresh-5/event.json" >/dev/null
[ "$(wc -l < "$tmp/state/appointments/appointments.tsv")" -eq 2 ] || exit 1
# A verified container-restart orphan is a new independent appointment, NOT
# a first-failure Act19 transient reset or continuation of the previous prompt.
printf failed-restart > "$MOCK/$f"
g=$(/bin/sh "$script" ensure executive)
[ "$g" = fresh-7 ] || { echo 'Restart orphan did not renew' >&2; exit 1; }
jq -e '.state=="failed" and .agent_id=="fresh-6" and .failure_class==null' \
  "$tmp/state/appointments/terminal-evidence/fresh-6/event.json" >/dev/null
jq -e '.kind=="container_restart_orphan_new_appointment_no_prompt_replay" and
       .previous=="fresh-6" and .successor=="fresh-7"' \
  "$tmp/state/appointments/restart-renewals.jsonl" >/dev/null
[ "$(/bin/sh "$script" ensure executive)" = "$g" ]
[ "$(wc -l < "$tmp/state/appointments/restart-renewals.jsonl")" -eq 1 ]
jq -e '.caller=="appointments.ensure" and .trigger=="restart_orphan" and
       .expected_prior_id=="fresh-6" and .reason=="confirmed PID1 restart orphan; no prompt replay"' \
  "$tmp/state/appointments/replacement-provenance.jsonl" >/dev/null
# An unrelated failure that happened after this incarnation began must NOT
# be mistaken for an orphan, even if the error text was identical.
printf failed-restart-late > "$MOCK/$g"
[ "$(/bin/sh "$script" ensure executive)" = "$g" ]
h=$(/bin/sh "$script" replace executive "$g" appointments-smoke fixture 'late restart signature fixture')
[ "$h" = fresh-8 ]
# A backend error is not a missing-container-process error.
printf failed-restart-with-error > "$MOCK/$h"
[ "$(/bin/sh "$script" ensure executive)" = "$h" ]
i=$(/bin/sh "$script" replace executive "$h" appointments-smoke fixture 'backend error fixture')
[ "$i" = fresh-9 ]
# Pending steers require explicit review; do not discard their intent.
printf failed-restart-with-steer > "$MOCK/$i"
[ "$(/bin/sh "$script" ensure executive)" = "$i" ]
j=$(/bin/sh "$script" replace executive "$i" appointments-smoke fixture 'pending steer fixture')
[ "$j" = fresh-10 ]
# Even true container orphans may not bypass an explicit unsafe hold.
mkdir -p "$tmp/state/liveness/holds/executive"
hold_now=$(date +%s)
cat > "$tmp/state/liveness/holds/executive/h1.hold" <<EOF
office=executive
owner=executive
reason=unsafe
start=$hold_now
expiry=$((hold_now + 3600))
enforcement=appointments.sh
EOF
printf failed-restart > "$MOCK/$j"
[ "$(/bin/sh "$script" ensure executive)" = "$j" ]
[ "$(wc -l < "$tmp/state/appointments/restart-renewals.jsonl")" -eq 1 ]
# A post-registry provenance rename failure is a successful replacement with
# its prepared intent retained for reconciliation, never a failed retry signal.
printf stopped > "$MOCK/$y"
before=$(cat "$MOCK/counter")
recovered=$(VICHE_TEST_FAIL_PROVENANCE_RENAME=yes /bin/sh "$script" replace a1 "$y" appointments-smoke fixture 'provenance rename failure')
[ "$(/bin/sh "$script" resolve a1)" = "$recovered" ]
test "$(cat "$MOCK/counter")" -eq "$((before+1))"
prepared=$(printf '%s\n' "$tmp"/state/appointments/replacement-intents/*.json)
jq -e --arg prior "$y" --arg successor "$recovered" \
  '.state=="prepared" and .expected_prior_id==$prior and .proposed_successor==$successor and
   .caller=="appointments-smoke" and .reason=="provenance rename failure"' "$prepared" >/dev/null
[ "$(/bin/sh "$script" ensure a1)" = "$recovered" ]
test "$(cat "$MOCK/counter")" -eq "$((before+1))"
# No secret powers granted by supplying an unknown role key.
if /bin/sh "$script" ensure a2 >/dev/null 2>&1; then exit 1; fi
printf 'a1\tbad-1\na1\tbad-2\n' > "$tmp/state/appointments/appointments.tsv"
if /bin/sh "$script" ensure a1 >/dev/null 2>&1; then echo 'duplicate appointee accepted' >&2; exit 1; fi
echo 'appointment recovery tests passed'
    )
    ;;
  audit-correction-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic test of Act 17 (Audit Verdict Correction Act): superseding verdicts,
# the Git-anchored append-only corrections trail, corrected_finding visibility,
# finality (one correction per cycle, no bare re-flip) and honest procedural
# (not independent) second-pass labelling.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/bin" "$scratch/state/oversight/random/cases" \
    "$scratch/state/oversight/random/outcomes" "$scratch/town/records" \
    "$scratch/seats/branches/judiciary"
printf 'authoritative fixture\n' > "$scratch/charter"
: > "$scratch/town/records/SUMMONED.txt"
git -C "$scratch/town" init -q -b main
git -C "$scratch/town" -c user.name=Fixture -c user.email=fixture@example.invalid \
  commit --allow-empty -qm 'initial Git state: no effective corrections yet'
CASE=0123456789abcdef01
TOKEN=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
printf '{"case_id":"%s","population":"ignored_work","id":"301","at":2000000000}\n' \
    "$CASE" > "$scratch/state/oversight/random/cases/$CASE.json"
cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
"agent list")
    printf '{"agents":[{"id":"c1e00008"}],"unreadable":0}\n' ;;
"agent status")
    printf '{"state":"idle","model":"test-provider/example","variant":"low"}\n' ;;
*) echo "unexpected mock call: $*" >&2; exit 90 ;;
esac
MOCK
chmod +x "$scratch/bin/antonina"
PATH=$scratch/bin:$PATH
VICHE_STATE_ROOT=$scratch/state
VICHE_TOWN_ROOT=$scratch/town
VICHE_SEATS_ROOT=$scratch/seats
VICHE_CONSTITUTION=$scratch/charter
VICHE_OVERSIGHT_NOW=2000000000
VICHE_AUDIT_CYCLE_ID=$TOKEN
printf '%s\n' "$TOKEN" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000000\t%s\n' "$TOKEN" > "$scratch/state/oversight/audit-cycle-identities.tsv"
export PATH VICHE_STATE_ROOT VICHE_TOWN_ROOT VICHE_SEATS_ROOT VICHE_CONSTITUTION VICHE_OVERSIGHT_NOW VICHE_AUDIT_CYCLE_ID

trail="$scratch/town/records/oversight/corrections/$CASE.jsonl"
CTRL="$repo/government/audit-accountability.py"

# 1. Ordinary filing of a non-finding verdict (the prior lockout target).
python3 "$CTRL" report --case "$CASE" --verdict not_assigned \
    --evidence "board #301 original sample" >/dev/null

# 2. A correction of that non-finding is now permitted (Act 17 §2.1/§2.5).
python3 "$CTRL" report --case "$CASE" --verdict finding \
    --evidence "commit:deadbeef stronger replay" --correction \
    --cycle-id "$TOKEN" \
    --supersedes not_assigned --auditor c1e00008 --reason_code corrected_on_replay \
    --why_stronger "replayed the full sample with an independent evaluator" >/dev/null

# 3. Git-anchored authoritative trail exists and records the pending correction.
[ -s "$trail" ]
grep -q '"correction": true' "$trail"
grep -q '"confirmed": false' "$trail"
grep -q '"supersedes": "not_assigned"' "$trail"
grep -q '"phase": "correction_filed"' "$trail"
grep -q "\"cycle_id\": \"$TOKEN\"" "$trail"

# 4. Until the second procedural pass, the current verdict is unchanged and the
#    case is reported correction_pending (Act 17 §2.4).
python3 "$CTRL" check > "$scratch/check"
jq -e '[.signals[].type]|index("correction_pending")' "$scratch/check" >/dev/null
jq -e --arg c "$CASE" '.signals[]|select(.type=="correction_pending" and .case_id==$c)' \
    "$scratch/check" >/dev/null
# current verdict in the cache is still the prior one
jq -e --arg c "$CASE" '.verdict' "$scratch/state/oversight/random/outcomes/$CASE.json" >/dev/null
[ "$(jq -r .verdict "$scratch/state/oversight/random/outcomes/$CASE.json")" = not_assigned ]

# 5. Second procedural pass (same office/model — NOT independent) confirms it.
python3 "$CTRL" report --case "$CASE" --confirm --evidence "second procedural replay" >/dev/null
python3 "$CTRL" check > "$scratch/check"
jq -e --arg c "$CASE" '.signals[]|select(.type=="correction_not_effective" and .case_id==$c)' "$scratch/check" >/dev/null
# Only a committed Git version, not a writable state-dir cache or untracked
# file, makes that first confirmed correction legally effective.
git -C "$scratch/town" add records/oversight/corrections/"$CASE".jsonl
git -C "$scratch/town" -c user.name=Fixture -c user.email=fixture@example.invalid \
  commit -qm 'anchor first confirmed correction'
grep -q '"phase": "second_procedural_pass_not_independent"' "$trail"
grep -q '"confirmed": true' "$trail"
[ "$(jq -r .verdict "$scratch/state/oversight/random/outcomes/$CASE.json")" = finding ]
python3 "$CTRL" check > "$scratch/check"
if jq -e '[.signals[].type]|index("correction_pending")' "$scratch/check" >/dev/null; then
    echo "correction_pending cleared after confirmation" >&2; exit 1
fi

# 6. A finding may be corrected to a non-finding in a distinct dispatch cycle;
#    confirmation of that correction does not consume another slot.
TOKEN2=bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb
VICHE_AUDIT_CYCLE_ID=$TOKEN2
printf '%s\n' "$TOKEN2" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000001\t%s\n' "$TOKEN2" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
python3 "$CTRL" report --case "$CASE" --verdict not_assigned \
    --evidence "commit:cafebabe still stronger retraction" --correction \
    --cycle-id "$TOKEN2" \
    --supersedes finding --auditor c1e00008 --reason_code retracted_on_stronger_evidence \
    --why_stronger "new replay shows the original finding was a false positive" >/dev/null
python3 "$CTRL" report --case "$CASE" --confirm --evidence "procedural retraction replay" >/dev/null
# This uncommitted retraction is a false-positive corrected_finding signal
# unless check() derives its effective state from Git HEAD instead of cache.
python3 "$CTRL" check > "$scratch/check"
jq -e --arg c "$CASE" '.signals[]|select(.type=="correction_not_effective" and .case_id==$c)' "$scratch/check" >/dev/null
jq -e --arg c "$CASE" '.signals[]|select(.type=="unresolved_finding" and .case_id==$c)' "$scratch/check" >/dev/null
git -C "$scratch/town" add records/oversight/corrections/"$CASE".jsonl
git -C "$scratch/town" -c user.name=Fixture -c user.email=fixture@example.invalid \
  commit -qm 'anchor second confirmed correction'
python3 "$CTRL" check > "$scratch/check"
jq -e '[.signals[].type]|index("corrected_finding")' "$scratch/check" >/dev/null
if jq -e '[.signals[].type]|index("unresolved_finding")' "$scratch/check" >/dev/null; then
    echo "corrected finding must not raise unresolved_finding" >&2; exit 1
fi

# After a confirmed finding correction, ordinary verdict submission cannot
# bypass the correction evidence and cycle-token requirements.
if python3 "$CTRL" report --case "$CASE" --verdict finding \
    --evidence "ordinary overwrite" 2>/dev/null; then
    echo "ordinary report bypassed post-correction safeguards" >&2; exit 1
fi
if python3 "$CTRL" report --case "$CASE" --confirm --evidence "unbound confirmation" \
    --cycle-id "$TOKEN" 2>/dev/null; then
    echo "confirmation of non-pending correction accepted" >&2; exit 1
fi

# The other correction direction (not_assigned -> finding) clears the
# corrected_from_finding signal. Ordinary reports must still be blocked both
# during the pending correction and after its confirmation.
CASE_PENDING=121212121212121212
printf '{"case_id":"%s","population":"ignored_work","id":"311","at":2000000000}\n' \
    "$CASE_PENDING" > "$scratch/state/oversight/random/cases/$CASE_PENDING.json"
TOKEN_PENDING=12121212121212121212121212121212
VICHE_AUDIT_CYCLE_ID=$TOKEN_PENDING
printf '%s\n' "$TOKEN_PENDING" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000016\t%s\n' "$TOKEN_PENDING" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
python3 "$CTRL" report --case "$CASE_PENDING" --verdict not_assigned --evidence "initial" >/dev/null
python3 "$CTRL" report --case "$CASE_PENDING" --verdict finding --evidence "stronger" \
    --correction --cycle-id "$TOKEN_PENDING" --supersedes not_assigned --auditor c1e00008 \
    --reason_code corrected_to_finding --why_stronger "materially stronger evidence" >/dev/null
if python3 "$CTRL" report --case "$CASE_PENDING" --verdict not_assigned --evidence "pending overwrite" 2>/dev/null; then
    echo "ordinary verdict changed a pending correction" >&2; exit 1
fi
python3 "$CTRL" report --case "$CASE_PENDING" --confirm --evidence "confirmation" >/dev/null
if python3 "$CTRL" report --case "$CASE_PENDING" --verdict not_assigned --evidence "confirmed overwrite" 2>/dev/null; then
    echo "ordinary verdict changed a confirmed finding correction" >&2; exit 1
fi

# A non-finding-to-non-finding correction also establishes durable correction
# history and cannot be overwritten by ordinary reporting after confirmation.
CASE_NONFINDING=131313131313131313
printf '{"case_id":"%s","population":"ignored_work","id":"312","at":2000000000}\n' \
    "$CASE_NONFINDING" > "$scratch/state/oversight/random/cases/$CASE_NONFINDING.json"
TOKEN_NONFINDING=13131313131313131313131313131313
VICHE_AUDIT_CYCLE_ID=$TOKEN_NONFINDING
printf '%s\n' "$TOKEN_NONFINDING" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000017\t%s\n' "$TOKEN_NONFINDING" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
python3 "$CTRL" report --case "$CASE_NONFINDING" --verdict not_assigned --evidence "initial" >/dev/null
python3 "$CTRL" report --case "$CASE_NONFINDING" --verdict inconclusive --evidence "stronger" \
    --correction --cycle-id "$TOKEN_NONFINDING" --supersedes not_assigned --auditor c1e00008 \
    --reason_code correction_nonfinding --why_stronger "materially stronger evidence" >/dev/null
python3 "$CTRL" report --case "$CASE_NONFINDING" --confirm --evidence "confirmation" >/dev/null
if python3 "$CTRL" report --case "$CASE_NONFINDING" --verdict not_assigned --evidence "confirmed overwrite" 2>/dev/null; then
    echo "ordinary verdict changed a confirmed non-finding correction" >&2; exit 1
fi

orphan_case=969696969696969696
printf '{"case_id":"%s","population":"ignored_work","id":"310","at":2000000000}\n' \
    "$orphan_case" > "$scratch/state/oversight/random/cases/$orphan_case.json"
TOKEN18=cdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcd
VICHE_AUDIT_CYCLE_ID=$TOKEN18
printf '%s\n' "$TOKEN18" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000015\t%s\n' "$TOKEN18" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
python3 "$CTRL" report --case "$orphan_case" --verdict not_assigned --evidence "orphan prior" >/dev/null
python3 - "$scratch/state/oversight/random/outcomes/$orphan_case.json" <<'PY'
import json,sys
p=sys.argv[1]
data=json.load(open(p)); data.update(correction_pending=True, history=[{
 "correction":True,"confirmed":False,"verdict":"finding","supersedes":"not_assigned"}])
json.dump(data,open(p,"w"))
PY
if python3 "$CTRL" report --case "$orphan_case" --confirm --evidence "no trail row" 2>/dev/null; then
    echo "confirmation without authoritative correction entry accepted" >&2; exit 1
fi

# 7. Pending correction blocks a second same-cycle correction.
TOKEN3=cccccccccccccccccccccccccccccccc
VICHE_AUDIT_CYCLE_ID=$TOKEN3
printf '%s\n' "$TOKEN3" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000002\t%s\n' "$TOKEN3" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
python3 "$CTRL" report --case "$CASE" --verdict verified \
    --evidence "commit:feedface third look" --correction \
    --cycle-id "$TOKEN3" \
    --supersedes not_assigned --auditor c1e00008 --reason_code third \
    --why_stronger "yet another replay" >/dev/null
if python3 "$CTRL" report --case "$CASE" --verdict finding \
    --evidence "commit:feedface dup" --correction --supersedes not_assigned \
    --cycle-id "$TOKEN3" \
    --auditor c1e00008 --reason_code dup --why_stronger "again" 2>/dev/null; then
    echo "second concurrent pending correction must be refused" >&2; exit 1
fi
# 8. Guardrails: a correction missing why_stronger / reason_code / auditor /
#    supersedes, or citing the original evidence, is refused.
if python3 "$CTRL" report --case "$CASE" --verdict inconclusive \
    --evidence "commit:x1" --correction --supersedes verified \
    --cycle-id "$TOKEN3" \
    --auditor c1e00008 --reason_code no_why --why_stronger "" 2>/dev/null; then
    echo "empty why_stronger must be refused" >&2; exit 1
fi
if python3 "$CTRL" report --case "$CASE" --verdict inconclusive \
    --evidence "commit:x1" --correction --supersedes verified \
    --cycle-id "$TOKEN3" \
    --auditor c1e00008 --reason_code no_why --why_stronger "diff" 2>/dev/null; then
    echo "duplicate evidence must be refused" >&2; exit 1
fi
if python3 "$CTRL" report --case "$CASE" --verdict inconclusive \
    --evidence "board #301 original sample" --correction --supersedes verified \
    --cycle-id "$TOKEN3" \
    --auditor c1e00008 --reason_code orig --why_stronger "same ref" 2>/dev/null; then
    echo "original evidence reuse must be refused" >&2; exit 1
fi

# 9. verified_fixed still requires a previous finding (unchanged).
CASE2=fedcba9876543210fe
printf '{"case_id":"%s","population":"claimed_delivery","id":"218","at":2000000000}\n' \
    "$CASE2" > "$scratch/state/oversight/random/cases/$CASE2.json"
if python3 "$CTRL" report --case "$CASE2" --verdict verified_fixed \
    --evidence "commit:nope" 2>/dev/null; then
    echo "verified_fixed without a prior finding must be refused" >&2; exit 1
fi

# 11. The trail is append-only: the number of committed lines equals the number
#    of correction/confirmation filings (no overwrite).
n=$(wc -l < "$trail")
[ "$n" -ge 4 ]

# A separate case exercises current/stale/forged/missing tokens without being
# confounded by its verdict history.
CASE3=abcdefabcdefabcdef
printf '{"case_id":"%s","population":"ignored_work","id":"303","at":2000000000}\n' \
    "$CASE3" > "$scratch/state/oversight/random/cases/$CASE3.json"
TOKEN5=55555555555555555555555555555555
VICHE_AUDIT_CYCLE_ID=$TOKEN5
printf '%s\n' "$TOKEN5" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000003\t%s\n' "$TOKEN5" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
VICHE_AUDIT_CYCLE_ENFORCE=1
export VICHE_AUDIT_CYCLE_ID
export VICHE_AUDIT_CYCLE_ENFORCE
python3 "$CTRL" report --case "$CASE3" --verdict not_assigned --evidence "start #303" >/dev/null
for invalid in forged stale missing; do
    case $invalid in
        forged) token=dddddddddddddddddddddddddddddddd ;;
        stale) token=$TOKEN ;;
        missing) token= ;;
    esac
    if python3 "$CTRL" report --case "$CASE3" --verdict finding \
        --evidence "rejected $invalid" --correction --cycle-id "$token" \
        --supersedes not_assigned --auditor c1e00008 --reason_code invalid \
        --why_stronger "not accepted" 2>/dev/null; then
        echo "invalid or stale cycle token accepted: $invalid" >&2; exit 1
    fi
done
# A valid current dispatch token files and confirms a correction.
python3 "$CTRL" report --case "$CASE3" --verdict finding --evidence "new cycle" \
    --correction --cycle-id "$TOKEN5" --supersedes not_assigned --auditor c1e00008 \
    --reason_code new_cycle --why_stronger "new dispatch evidence" >/dev/null
python3 "$CTRL" report --case "$CASE3" --confirm --evidence "confirmation" >/dev/null
if python3 "$CTRL" report --case "$CASE3" --verdict finding --evidence "same cycle retry" \
    --correction --cycle-id "$TOKEN5" --supersedes finding --auditor c1e00008 \
    --reason_code retry --why_stronger "retry after confirmation" 2>/dev/null; then
    echo "same-cycle correction after confirmation must be refused" >&2; exit 1
fi
# After confirmation, the same identity remains spent; a fresh current token
# can be issued only for a separate dispatch.
TOKEN6=66666666666666666666666666666666
VICHE_AUDIT_CYCLE_ID=$TOKEN6
printf '%s\n' "$TOKEN6" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000004\t%s\n' "$TOKEN6" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
if python3 "$CTRL" report --case "$CASE3" --verdict finding --evidence "missing token" \
    --correction --supersedes inconclusive --auditor c1e00008 \
    --reason_code missing --why_stronger "missing" 2>/dev/null; then
    echo "missing cycle token must fail closed" >&2; exit 1
fi
CASE4=ababababababababab
printf '{"case_id":"%s","population":"ignored_work","id":"304","at":2000000000}\n' \
    "$CASE4" > "$scratch/state/oversight/random/cases/$CASE4.json"
TOKEN19=abababababababababababababababab
VICHE_AUDIT_CYCLE_ID=$TOKEN19
printf '%s\n' "$TOKEN19" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000011\t%s\n' "$TOKEN19" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
python3 "$CTRL" report --case "$CASE4" --verdict not_assigned --evidence "forged case original" >/dev/null

# Legacy correction history without cycle_id remains untouched/unclassified.
TOKEN11=bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbc
VICHE_AUDIT_CYCLE_ID=$TOKEN11
printf '%s\n' "$TOKEN11" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000008\t%s\n' "$TOKEN11" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
python3 "$CTRL" report --case "$CASE2" --verdict not_assigned --evidence "old original" >/dev/null
legacy_trail="$scratch/town/records/oversight/corrections/$CASE2.jsonl"
printf '{"case_id":"%s","correction":true,"confirmed":true}\n' "$CASE2" > "$legacy_trail"
cp "$legacy_trail" "$scratch/legacy-before"
TOKEN12=bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbd
VICHE_AUDIT_CYCLE_ID=$TOKEN12
printf '%s\n' "$TOKEN12" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000009\t%s\n' "$TOKEN12" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
if python3 "$CTRL" report --case "$CASE2" --verdict finding --evidence "fresh evidence" \
    --correction --cycle-id "$TOKEN12" --supersedes not_assigned --auditor c1e00008 \
    --reason_code legacy --why_stronger "fresh evidence" 2>/dev/null; then
    echo "legacy correction trail without cycle_id must fail closed" >&2; exit 1
fi
cmp "$scratch/legacy-before" "$legacy_trail"

# A legacy correction row is preserved, but its absent identity cannot be
# assigned a guessed cycle or used as a safe basis for a new correction.
legacy_case=989898989898989898
printf '{"case_id":"%s","population":"ignored_work","id":"308","at":2000000000}\n' \
    "$legacy_case" > "$scratch/state/oversight/random/cases/$legacy_case.json"
TOKEN15=eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee
VICHE_AUDIT_CYCLE_ID=$TOKEN15
printf '%s\n' "$TOKEN15" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000012\t%s\n' "$TOKEN15" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
python3 "$CTRL" report --case "$legacy_case" --verdict not_assigned --evidence "before old trail" >/dev/null
legacy_trail="$scratch/town/records/oversight/corrections/$legacy_case.jsonl"
printf '{"case_id":"%s","correction":true,"confirmed":true}\n' "$legacy_case" > "$legacy_trail"
cp "$legacy_trail" "$scratch/legacy-before"
TOKEN16=ffffffffffffffffffffffffffffffff
VICHE_AUDIT_CYCLE_ID=$TOKEN16
printf '%s\n' "$TOKEN16" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000013\t%s\n' "$TOKEN16" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
if python3 "$CTRL" report --case "$legacy_case" --verdict finding --evidence "new" \
    --correction --cycle-id "$TOKEN16" --supersedes not_assigned --auditor c1e00008 \
    --reason_code old_trail --why_stronger "new" 2>/dev/null; then
    echo "legacy authoritative correction without cycle_id must fail closed" >&2; exit 1
fi
cmp "$scratch/legacy-before" "$legacy_trail"

malformed_case=999999999999999999
printf '{"case_id":"%s","population":"ignored_work","id":"307","at":2000000000}\n' \
    "$malformed_case" > "$scratch/state/oversight/random/cases/$malformed_case.json"
TOKEN13=cccccccccccccccccccccccccccccccc
VICHE_AUDIT_CYCLE_ID=$TOKEN13
printf '%s\n' "$TOKEN13" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000010\t%s\n' "$TOKEN13" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
python3 "$CTRL" report --case "$malformed_case" --verdict not_assigned --evidence "prior" >/dev/null
malformed_trail="$scratch/town/records/oversight/corrections/$malformed_case.jsonl"
printf '{"case_id":"%s","correction":true,"confirmed":true}\nnot-json\n' \
    "$malformed_case" > "$malformed_trail"
TOKEN9=99999999999999999999999999999999
VICHE_AUDIT_CYCLE_ID=$TOKEN9
printf '%s\n' "$TOKEN9" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000000\t%s\n' "$TOKEN9" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
if python3 "$CTRL" report --case "$malformed_case" --verdict finding --evidence "new" \
    --correction --cycle-id "$TOKEN9" --supersedes not_assigned --auditor c1e00008 \
    --reason_code malformed --why_stronger "stronger" 2>/dev/null; then
    echo "malformed authoritative correction trail did not fail closed" >&2; exit 1
fi
[ "$(wc -l < "$malformed_trail")" -eq 2 ]

# A current-token file without the matching durable dispatch-ledger entry is
# forged and rejected; no environment variable alone creates a dispatch.
no_token_case=979797979797979797
printf '{"case_id":"%s","population":"ignored_work","id":"309","at":2000000000}\n' \
    "$no_token_case" > "$scratch/state/oversight/random/cases/$no_token_case.json"
TOKEN17=abababababababababababababababab
VICHE_AUDIT_CYCLE_ID=$TOKEN17
printf '%s\n' "$TOKEN17" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000014\t%s\n' "$TOKEN17" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
python3 "$CTRL" report --case "$no_token_case" --verdict not_assigned --evidence "no-token prior" >/dev/null
rm "$scratch/state/oversight/current-audit-cycle"
if python3 "$CTRL" report --case "$no_token_case" --verdict finding --evidence "no current dispatch" \
    --correction --cycle-id "$TOKEN17" --supersedes not_assigned --auditor c1e00008 \
    --reason_code no_current --why_stronger "should fail closed" 2>/dev/null; then
    echo "missing current dispatch token accepted" >&2; exit 1
fi
TOKEN10=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaab
VICHE_AUDIT_CYCLE_ID=$TOKEN10
printf '%s\n' "$TOKEN10" > "$scratch/state/oversight/current-audit-cycle"
if python3 "$CTRL" report --case "$CASE4" --verdict finding --evidence "forged dispatch" \
    --correction --cycle-id "$TOKEN10" --supersedes not_assigned --auditor c1e00008 \
    --reason_code forged --why_stronger "unsupported" 2>/dev/null; then
    echo "unledgered dispatch token accepted" >&2; exit 1
fi
# Two CLI submissions racing for the SAME case and cycle must not both
# pass the read/check/append gate. This is a real concurrent-process test.
RACE_CASE=454545454545454545
RACE_TOKEN=45454545454545454545454545454545
printf '{"case_id":"%s","population":"ignored_work","id":"301","at":2000000000}\n' \
  "$RACE_CASE" > "$scratch/state/oversight/random/cases/$RACE_CASE.json"
printf '%s\n' "$RACE_TOKEN" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000020\t%s\n' "$RACE_TOKEN" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
python3 "$CTRL" report --case "$RACE_CASE" --verdict not_assigned --evidence "baseline" >/dev/null
for contender in first second; do
 (
  set +e
  python3 "$CTRL" report --case "$RACE_CASE" --verdict finding \
    --evidence "strong-$contender" --correction --cycle-id "$RACE_TOKEN" \
    --supersedes not_assigned --auditor c1e00008 --reason_code parallel \
    --why_stronger "verified-new-$contender" > "$scratch/race-$contender.out" 2> "$scratch/race-$contender.err"
  echo "$?" > "$scratch/race-$contender.rc"
 ) &
done
wait
a=$(cat "$scratch/race-first.rc")
b=$(cat "$scratch/race-second.rc")
if ! { [ "$a" -eq 0 ] && [ "$b" -ne 0 ]; } &&
   ! { [ "$b" -eq 0 ] && [ "$a" -ne 0 ]; }; then
  echo "Concurrent same-cycle correction cap was bypassed: $a $b" >&2
  exit 1
fi
[ "$(wc -l < "$scratch/town/records/oversight/corrections/$RACE_CASE.jsonl")" -eq 1 ]
# Historical failure: a state cache advertises corrected_finding but its
# two correction rows were never Git anchored. Act17 §2.2 keeps the original
# finding operative. Do not create an imaginary independent confirmation.
UNANCHORED=787878787878787878
printf '{"case_id":"%s","population":"ignored_work","id":"999","at":2000000000}\n' \
  "$UNANCHORED" > "$scratch/state/oversight/random/cases/$UNANCHORED.json"
printf '{"case_id":"%s","verdict":"not_assigned","at":2000000000,"evidence_ref":"cached unanchored retraction","corrected_from_finding":true,"correction_pending":false,"history":[{"correction":true,"confirmed":true,"supersedes":"finding","verdict":"not_assigned"}]}\n' \
  "$UNANCHORED" > "$scratch/state/oversight/random/outcomes/$UNANCHORED.json"
python3 "$CTRL" check > "$scratch/check"
jq -e --arg c "$UNANCHORED" '.signals[]|select(.type=="correction_not_effective" and .case_id==$c)' "$scratch/check" >/dev/null
jq -e --arg c "$UNANCHORED" '.signals[]|select(.type=="unresolved_finding" and .case_id==$c)' "$scratch/check" >/dev/null
if jq -e --arg c "$UNANCHORED" '.signals[]|select(.type=="corrected_finding" and .case_id==$c)' "$scratch/check" >/dev/null; then
  echo 'Uncommitted cache falsely corrected an unresolved finding' >&2; exit 1
fi
# Exact historical failure pattern: original inconclusive -> (unanchored)
# finding -> (unanchored) not_assigned. Both invalid corrections cannot
# generate corrected_finding or turn the original inconclusive into finding.
TWO_STEP=898989898989898989
printf '{"case_id":"%s","population":"ignored_work","id":"998","at":2000000000}\n' \
 "$TWO_STEP" > "$scratch/state/oversight/random/cases/$TWO_STEP.json"
printf '{"case_id":"%s","verdict":"not_assigned","at":2000000000,"evidence_ref":"cached second retraction","corrected_from_finding":true,"history":[{"correction":true,"confirmed":true,"supersedes":"inconclusive","verdict":"finding"},{"correction":true,"confirmed":true,"supersedes":"finding","verdict":"not_assigned"}]}\n' \
 "$TWO_STEP" > "$scratch/state/oversight/random/outcomes/$TWO_STEP.json"
python3 "$CTRL" check > "$scratch/check"
jq -e --arg c "$TWO_STEP" '.signals[]|select(.type=="correction_not_effective" and .case_id==$c)' "$scratch/check" >/dev/null
if jq -e --arg c "$TWO_STEP" '.signals[]|select((.type=="corrected_finding" or .type=="unresolved_finding") and .case_id==$c)' "$scratch/check" >/dev/null; then
 echo 'Unanchored two-step history changed original inconclusive verdict' >&2;exit 1
fi
# Excess same-cycle correction after a legacy (cycle-unidentified)
# confirmation is refused fail-closed (Act 17 §2.6.1 finality). Mirrors the
# real pattern: two corrections tied to one frozen draw with no distinct
# documented cycle; later corrections must not be accepted on that chain.
CASE5=505050505050505050
printf '{"case_id":"%s","population":"ignored_work","id":"305","at":2000000000}\n' "$CASE5" \
    > "$scratch/state/oversight/random/cases/$CASE5.json"
TOKEN21=ecececececececececececececececec
VICHE_AUDIT_CYCLE_ID=$TOKEN21
printf '%s\n' "$TOKEN21" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000021\t%s\n' "$TOKEN21" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
python3 "$CTRL" report --case "$CASE5" --verdict not_assigned --evidence "initial legacy-chain case" >/dev/null
legacy_outcomes="$scratch/state/oversight/random/outcomes/$CASE5.json"
python3 - "$legacy_outcomes" <<'PY'
import json,sys
p=sys.argv[1]; d=json.load(open(p))
d["history"]=[{"correction":True,"confirmed":True,"verdict":"finding",
               "supersedes":"not_assigned","cycle_id":None,"at":1792738483}]
d["verdict"]="finding"; d["correction_pending"]=False
json.dump(d,open(p,"w"))
PY
if python3 "$CTRL" report --case "$CASE5" --verdict not_assigned --evidence "excess legacy correction" \
    --correction --cycle-id "$TOKEN21" --supersedes finding --auditor c1e00008 \
    --reason_code excess --why_stronger "excess correction on unidentified legacy cycle" 2>/dev/null; then
    echo "excess correction on legacy-identified chain accepted" >&2; exit 1
fi
# A correction repeating the cycle identity of the last confirmed correction
# is refused ("finality"), even with a new current token.
TOKEN22=b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1b1
VICHE_AUDIT_CYCLE_ID=$TOKEN22
printf '%s\n' "$TOKEN22" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000022\t%s\n' "$TOKEN22" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
TOKEN_A=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
VICHE_AUDIT_CYCLE_ID=$TOKEN_A
printf '%s\n' "$TOKEN_A" > "$scratch/state/oversight/current-audit-cycle"
printf '2000000023\t%s\n' "$TOKEN_A" >> "$scratch/state/oversight/audit-cycle-identities.tsv"
export VICHE_AUDIT_CYCLE_ID
python3 - "$legacy_outcomes" "$TOKEN_A" <<'PY'
import json,sys
p=sys.argv[1]; token=sys.argv[2]
d=json.load(open(p))
d["history"]=[{"correction":True,"confirmed":True,"verdict":"finding",
               "supersedes":"not_assigned","cycle_id":token,"at":1792738483}]
d["correction_finality_cycle_id"]=token
json.dump(d,open(p,"w"))
PY
if python3 "$CTRL" report --case "$CASE5" --verdict not_assigned --evidence "same final cycle" \
    --correction --cycle-id "$TOKEN_A" --supersedes finding --auditor c1e00008 \
    --reason_code finality --why_stronger "repeat of confirmed correction cycle" 2>/dev/null; then
    echo "same-cycle correction after confirmation accepted" >&2; exit 1
fi
echo 'Act 17 audit correction smoke passed'
    )
    ;;
  audit-cycle-identity-smoke.sh)
    shift
    (
#!/bin/sh
# A frozen sampled cohort, not each incident dispatch, is one correction cycle.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/town/government" "$d/state/oversight/random" "$d/seats/branches/judiciary" "$d/bin"
cp "$repo/government/audit-cycle.sh" "$d/town/government/audit-cycle.sh"
cp "$repo/government/office-continuity.sh" "$d/town/government/office-continuity.sh"
cp "$repo/government/INSTITUTIONAL-MANUAL.md" "$repo/government/history.py" "$d/town/government/"
printf 'Charter\n' > "$d/charter"
printf 'observation\n' > "$d/state/oversight/observations.tsv"
printf 'incident\n' > "$d/state/oversight/incident.json"
cat > "$d/town/government/appointments.sh" <<'APPOINT'
#!/bin/sh
printf 'judicial-fixture-agent\n'
APPOINT
cat > "$d/town/government/audit-accountability.py" <<'SAMPLE'
import json,os,pathlib
now=int(os.environ['VICHE_OVERSIGHT_NOW'])
r=pathlib.Path(os.environ['VICHE_STATE_ROOT'])/'oversight/random'
v={'at':now,'seed_after_snapshot':'b'*64,
   'cases':[{'case_id':'0123456789abcdef01'}]}
(r/'latest.json').write_text(json.dumps(v)+'\n')
print(json.dumps(v))
SAMPLE
cat > "$d/bin/antonina" <<'ANTONINA'
#!/bin/sh
case "$1 $2" in
 'agent status') printf '{"state":"idle"}\n' ;;
 'agent run')
    root=$VICHE_STATE_ROOT/oversight
    [ -s "$root/current-audit-cycle" ] || exit 3
    token=$(cat "$root/current-audit-cycle")
    awk -F '\t' -v t="$token" '$2==t{found++} END{exit found!=1}' \
      "$root/audit-cycle-identities.tsv" || exit 4
    printf '%s\n' "$token" >> "$MOCK_RUNS"
    [ "${MOCK_FAIL_RUN:-no}" != yes ] ;;
 *) echo "Unexpected Antonina: $*" >&2; exit 2 ;;
esac
ANTONINA
chmod +x "$d/town/government/appointments.sh" "$d/bin/antonina"
base=2000000000
python3 - "$d/state/oversight/random/latest.json" "$base" <<'PY'
import json,sys
open(sys.argv[1],'w').write(json.dumps({'at':int(sys.argv[2]),
 'seed_after_snapshot':'a'*64,'cases':[{'case_id':'0123456789abcdef01'}]})+'\n')
PY
export VICHE_STATE_ROOT="$d/state" VICHE_TOWN_ROOT="$d/town" \
 VICHE_SEATS_ROOT="$d/seats" VICHE_CONSTITUTION="$d/charter" \
 VICHE_OVERSIGHT_NOW="$base" VICHE_AUDIT_CHECKS=0 VICHE_AUDIT_SELECTION=1 \
 MOCK_RUNS="$d/runs" PATH="$d/bin:$PATH"
# This fixture isolates audit cohort identity from dispatch deduplication.
# Before module consolidation no separate dispatch-gate script was installed.
run() { VICHE_DISPATCH_GATE=off /bin/sh "$d/town/government/audit-cycle.sh"; }
run
first=$(cat "$d/state/oversight/current-audit-cycle")
[ "${#first}" -eq 32 ]
[ "$(wc -l < "$d/state/oversight/audit-cycle-identities.tsv")" -eq 1 ]
[ "$(wc -l < "$MOCK_RUNS")" -eq 1 ]

# The incident-driven 30min dispatch retains the same frozen sample.
VICHE_OVERSIGHT_NOW=$((base+1801));export VICHE_OVERSIGHT_NOW
run
second=$(cat "$d/state/oversight/current-audit-cycle")
[ "$second" = "$first" ] || { echo 'Duplicate cycle for frozen batch' >&2; exit 1; }
[ "$(wc -l < "$d/state/oversight/audit-cycle-identities.tsv")" -eq 1 ]
[ "$(wc -l < "$MOCK_RUNS")" -eq 2 ]

# A fresh sample after six hours opens a new legally distinguishable cycle.
VICHE_OVERSIGHT_NOW=$((base+21601));export VICHE_OVERSIGHT_NOW
run
third=$(cat "$d/state/oversight/current-audit-cycle")
[ "$third" != "$first" ] || exit 1
[ "$(wc -l < "$d/state/oversight/audit-cycle-identities.tsv")" -eq 2 ]
[ "$(wc -l < "$MOCK_RUNS")" -eq 3 ]

# Ambiguous detached launch must have durable token before it starts and
# cannot cause an immediate duplicate dispatch on retry.
VICHE_OVERSIGHT_NOW=$((base+43202));export VICHE_OVERSIGHT_NOW
if MOCK_FAIL_RUN=yes run >/dev/null 2>&1; then
 echo 'Ambiguous launch unexpectedly succeeded' >&2; exit 1
fi
fourth=$(cat "$d/state/oversight/current-audit-cycle")
[ "$fourth" != "$third" ] || exit 1
[ "$(wc -l < "$d/state/oversight/audit-cycle-identities.tsv")" -eq 3 ]
before=$(wc -l < "$MOCK_RUNS")
run
[ "$(wc -l < "$MOCK_RUNS")" -eq "$before" ] ||
 { echo 'Immediate duplicate after ambiguous launch' >&2; exit 1; }
echo 'Act17 frozen-sample identity and pre-launch durability passed'
    )
    ;;
  continuity-incidents-smoke.sh)
    shift
    (
#!/bin/sh
# Repeated observing of one failure is not N failures or N unsafe holds.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
. "$repo/government/office-continuity.sh"
mkdir -p "$tmp/liveness"
oc_mark_unsafe_hold "$tmp/liveness" executive agent-1 run-1
oc_mark_unsafe_hold "$tmp/liveness" executive agent-1 run-1
[ "$(wc -l < "$tmp/liveness/unsafe-holds/executive")" -eq 1 ]
# Act 35 §6(4): the writer records the required machine-readable fields once.
hold_rec=$(printf '%s\n' "$tmp"/liveness/holds/executive/*.hold)
[ -f "$hold_rec" ] || { echo 'No structured hold record written' >&2; exit 1; }
for field in owner reason start expiry enforcement; do
  grep -Eq "^$field=.+" "$hold_rec" || { echo "Hold record missing $field" >&2; exit 1; }
done
[ "$(ls "$tmp/liveness/holds/executive" | wc -l)" -eq 1 ]
oc_mark_unsafe_hold "$tmp/liveness" executive agent-1 run-2
[ "$(wc -l < "$tmp/liveness/unsafe-holds/executive")" -eq 2 ]
oc_surface_permanent "$tmp/liveness" agent-1 ""
oc_surface_permanent "$tmp/liveness" agent-1 ""
grep -Fq 'unclassified_failure classification=missing_backend_classification' \
 "$tmp/liveness/permanent-incidents.log"
if grep -Fq 'permanent_failure classification=missing_backend_classification' "$tmp/liveness/permanent-incidents.log"; then
 echo 'Missing classification was fabricated as permanent' >&2; exit 1
fi
[ "$(wc -l < "$tmp/liveness/permanent-incidents.log")" -eq 1 ]
oc_surface_permanent "$tmp/liveness" agent-2 invalid_api_key
oc_surface_permanent "$tmp/liveness" agent-2 invalid_api_key
[ "$(wc -l < "$tmp/liveness/permanent-incidents.log")" -eq 2 ]
grep -Fq 'permanent_failure classification=invalid_api_key' \
 "$tmp/liveness/permanent-incidents.log"
# If the append-only incident log is lost before durable publication, no
# stale auxiliary marker may prevent a later observation from reporting it.
cp "$tmp/liveness/permanent-incidents.log" "$tmp/previous-log"
: > "$tmp/liveness/permanent-incidents.log"
oc_surface_permanent "$tmp/liveness" agent-2 invalid_api_key
[ "$(wc -l < "$tmp/liveness/permanent-incidents.log")" -eq 1 ]
echo 'Idempotent holds and honest incident classifications smoke passed'
    )
    ;;
  institutional-recovery-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic institutional continuity, case lifecycle and executive-only enactment gate.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/bin" "$d/town/government" "$d/seats/branches/innovation-centre" "$d/state/branches" "$d/mock"
git -C "$d/seats/branches/innovation-centre" init -q
git -C "$d/seats/branches/innovation-centre" -c user.name=fixture -c user.email=fixture@example.com commit --allow-empty -qm baseline
mkdir -p "$d/seats/branches/innovation-office"
git -C "$d/seats/branches/innovation-office" init -q
git -C "$d/seats/branches/innovation-office" -c user.name=fixture -c user.email=fixture@example.com commit --allow-empty -qm office-baseline
printf 'old-agent\n' > "$d/mock/registry"
printf '{"state":"failed","alive":false,"active_runner":false,"native_session_id":"ses_fixture","steers_pending":0,"backend_error":{"transient":true,"automatic_retry_safe":false,"classification":"transient_backend_server_error"}}\n' > "$d/mock/old-agent.json"
printf '{"state":"idle","alive":false,"active_runner":false}\n' > "$d/mock/new-agent.json"
cat > "$d/town/government/appointments.sh" <<'MOCK'
#!/bin/sh
case "$1" in
  resolve|ensure) cat "$MOCK_ROOT/registry" ;;
  replace)
    [ "$3" = "$(cat "$MOCK_ROOT/registry")" ] || exit 1
    printf '%s\n' "$*" >> "$MOCK_ROOT/replacements"
    printf 'new-agent\n' > "$MOCK_ROOT/registry"
    printf 'new-agent\n' ;;
  *) exit 5 ;;
esac
MOCK
cat > "$d/bin/antonina" <<'MOCK'
#!/bin/sh
case "$1 $2" in
  'agent status')
    if [ "$4" = real-new ]; then printf '{"state":"idle"}\n'
    else cat "$MOCK_ROOT/$4.json"; fi ;;
  'agent new') printf '%s\n' "$*" > "$MOCK_ROOT/new-agent-args"; printf 'real-new\n' ;;
  'agent run') printf '%s\n' "$*" >> "$MOCK_ROOT/runs" ;;
  *) exit 6 ;;
esac
MOCK
chmod +x "$d/bin/antonina" "$d/town/government/appointments.sh"
cp "$repo/government/INSTITUTIONAL-MANUAL.md" "$repo/government/history.py" "$d/town/government/"
printf '# Historic Act 14 — Legislative Centre\n' > "$d/town/government/LAWS.md"
printf 'Founder-controlled fixture Constitution\n' > "$d/charter"
export PATH="$d/bin:$PATH" MOCK_ROOT="$d/mock"
cp "$repo/government/INSTITUTIONAL-MANUAL.md" "$repo/government/history.py" "$d/town/government/"
cp "$repo/government/git-workflow.py" "$d/town/government/git-workflow.py"
export VICHE_TOWN_ROOT="$d/town" VICHE_SEATS_ROOT="$d/seats" VICHE_STATE_ROOT="$d/state" VICHE_CONSTITUTION="$d/charter"

# No legislative transfer without an actually enacted law record.
if /bin/sh "$repo/government/innovation-centre-cycle.sh" executive 2>/dev/null; then
  echo 'Executive migration accepted without legal enactment' >&2; exit 1
fi
test ! -e "$MOCK_ROOT/runs"

# A terminal 5xx is recorded in the single-source per-office ledger by the
# office supervisor; terminal continuity by itself does not replace while
# the shared supervisor decision point is not due — a fresh terminal event
# never triggers an immediate new appointment.
cp "$repo/government/office-continuity.sh" "$d/town/government/office-continuity.sh"
. "$repo/government/office-continuity.sh"
oc_record_failure "$d/state/liveness" innovation-centre old-agent run-old \
  transient_backend_server_error "$(date +%s)" "no" "$(date +%s)" \
  "$d/seats/branches/innovation-centre" failed true ""
: > "$MOCK_ROOT/replacements"
if /bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre 2>"$d/fresh-err"; then
  echo 'terminal continuity replaced without the decision point being due' >&2; exit 1
fi
test "$(cat "$MOCK_ROOT/registry")" = old-agent
test "$(wc -l < "$MOCK_ROOT/replacements")" -eq 0
grep -Fq 'not due for replacement' "$d/fresh-err"
# Once the terminal event ages past the decision point cooldown, the office
# is due: a newly dead office earns a NEW reconciliation appointment with
# durable evidence, never a literal replay of the failed native turn. The
# ledger is the single source of terminal events; age the recorded event to
# simulate the passage of time.
awk -v aged="$(( $(date +%s) - 3600 ))" '
  NR == 1 { sub(/^[0-9]+/, aged); print; next }
  { print }
' "$d/state/liveness/failures/events.tsv" > "$d/state/liveness/failures/events.tsv.aged"
mv "$d/state/liveness/failures/events.tsv.aged" "$d/state/liveness/failures/events.tsv"
/bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre
test "$(cat "$MOCK_ROOT/registry")" = new-agent
test "$(wc -l < "$MOCK_ROOT/replacements")" -eq 1
jq -e '.state=="awaiting_reconciliation" and .previous_agent=="old-agent" and .successor_agent=="new-agent" and .old_session_preserved==true' "$d/state/continuity/reconciliation-innovation-centre.json" >/dev/null
# Act 25 continuity evidence must point at the clean Executive worktree, not
# the historical legislative one, while the latter remains intact.
test "$(jq -r '.worktree_head' "$d/state/continuity/reconciliation-innovation-centre.json")" = \
  "$(git -C "$d/seats/branches/innovation-office" rev-parse HEAD)"
test "$(git -C "$d/seats/branches/innovation-centre" rev-parse --verify HEAD)" != \
  "$(git -C "$d/seats/branches/innovation-office" rev-parse HEAD)"
/bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre
test "$(wc -l < "$MOCK_ROOT/replacements")" -eq 1
/bin/sh "$repo/government/terminal-continuity.sh" instruction innovation-centre > "$d/reconciliation-prompt"
grep -Fq 'Do NOT blindly' "$d/reconciliation-prompt"
grep -Fq 'old-agent' "$d/reconciliation-prompt"

# Deterministic cross-branch case survives agent/process restarts.
printf '{"signals":["innovation_stale"],"observed_at":1000}\n' > "$d/state/branches/incident.json"
export VICHE_CASE_NOW=1000
python3 "$repo/government/institutional-cases.py" reconcile > "$d/cases"
jq -e '.open_cases | length==2' "$d/cases" >/dev/null
jq -e '.state=="open" and .owner=="executive"' "$d/state/institutional-cases/continuity_unverified_innovation-centre.json" >/dev/null
jq -e '.state=="open" and .owner=="executive" and .first_seen==1000' "$d/state/institutional-cases/innovation_stale.json" >/dev/null
jq -e '.closure_rule | startswith("closes automatically after")' "$d/state/institutional-cases/innovation_stale.json" >/dev/null
rm "$d/state/branches/incident.json"
VICHE_CASE_NOW=1100 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.state=="open"' "$d/state/institutional-cases/innovation_stale.json" >/dev/null
VICHE_CASE_NOW=1200 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.state=="open" and .clear_observations==2 and (.last_clear_observed_at==1200)' "$d/state/institutional-cases/innovation_stale.json" >/dev/null
jq -e '.state=="open"' "$d/state/institutional-cases/continuity_unverified_innovation-centre.json" >/dev/null
# A matching Judiciary verification clears the underlying signal, but signal
# absence alone must NOT close the case; it stays open for agent-led
# investigation and independent disposition.
printf '{"previous_agent":"old-agent","successor_agent":"new-agent","verified_by":"judiciary","verification_scope":"external_effect_reconciled","evidence_ref":"fixture:independent-reviewed-effects"}\n' > "$d/state/continuity/verified-innovation-centre.json"
VICHE_CASE_NOW=1300 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
VICHE_CASE_NOW=1400 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.state=="open" and .clear_observations==2' "$d/state/institutional-cases/continuity_unverified_innovation-centre.json" >/dev/null

# An existing case must follow a changed owner mapping, not keep the owner
# recorded when it was first created.
printf '{"id":"judiciary_mailbox_pending:1","signal":"judiciary_mailbox_pending","state":"open","first_seen":1,"last_seen":1,"clear_observations":0,"owner":"legislature"}\n' > "$d/state/institutional-cases/judiciary_mailbox_pending.json"
VICHE_CASE_NOW=1500 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.owner=="judiciary" and .state=="open"' "$d/state/institutional-cases/judiciary_mailbox_pending.json" >/dev/null

# A JSON-list evidence file beside case objects must be preserved without
# crashing either reconcile or report.
printf '[{"case":"evidence","note":"list"}]\n' > "$d/state/institutional-cases/addendum-fixture.json"
addendum_sum=$(sha256sum "$d/state/institutional-cases/addendum-fixture.json" | cut -d ' ' -f1)
VICHE_CASE_NOW=1600 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
VICHE_CASE_NOW=1600 python3 "$repo/government/institutional-cases.py" report >/dev/null
test "$(sha256sum "$d/state/institutional-cases/addendum-fixture.json" | cut -d ' ' -f1)" = "$addendum_sum"

# A historical verified_closed label without a case-bound closure artifact
# must remain visible as unresolved rather than silently counting as resolution.
printf '{"id":"legacy_closed:900","signal":"legacy_closed","state":"verified_closed","first_seen":900,"last_seen":900,"verification":"two successive deterministic health checks without signal"}\n' > "$d/state/institutional-cases/legacy_closed.json"
VICHE_CASE_NOW=1700 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.unresolved_without_closure_evidence | map(.id) | index("legacy_closed:900") != null' "$d/state/institutional-cases/index.json" >/dev/null
jq -e '.state=="verified_closed"' "$d/state/institutional-cases/legacy_closed.json" >/dev/null
# A complete Clerk-recorded closure artifact that cites an independent
# Judiciary disposition is accepted; an incomplete or self-declared one is not.
printf '{"id":"legacy_closed_ok:901","signal":"legacy_closed_ok","state":"verified_closed","first_seen":901,"last_seen":901,"closure_evidence":{"closure_eligible":true,"disposition":"confirmed_resolved","verified_by":"judiciary","verifier":"judge-a","evidence_ref":"fixture:independent-review","recorded_by":"clerk"}}\n' > "$d/state/institutional-cases/legacy_closed_ok.json"
printf '{"id":"legacy_closed_bad:902","signal":"legacy_closed_bad","state":"verified_closed","first_seen":902,"last_seen":902,"closure_evidence":{"closure_eligible":true,"disposition":"confirmed_resolved","verified_by":"judiciary","verifier":"judge-b","evidence_ref":"fixture:not-clerk","recorded_by":"executive"}}\n' > "$d/state/institutional-cases/legacy_closed_bad.json"
printf '{"id":"legacy_closed_self:903","signal":"legacy_closed_self","state":"verified_closed","first_seen":903,"last_seen":903,"closure_evidence":{"closure_eligible":true,"disposition":"confirmed_resolved","verified_by":"executive","verifier":"self","evidence_ref":"fixture:self-declared","recorded_by":"clerk"}}\n' > "$d/state/institutional-cases/legacy_closed_self.json"
VICHE_CASE_NOW=1800 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.unresolved_without_closure_evidence | map(.id) | index("legacy_closed_ok:901") == null' "$d/state/institutional-cases/index.json" >/dev/null
jq -e '.unresolved_without_closure_evidence | map(.id) | index("legacy_closed_bad:902") != null' "$d/state/institutional-cases/index.json" >/dev/null
jq -e '.unresolved_without_closure_evidence | map(.id) | index("legacy_closed_self:903") != null' "$d/state/institutional-cases/index.json" >/dev/null
# The command output carries the same unresolved obligations as the index, so
# an empty open_cases list cannot be read as "everything is resolved".
VICHE_CASE_NOW=1800 python3 "$repo/government/institutional-cases.py" report > "$d/report-closures"
jq -e '.open_cases | map(.id) | index("legacy_closed:900") == null' "$d/report-closures" >/dev/null
jq -e '.unresolved_without_closure_evidence | map(.id) | index("legacy_closed:900") != null' "$d/report-closures" >/dev/null
jq -e '.unresolved_without_closure_evidence | map(.id) | index("legacy_closed_ok:901") == null' "$d/report-closures" >/dev/null
jq -e '.unresolved_without_closure_evidence_count == (.unresolved_without_closure_evidence | length)' "$d/report-closures" >/dev/null

# First-ever signals have no prior case to archive; opening them must not crash.
printf '{"signals":["new_case"],"observed_at":1850}\n' > "$d/state/branches/incident.json"
VICHE_CASE_NOW=1850 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.id=="new_case:1850" and .state=="open" and .observations==1' "$d/state/institutional-cases/new_case.json" >/dev/null
rm "$d/state/institutional-cases/new_case.json" "$d/state/branches/incident.json"

# A signal re-firing after a verified close archives the superseded object
# in an individually indexed JSON record, preserving old ID and evidence.
printf '{"id":"refire_case:2000","signal":"refire_case","state":"verified_closed","first_seen":2000,"last_seen":2000,"verified_at":2000,"observations":5,"owner":"judiciary"}\n' > "$d/state/institutional-cases/refire_case.json"
printf '{"signals":["refire_case"],"observed_at":1900}\n' > "$d/state/branches/incident.json"
VICHE_CASE_NOW=1900 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.state=="open" and .id=="refire_case:1900" and .first_seen==1900 and .observations==1 and .clear_observations==0' "$d/state/institutional-cases/refire_case.json" >/dev/null
archived="$d/state/institutional-cases/archive-refire_case-2000.json"
jq -e '.id=="refire_case:2000" and .state=="verified_closed" and .verified_at==2000 and .observations==5 and .archive_reason=="re-fire after close"' "$archived" >/dev/null
# An unsupported historical closure remains an explicit obligation in the index.
jq -e '.unresolved_without_closure_evidence | map(.id) | index("refire_case:2000") != null' "$d/state/institutional-cases/index.json" >/dev/null
# Simulate a crash AFTER archive write but BEFORE swapping the live case.
# Retrying the same old case must reuse the exact archive without corruption.
archive_digest=$(sha256sum "$archived" | cut -d' ' -f1)
printf '{"id":"refire_case:2000","signal":"refire_case","state":"verified_closed","first_seen":2000,"last_seen":2000,"verified_at":2000,"observations":5,"owner":"judiciary"}\n' > "$d/state/institutional-cases/refire_case.json"
VICHE_CASE_NOW=1920 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
test "$(sha256sum "$archived" | cut -d' ' -f1)" = "$archive_digest"
jq -e '.state=="open" and .id=="refire_case:1920"' "$d/state/institutional-cases/refire_case.json" >/dev/null
# Signal absence afterwards must not duplicate the archive: only re-fire archives.
rm "$d/state/branches/incident.json"
VICHE_CASE_NOW=1950 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
test "$(find "$d/state/institutional-cases" -maxdepth 1 -name 'archive-refire_case-*.json' | wc -l)" -eq 1
jq -e '.state=="open" and .clear_observations==1' "$d/state/institutional-cases/refire_case.json" >/dev/null

# Founder directive 2026-11-16: a case whose signal stays clear for the
# configured run of observations closes itself, with a machine closure record.
VICHE_CASE_AUTOCLOSE_CLEAR=3 VICHE_CASE_NOW=1960 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.state=="open" and .clear_observations==2' "$d/state/institutional-cases/refire_case.json" >/dev/null
VICHE_CASE_AUTOCLOSE_CLEAR=3 VICHE_CASE_NOW=1970 python3 "$repo/government/institutional-cases.py" reconcile > "$d/cases-after-close"
jq -e '.state=="auto_closed" and .closed_at==1970 and .clear_observations==3
  and .closure_evidence.disposition=="auto_clear"
  and (.closure_evidence.scope | contains("not a finding"))' "$d/state/institutional-cases/refire_case.json" >/dev/null
jq -e '.open_cases | map(.signal) | index("refire_case") == null' "$d/cases-after-close" >/dev/null
VICHE_CASE_NOW=1975 python3 "$repo/government/institutional-cases.py" report | jq -e '.open_cases | map(.signal) | index("refire_case") == null' >/dev/null
jq -e '(.auto_closed | map(.id) | index("refire_case:1920") != null) and .auto_closed_count >= 1
  and (.active | index("refire_case:1920") == null)
  and (.unresolved_without_closure_evidence | map(.id) | index("refire_case:1920") == null)' \
  "$d/state/institutional-cases/index.json" >/dev/null
# Further clear observations leave a closed case alone.
VICHE_CASE_AUTOCLOSE_CLEAR=3 VICHE_CASE_NOW=1980 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.state=="auto_closed" and .clear_observations==3' "$d/state/institutional-cases/refire_case.json" >/dev/null
# A re-fire after auto-closure archives it and opens a fresh case.
printf '{"signals":["refire_case"],"observed_at":1990}\n' > "$d/state/branches/incident.json"
VICHE_CASE_AUTOCLOSE_CLEAR=3 VICHE_CASE_NOW=1990 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.state=="open" and .id=="refire_case:1990"' "$d/state/institutional-cases/refire_case.json" >/dev/null
jq -e '.state=="auto_closed" and .archive_reason=="re-fire after close"' "$d/state/institutional-cases/archive-refire_case-1920.json" >/dev/null
# A still-firing case never auto-closes, however low the threshold.
for n in 1 2 3; do VICHE_CASE_AUTOCLOSE_CLEAR=1 VICHE_CASE_NOW=$((1990 + n)) python3 "$repo/government/institutional-cases.py" reconcile >/dev/null; done
jq -e '.state=="open" and .clear_observations==0 and .observations==4' "$d/state/institutional-cases/refire_case.json" >/dev/null
rm "$d/state/branches/incident.json"
# Zero disables automatic closure entirely.
for n in 1 2 3 4; do VICHE_CASE_AUTOCLOSE_CLEAR=0 VICHE_CASE_NOW=$((2000 + n)) python3 "$repo/government/institutional-cases.py" reconcile >/dev/null; done
jq -e '.state=="open" and .clear_observations==4' "$d/state/institutional-cases/refire_case.json" >/dev/null

# After a real enactment, new Executive work has a clean worktree, separate
# from the historical legislative one. Mock only the dispatcher prerequisites.
git -C "$d/town" init -q
git -C "$d/town" -c user.name=fixture -c user.email=fixture@example.com commit --allow-empty -qm baseline
printf '## Act 23 — Executive Innovation Office Act (enacted 2026-10-25 by recorded vote)\n' > "$d/town/government/LAWS.md"
printf '#!/bin/sh\nexit 0\n' > "$d/town/government/branch.sh"
chmod +x "$d/town/government/branch.sh"
cp "$repo/government/institutional-cases.py" "$d/town/government/institutional-cases.py"
cp "$repo/government/terminal-continuity.sh" "$d/town/government/terminal-continuity.sh"
/bin/sh "$repo/government/innovation-centre-cycle.sh" executive
jq -e '.executive_office==true and .legislative_branch==false and .controlled_by=="executive" and .voting_seat==false' "$d/state/executive/innovation-office/health.json" >/dev/null
grep -Fq 'EXECUTIVE INNOVATION OFFICE' "$MOCK_ROOT/runs"
grep -Fq 'Do not stop with a status memo' "$MOCK_ROOT/runs"
grep -Fq "$d/seats/branches/innovation-office" "$MOCK_ROOT/runs"
test -e "$d/seats/branches/innovation-office/.git"
# The historical Centre retains its own separate repository and evidence.
git -C "$d/seats/branches/innovation-centre" rev-parse --verify HEAD >/dev/null
! grep -Fq 'permanent LEGISLATIVE' "$MOCK_ROOT/runs"
# Exercise the real appointment path, not the fixture stub: Act 25's stable
# key must create the disposable agent in the clean office worktree.
mkdir -p "$d/real/town/government" "$d/real/seats/branches/innovation-office" "$d/real/state"
printf 'c1a00001\tClerk\tintake\n' > "$d/real/town/government/seats.tsv"
printf '## Act 25 — Executive Innovation Office Act (enacted 2026-11-08T12:15:51Z by recorded vote)\n' > "$d/real/town/government/LAWS.md"
git -C "$d/real/seats/branches/innovation-office" init -q
git -C "$d/real/seats/branches/innovation-office" -c user.name=fixture -c user.email=fixture@example.com commit --allow-empty -qm office
VICHE_TOWN_ROOT="$d/real/town" VICHE_SEATS_ROOT="$d/real/seats" VICHE_STATE_ROOT="$d/real/state" \
  PATH="$d/bin:$PATH" /bin/sh "$repo/government/appointments.sh" ensure innovation-centre >/dev/null
grep -Fq 'innovation-office' "$MOCK_ROOT/new-agent-args"
! grep -Fq 'innovation-centre' "$MOCK_ROOT/new-agent-args"
echo 'Institutional continuity + executive innovation gate smoke passed'


# Git-only case recovery: closed history, unsubstantiated closure and an open
# obligation survive without an observation index. No restored case is allowed
# to auto-close merely because the new host has not produced observations.
rt="$d/recovery-town"
rs="$d/recovery-state"
mkdir -p "$rt/records/oversight" "$rt/government" "$d/case-capture/institutional-cases"
git -C "$rt" init -q
python3 - "$d/case-capture/institutional-cases" <<'PYCASE'
import json,sys
from pathlib import Path
folder=Path(sys.argv[1])
for signal,state in (("old_open","open"),("unsubstantiated","verified_closed")):
 row={"signal":signal,"id":signal+":100","first_seen":100,"last_seen":100,
      "observations":2,"clear_observations":19,"state":state,"owner":"executive",
      "private_note":"must not publish this unrelated text"}
 (folder/(signal+".json")).write_text(json.dumps(row))
PYCASE
VICHE_STATE_ROOT="$d/case-capture" python3 "$repo/government/institutional-cases.py" checkpoint > "$rt/records/oversight/cases.json"
! grep -q 'private_note' "$rt/records/oversight/cases.json"
git -C "$rt" add .
git -C "$rt" -c user.name=Fixture -c user.email=fixture@example.invalid commit -qm checkpoint
VICHE_TOWN_ROOT="$rt" VICHE_STATE_ROOT="$rs" python3 "$repo/government/institutional-cases.py" report > "$d/restore-result"
jq -e '.recovery_review_required and (.open_cases|length)==1 and .unresolved_without_closure_evidence_count==1' "$d/restore-result" >/dev/null
test ! -e "$rs/institutional-cases/index.json"
test "$(jq -r .clear_observations "$rs/institutional-cases/old_open.json")" -eq 0
VICHE_TOWN_ROOT="$rt" VICHE_STATE_ROOT="$rs" VICHE_CASE_AUTOCLOSE_CLEAR=1 VICHE_CASE_NOW=200 python3 "$repo/government/institutional-cases.py" reconcile > "$d/restored-reconcile"
jq -e '.recovery_review_required and (.open_cases|length)==1' "$d/restored-reconcile" >/dev/null
if VICHE_TOWN_ROOT="$rt" VICHE_STATE_ROOT="$rs" python3 "$repo/government/institutional-cases.py" checkpoint >/dev/null 2>&1; then
 echo 'recovered incomplete floor was republished as complete' >&2; exit 1
fi
printf '\n' >> "$rt/records/oversight/cases.json"
if VICHE_TOWN_ROOT="$rt" VICHE_STATE_ROOT="$d/tampered-state" python3 "$repo/government/institutional-cases.py" report >/dev/null 2>&1; then
 echo 'uncommitted case checkpoint accepted' >&2; exit 1
fi
echo 'Institutional case checkpoint: no replay, no auto-closure from absent sensors, exact committed input'
    )
    ;;
  intake-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic regression: busy clerk must receive Founder messages despite sitting skip.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' 0
mkdir -p "$d/bin" "$d/town/government" "$d/state" "$d/seats/c1a00001" "$d/charter" "$d/mock"
printf 'c1a00001\tClerk\tFounder intake\n' > "$d/town/government/seats.tsv"
printf 'Protected constitution fixture\n' > "$d/charter/CONSTITUTION.md"
cp "$repo/government/history.py" "$d/town/government/"
printf '<!-- viche-policy:reporting:begin -->\nReport material blockers to the Judiciary mailbox.\n<!-- viche-policy:reporting:end -->\n' > "$d/town/government/INSTITUTIONAL-MANUAL.md"
cat > "$d/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
'board show')
  while [ "$#" -gt 0 ]; do
    case "$1" in --page) page=$2; shift 2;; *) shift;; esac
  done
  jq -c --argjson page "$page" '{messages:(.messages | (length) as $n | .[([0,$n-$page*50]|max):($n-($page-1)*50)])}' "$MOCK_DIR/comments"
  ;;
'board feed')
  if [ ! -s "$MOCK_DIR/feed" ]; then
    echo '{"entries":[]}'
  else
    page=1
    limit=100
    while [ "$#" -gt 0 ]; do
      case "$1" in --page) page=$2; shift 2;; --limit) limit=$2; shift 2;; *) shift;; esac
    done
    jq -c --argjson start "$(((page-1)*limit))" --argjson end "$((page*limit))" \
      '{entries:(.entries[$start:$end])}' "$MOCK_DIR/feed"
  fi
  ;;
'agent status')
  printf '{"state":"%s"}\n' "$(cat "$MOCK_DIR/status")"
  ;;
'agent run')
  if [ "${MOCK_FAIL:-0}" = 1 ]; then exit 9; fi
  printf '%s\n' "$*" >> "$MOCK_DIR/prompts"
  while [ "$#" -gt 0 ]; do
    if [ "$1" = --prompt ]; then
      shift
      printf '%s\n' "$1" > "$MOCK_DIR/last-prompt"
      break
    fi
    shift
  done
  printf '1\n' >> "$MOCK_DIR/calls"
  ;;
*) echo "Unexpected mock Antonina call: $*" >&2; exit 9;;
esac
MOCK
chmod +x "$d/bin/antonina"
cat > "$d/mock/comments" <<'JSON'
{"messages":[{"id":"a","author":"other","createdAt":"2026-10-14T01:00:00Z","body":"ignore"},{"id":"b","author":"Vitalik","createdAt":"2026-10-14T02:00:00Z","body":"Issue #298 Janitor Office"}]}
JSON
printf 'running\n' > "$d/mock/status"
PATH="$d/bin:$PATH"
MOCK_DIR="$d/mock"
VICHE_TOWNHALL_ID=302
mkdir -p "$d/town/government"
dash "$repo/tests/cases-governance.sh" --appointment-stub > "$d/town/government/appointments.sh"
chmod +x "$d/town/government/appointments.sh"
VICHE_TOWN_ROOT="$d/town"
VICHE_SEATS_ROOT="$d/seats"
VICHE_STATE_ROOT="$d/state"
VICHE_CONSTITUTION_DIR="$d/charter"
export PATH MOCK_DIR VICHE_TOWNHALL_ID VICHE_TOWN_ROOT VICHE_SEATS_ROOT VICHE_STATE_ROOT VICHE_CONSTITUTION_DIR
/bin/sh "$repo/government/intake-watch.sh" --once
[ "$(wc -l < "$d/mock/calls")" -eq 1 ]
grep -q -- '--steer' "$d/mock/prompts"
grep -Fq "current $d/town/AGENTS.md and $d/town/government/LAWS.md" "$d/mock/last-prompt"
grep -Fq 'initiate or delegate productive work only for issues explicitly assigned to billy-dev through the Antonina execution-target/dispatch surface' "$d/mock/last-prompt"
grep -Fq 'an issue title alone is not an assignment' "$d/mock/last-prompt"
grep -Fq 'Preserve existing in-flight work and handoffs' "$d/mock/last-prompt"
grep -Fq 'Antonina controls provider and model selection' "$d/mock/last-prompt"
if grep -Fq 'Viche+Kawun exclusive scope' "$d/mock/last-prompt" ||
   grep -Fq 'free model' "$d/mock/last-prompt" ||
   grep -Fq 'model pin' "$d/mock/last-prompt"; then
  echo 'Stale project or model restriction remains in Founder-intake prompt' >&2; exit 1
fi
[ "$(find "$d/state/founder-inbox/ack" -type f | wc -l)" -eq 0 ]
[ "$(find "$d/state/founder-inbox/sent" -name '*.json' | wc -l)" -eq 1 ]
/bin/sh "$repo/government/intake-watch.sh" --once
[ "$(wc -l < "$d/mock/calls")" -eq 1 ]
# Failed backend retains durable pending queue; an idle clerk can be restarted.
cat > "$d/mock/comments" <<'JSON'
{"messages":[{"id":"a","author":"other","createdAt":"2026-10-14T01:00:00Z","body":"ignore"},{"id":"b","author":"Vitalik","createdAt":"2026-10-14T02:00:00Z","body":"first"},{"id":"c","author":"Vitalik","createdAt":"2026-10-14T03:00:00Z","body":"second"}]}
JSON
if MOCK_FAIL=1 /bin/sh "$repo/government/intake-watch.sh" --once >/dev/null 2>&1; then
  echo 'Expected backend failure' >&2; exit 1
fi
[ "$(find "$d/state/founder-inbox/pending" -name '*.json' | wc -l)" -eq 1 ]
printf '0\n' > "$d/state/founder-inbox/next-dispatch"
printf 'failed\n' > "$d/mock/status"
/bin/sh "$repo/government/intake-watch.sh" --once
[ "$(wc -l < "$d/mock/calls")" -eq 2 ]
if tail -n 1 "$d/mock/prompts" | grep -q -- '--steer'; then exit 1; fi
# Pagination regression: 55 comments must retrieve a Founder message on page 2.
jq -n '{messages:[range(0;55)|{id:(.|tostring),author:(if .==3 then "Vitalik" else "other" end),createdAt:"2026-10-14T04:00:00Z",body:"paginated instruction"}]}' > "$d/mock/comments"
/bin/sh "$repo/government/intake-watch.sh" --once
[ "$(wc -l < "$d/mock/calls")" -eq 3 ]
[ "$(find "$d/state/founder-inbox/sent" -name '*.json' | wc -l)" -eq 3 ]
# A previously sent event without a receipt is requeued after ten minutes.
oldfile=$(find "$d/state/founder-inbox/sent" -name '*.json' | head -n 1)
touch -d '11 minutes ago' "$oldfile"
/bin/sh "$repo/government/intake-watch.sh" --once
[ "$(wc -l < "$d/mock/calls")" -eq 4 ]
# Feed cursors are opaque event identities, not necessarily numeric positions.
# The saved anchor can be on a later page; process every newer item exactly once.
jq -n '{entries:[range(0;502)|
  {id:("sha256:message-"+(.|tostring)),position:(1000-.),
   author:(if .==0 then "Vitalik" else "other" end),
   issueNumber:"303",at:"2026-10-15T01:00:00Z",body:"new instruction"}]}' > "$d/mock/feed"
printf '%s\n' 'sha256:message-501' > "$d/state/founder-inbox/feed-cursor"
/bin/sh "$repo/government/intake-watch.sh" --once
[ "$(cat "$d/state/founder-inbox/feed-cursor")" = 'sha256:message-0' ]
[ "$(wc -l < "$d/mock/calls")" -eq 5 ]
# A non-Founder opaque anchor must stop the scan even if a Founder message
# appears later on the same page. No old message may enter the queue.
jq -n '{entries:[
  {id:"new-other",position:1002,author:"other",issueNumber:"303"},
  {id:"sha256:message-0",position:1000,author:"other",issueNumber:"303"},
  {id:"older-founder",position:999,author:"Vitalik",issueNumber:"303",body:"must not dispatch"}]}' > "$d/mock/feed"
/bin/sh "$repo/government/intake-watch.sh" --once
[ "$(cat "$d/state/founder-inbox/feed-cursor")" = 'new-other' ]
[ "$(wc -l < "$d/mock/calls")" -eq 5 ]
# Preserve the legacy numeric cursor boundary, including non-Founder entries.
printf '%s\n' '1000' > "$d/state/founder-inbox/feed-cursor"
/bin/sh "$repo/government/intake-watch.sh" --once
[ "$(cat "$d/state/founder-inbox/feed-cursor")" = 'new-other' ]
[ "$(wc -l < "$d/mock/calls")" -eq 5 ]
# Keep the current anchor present for the repeated-observation regression.

/bin/sh "$repo/government/intake-watch.sh" --once
[ "$(wc -l < "$d/mock/calls")" -eq 5 ]
# An unknown prior anchor must never be silently skipped during a cutover.
printf '%s\n' 'sha256:missing-event' > "$d/state/founder-inbox/feed-cursor"
if /bin/sh "$repo/government/intake-watch.sh" --once >/dev/null 2>&1; then
  echo 'Missing founder feed anchor was incorrectly accepted' >&2; exit 1
fi
[ "$(cat "$d/state/founder-inbox/feed-cursor")" = 'sha256:missing-event' ]
# A complete checkpoint restores only exact matching acknowledgments; an
# unresolved legacy receipt must never become an acknowledgment on recovery.
mkdir -p "$d/town/records/founder-intake" "$d/snapshot/pending" "$d/snapshot/sent" "$d/snapshot/ack"
cp "$repo/government/founder-incidents.py" "$d/town/government/"
python3 - "$d/snapshot" "$d/mock" <<'PYFIX'
import hashlib,json,sys
from pathlib import Path
q,mock=map(Path,sys.argv[1:])
town="sha256:"+"A"*43; feed="sha256:"+"B"*43
for k,v in (("town-cursor",town),("feed-cursor",feed)):
 (q/k).write_text(v+"\n")
known="known-founder-event"
key=hashlib.sha256(known.encode()).hexdigest()
bad="f"*64
for k,event in ((key,known),(bad,"old-inconsistent-id")):
 (q/"sent"/(k+".json")).write_text(json.dumps({"id":event,"author":"Vitalik","body":"private fixture body"}))
 (q/"ack"/k).touch()
(mock/"comments").write_text(json.dumps({"messages":[{"id":town,"author":"other"},{"id":"new-founder","author":"Vitalik","body":"new instruction"}]}))
(mock/"feed").write_text(json.dumps({"entries":[{"id":feed,"author":"other","position":1}]}))
PYFIX
tool="$d/town/government/founder-incidents.py"
cpfile="$d/town/records/founder-intake/checkpoint.json"
if python3 "$tool" checkpoint-intake --inbox "$d/snapshot" > /dev/null 2>&1; then
  echo 'FAIL: strict checkpoint accepted mismatched event ID' >&2; exit 1
fi
python3 "$tool" checkpoint-intake --floor --inbox "$d/snapshot" > "$cpfile"
jq -e '(.acknowledged|length)==1 and (.unverified|length)==1' "$cpfile" >/dev/null
! grep -q 'private fixture body' "$cpfile"
VICHE_STATE_ROOT="$d/recovered"; export VICHE_STATE_ROOT
if /bin/sh "$repo/government/intake-watch.sh" --once >/dev/null 2>&1; then
  echo 'FAIL: recovery with unresolved receipt and newer event did not block' >&2; exit 1
fi
q="$VICHE_STATE_ROOT/founder-inbox"
[ "$(find "$q/ack" -type f | wc -l)" -eq 1 ]
[ "$(find "$q/pending" -name '*.json' | wc -l)" -eq 1 ]
[ -f "$q/recovery-review-required" ]
[ -f "$q/recovery-unverified.json" ]
[ "$(wc -l < "$d/mock/calls")" -eq 5 ]
if python3 "$tool" restore-intake "$cpfile" --inbox "$q" >/dev/null 2>&1; then
  echo 'FAIL: restore replaced existing local state' >&2; exit 1
fi
# A settled checkpoint with both anchors still present and no newer Founder
# event can resume without a needless operator hold.
jq '.unverified=[]' "$cpfile" > "$d/settled"
mv "$d/settled" "$cpfile"
jq '.messages=[.messages[0]]' "$d/mock/comments" > "$d/settled"
mv "$d/settled" "$d/mock/comments"
VICHE_STATE_ROOT="$d/settled-state"; export VICHE_STATE_ROOT
/bin/sh "$repo/government/intake-watch.sh" --once
[ ! -e "$VICHE_STATE_ROOT/founder-inbox/recovery-review-required" ]
[ "$(wc -l < "$d/mock/calls")" -eq 5 ]
echo 'Founder intake checkpoint recovery: exact receipts, unknown quarantine, no replay, no overwrite'
echo 'Viche Founder intake smoke passed'
    )
    ;;
  office-failure-recorder-integration-smoke.sh)
    shift
    (
#!/bin/sh
# Real integration path for Act 19 §3: the office supervisor (branch-bootstrap)
# records every terminal appointment event in the single-source per-office
# ledger (with retry-safe and durable evidence); the shared supervisor decision
# point (oc_supervisor_replacement_due) gates every new appointment;
# terminal-continuity and sitting consult the same decision point.
#
# Property under test: a failed/stopped/killed appointment by itself causes NO
# new Antonina ID and NO registry overwrite. Replacements happen only when the
# decision point is due: the Act 19 §3.1 threshold, or the aged
# terminal-continuity reconcile boundary.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM

mkdir -p "$d/bin" \
         "$d/town/government" \
         "$d/seats/branches/executive" "$d/seats/branches/judiciary" \
         "$d/seats/branches/economy" "$d/seats/branches/innovation-centre" \
         "$d/state" "$d/mock"
printf 'c1a00001\tClerk\tintake\n' > "$d/town/government/seats.tsv"
for f in appointments.sh branch.sh office-continuity.sh \
         terminal-continuity.sh sitting.sh \
         INSTITUTIONAL-MANUAL.md history.py; do
    cp "$repo/government/$f" "$d/town/government/$f"
done
for branch in executive judiciary economy innovation-centre; do
    git -C "$d/seats/branches/$branch" init -q
    git -C "$d/seats/branches/$branch" -c user.name=fixture -c user.email=fixture@example.com \
        commit --allow-empty -qm "$branch-baseline"
done

cat > "$d/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
  'agent status')
    id=$4
    [ -s "$MOCK_ROOT/$id.json" ] || exit 3
    cat "$MOCK_ROOT/$id.json" ;;
  'agent new')
    n=0; [ ! -s "$MOCK_ROOT/next" ] || n=$(cat "$MOCK_ROOT/next")
    n=$((n+1)); printf '%s\n' "$n" > "$MOCK_ROOT/next"
    id="id-$n"
    printf '{"state":"idle","model":null,"variant":null}\n' > "$MOCK_ROOT/$id.json"
    printf '%s\n' "$id" ;;
  'agent log')
    printf 'captured log\n' ;;
  'agent stop')
    id=$4
    jq '.state="stopped"' "$MOCK_ROOT/$id.json" > "$MOCK_ROOT/$id.next"
    mv "$MOCK_ROOT/$id.next" "$MOCK_ROOT/$id.json" ;;
  'board list') printf '[]\n' ;;
  'board show') printf '{"body":"","messages":[]}\n' ;;
  *) echo "unexpected Antonina call: $*" >&2; exit 9 ;;
esac
MOCK
chmod +x "$d/bin/antonina"
export PATH="$d/bin:$PATH" MOCK_ROOT="$d/mock" \
       VICHE_TOWN_ROOT="$d/town" VICHE_SEATS_ROOT="$d/seats" VICHE_STATE_ROOT="$d/state"

# Real scripts under test, sourced from the fixture town.
. "$d/town/government/office-continuity.sh"
mkdir -p "$VICHE_STATE_ROOT/appointments"
liv=$VICHE_STATE_ROOT/liveness
registry=$VICHE_STATE_ROOT/appointments/appointments.tsv
ledger=$liv/failures/events.tsv

# $1 state, $2 finished_at, $3 invocation, $4 classification,
# $5 transient, $6 automatic_retry_safe, $7 agent id
set_status() {
  printf '{"state":"%s","alive":false,"active_runner":false,"model":null,"variant":"low","finished_at":"%s","invocation_id":"%s","backend_error":{"classification":"%s","transient":%s,"automatic_retry_safe":%s}}\n' \
    "$1" "$2" "$3" "$4" "$5" "$6" > "$MOCK_ROOT/$7.json"
}
run_branch() { /bin/sh "$VICHE_TOWN_ROOT/government/branch.sh" bootstrap "$1"; }
registry_row() { awk -F '\t' -v k="$1" '$1==k {print $2}' "$registry"; }
ledger_rows_for() { awk -F '\t' -v k="$1" '$2==k {n++} END {print n+0}' "$ledger"; }

# --- Part 1: the office supervisor path (branch-bootstrap) ------------------
printf '{"state":"idle","model":null,"variant":"low"}\n' > "$MOCK_ROOT/executive-agent.json"
printf 'executive\texecutive-agent\n' > "$registry"
base=$(date +%s)

# A: a single transient failure enters the ledger; no new appointment.
set_status failed "$((base+1))" run-a1 upstream_endpoint_unavailable true true executive-agent
run_branch executive
test "$(registry_row executive)" = executive-agent
test "$(ledger_rows_for executive)" -eq 1
test "$(awk -F '\t' -v k=executive '$2==k && $8=="failed" {n++} END {print n+0}' "$ledger")" -eq 1
test "$(awk -F '\t' -v k=executive '$2==k && $6=="yes" {n++} END {print n+0}' "$ledger")" -eq 1
test "$(awk -F '\t' -v k=executive '$2==k && $9=="true" {n++} END {print n+0}' "$ledger")" -eq 1
test -s "$VICHE_STATE_ROOT/appointments/terminal-evidence/executive-agent"
# A fresh terminal event is NOT an immediate replacement.
if oc_supervisor_replacement_due "$liv" executive "$(date +%s)" failed; then
  echo 'decision point fired on a fresh terminal event' >&2; exit 1
fi

# B: a second distinct transient failure is still below the threshold.
set_status failed "$((base+2))" run-a2 upstream_endpoint_unavailable true true executive-agent
run_branch executive
test "$(registry_row executive)" = executive-agent
test "$(ledger_rows_for executive)" -eq 2
if oc_supervisor_replacement_due "$liv" executive "$(date +%s)" failed; then
  echo 'decision point fired below the Act 19 threshold' >&2; exit 1
fi

# C: the third distinct transient failure inside the window reaches the
# Act 19 §3.1 threshold: branch-bootstrap performs exactly one replacement.
set_status failed "$((base+3))" run-a3 upstream_endpoint_unavailable true true executive-agent
run_branch executive
new_exec_id=$(/bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" resolve executive)
test "$new_exec_id" != executive-agent
test "$(registry_row executive)" = "$new_exec_id"
test "$(wc -l < "$VICHE_STATE_ROOT/liveness/recoveries.log")" -eq 1

# C2: a permanent (non-transient) failure records the same complete row shape.
# Regression: a stray "$tflag" before "$now" shifted now into the workdir
# column (so the head column became "-") and pushed terminal_state, the
# transient flag and the evidence path one column too far right.
exec_head=$(git -C "$d/seats/branches/executive" rev-parse HEAD)
set_status failed "$((base+4))" run-a4 auth_invalid false false "$new_exec_id"
run_branch executive
permanent_row=$(awk -F '\t' -v k=executive '$2==k && $5=="auth_invalid"' "$ledger")
test -n "$permanent_row"
test "$(printf '%s\n' "$permanent_row" | awk -F '\t' '{print $7}')" = "$exec_head"
test "$(printf '%s\n' "$permanent_row" | awk -F '\t' '{print $8}')" = failed
test "$(printf '%s\n' "$permanent_row" | awk -F '\t' '{print $9}')" = false
test "$(printf '%s\n' "$permanent_row" | awk -F '\t' '{print $10}')" = "$(oc_terminal_evidence_path "$new_exec_id")"

# --- Part 2: the terminal-continuity decision-point path -------------------
# D: a freshly dead office below threshold — terminal continuity defers.
judge_id=$(/bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" ensure judiciary)
set_status failed "$(date +%s)" run-judge-fresh upstream_endpoint_unavailable true true "$judge_id"
run_branch judiciary
test "$(registry_row judiciary)" = "$judge_id"
if oc_supervisor_replacement_due "$liv" judiciary "$(date +%s)" failed; then
  echo 'decision point fired on a fresh terminal event (judiciary)' >&2; exit 1
fi

# E: an aged terminal event — the decision point is due: terminal continuity
# replaces the dead appointment with a new reconcilatory one.
econ_id=$(/bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" ensure economy)
set_status failed "$(( $(date +%s) - 3600 ))" run-econ-death upstream_endpoint_unavailable true true "$econ_id"
run_branch economy
econ_id_after=$(registry_row economy)
test "$econ_id_after" != "$econ_id"
jq -e '.state=="awaiting_reconciliation" and .previous_agent=="'"$econ_id"'"' \
  "$d/state/continuity/reconciliation-economy.json" >/dev/null
test -s "$d/state/liveness/last-reset-economy"

# --- Part 3: sitting consults the same decision point -----------------------
# F: sitting on a fresh death defers (no immediate new appointment).
innov_id=$(/bin/sh "$VICHE_TOWN_ROOT/government/appointments.sh" ensure innovation-centre)
set_status failed "$(date +%s)" run-inv-0 upstream_endpoint_unavailable true true "$innov_id"
oc_record_failure "$liv" innovation-centre "$innov_id" run-inv-0 upstream_endpoint_unavailable "$(date +%s)" yes "$(date +%s)" "$d/seats/branches/innovation-centre" failed true "$(oc_terminal_evidence_path "$innov_id")"
/bin/sh "$VICHE_TOWN_ROOT/government/sitting.sh" innovation-centre
test "$(registry_row innovation-centre)" = "$innov_id"
if oc_supervisor_replacement_due "$liv" innovation-centre "$(date +%s)" failed; then
  echo 'decision point fired on a fresh terminal event (innovation-centre)' >&2; exit 1
fi

# F2: the §3.1 threshold is reached — sitting replaces through the shared
# decision point and re-resolves the seat before returning.
oc_record_failure "$liv" innovation-centre "$innov_id" run-inv-1 upstream_endpoint_unavailable "$(date +%s)" yes "$(date +%s)" "$d/seats/branches/innovation-centre" failed true "$(oc_terminal_evidence_path "$innov_id")"
oc_record_failure "$liv" innovation-centre "$innov_id" run-inv-2 upstream_endpoint_unavailable "$(date +%s)" yes "$(date +%s)" "$d/seats/branches/innovation-centre" failed true "$(oc_terminal_evidence_path "$innov_id")"
set_status failed "$(date +%s)" run-inv-2 upstream_endpoint_unavailable true true "$innov_id"
/bin/sh "$VICHE_TOWN_ROOT/government/sitting.sh" innovation-centre
innov_id_after=$(registry_row innovation-centre)
test "$innov_id_after" != "$innov_id"
jq -e '.state=="awaiting_reconciliation" and .previous_agent=="'"$innov_id"'"' \
  "$d/state/continuity/reconciliation-innovation-centre.json" >/dev/null

echo 'Office failure-recorder real-integration smoke passed'
    )
    ;;
  oversight-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic test of independent, clocked failure detection and auditor dispatch.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/bin" "$scratch/town/government" "$scratch/town/records" "$scratch/state" "$scratch/seats/branches/judiciary"
printf 'authoritative fixture\n' > "$scratch/charter"
: > "$scratch/town/records/SUMMONED.txt"
cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
"board comment")
    printf "posted\\n" >> "$NOTICES"
    ;;
"board list")
    printf '%s\n' "$MOCK_BOARD"
    ;;
"agent status")
    case "$*" in
        *c1e00008*) printf '{"state":"%s","model":"%s","variant":"%s"}\n' "$AUDIT_STATE" "$MODEL" "$VARIANT";;
        *) printf '{"state":"%s","last_activity_at":%s,"backend_error":{"classification":"%s"}}\n' "$EXEC_STATE" "$LAST" "$ERROR";;
    esac
    ;;
"agent run")
    case "$*" in
        *"authoritative fixture"*) printf 'audit-dispatch\n' >> "$DISPATCHES";;
        *) exit 70;;
    esac
    ;;
*) exit 90 ;;
esac
MOCK
chmod +x "$scratch/bin/antonina"
PATH=$scratch/bin:$PATH
mkdir -p "$scratch/town/government"
dash "$repo/tests/cases-governance.sh" --appointment-stub > "$scratch/town/government/appointments.sh"
chmod +x "$scratch/town/government/appointments.sh"
cp "$repo/government/INSTITUTIONAL-MANUAL.md" "$repo/government/history.py" "$scratch/town/government/"
cp "$repo/government/git-workflow.py" "$scratch/town/government/git-workflow.py"
cp "$repo/government/office-continuity.sh" "$scratch/town/government/office-continuity.sh"
VICHE_TOWN_ROOT=$scratch/town
VICHE_SEATS_ROOT=$scratch/seats
VICHE_STATE_ROOT=$scratch/state
VICHE_CONSTITUTION=$scratch/charter
VICHE_OVERSIGHT_REPO=$scratch/unavailable-kawun
VICHE_OVERSIGHT_NOW=20000
VICHE_OVERSIGHT_ISSUE_PATTERN=Kawun
VICHE_OVERSIGHT_ISSUE_PATTERN=Kawun
MOCK_BOARD='[{"number":152,"title":"Kawun: audit secrets"},{"number":43,"title":"Unrelated project"}]'
EXEC_STATE=failed
ERROR=upstream_endpoint_unavailable
LAST=19500
AUDIT_STATE=idle
MODEL=test-provider/example
VARIANT=low
DISPATCHES=$scratch/dispatches
NOTICES=$scratch/notices
VICHE_TOWNHALL_ID=302
export PATH VICHE_TOWN_ROOT VICHE_SEATS_ROOT VICHE_STATE_ROOT VICHE_CONSTITUTION
export VICHE_OVERSIGHT_REPO VICHE_OVERSIGHT_ISSUE_PATTERN VICHE_OVERSIGHT_NOW MOCK_BOARD EXEC_STATE ERROR LAST
VICHE_AUDIT_SELECTION=0
VICHE_AUDIT_CHECKS=0
export AUDIT_STATE MODEL VARIANT DISPATCHES NOTICES VICHE_TOWNHALL_ID VICHE_AUDIT_SELECTION VICHE_AUDIT_CHECKS
/bin/sh "$repo/government/board-trail.sh" watch
incident=$scratch/state/oversight/incident.json
jq -e '.first_seen == 20000 and (.signals | index("executive_failed")) and .open_assigned_issues_first_page == 1' "$incident" >/dev/null
/bin/sh "$repo/government/audit-cycle.sh"
[ "$(wc -l < "$DISPATCHES")" -eq 1 ]
/bin/sh "$repo/government/audit-cycle.sh"
[ "$(wc -l < "$DISPATCHES")" -eq 1 ]

VICHE_OVERSIGHT_NOW=28001
export VICHE_OVERSIGHT_NOW
/bin/sh "$repo/government/board-trail.sh" watch
jq -e '.parliamentary_response_overdue == true and .parliamentary_hearing_recorded == false and .first_seen == 20000' "$incident" >/dev/null
[ "$(wc -l < "$NOTICES")" -eq 1 ]
/bin/sh "$repo/government/board-trail.sh" watch
[ "$(wc -l < "$NOTICES")" -eq 1 ]

printf '%s\n' '{"incident_id":20000,"evidence_ref":"https://example.com/hearing"}' > "$scratch/state/oversight/hearings/20000.json"
/bin/sh "$repo/government/board-trail.sh" watch
jq -e '.parliamentary_response_overdue == false and .parliamentary_hearing_recorded == true' "$incident" >/dev/null
printf '%s\n' c1a00008 > "$scratch/town/records/SUMMONED.txt"
/bin/sh "$repo/government/audit-cycle.sh"
[ "$(wc -l < "$DISPATCHES")" -eq 2 ]

: > "$scratch/town/records/SUMMONED.txt"
MODEL=other-provider/other-model
export MODEL
/bin/sh "$repo/government/audit-cycle.sh"
[ "$(wc -l < "$DISPATCHES")" -eq 2 ]
MODEL=test-provider/example
EXEC_STATE=idle
MOCK_BOARD='[]'
export MODEL EXEC_STATE MOCK_BOARD
/bin/sh "$repo/government/board-trail.sh" watch
[ ! -e "$incident" ]
[ -s "$scratch/state/oversight/history.jsonl" ]
echo 'Independent oversight smoke checks passed'
    )
    ;;
  terminal-continuity-o1-smoke.sh)
    shift
    (
#!/bin/sh
# O1: stopped/killed appointments must never auto-renew. A null intent does
# NOT prove accidental termination (an out-of-band human SIGTERM looks
# identical), so ambiguous terminal states record a durable hold for
# agent-led Executive investigation instead of blindly replacing. Only a
# positively dead failed backend turn keeps the automatic reconciliatory
# appointment; explicit stop intent and live runners must never respawn.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/bin" "$d/town/government" "$d/seats/branches/innovation-centre" "$d/seats/branches/innovation-office" "$d/seats/c1a00001" "$d/state" "$d/mock"
git -C "$d/seats/branches/innovation-centre" init -q
git -C "$d/seats/branches/innovation-centre" -c user.name=fixture -c user.email=fixture@example.com commit --allow-empty -qm baseline
git -C "$d/seats/branches/innovation-office" init -q
git -C "$d/seats/branches/innovation-office" -c user.name=fixture -c user.email=fixture@example.com commit --allow-empty -qm office
git -C "$d/seats/c1a00001" init -q
git -C "$d/seats/c1a00001" -c user.name=fixture -c user.email=fixture@example.com commit --allow-empty -qm clerk
printf 'c1a00001\tClerk\tintake\n' > "$d/town/government/seats.tsv"
cat > "$d/town/government/appointments.sh" <<'MOCK'
#!/bin/sh
case "$1" in
  resolve|ensure) cat "$MOCK_ROOT/registry" ;;
  replace)
    [ "$3" = "$(cat "$MOCK_ROOT/registry")" ] || exit 1
    printf '%s\n' "$*" >> "$MOCK_ROOT/replacements"
    printf 'new-agent\n' > "$MOCK_ROOT/registry"
    printf 'new-agent\n' ;;
  *) exit 5 ;;
esac
MOCK
cat > "$d/bin/antonina" <<'MOCK'
#!/bin/sh
case "$1 $2" in
  'agent status') cat "$MOCK_ROOT/$4.json" ;;
  'agent log') echo "mock log" ;;
  *) exit 6 ;;
esac
MOCK
chmod +x "$d/bin/antonina" "$d/town/government/appointments.sh"
cp "$repo/government/terminal-continuity.sh" "$d/town/government/terminal-continuity.sh"
export PATH="$d/bin:$PATH" MOCK_ROOT="$d/mock"
export VICHE_TOWN_ROOT="$d/town" VICHE_SEATS_ROOT="$d/seats" VICHE_STATE_ROOT="$d/state"

# Control: a positively dead failed backend turn enters the single-source
# ledger; terminal continuity by itself does not replace while the shared
# supervisor decision point is not due — a fresh terminal event never
# triggers an immediate new appointment.
printf 'old-agent\n' > "$d/mock/registry"
: > "$d/mock/replacements"
printf '{"state":"failed","alive":false,"active_runner":false,"intent":null,"native_session_id":"ses_failed","steers_pending":0,"finished_at":1000.0,"backend_error":{"classification":"transient_backend_server_error","transient":true,"automatic_retry_safe":false}}\n' > "$d/mock/old-agent.json"
cp "$repo/government/office-continuity.sh" "$d/town/government/office-continuity.sh"
. "$repo/government/office-continuity.sh"
if /bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre 2>"$d/fresh-err"; then
  echo 'terminal continuity replaced without the decision point being due' >&2; exit 1
fi
test "$(cat "$d/mock/registry")" = old-agent
test "$(wc -l < "$d/mock/replacements")" -eq 0
grep -Fq 'not due for replacement' "$d/fresh-err"
# Once the terminal event ages past the decision point cooldown, the office
# is due: a newly dead office earns a new reconciliatory appointment with
# durable evidence, never a prompt replay of the uncertain turn.
now_s=$(date +%s)
oc_record_failure "$d/state/liveness" innovation-centre old-agent run-old-aged \
  upstream_endpoint_unavailable "$((now_s - 3600))" yes "$now_s" \
  "$d/seats/branches/innovation-centre" failed true ""
/bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre
test "$(cat "$d/mock/registry")" = new-agent
test "$(wc -l < "$d/mock/replacements")" -eq 1
jq -e '.state=="awaiting_reconciliation" and .previous_agent=="old-agent"' "$d/state/continuity/reconciliation-innovation-centre.json" >/dev/null

reset_office() {
  printf 'old-agent\n' > "$d/mock/registry"
  : > "$d/mock/replacements"
  rm -f "$d/state/continuity/reconciliation-innovation-centre.json"
  rm -f "$d/state/liveness/unsafe-holds/innovation-centre"
  # Each scenario is independent: the replacement boundary recorded by an
  # earlier scenario must not suppress a later one. The durable aged ledger
  # event remains, so the shared decision point can still be exercised.
  rm -f "$d/state/liveness/last-reset-innovation-centre"
}

# Null-intent killed: ambiguous (human SIGTERM looks identical). No renewal;
# a durable hold is recorded exactly once for agent-led investigation.
reset_office
printf '{"state":"killed","alive":false,"active_runner":null,"intent":null,"native_session_id":"ses_killed","steers_pending":0,"finished_at":2000.0,"backend_error":null}\n' > "$d/mock/old-agent.json"
if /bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre 2>"$d/killed-err"; then
  echo 'killed null-intent strand auto-renewed' >&2; exit 1
fi
test "$(cat "$d/mock/registry")" = old-agent
test "$(wc -l < "$d/mock/replacements")" -eq 0
test ! -e "$d/state/continuity/reconciliation-innovation-centre.json"
grep -Fq 'old-agent' "$d/state/liveness/unsafe-holds/innovation-centre"
grep -Fq 'ambiguous intent' "$d/killed-err"
# Repeated polls are not new invocations: the same hold is recorded once.
if /bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre 2>/dev/null; then
  echo 'killed re-poll unexpectedly renewed' >&2; exit 1
fi
test "$(wc -l < "$d/state/liveness/unsafe-holds/innovation-centre")" -eq 1
test "$(wc -l < "$d/mock/replacements")" -eq 0

# Positively identified model-capacity kill: a provider quota stop is not an
# ambiguous worker termination. It reconciles to a fresh appointment, and no
# blocking hold is left behind for an office that no automatic path could clear.
reset_office
printf '{"state":"killed","alive":false,"active_runner":null,"intent":null,"native_session_id":"ses_quota","steers_pending":0,"finished_at":2500.0,"backend_error":{"classification":"model_quota_exhausted","transient":false,"automatic_retry_safe":false}}\n' > "$d/mock/old-agent.json"
if ! /bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre 2>"$d/quota-err"; then
  echo 'model-quota kill did not reconcile' >&2; exit 1
fi
test "$(cat "$d/mock/registry")" = new-agent
test "$(wc -l < "$d/mock/replacements")" -eq 1
test ! -e "$d/state/liveness/unsafe-holds/innovation-centre"
grep -Fq 'model quota exhaustion' "$d/quota-err"

# Positively identified in-band supervisor stop: the budget engine records the
# exact appointment and reason. It is not an ambiguous out-of-band kill, so it
# reconciles to a fresh appointment and the old cause record is archived.
reset_office
mkdir -p "$d/state/liveness/terminal-causes"
printf '2600\tbudget_supervisor_hold:meter_or_session_binding_unknown_after_launch\told-agent\tr123\n' > "$d/state/liveness/terminal-causes/old-agent"
printf '{"state":"killed","alive":false,"active_runner":null,"intent":null,"native_session_id":"ses_timeout","steers_pending":0,"finished_at":2600.0,"backend_error":null}\n' > "$d/mock/old-agent.json"
if ! /bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre 2>"$d/timeout-err"; then
  echo 'identified in-band stop did not reconcile' >&2; exit 1
fi
test "$(cat "$d/mock/registry")" = new-agent
test "$(wc -l < "$d/mock/replacements")" -eq 1
test ! -e "$d/state/liveness/unsafe-holds/innovation-centre"
test -s "$d/state/liveness/archived-terminal-causes/old-agent"
grep -Fq 'budget_supervisor_hold' "$d/timeout-err"

# A malformed cause record is not identification: keep the hold.
reset_office
printf '2600\tnot a valid cause\told-agent\tr124\n' > "$d/state/liveness/terminal-causes/old-agent"
printf '{"state":"killed","alive":false,"active_runner":null,"intent":null,"native_session_id":"ses_timeout2","steers_pending":0,"finished_at":2601.0,"backend_error":null}\n' > "$d/mock/old-agent.json"
if /bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre 2>/dev/null; then
  echo 'malformed cause cleared a hold' >&2; exit 1
fi
test "$(cat "$d/mock/registry")" = old-agent
grep -Fq 'old-agent' "$d/state/liveness/unsafe-holds/innovation-centre"
rm -f "$d/state/liveness/terminal-causes/old-agent"

# Explicit stop intent: a positive manual stop must never respawn.
reset_office
printf '{"state":"stopped","alive":false,"active_runner":false,"intent":"stop","native_session_id":"ses_stop","steers_pending":0,"finished_at":3000.0,"backend_error":null}\n' > "$d/mock/old-agent.json"
if /bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre 2>"$d/stop-err"; then
  echo 'intentional stop respawned' >&2; exit 1
fi
test "$(cat "$d/mock/registry")" = old-agent
test "$(wc -l < "$d/mock/replacements")" -eq 0
grep -Fq 'intentionally stopped' "$d/stop-err"

# Live runner: an uncertain active process must never be duplicated.
reset_office
printf '{"state":"stopped","alive":false,"active_runner":true,"intent":null,"native_session_id":"ses_live","steers_pending":0,"finished_at":4000.0,"backend_error":null}\n' > "$d/mock/old-agent.json"
if /bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre 2>"$d/live-err"; then
  echo 'live runner duplicated' >&2; exit 1
fi
test "$(cat "$d/mock/registry")" = old-agent
test "$(wc -l < "$d/mock/replacements")" -eq 0
test ! -e "$d/state/liveness/unsafe-holds/innovation-centre"
grep -Fq 'live process' "$d/live-err"

# Unknown: a transient observation is neither terminal nor idle evidence.
reset_office
printf '{"state":"unknown","alive":true,"active_runner":null,"intent":null,"native_session_id":"ses_unknown","steers_pending":0,"backend_error":null}\n' > "$d/mock/old-agent.json"
if ! /bin/sh "$repo/government/terminal-continuity.sh" recover innovation-centre 2>/dev/null; then
  echo 'unknown observation treated as terminal' >&2; exit 1
fi
test "$(cat "$d/mock/registry")" = old-agent
test "$(wc -l < "$d/mock/replacements")" -eq 0
test ! -e "$d/state/liveness/unsafe-holds/innovation-centre"

# Clerk gate: a terminally killed Clerk must block intake/sitting dispatch,
# not pass silently. A healthy idle Clerk still passes.
printf 'clerk-agent\n' > "$d/mock/registry"
printf '{"state":"killed","alive":false,"active_runner":false,"intent":null,"native_session_id":"ses_clerk","steers_pending":0,"finished_at":5000.0,"backend_error":null}\n' > "$d/mock/clerk-agent.json"
if /bin/sh "$repo/government/branch.sh" parliament clerk --gate 2>"$d/gate-err"; then
  echo 'Clerk gate passed a killed appointment' >&2; exit 1
fi
grep -Fq 'clerk-agent' "$d/state/liveness/unsafe-holds/c1a00001"
printf '{"state":"idle","alive":false,"active_runner":false,"intent":null,"native_session_id":"ses_clerk2","steers_pending":0,"backend_error":null}\n' > "$d/mock/clerk-agent.json"
rm -f "$d/state/liveness/unsafe-holds/c1a00001"
if ! /bin/sh "$repo/government/branch.sh" parliament clerk --gate 2>/dev/null; then
  echo 'Clerk gate blocked a healthy appointment' >&2; exit 1
fi

# Clerk gate branch in isolation (no terminal-continuity to run first): a
# still-terminal killed Clerk at gate time is refused reconciliation, not reuse.
mkdir -p "$d/town2/government"
cp "$d/town/government/appointments.sh" "$d/town2/government/appointments.sh"
cp "$d/town/government/seats.tsv" "$d/town2/government/seats.tsv"
printf 'clerk-agent\n' > "$d/mock/registry"
printf '{"state":"killed","alive":false,"active_runner":false,"intent":null,"native_session_id":"ses_clerk3","steers_pending":0,"finished_at":6000.0,"backend_error":null}\n' > "$d/mock/clerk-agent.json"
if VICHE_TOWN_ROOT="$d/town2" /bin/sh "$repo/government/branch.sh" parliament clerk --gate 2>"$d/gate2-err"; then
  echo 'Clerk gate passed terminal killed state' >&2; exit 1
fi
grep -Fq 'reconciliation required' "$d/gate2-err"
echo 'Terminal-continuity O1 hold-not-renew smoke passed'
    )
    ;;
  cold-recovery-floor-smoke.sh)
    shift
    (
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' 0
VICHE_TOWN_ROOT=$repo
VICHE_STATE_ROOT=$scratch/state
export VICHE_TOWN_ROOT VICHE_STATE_ROOT
mkdir -p "$VICHE_STATE_ROOT"
# All input is committed source, ledgers or reachable Git history.
# A linked worktree may see unpublished branch objects, unlike a fresh clone.
# Require the exact independently reviewed legacy marker to be in HEAD ancestry.
marker_commit=$(python3 "$repo/government/history.py" --root "$repo" read records/reviews/CLERK-ACT27-LEGACY-MARKER-INDEPENDENT-REVIEW-20261120.md | sed -n 's/.*marker commit `\([0-9a-f]\{40\}\)`.*/\1/p')
test -n "$marker_commit"
git -C "$repo" merge-base --is-ancestor "$marker_commit" HEAD
python3 "$repo/government/history.py" verify
python3 "$repo/government/bills.py" verify-archive
python3 "$repo/government/obligation-expiry.py" proceed verify "$repo" "$VICHE_STATE_ROOT"
python3 "$repo/government/founder-incidents.py" restore-intake "$repo/records/recovery.json" --inbox "$VICHE_STATE_ROOT/founder-inbox"
python3 "$repo/government/knowledge-budget-tool.py" recovery restore "$repo/records/recovery.json" "$VICHE_STATE_ROOT/knowledge/budget"
python3 "$repo/government/institutional-cases.py" report > "$scratch/cases.json"
python3 - "$repo" "$scratch" <<'PYRECOVERY'
import importlib.util,json,pathlib,sys
repo,scratch=map(pathlib.Path,sys.argv[1:])
state=scratch/"state"
def read(path): return json.loads(path.read_text())
def load(name):
 spec=importlib.util.spec_from_file_location(name,repo/"government"/(name+".py"))
 m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
bundle=read(repo/"records/recovery.json")["sections"]
history=load("history")
for section in history.RECOVERY_PATHS:
 assert json.loads(history.recovery_section(repo,section))==bundle[section]
# Isolated clone: reject modified, missing, and mixed recovery data.
import subprocess
fixture=scratch/"recovery-tamper"
subprocess.run(["git","clone","-q","--shared",str(repo),str(fixture)],check=True)
path=fixture/"records/recovery.json"
original=path.read_bytes()
for raw in (original+b" ", b"{}"):
 path.write_bytes(raw)
 try:history.recovery_section(fixture,"cases")
 except (ValueError,subprocess.CalledProcessError):pass
 else:raise AssertionError("uncommitted recovery data accepted")
path.write_bytes(original)
shadow=fixture/history.RECOVERY_PATHS["cases"]
shadow.parent.mkdir(parents=True,exist_ok=True); shadow.write_text("{}")
try:history.recovery_section(fixture,"cases")
except ValueError:pass
else:raise AssertionError("mixed recovery formats accepted")
shadow.unlink()
path.unlink()
try:history.recovery_section(fixture,"cases")
except ValueError:pass
else:raise AssertionError("missing recovery data accepted")
# A committed JSON object with duplicate keys is ambiguous too; exact Git
# provenance alone must not make two contradictory representations valid.
path.write_bytes(b'{"schema":"wrong",'+original.lstrip()[1:])
subprocess.run(["git","-C",str(fixture),"add","records/recovery.json"],check=True)
subprocess.run(["git","-C",str(fixture),"-c","user.name=Fixture",
 "-c","user.email=fixture@example.invalid","-c","commit.gpgsign=false",
 "commit","-qm","duplicate recovery schema"],check=True)
try:history.recovery_section(fixture,"cases")
except ValueError as exc:assert "duplicate recovery JSON key" in str(exc)
else:raise AssertionError("ambiguous committed recovery JSON accepted")
intake=bundle["intake"]
inbox=state/"founder-inbox"
assert {p.name for p in (inbox/"ack").iterdir()}==set(intake["acknowledged"])
assert not list((inbox/"pending").iterdir())
assert not list((inbox/"sent").iterdir())
assert (inbox/"recovery-review-required").is_file()
if intake["unverified"]:
 assert read(inbox/"recovery-unverified.json")==intake["unverified"]
budget=bundle["budget"]
restored=state/"knowledge/budget"
assert (restored/"recovery-unverified.json").is_file()
assert {p.stem for p in (restored/"reservations").glob("*.json")}=={r["id"] for r in budget["rows"]}
for row in budget["rows"]:
 assert read(restored/"reservations"/(row["id"]+".json"))==row
cases=bundle["cases"]
report=read(scratch/"cases.json")
assert report["recovery_review_required"] is True
case_module=load("institutional-cases")
# The committed appointment history is useful evidence, not a live registry.
appointment_history=case_module.historical_appointments()
assert not (state/"appointments").exists()
assert appointment_history["registry"] and appointment_history["transitions"]
print("Historical appointments: %d transitions, %d omitted rows, %d chain breaks" % (
 len(appointment_history["transitions"]),len(appointment_history["omitted"]),
 len(appointment_history["summary"]["gaps"])))
bad=dict(appointment_history,summary={"gaps":[],"current_mismatches":["invalid"]})
try:
 case_module.validate_appointment_history(bad)
except ValueError:
 pass
else:
 raise AssertionError("false appointment summary accepted")
rows=[r["case"] for r in cases["records"].values()]
assert {r["id"] for r in report["open_cases"]}=={r["id"] for r in rows if r["state"]=="open"}
assert report["unresolved_without_closure_evidence_count"]==sum(case_module.closure_unsubstantiated(r) for r in rows)
audit=load("audit-accountability")
ledger=repo/"records/oversight/corrections/ledger.jsonl"
ids={r["case_id"] for r in map(json.loads,ledger.read_text().splitlines()) if r.get("type")!="cycle_registry_checkpoint"}
confirmed=sum(audit.committed_confirmed_correction(case_id) is not None for case_id in sorted(ids))
assert confirmed>0
assert not audit.current_cycle_token()
print("Cold recovery floor: %d audit cases, %d confirmed corrections, %d institutional cases, %d known liabilities, %d acknowledged receipts" % (len(ids),confirmed,len(rows),len(budget["rows"]),len(intake["acknowledged"])))
print("Recovery reconciliation remains required; no claim of full operational recovery")
PYRECOVERY
# A symlink target is a Git blob but never valid regular evidence.
python3 - "$repo" "$scratch" <<'PYHISTORY'
import pathlib,subprocess,sys,hashlib
repo,scratch=map(pathlib.Path,sys.argv[1:])
fixture=scratch/"mode-fixture"
fixture.mkdir()
subprocess.run(["git","-C",str(fixture),"init","-q"],check=True)
(fixture/"records").mkdir()
(fixture/"records/bad").symlink_to("target")
subprocess.run(["git","-C",str(fixture),"add","records/bad"],check=True)
subprocess.run(["git","-C",str(fixture),"-c","user.name=Fixture","-c","user.email=fixture@example.invalid","-c","commit.gpgsign=false","commit","-qm","symlink"],check=True)
commit=subprocess.check_output(["git","-C",str(fixture),"rev-parse","HEAD"],text=True).strip()
(fixture/"records/history.tsv").write_text("path\tcommit\tsha256\tbytes\tcategory\ttitle\nrecords/bad\t"+commit+"\t"+hashlib.sha256(b"target").hexdigest()+"\t6\tevidence\tfixture\n")
run=subprocess.run([sys.executable,str(repo/"government/history.py"),"--root",str(fixture),"verify"],capture_output=True,text=True)
assert run.returncode!=0 and "not a regular file" in run.stderr
print("Historical source mode substitution rejected")
PYHISTORY
    )
    ;;
  appointment-lock-signal-smoke.sh)
    shift
    (
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
python3 - "$repo" <<'PYLOCK'
import os,pathlib,signal,subprocess,sys,tempfile,time
repo=pathlib.Path(sys.argv[1])
with tempfile.TemporaryDirectory() as directory:
    root=pathlib.Path(directory)
    town,state,seats,binpath=[root/n for n in ("town","state","seats","bin")]
    for p in (town/"government",state/"appointments",seats/"c1a00001",binpath):
        p.mkdir(parents=True)
    (town/"government/seats.tsv").write_text("c1a00001\tClerk\tintake\n")
    registry=state/"appointments/appointments.tsv"
    registry.write_text("c1a00001\tfixture-agent\n")
    mock=binpath/"antonina"
    mock.write_text("""#!/bin/sh
set -eu
[ "$1 $2" = "agent status" ] || exit 99
if [ "${BLOCK_STATUS:-}" = yes ]; then
  touch "$FIXTURE_ROOT/entered"
  while [ ! -e "$FIXTURE_ROOT/release" ]; do sleep 0.05; done
fi
printf '{"state":"idle"}\n'
""")
    mock.chmod(0o755)
    env=dict(os.environ,PATH=str(binpath)+":"+os.environ["PATH"],
             VICHE_TOWN_ROOT=str(town),VICHE_STATE_ROOT=str(state),
             VICHE_SEATS_ROOT=str(seats),VICHE_SESSION_ROTATION="off",
             FIXTURE_ROOT=str(root),BLOCK_STATUS="yes")
    command=["/bin/sh",str(repo/"government/appointments.sh"),"ensure","c1a00001"]
    first=subprocess.Popen(command,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    second=None
    try:
        deadline=time.monotonic()+5
        while not (root/"entered").exists() and time.monotonic()<deadline:
            time.sleep(.02)
        assert (root/"entered").exists() and (state/"appointments/lock").is_dir()
        # Second caller cannot enter while the first retains its critical section.
        second=subprocess.Popen(command,env=dict(env,BLOCK_STATUS="no"),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        first.send_signal(signal.SIGTERM)
        (root/"release").touch()
        out,err=first.communicate(timeout=10)
        assert first.returncode==130,(first.returncode,out,err)
        out,err=second.communicate(timeout=12)
        assert second.returncode==0 and out==b"fixture-agent\n",(second.returncode,out,err)
        assert not (state/"appointments/lock").exists()
        assert registry.read_text()=="c1a00001\tfixture-agent\n"
    finally:
        (root/"release").touch()
        for proc in (first,second):
            if proc is not None and proc.poll() is None:
                proc.kill();proc.communicate(timeout=5)
print("Appointment lock signal: holder exits, successor serialized, registry unchanged")
PYLOCK
    )
    ;;
# Former suite: tests/cases-governance.sh


  ballot-completeness-smoke.sh)
    shift
    (
#!/bin/sh
# ballot-completeness.sh smoke test (hermetic; POSIX /bin/sh).
# Proves the consolidation audit re-fetches and reports an origin ballot branch
# whose seat line is absent from the durable ballot record (the 2026-10-21 Act 22
# defect), and passes when every origin branch is counted.
set -eu

repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT

origin=$scratch/origin.git
town=$scratch/town
git init -q --bare "$origin"
git clone -q "$origin" "$town"
mkdir -p "$town/government" "$town/records/ballots"
cp "$repo/government/tally.sh" "$town/government/"
git -C "$town" config user.email t@t
git -C "$town" config user.name t
echo seed > "$town/seed"
git -C "$town" add -A
git -C "$town" commit -qm init
git -C "$town" push -q origin HEAD:main
git -C "$town" branch -q main 2>/dev/null || true

for seat in c1a00001 c1a00002; do
    git -C "$town" checkout -q -b "ballot/$seat-b"
    mkdir -p "$town/records/ballots"
    printf '%s\tyes\tdeadbeef\n' "$seat" > "$town/records/ballots/b.tsv"
    git -C "$town" add -A
    git -C "$town" commit -qm "$seat ballot"
    git -C "$town" push -q origin "ballot/$seat-b"
    git -C "$town" checkout -q main
done

# Durable record counts only c1a00001 -> c1a00002 must be reported missing.
mkdir -p "$town/records/ballots"
printf 'c1a00001\tyes\tdeadbeef\n' > "$town/records/ballots/b.tsv"
if VICHE_TOWN_ROOT=$town /bin/sh "$town/government/tally.sh" completeness b; then
    echo "FAIL: expected a missing-ballot failure"; exit 1
fi

# Count c1a00002 too -> complete.
mkdir -p "$town/records/ballots"
printf 'c1a00001\tyes\tdeadbeef\nc1a00002\tyes\tdeadbeef\n' > "$town/records/ballots/b.tsv"
VICHE_TOWN_ROOT=$town /bin/sh "$town/government/tally.sh" completeness b >/dev/null

echo "ballot-completeness smoke passed"
    )
    ;;

  bills-smoke.sh)
    shift
    (
#!/bin/sh
# Act 31 §8: a bill's state comes from the records that decide it, never from
# its own (often stale) header or from file times.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
t=$d/town
mkdir -p "$t/government" "$t/records/bills" "$t/records/ballots"
git -C "$t" init -q -b main
git -C "$t" config user.name Fixture
git -C "$t" config user.email fixture@example.invalid
git -C "$t" config commit.gpgsign false
printf 'c1a00001\tClerk\tx\nc1a00002\tA\tx\nc1a00003\tB\tx\n' > "$t/government/seats.tsv"
# Enacted bills keep a stale "DRAFT ... NOT ENACTED" header; the law decides.
printf '# DRAFT — Old Act (NOT ENACTED)\n' > "$t/records/bills/old-act.md"
printf '# Laws\n## Act 3 — Old Act (enacted by recorded vote on bill old-act)\n' > "$t/government/LAWS.md"
printf '# DRAFT — Gate Act (NOT ENACTED)\n' > "$t/records/bills/gate-act.md"
printf '*`government/tally.sh gate-act` PASSED.*\n' >> "$t/government/LAWS.md"
# Withdrawn by its sponsor even though ballots were once solicited.
printf '# WITHDRAWN — Bad Act\n' > "$t/records/bills/bad-act.md"
printf 'vote\n' > "$t/records/ballots/bad-act-vote-instructions.md"
# A draft nobody solicited ballots for is not vote business.
printf '# DRAFT — Idea\n' > "$t/records/bills/idea.md"
# An open bill: solicited; one seat voted on the current text, one on an old text.
printf '# Live Act\n' > "$t/records/bills/live-act.md"
printf 'vote\n' > "$t/records/ballots/live-act-vote-instructions.md"
digest=$(sha256sum "$t/records/bills/live-act.md" | cut -d ' ' -f 1)
printf 'c1a00002\tyes\t%s\nc1a00003\tno\tstale\n' "$digest" > "$t/records/ballots/live-act.tsv"
# Versions: v1 is superseded by a solicited v2; the old upper-case marker counts.
printf '# Twin Act\n' > "$t/records/bills/twin-act.md"
printf 'vote\n' > "$t/records/ballots/twin-act-vote-instructions.md"
printf '# Twin Act v2\n' > "$t/records/bills/twin-act-v2.md"
printf 'vote\n' > "$t/records/ballots/TWIN-ACT-V2-VOTE.md"
# Lapsed: solicited, then nothing for more than 14 days (by commit time).
printf '# Stale Act\n' > "$t/records/bills/stale-act.md"
printf 'vote\n' > "$t/records/ballots/stale-act-vote-instructions.md"
git -C "$t" add records/bills/stale-act.md records/ballots/stale-act-vote-instructions.md
GIT_COMMITTER_DATE='2026-10-01T00:00:00Z' GIT_AUTHOR_DATE='2026-10-01T00:00:00Z' git -C "$t" commit -qm stale
git -C "$t" add -A
git -C "$t" commit -qm rest
touch "$t/records/bills/stale-act.md"          # a fresh file time must not reopen it

export VICHE_TOWN_ROOT="$t" VICHE_BILLS_NOW
VICHE_BILLS_NOW=$(date -u -d 2026-11-18T12:00:00Z +%s)
b() { python3 "$repo/government/bills.py" "$@"; }
state() { b status "$1" | jq -r .state; }
test "$(state old-act)" = enacted
test "$(state gate-act)" = enacted
test "$(state bad-act)" = withdrawn
test "$(state idea)" = draft
test "$(state live-act)" = open
test "$(state twin-act)" = superseded
test "$(state twin-act-v2)" = open
test "$(state stale-act)" = lapsed
b status live-act | jq -e '.voted == ["c1a00002"] and .not_voted == ["c1a00001","c1a00003"]' >/dev/null
test "$(b open --json | jq -r '[.[].id] | join(" ")')" = 'live-act twin-act-v2'
if b status no-such-bill >/dev/null 2>&1; then echo 'unknown bill accepted' >&2; exit 1; fi
# Moving an unsolicited draft into its ledger preserves exact text and status.
python3 - "$t" <<'PYDRAFT'
import pathlib, json, hashlib, sys
root=pathlib.Path(sys.argv[1])/"records/bills"
p=root/"idea.md"
raw=p.read_bytes()
(root/"drafts.jsonl").write_text(json.dumps(dict(id="idea",text=raw.decode(),sha256=hashlib.sha256(raw).hexdigest()))+"\n")
p.unlink()
PYDRAFT
test "$(state idea)" = draft
test "$(b read-text idea)" = '# DRAFT — Idea'
test "$(b evidence-link idea)" = 'records/bills/drafts.jsonl#idea'
printf 'vote\n' > "$t/records/ballots/idea-vote-instructions.md"
if b list >/dev/null 2>&1; then echo 'solicited draft ledger row accepted' >&2; exit 1; fi
rm "$t/records/ballots/idea-vote-instructions.md"
b read-text idea > "$d/idea.md"
cp "$d/idea.md" "$t/records/bills/idea.md"
if b list >/dev/null 2>&1; then echo 'shadowed draft accepted' >&2; exit 1; fi
# The same exact draft can be promoted in a normal reviewed change.
rm "$t/records/bills/drafts.jsonl"
test "$(state idea)" = draft
# The combined format uses the same exact validation rules.
python3 - "$t" <<'PYTYPED'
import pathlib,json,hashlib,sys
root=pathlib.Path(sys.argv[1])/"records/bills"
p=root/"idea.md"
raw=p.read_bytes()
row={"kind":"draft","record":{"id":"idea","text":raw.decode(),"sha256":hashlib.sha256(raw).hexdigest()}}
(root/"ledger.jsonl").write_text(json.dumps(row)+"\n")
p.unlink()
PYTYPED
test "$(state idea)" = draft
test "$(b evidence-link idea)" = 'records/bills/ledger.jsonl#idea'
touch "$t/records/bills/drafts.jsonl"
if b list >/dev/null 2>&1; then echo 'mixed legislative formats accepted' >&2; exit 1; fi
rm "$t/records/bills/drafts.jsonl"
cp "$t/records/bills/ledger.jsonl" "$d/typed.jsonl"
cat "$d/typed.jsonl" >> "$t/records/bills/ledger.jsonl"
if b list >/dev/null 2>&1; then echo 'duplicate legislative identity accepted' >&2; exit 1; fi
cp "$d/typed.jsonl" "$t/records/bills/ledger.jsonl"
b read-text idea > "$d/idea-typed.md"
cmp "$d/idea.md" "$d/idea-typed.md"
rm "$t/records/bills/ledger.jsonl"
cp "$d/idea-typed.md" "$t/records/bills/idea.md"
test "$(state idea)" = draft
printf 'vote\n' > "$t/records/ballots/idea-vote-instructions.md"
test "$(state idea)" = open
echo 'bills smoke passed'
    )
    ;;

  clerk-liveness-smoke.sh)
    shift
    (
#!/bin/sh
# Clerk integration coverage is part of the real appointment/office fixture,
# not repeated sightings of a single failed invocation.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
/bin/sh "$repo/tests/cases-governance.sh" appointment-recovery-integration-smoke.sh
echo 'Viche Clerk liveness smoke passed (real appointment and safety gates)'
    )
    ;;

  clerk-sitting-prompt-budget-smoke.sh)
    shift
    (
#!/bin/sh
# The Clerk's sitting prompt must stay under the kernel per-argument limit even
# when the randomized-audit incident is very large. The complete incident is
# preserved at its durable path; only a bounded index is inlined. Regression:
# the founder bootstrap passes the prompt as ONE argv string, so E2BIG made
# every Clerk dispatch fail while the dispatch gate had already been committed.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/town/government" "$d/state/oversight/random" "$d/bin"
printf 'c1a00001\tClerk\tintake\nc1a00002\tExecutive\tdelivery\n' > "$d/town/government/seats.tsv"
cp "$repo/government/INSTITUTIONAL-MANUAL.md" "$repo/government/history.py" "$d/town/government/"
cat > "$d/town/government/appointments.sh" <<'APPOINT'
#!/bin/sh
printf 'fixture-seat\n'
APPOINT
cat > "$d/bin/antonina" <<'ANTONINA'
#!/bin/sh
case "$1 $2" in
 'agent status') printf '{"state":"idle"}\n' ;;
 *) echo "Unexpected Antonina: $*" >&2; exit 2 ;;
esac
ANTONINA
chmod +x "$d/town/government/appointments.sh" "$d/bin/antonina"
# A large incident with a distinctive blob marker that must not be inlined.
python3 - "$d/state/oversight/random/incident.json" <<'PY'
import json,sys
marker='E2BIG_INLINE_MARKER_9f3c'
signals=[{'case_id':'case%04d'%i,'type':'unresolved_finding','blob':marker+'z'*1200}
         for i in range(200)]
obj={'at':1796542063,'cases_total':680,'cases_unreported_overdue':0,
     'finding_count':200,'signals':signals}
open(sys.argv[1],'w').write(json.dumps(obj))
PY
PATH="$d/bin:$PATH"
export PATH VICHE_TOWN_ROOT="$d/town" VICHE_STATE_ROOT="$d/state" VICHE_TOWNHALL_ID=302

/bin/sh "$repo/government/sitting.sh" c1a00001 > "$d/clerk.txt"

size=$(wc -c < "$d/clerk.txt")
[ "$size" -le 120000 ] || { echo "Clerk prompt too large: $size bytes" >&2; exit 1; }
grep -Fq "$d/state/oversight/random/incident.json" "$d/clerk.txt" ||
    { echo 'durable incident pointer missing from prompt' >&2; exit 1; }
grep -Fq 'case0199' "$d/clerk.txt" ||
    { echo 'bounded index lost the case ids' >&2; exit 1; }
if grep -Fq 'E2BIG_INLINE_MARKER_9f3c' "$d/clerk.txt"; then
    echo 'full incident evidence leaked inline into the prompt' >&2
    exit 1
fi
grep -Fq 'E2BIG_INLINE_MARKER_9f3c' "$d/state/oversight/random/incident.json" ||
    { echo 'durable incident evidence was lost' >&2; exit 1; }
echo "Clerk sitting prompt budget passed ($size bytes)"
    )
    ;;

  daily-sitting-smoke.sh)
    shift
    (
#!/bin/sh
# Act 30 §6 as amended by Act 31 §8: Parliament sits once per UTC day, summons
# only the seats that owe a ballot on an open bill (government/bills.py), never
# touches the Clerk's own summonses, releases the seats it added once they have
# sat, and summons nobody when there is no business.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/town/government" "$d/town/records/bills" "$d/town/records/ballots" "$d/state"
cp "$repo/government/bills.py" "$d/town/government/bills.py"
for n in 1 2 3 4 5 6 7 8 9 10; do
  printf 'c1a%05d\tSeat %s\tx\n' "$n" "$n"
done > "$d/town/government/seats.tsv"
printf '# Laws\n' > "$d/town/government/LAWS.md"
export VICHE_TOWN_ROOT="$d/town" VICHE_STATE_ROOT="$d/state"
no() { if grep -q "$@"; then echo "unexpected match: $*" >&2; exit 1; fi; }
ds() { python3 "$repo/government/bills.py" plenary "$@"; }
at() { date -u -d "$1" +%s; }
summoned=$d/state/SUMMONED.txt
record() { cat "$d/state/parliament/daily/$1.json"; }

# Before inauguration nothing happens.
VICHE_DAILY_NOW=$(at 2026-11-16T18:00:00Z) ds run 2>/dev/null
test ! -e "$summoned"
touch "$d/state/inaugurated"

# Before the sitting hour: nothing.
VICHE_DAILY_NOW=$(at 2026-11-16T16:59:00Z) ds run 2>/dev/null
test ! -e "$summoned"

# B1 is open (ballots solicited) and seat 4 already voted on its current text.
# B2 was withdrawn and B3 never solicited: neither is business, however recent.
printf '# B1\n' > "$d/town/records/bills/B1.md"
printf 'vote\n' > "$d/town/records/ballots/B1-vote-instructions.md"
printf 'c1a00004\tyes\t%s\n' "$(sha256sum "$d/town/records/bills/B1.md" | cut -d ' ' -f 1)" > "$d/town/records/ballots/B1.tsv"
printf '# WITHDRAWN — B2\n' > "$d/town/records/bills/B2.md"
printf 'vote\n' > "$d/town/records/ballots/B2-vote-instructions.md"
printf '# DRAFT — B3\n' > "$d/town/records/bills/B3.md"
# The Clerk had already summoned seat 3 for specific work.
printf 'c1a00003\n' > "$summoned"
mkdir -p "$d/state/summons"
printf 'Specific assignment from the Clerk.\n' > "$d/state/summons/c1a00003.md"

# Sitting: the eight non-Clerk seats that owe a ballot (all but seat 4).
VICHE_DAILY_NOW=$(at 2026-11-16T17:00:00Z) ds run 2>/dev/null
test "$(wc -l < "$summoned")" -eq 8
# The Founder-controlled bootstrap still greps the legacy town file to decide
# dispatch, so the durable state list must be mirrored there too.
test "$(cat "$d/town/records/SUMMONED.txt")" = "$(cat "$summoned")"
no '^c1a00001$' "$summoned"
no '^c1a00004$' "$summoned"
agenda=$d/state/parliament/daily/plenary-agenda.md
grep -q 'B1 (records/bills/B1.md)' "$agenda"
no 'B2' "$agenda"
no 'B3' "$agenda"
grep -q 'propose-delivery.sh --office' "$agenda"
no 'Then stop' "$agenda"
grep -q 'daily-plenary' "$d/state/summons/c1a00002.md"
grep -q 'Your ballot is owed on: B1' "$d/state/summons/c1a00002.md"
grep -q '^Specific assignment from the Clerk.$' "$d/state/summons/c1a00003.md"
record 2026-11-16 | jq -e '.convened == true and (.added | length) == 7 and .clerk == "c1a00001"
  and .bills_listed == ["B1"] and .owed.c1a00002 == ["B1"]' >/dev/null

# Once per day: running again adds nothing.
VICHE_DAILY_NOW=$(at 2026-11-16T17:05:00Z) ds run 2>/dev/null
test "$(wc -l < "$summoned")" -eq 8

# Seats that sat are released; seat 3 (the Clerk's own summons) is not ours.
for n in 02 05 06; do VICHE_DAILY_NOW=$(at 2026-11-16T17:10:00Z) ds dispatched c1a000$n; done
VICHE_DAILY_NOW=$(at 2026-11-16T17:10:00Z) ds dispatched c1a00003     # not in "added": ignored
VICHE_DAILY_NOW=$(at 2026-11-16T17:12:00Z) ds run 2>/dev/null
no '^c1a00002$' "$summoned"
grep -q '^c1a00003$' "$summoned"
grep -q '^c1a00007$' "$summoned"
test "$(wc -l < "$summoned")" -eq 5
record 2026-11-16 | jq -e '(.dispatched | length) == 3 and (.released | length) == 3' >/dev/null

# Seats that never sat are released after six hours (no wedged summonses).
VICHE_DAILY_NOW=$(at 2026-11-16T23:30:00Z) ds run 2>/dev/null
test "$(cat "$summoned")" = c1a00003

# The seat limit still applies to the seats that owe a ballot.
VICHE_PARLIAMENT_SEATS=3 VICHE_DAILY_NOW=$(at 2026-11-17T17:30:00Z) ds run 2>/dev/null
record 2026-11-17 | jq -e '.added == ["c1a00002"]' >/dev/null          # seats 2-4; 3 present, 4 voted
VICHE_DAILY_NOW=$(at 2026-11-17T17:31:00Z) ds status | jq -e '.day == "2026-11-17"' >/dev/null

# No business: every seat has voted, so nobody is summoned and that is recorded.
for n in 1 2 3 5 6 7 8 9 10; do
  printf 'c1a%05d\tyes\t%s\n' "$n" "$(sha256sum "$d/town/records/bills/B1.md" | cut -d ' ' -f 1)"
done >> "$d/town/records/ballots/B1.tsv"
printf 'c1a00003\n' > "$summoned"
VICHE_DAILY_NOW=$(at 2026-11-18T17:30:00Z) ds run 2>&1 | grep -q convened && { echo 'convened without business' >&2; exit 1; }
test "$(cat "$summoned")" = c1a00003
record 2026-11-18 | jq -e '.convened == false and .added == [] and .owed == {}' >/dev/null
grep -q 'No seat owes a ballot' "$agenda"

# Unreadable bill state convenes nobody and is retried (no record written).
mv "$d/town/government/bills.py" "$d/town/government/bills.py.off"
VICHE_DAILY_NOW=$(at 2026-11-19T17:30:00Z) ds run 2>/dev/null
test ! -e "$d/state/parliament/daily/2026-11-19.json"
mv "$d/town/government/bills.py.off" "$d/town/government/bills.py"

# The switch turns it off.
VICHE_DAILY_SITTING=off VICHE_DAILY_NOW=$(at 2026-11-20T18:00:00Z) ds run 2>/dev/null
test ! -e "$d/state/parliament/daily/2026-11-20.json"

echo 'daily sitting smoke passed'
    )
    ;;

  innovation-legislature-dialogue-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic check that BOTH existing offices receive the same durable dialogue.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/bin" "$scratch/town/government" "$scratch/town/records" \
    "$scratch/state" "$scratch/seats/branches/innovation-office"
: > "$scratch/seats/branches/innovation-office/.git"
printf 'Founder charter fixture\n' > "$scratch/charter"
printf 'c1a00001\tClerk\tlegislature\nc1a00002\tExecutive\tlegislature\n' \
    > "$scratch/town/government/seats.tsv"
cat > "$scratch/town/government/LAWS.md" <<'LAWS'
## Act 25 — Executive Innovation Office Act (re-enacted in fixture)
LAWS
cp "$repo/government/history.py" "$scratch/town/government/"
{ printf '<!-- viche-policy:reporting:begin -->\nFounder reports policy fixture\n<!-- viche-policy:reporting:end -->\n<!-- viche-policy:dialogue:begin -->\n'; python3 "$repo/government/history.py" policy dialogue --root "$repo"; printf '<!-- viche-policy:dialogue:end -->\n'; } > "$scratch/town/government/INSTITUTIONAL-MANUAL.md"
cat > "$scratch/town/government/branch.sh" <<'SH'
#!/bin/sh
exit 0
SH
cat > "$scratch/town/government/appointments.sh" <<'SH'
#!/bin/sh
printf 'test-agent-id\n'
SH
cat > "$scratch/town/government/terminal-continuity.sh" <<'SH'
#!/bin/sh
echo 'No recovery holds in fixture'
SH
cat > "$scratch/bin/antonina" <<'SH'
#!/bin/sh
set -eu
case "$1 $2" in
 "agent status") echo '{"state":"idle","alive":false}' ;;
 "agent run")
    printf '%s\n' "$@" > "$PROMPT_LOG"
    echo 'started' ;;
 *) echo "Unexpected command: $*" >&2; exit 1 ;;
esac
SH
chmod +x "$scratch/bin/antonina" "$scratch/town/government/"*.sh
PATH=$scratch/bin:$PATH
VICHE_TOWN_ROOT=$scratch/town
VICHE_STATE_ROOT=$scratch/state
VICHE_SEATS_ROOT=$scratch/seats
VICHE_CONSTITUTION=$scratch/charter
VICHE_TOWNHALL_ID=302
PROMPT_LOG=$scratch/invocation.txt
export PATH VICHE_TOWN_ROOT VICHE_STATE_ROOT VICHE_SEATS_ROOT VICHE_CONSTITUTION VICHE_TOWNHALL_ID PROMPT_LOG
/bin/sh "$repo/government/innovation-centre-cycle.sh" executive
grep -Fq 'GT2QzYsFG4t92DvJkE4Wuk-lodge' "$PROMPT_LOG"
grep -Fq 'parallel, orthogonal' "$PROMPT_LOG"
grep -Fq 'do NOT originate or sponsor' "$PROMPT_LOG"
grep -Fq 'current problems AND unrealized opportunities' "$PROMPT_LOG"
grep -Fq 'Judiciary independently investigates violations' "$PROMPT_LOG"
grep -Fq 'Executive implements only measures authorized' "$PROMPT_LOG"
jq -e '.controlled_by=="executive" and .quality_verified==false' \
    "$scratch/state/executive/innovation-office/health.json" >/dev/null
/bin/sh "$repo/government/sitting.sh" c1a00001 > "$scratch/clerk.txt"
grep -Fq 'GT2QzYsFG4t92DvJkE4Wuk-lodge' "$scratch/clerk.txt"
grep -Fq 'only voting members may' "$scratch/clerk.txt"
grep -Fq 'Neither a question nor a dialogue comment changes' "$scratch/clerk.txt"
/bin/sh "$repo/government/sitting.sh" c1a00002 > "$scratch/member.txt"
grep -Fq 'GT2QzYsFG4t92DvJkE4Wuk-lodge' "$scratch/member.txt"
# A law naming new Post offices is NOT evidence of independently accepted
# migration; the established two-way channel must still be visible.
printf '%s\n' '## Act 32 — Institutional Knowledge and Communications Act (enacted fixture)' \
    >> "$scratch/town/government/LAWS.md"
rm -f "$scratch/state/executive/innovation-office/last-dispatch"
 /bin/sh "$repo/government/innovation-centre-cycle.sh" executive
grep -Fq 'GT2QzYsFG4t92DvJkE4Wuk-lodge' "$PROMPT_LOG"
/bin/sh "$repo/government/sitting.sh" c1a00001 > "$scratch/enacted-clerk.txt"
grep -Fq 'GT2QzYsFG4t92DvJkE4Wuk-lodge' "$scratch/enacted-clerk.txt"
# Private/sensitive blockers must not be automatically rerouted to PUBLIC Post.
grep -Fq 'mailbox remains the operational path' \
    "$repo/government/INSTITUTIONAL-MANUAL.md"
echo 'Innovation–Legislature dialogue survives knowledge-Act enactment; public Post cannot replace protected mailbox automatically'
    )
    ;;

  predict-clock-production-smoke.sh)
    shift
    (
#!/bin/sh
# Live time cannot be overridden on a Git worktree. Fixture time remains
# supported only with a separately selected scratch town and local ledger.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
script="$repo/government/predict-ledger.py"
# A malicious caller cannot bypass the check by selecting an /tmp ledger
# while retaining the real code checkout as its town root.
if VICHE_TOWN_ROOT="$repo" VICHE_PREDICT_LEDGER="$tmp/live.json" \
   VICHE_PREDICT_NOW=90 python3 "$script" register \
   --bill fake --proposition 'Old event' --probability .8 \
   --resolution-date 1970-01-02 --evidence fake --author seat >/dev/null 2>&1; then
  echo "Production clock override accepted" >&2; exit 1
fi
test ! -e "$tmp/live.json"
# An override must not escape an otherwise harmless scratch fixture root.
if VICHE_TOWN_ROOT="$tmp" VICHE_PREDICT_LEDGER="$repo/records/predictions/ledger.json" \
   VICHE_PREDICT_NOW=90 python3 "$script" register \
   --bill fake --proposition 'Old event' --probability .8 \
   --resolution-date 1970-01-02 --evidence fake --author seat >/dev/null 2>&1; then
  echo "Scratch root redirected synthetic-clock write to production" >&2; exit 1
fi
# Synthetic fixture still works: legacy tests depend on deterministic clock.
VICHE_TOWN_ROOT="$tmp" VICHE_PREDICT_NOW=90 python3 "$script" register \
    --bill fixture --proposition 'Fixture event' --probability .8 \
    --resolution-date 1970-01-02 --evidence fixture --author seat > /dev/null
VICHE_TOWN_ROOT="$tmp" python3 "$script" verify > /dev/null
python3 - "$tmp/records/predictions/ledger.json" <<'PY'
import json,sys
a=json.load(open(sys.argv[1]))
assert len(a["entries"])==1 and a["entries"][0]["registered_at"]==90
PY
echo "Act22 production/test clock boundary passed"
    )
    ;;

  predict-due-coverage-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
cd "$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)"
repo=$(pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir -p "$tmp/records/predictions" "$tmp/government"
cp government/predict-ledger.py "$tmp/government/"
export VICHE_TOWN_ROOT="$tmp" VICHE_PREDICT_LEDGER="$tmp/records/predictions/ledger.json"
export VICHE_PREDICT_CALIBRATION="$tmp/records/predictions/calibration.json"
VICHE_PREDICT_NOW=90 python3 "$tmp/government/predict-ledger.py" register \
 --bill due --proposition 'An independently visible event' \
 --probability 0.6 --resolution-date 1970-01-02 --evidence audit:event \
 --author seat1 >/dev/null
VICHE_PREDICT_NOW=90 python3 "$tmp/government/predict-ledger.py" register \
 --bill later --proposition 'A future observation' \
 --probability 0.4 --resolution-date 1970-01-04 --evidence audit:future \
 --author seat2 >/dev/null
VICHE_PREDICT_NOW=90000 python3 "$tmp/government/predict-ledger.py" resolve \
 --id due-registration-1 --outcome unresolved --resolver audit \
 --evidence audit:event#unavailable --reason 'Evidence genuinely unavailable' >/dev/null
python3 "$tmp/government/predict-ledger.py" score --now 90001 >/dev/null
jq -e '.counts.due==1 and .counts.due_resolved==1 and
       .counts.due_scored==0 and .coverage==0.5 and
       .due_resolution_coverage==1.0 and .due_scored_coverage==0.0 and
       .act32_calibration_minimum_gate.eligible==false and
       (.per_author[]|select(.author=="seat1")|.due_resolution_coverage)==1.0' \
 "$VICHE_PREDICT_CALIBRATION" >/dev/null
# A second due case provides a true/false score but there is still only
# one scored event, so a calibration claim is impossible.
VICHE_PREDICT_NOW=90 python3 "$tmp/government/predict-ledger.py" register \
 --bill due2 --proposition 'A second independently visible event' \
 --probability 0.3 --resolution-date 1970-01-02 --evidence audit:event2 \
 --author seat2 >/dev/null
VICHE_PREDICT_NOW=90000 python3 "$tmp/government/predict-ledger.py" resolve \
 --id due2-registration-1 --outcome false --resolver audit \
 --evidence audit:event2#verified --evidence-at 90000 >/dev/null
python3 "$tmp/government/predict-ledger.py" score --now 90001 >/dev/null
jq -e '.counts.due==2 and .counts.due_resolved==2 and
       .counts.due_scored==1 and .due_resolution_coverage==1.0 and
       .act32_calibration_minimum_gate.eligible==false' \
 "$VICHE_PREDICT_CALIBRATION" >/dev/null
# A third scored outcome allows the statutory minimum only if due coverage
# is >= 0.8 and the integrity ledger is clean. It remains descriptive only.
VICHE_PREDICT_NOW=90 python3 "$tmp/government/predict-ledger.py" register \
 --bill due3 --proposition 'A third independently visible event' \
 --probability 0.8 --resolution-date 1970-01-02 --evidence audit:event3 \
 --author seat3 >/dev/null
VICHE_PREDICT_NOW=90000 python3 "$tmp/government/predict-ledger.py" resolve \
 --id due3-registration-1 --outcome true --resolver audit \
 --evidence audit:event3#verified --evidence-at 90000 >/dev/null
python3 "$tmp/government/predict-ledger.py" score --now 90001 >/dev/null
jq -e '.counts.due==3 and .counts.due_resolved==3 and
       .counts.due_scored==2 and .due_resolution_coverage==1.0 and
       .act32_calibration_minimum_gate.eligible==true' \
 "$VICHE_PREDICT_CALIBRATION" >/dev/null
# Any tampering must not generate a permitted Act32 calibration claim.
python3 - "$VICHE_PREDICT_LEDGER" <<'PY'
import json,sys
p=sys.argv[1]
d=json.load(open(p))
d['entries'][0]['probability']=0.1
open(p,'w').write(json.dumps(d))
PY
python3 "$tmp/government/predict-ledger.py" score --now 90001 >/dev/null
jq -e '.integrity.clean==false and
       .act32_calibration_minimum_gate.eligible==false' \
 "$VICHE_PREDICT_CALIBRATION" >/dev/null
echo 'Act32 due-resolution coverage and two-scored integrity threshold: passed'
    )
    ;;

  predict-due-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
cd "$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)"
repo=$(pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir -p "$tmp/government" "$tmp/records/predictions" "$tmp/records/bills"
cp "$repo/government/predict-ledger.py" \
   "$tmp/government/"
echo '# WITHDRAWN — sample plan' > "$tmp/records/bills/withdrawn-bill.md"
export VICHE_TOWN_ROOT="$tmp" VICHE_PREDICT_LEDGER="$tmp/records/predictions/ledger.json"
VICHE_PREDICT_NOW=90 python3 "$tmp/government/predict-ledger.py" register \
  --bill withdrawn-bill --proposition 'A consequential event occurs' \
  --resolution-date 1970-01-02 --probability 0.7 \
  --evidence 'independent:event-log' --author c1a00001 >/dev/null
VICHE_PREDICT_NOW=90 python3 "$tmp/government/predict-ledger.py" register \
  --bill future-bill --proposition 'A future event occurs' \
  --resolution-date 1970-01-04 --probability 0.4 \
  --evidence 'independent:event-log' --author c1a00007 >/dev/null
python3 "$tmp/government/predict-ledger.py" due --now 90000 > "$tmp/agenda"
jq -e '.integrity=="clean" and .due==1 and
       .awaiting_independent_resolution==1 and .future_registered==1 and
       .items[0].required_resolver=="c1a0000b" and
       .items[0].conditional_withdrawn_bill==true' "$tmp/agenda" >/dev/null
VICHE_PREDICT_NOW=90001 python3 "$tmp/government/predict-ledger.py" resolve \
  --id withdrawn-bill-registration-1 --outcome unresolved \
  --resolver c1a0000b --reason 'A withdrawn plan supplies no observed result' \
  --evidence 'independent:event-log#missing' >/dev/null
python3 "$tmp/government/predict-ledger.py" due --now 90002 > "$tmp/agenda"
jq -e '.integrity=="clean" and .awaiting_independent_resolution==0 and
       .unresolved==1 and .scored==0' "$tmp/agenda" >/dev/null
python3 - "$tmp/records/predictions/ledger.json" <<'PY'
import json,sys
p=sys.argv[1]; d=json.load(open(p)); d['entries'][0]['probability']=.01
open(p,'w').write(json.dumps(d))
PY
if python3 "$tmp/government/predict-ledger.py" due --now 90002 > "$tmp/agenda" 2>/dev/null; then
  echo 'Tampered ledger accepted as a reliable resolution agenda' >&2; exit 1
fi
jq -e '.integrity=="failed"' "$tmp/agenda" >/dev/null
grep -q 'government/predict-ledger.py" due --resolver' "$repo/government/sitting.sh"
grep -q -- '--resolver "$seat"' "$repo/government/sitting.sh"
# Tomorrow 17 come due: 15 authored by c1a00004 are Clerk-owned,
# two authored by Clerk require Audit. No silently dropped twelfth+ items.
export VICHE_PREDICT_LEDGER="$tmp/cohort.json"
for n in $(seq 1 17); do
  if [ "$n" -le 15 ]; then author=c1a00004; else author=c1a00001; fi
  VICHE_PREDICT_NOW=90 python3 "$tmp/government/predict-ledger.py" register \
    --bill "cohort-$n" --proposition "Check future cohort event $n" \
    --resolution-date 1970-01-02 --probability 0.6 \
    --evidence "independent:cohort-event-$n" --author "$author" >/dev/null
done
python3 "$tmp/government/predict-ledger.py" due --now 90000 \
  --resolver c1a00001 > "$tmp/clerk"
python3 "$tmp/government/predict-ledger.py" due --now 90000 \
  --resolver c1a0000b > "$tmp/audit"
jq -e '.awaiting_independent_resolution==17 and
       .awaiting_assigned_resolution==15 and
       (.items|length)==15 and .truncated==false and
       (.items|all(.required_resolver=="c1a00001"))' "$tmp/clerk" >/dev/null
jq -e '.awaiting_independent_resolution==17 and
       .awaiting_assigned_resolution==2 and
       (.items|length)==2 and .truncated==false and
       (.items|all(.required_resolver=="c1a0000b"))' "$tmp/audit" >/dev/null
python3 "$tmp/government/predict-ledger.py" due --now 90000 \
  --resolver c1a00001 --limit 8 --offset 0 > "$tmp/page1"
python3 "$tmp/government/predict-ledger.py" due --now 90000 \
  --resolver c1a00001 --limit 8 --offset 8 > "$tmp/page2"
jq -e '(.items|length)==8 and .truncated==true and .next_offset==8' "$tmp/page1" >/dev/null
jq -e '(.items|length)==7 and .truncated==false and .next_offset==null' "$tmp/page2" >/dev/null
test "$(wc -c < "$tmp/clerk")" -lt 32768
echo 'Act22 due queue: independent resolver routing, all 17 due, pagination, withdrawn evidence and integrity pass'
    )
    ;;

  predict-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
root=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
export VICHE_TOWN_ROOT=$tmp
export VICHE_PREDICT_LEDGER=$tmp/ledger.json
export VICHE_PREDICT_CALIBRATION=$tmp/calibration.json
mkdir -p "$tmp/records/predictions"
printf 'bill\n' > "$tmp/records/predictions/pilot.tsv"
if VICHE_PREDICT_NOW=90 python3 "$root/government/predict-ledger.py" register \
    --bill no-source --proposition 'No evidence' --probability .5 \
    --resolution-date 1970-01-02 --author seat >/dev/null 2>&1; then
    echo 'registration without a named evidence source unexpectedly passed' >&2; exit 1
fi
if /bin/sh "$root/government/tally.sh" prediction-gate --all --at 100 bill >/dev/null 2>&1; then
    echo 'gate unexpectedly passed without registration' >&2; exit 1
fi
VICHE_PREDICT_NOW=90 python3 "$root/government/predict-ledger.py" register --bill bill --proposition 'Will event occur?' --probability .8 --resolution-date 1970-01-02 --evidence fixture --author seat
# Act 22 §2 registration requires 2–5 predictions; one must not clear the gate.
if /bin/sh "$root/government/tally.sh" prediction-gate --all --at 100 bill >/dev/null 2>&1; then
    echo 'gate accepted only one prediction (Act 22 requires 2–5)' >&2; exit 1
fi
# A registered prediction for a different bill must not open this bill's gate.
if /bin/sh "$root/government/tally.sh" prediction-gate --all --at 100 other-bill >/dev/null 2>&1; then
    echo 'gate incorrectly borrowed another bill prediction' >&2; exit 1
fi
if /bin/sh "$root/government/tally.sh" prediction-gate --all --at 89 bill >/dev/null 2>&1; then
    echo 'gate accepted a prediction registered after the ballot timestamp' >&2; exit 1
fi
VICHE_PREDICT_NOW=90 python3 "$root/government/predict-ledger.py" register --bill bill --proposition 'Will the second event occur?' --probability .2 --resolution-date 1970-01-02 --evidence fixture2 --author seat2 >/dev/null
if ! /bin/sh "$root/government/tally.sh" prediction-gate --all --at 100 bill >/dev/null 2>&1; then
    echo 'gate rejected an earlier prediction for the bill' >&2; exit 1
fi
# Consequential pilot orders use their explicit effect timestamp and the same
# pre-effect registration gate as bills.
printf 'order-1\n' >> "$tmp/records/predictions/pilot.tsv"
if /bin/sh "$root/government/tally.sh" prediction-gate --at 100 order-1 >/dev/null 2>&1; then
    echo 'consequential order passed without preregistration' >&2; exit 1
fi
order_ledger=$tmp/order-ledger.json
for n in 1 2; do
    VICHE_PREDICT_LEDGER=$order_ledger VICHE_PREDICT_NOW=90 \
        python3 "$root/government/predict-ledger.py" register --bill order-1 \
        --proposition "Order outcome $n" --probability .6 \
        --resolution-date 2026-12-01 --evidence fixture --author "seat$n" >/dev/null
done
if ! VICHE_PREDICT_LEDGER=$order_ledger /bin/sh "$root/government/tally.sh" prediction-gate --at 100 order-1 >/dev/null 2>&1; then
    echo 'consequential order gate rejected earlier evidence-linked predictions' >&2; exit 1
fi
future_ledger=$tmp/future-ledger.json
VICHE_PREDICT_LEDGER=$future_ledger VICHE_PREDICT_NOW=90 \
    python3 "$root/government/predict-ledger.py" register --bill future \
    --proposition 'Will the future event occur?' --probability .7 \
    --resolution-date 2026-12-01 --evidence future-source --author seat >/dev/null
if VICHE_PREDICT_LEDGER=$future_ledger VICHE_PREDICT_NOW=100 \
    python3 "$root/government/predict-ledger.py" resolve --id future-registration-1 \
    --outcome true --resolver clerk --evidence future-source#1 --evidence-at 95 >/dev/null 2>&1; then
    echo 'prediction resolved before its resolution date' >&2; exit 1
fi
if VICHE_PREDICT_NOW=90000 python3 "$root/government/predict-ledger.py" \
    resolve --id bill-registration-1 --outcome true --resolver clerk \
    --evidence fixture#early --evidence-at 80 >/dev/null 2>&1; then
    echo 'outcome evidence dated before registration was accepted' >&2; exit 1
fi
if VICHE_PREDICT_NOW=90000 python3 "$root/government/predict-ledger.py" \
    resolve --id bill-registration-1 --outcome true --resolver clerk \
    --evidence fixture#same-time --evidence-at 90 >/dev/null 2>&1; then
    echo 'outcome evidence at registration time was treated as later' >&2; exit 1
fi
if VICHE_PREDICT_NOW=90000 python3 "$root/government/predict-ledger.py" \
    resolve --id bill-registration-1 --outcome unresolved --resolver clerk \
    --reason 'source unavailable' >/dev/null 2>&1; then
    echo 'unresolved result without evidence citation was accepted' >&2; exit 1
fi
VICHE_PREDICT_NOW=90000 python3 "$root/government/predict-ledger.py" resolve --id bill-registration-1 --outcome true --resolver clerk --evidence fixture#1 --evidence-at 90000
VICHE_PREDICT_NOW=90000 python3 "$root/government/predict-ledger.py" resolve --id bill-registration-2 --outcome false --resolver clerk --evidence fixture#2 --evidence-at 90000
python3 "$root/government/predict-ledger.py" score --now 90001 >/dev/null
# Regenerating with a different clock but unchanged ledger content must not
# rewrite the derived report: a timestamp-only rewrite dirties the canonical
# checkout (Founder issue 4s1dSoNf5DiizRZ1xXpo4u-cannula).
cp "$tmp/calibration.json" "$tmp/calibration.before"
python3 "$root/government/predict-ledger.py" score --now 90002 >/dev/null
if ! cmp -s "$tmp/calibration.before" "$tmp/calibration.json"; then
    echo 'calibration was rewritten although only the generation timestamp changed' >&2
    exit 1
fi
rm -f "$tmp/calibration.before"
python3 - "$tmp/calibration.json" <<'PY'
import json,sys
x=json.load(open(sys.argv[1]))
assert abs(x['brier']['aggregate']-0.04)<1e-8
assert x['coverage']==1.0, x['coverage']
assert x['baselines']['always_0_5']['brier']==0.25
assert abs(x['baselines']['base_rate']['brier']-0.25)<1e-8
assert abs(x['baselines']['base_rate']['skill_vs_ledger']-0.84)<1e-8
assert x['counts']['unresolved']==0
authors={a['author']:a for a in x['per_author']}
assert abs(authors['seat']['brier']-0.04)<1e-8
assert authors['seat']['coverage']==1.0
assert abs(authors['seat']['baselines']['always_0_5']['skill_vs_ledger']-0.84)<1e-8
assert authors['seat']['baselines']['base_rate']['skill_vs_ledger'] is None
assert authors['seat']['log_score'] is not None
assert 'reliability' in authors['seat'] and 'discrimination' in authors['seat']
PY
# The derived report must name the exact ledger bytes it read, so a reader can
# distinguish a current report from a stale regeneration without guessing.
python3 - "$tmp/ledger.json" "$tmp/calibration.json" <<'PY'
import hashlib,json,sys
ledger,cal=sys.argv[1],sys.argv[2]
x=json.load(open(cal))
s=x['source']
L=json.load(open(ledger))
assert s['ledger']=='records/predictions/ledger.json', s
assert s['ledger_sha256']==hashlib.sha256(open(ledger,'rb').read()).hexdigest(), s
assert s['ledger_entries']==len(L['entries']) and s['ledger_resolutions']==len(L['resolutions']), s
PY
# A resolution is part of the append-only evidence ledger: changing only its
# outcome must create an integrity defect and the scorer must exclude it.
resolution_tamper=$tmp/resolution-tamper.json
cp "$tmp/ledger.json" "$resolution_tamper"
python3 - "$resolution_tamper" <<'PY'
import json,sys
p=sys.argv[1]; x=json.load(open(p)); x['resolutions'][0]['outcome']='false'
open(p,'w').write(json.dumps(x))
PY
if VICHE_PREDICT_LEDGER=$resolution_tamper python3 "$root/government/predict-ledger.py" verify >/dev/null 2>&1; then
    echo 'resolution outcome tamper escaped integrity verification' >&2; exit 1
fi
VICHE_PREDICT_LEDGER=$resolution_tamper \
VICHE_PREDICT_CALIBRATION=$tmp/resolution-tampered-calibration.json \
    python3 "$root/government/predict-ledger.py" score --now 90001 >/dev/null
python3 - "$tmp/resolution-tampered-calibration.json" <<'PY'
import json,sys
x=json.load(open(sys.argv[1])); assert not x['integrity']['clean']
assert x['counts']['resolved_scored']==1, x['counts']
assert x['counts']['due_unresolved']==1, x['counts']
assert [r['id'] for r in x['brier']['per_prediction']]==['bill-registration-2']
assert any(d['defect']=='resolution_content_hash_mismatch' for d in x['integrity']['defects'])
PY
# Add a due prediction that remains unresolved: coverage must reflect the
# unresolved registration, while the score must exclude it.
VICHE_PREDICT_NOW=90 python3 "$root/government/predict-ledger.py" register --bill bill2 --proposition 'Will another event occur?' --probability .2 --resolution-date 1970-01-02 --evidence fixture2 --author seat2 >/dev/null
VICHE_PREDICT_NOW=90 python3 "$root/government/predict-ledger.py" register --bill bill3 --proposition 'Will unavailable event occur?' --probability .7 --resolution-date 1970-01-02 --evidence unavailable-source --author seat3 >/dev/null
VICHE_PREDICT_NOW=90001 python3 "$root/government/predict-ledger.py" resolve --id bill3-registration-1 --outcome unresolved --resolver clerk --evidence unavailable-source#missing --reason 'named source unavailable' >/dev/null
python3 "$root/government/predict-ledger.py" score --now 90001 >/dev/null
python3 - "$tmp/calibration.json" <<'PY'
import json,sys
x=json.load(open(sys.argv[1])); assert abs(x['coverage']-3/4)<1e-3, (x['coverage'],x['counts'])
assert x['counts']['due_unresolved']==1, x['counts']
assert x['counts']['unresolved']==1
assert x['counts']['resolved_scored']==2
PY
# Act 20 P1–P5 carry-forward records remain a separate checkpoint block, not
# Brier registrations. No fake probabilities or second registration are added.
checkpoint_ledger=$tmp/checkpoint-ledger.json
for checkpoint in P1 P2 P3 P4 P5; do
    VICHE_PREDICT_LEDGER=$checkpoint_ledger VICHE_PREDICT_NOW=90 \
        python3 "$root/government/predict-ledger.py" add-review-checkpoint \
        --id "$checkpoint" --proposition "Statutory checkpoint $checkpoint" \
        --resolution-date 2026-12-01 --evidence act20-report \
        --author c1e00011 --source-ref government/LAWS.md#act-20-section-7 \
        --source-registered-on 2026-10-20 >/dev/null
done
VICHE_PREDICT_LEDGER=$checkpoint_ledger \
VICHE_PREDICT_CALIBRATION=$tmp/checkpoint-calibration.json \
    python3 "$root/government/predict-ledger.py" score --now 100 >/dev/null
python3 - "$tmp/checkpoint-calibration.json" <<'PY'
import json,sys
x=json.load(open(sys.argv[1])); cps=x['review_checkpoint']['checkpoints']
assert x['counts']['registered']==0, x['counts']
assert [c['id'] for c in cps]==['P1','P2','P3','P4','P5']
assert all(c['registered'] and c['resolution']=='pending' for c in cps), cps
assert all(c['integrity']=='clean' for c in cps), cps
PY
python3 "$root/government/predict-ledger.py" verify >/dev/null
# The registration time is hash-bound; changing only it cannot make a late
# prediction appear pre-registered to the ballot gate.
timestamp_tamper=$tmp/timestamp-tamper.json
cp "$tmp/ledger.json" "$timestamp_tamper"
python3 - "$timestamp_tamper" <<'PY'
import json,sys
p=sys.argv[1]; x=json.load(open(p)); x['entries'][0]['registered_at']=99
open(p,'w').write(json.dumps(x))
PY
if VICHE_PREDICT_LEDGER=$timestamp_tamper python3 "$root/government/predict-ledger.py" verify >/dev/null 2>&1; then
    echo 'registration timestamp tamper escaped integrity verification' >&2; exit 1
fi
if VICHE_PREDICT_LEDGER=$timestamp_tamper /bin/sh "$root/government/tally.sh" prediction-gate --all --at 100 bill >/dev/null 2>&1; then
    echo 'gate accepted tampered registration timestamps' >&2; exit 1
fi
# A scorer detects tampering and excludes the compromised prediction.
scorer_tamper=$tmp/scorer-tamper.json
cp "$tmp/ledger.json" "$scorer_tamper"
python3 - "$scorer_tamper" <<'PY'
import json,sys
p=sys.argv[1]; x=json.load(open(p))
next(e for e in x['entries'] if e.get('kind')=='registration')['probability']=.01
open(p,'w').write(json.dumps(x))
PY
VICHE_PREDICT_LEDGER=$scorer_tamper \
VICHE_PREDICT_CALIBRATION=$tmp/tampered-calibration.json \
    python3 "$root/government/predict-ledger.py" score --now 90001 >/dev/null
python3 - "$tmp/tampered-calibration.json" <<'PY'
import json,sys
x=json.load(open(sys.argv[1]))
assert not x['integrity']['clean']
assert x['counts']['resolved_scored']==1
assert [r['id'] for r in x['brier']['per_prediction']]==['bill-registration-2']
PY
python3 - "$tmp/ledger.json" <<'PY'
import json,sys
p=sys.argv[1]; x=json.load(open(p)); x['entries'][0]['proposition']='tampered'; open(p,'w').write(json.dumps(x))
PY
if python3 "$root/government/predict-ledger.py" verify >/dev/null 2>&1; then
    echo 'tamper unexpectedly passed' >&2; exit 1
fi
# A bill ID cannot be rebound after registration: the ID is part of its hash,
# and the gate runs the integrity verifier before trusting the ledger.
rebound=$tmp/rebound.json
for n in 1 2; do
    VICHE_PREDICT_LEDGER=$rebound VICHE_PREDICT_NOW=90 \
        python3 "$root/government/predict-ledger.py" register --bill other-bill \
        --proposition "Other bill proposition $n" --probability .7 \
        --resolution-date 2026-12-01 --evidence fixture --author "seat$n" >/dev/null
done
python3 - "$rebound" <<'PY'
import json,sys
p=sys.argv[1]; x=json.load(open(p))
for e in x['entries']: e['bill_id']='bill'
open(p,'w').write(json.dumps(x))
PY
if VICHE_PREDICT_LEDGER=$rebound python3 "$root/government/predict-ledger.py" verify >/dev/null 2>&1; then
    echo 'ledger bill-id rebinding escaped integrity verification' >&2; exit 1
fi
if VICHE_PREDICT_LEDGER=$rebound /bin/sh "$root/government/tally.sh" prediction-gate --all --at 100 bill >/dev/null 2>&1; then
    echo 'gate accepted bill-id-rebound registrations' >&2; exit 1
fi
# The legal upper bound is five as well as the lower bound two.
for n in 1 2 3 4 5 6; do
    VICHE_PREDICT_NOW=90 python3 "$root/government/predict-ledger.py" register \
        --bill too-many --proposition "Prediction $n" --probability .6 \
        --resolution-date 2026-12-01 --evidence fixture --author "author$n" >/dev/null
done
if /bin/sh "$root/government/tally.sh" prediction-gate --all --at 100 too-many >/dev/null 2>&1; then
    echo 'gate accepted more than five predictions (Act 22 maximum is five)' >&2; exit 1
fi
# Act 20 §7 review checkpoints: a recorded resolution must be reported (not
# hardcoded "pending"), an absent one stays pending, and their due accounting
# must be visible and separate from registration coverage.
mkdir -p "$tmp/records/predictions"
cat > "$tmp/records/predictions/review-checkpoint.json" <<'JSON'
{"checkpoints": [
 {"id": "PC1", "proposition": "first", "resolution_date": "1970-01-02", "evidence_source": "fixture-e", "author": "seat", "label": "one"},
 {"id": "PC2", "proposition": "second", "resolution_date": "1970-01-02", "evidence_source": "fixture-e", "author": "seat", "label": "two"}
]}
JSON
python3 - "$root" "$tmp" <<'PY'
import importlib.util, json, sys
root, tmp = sys.argv[1], sys.argv[2]
spec = importlib.util.spec_from_file_location("scorer", root + "/government/predict-ledger.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
entries = []
for cid, prop in (("PC1", "first"), ("PC2", "second")):
    e = {"kind": "review_checkpoint", "id": cid, "proposition": prop,
         "resolution_date": "1970-01-02", "evidence_source": "fixture-e",
         "author": "seat", "source_ref": "fixture",
         "source_registered_on": "1970-01-01", "recorded_at": 90}
    e["content_hash"] = m.score_content_hash(e)
    entries.append(e)
res = {"id": "PC1", "outcome": "unresolved", "resolver": "seat",
       "evidence_citation": "fixture", "evidence_at": 90,
       "resolved_at": 92, "reason": "fixture"}
res["content_hash"] = m.score_resolution_hash(res)
json.dump({"entries": entries, "resolutions": [res]},
          open(tmp + "/pc-ledger.json", "w"))
PY
VICHE_PREDICT_LEDGER=$tmp/pc-ledger.json \
    VICHE_PREDICT_CALIBRATION=$tmp/pc-calibration.json \
    VICHE_PREDICT_NOW=100 python3 "$root/government/predict-ledger.py" score >/dev/null
python3 - "$tmp/pc-calibration.json" <<'PY'
import json, sys
x = json.load(open(sys.argv[1]))
rows = {r["id"]: r for r in x["review_checkpoint"]["checkpoints"]}
assert rows["PC1"]["resolution"] == "unresolved", rows["PC1"]
assert rows["PC2"]["resolution"] == "pending", rows["PC2"]
c = x["counts"]["review_checkpoint"]
assert c["due"] == 2 and c["due_unresolved"] == 1, c
assert c["excluded_from_due"] is True
assert x["integrity"]["clean"] is True, x["integrity"]
PY
# Act 22 §9 carried-forward checkpoints: the ledger verifier accepts a recorded
# resolution on a review_checkpoint (P1-P5 defect), without applying Brier-only
# timing/self-resolution rules to it; a tampered resolution is still detected and
# live registrations keep every check.
carried_ledger=$tmp/carried-ledger.json
python3 - "$root" "$carried_ledger" <<'PY'
import importlib.util, json, sys
root, path = sys.argv[1], sys.argv[2]
spec = importlib.util.spec_from_file_location("ledger", root + "/government/predict-ledger.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
e = {"kind": "review_checkpoint", "id": "P1", "proposition": "carried forward",
     "resolution_date": "2026-10-31", "evidence_source": "act20-report",
     "author": "c1e00011", "source_ref": "government/LAWS.md#act-20-section-7",
     "source_registered_on": "2026-10-20", "recorded_at": 100,
     "status": "carried_forward_not_brier_scored"}
e["content_hash"] = m.content_hash(e)
r = {"id": "P1", "outcome": "false", "resolver": "c1a00001",
     "evidence_citation": "act20-report#1", "evidence_at": 90,
     "resolved_at": 200, "reason": "fixture false checkpoint"}
r["content_hash"] = m.resolution_hash(r)
json.dump({"entries": [e], "resolutions": [r], "schema": "act22-ledger-v1"},
          open(path, "w"))
PY
if ! VICHE_PREDICT_LEDGER=$carried_ledger python3 "$root/government/predict-ledger.py" verify >/dev/null 2>&1; then
    echo 'verify rejected a legitimate carried-forward checkpoint resolution' >&2; exit 1
fi
carried_tamper=$tmp/carried-tamper.json
cp "$carried_ledger" "$carried_tamper"
python3 - "$carried_tamper" <<'PY'
import json,sys
p=sys.argv[1]; x=json.load(open(p)); x["resolutions"][0]["outcome"]="true"
open(p,"w").write(json.dumps(x))
PY
if VICHE_PREDICT_LEDGER=$carried_tamper python3 "$root/government/predict-ledger.py" verify >/dev/null 2>&1; then
    echo 'tampered carried-forward resolution escaped verify' >&2; exit 1
fi
# The committed ledger must now verify clean (carried-forward P1-P5 accepted).
# VICHE_PREDICT_LEDGER is still exported to a tmp path above, so override it here.
if ! VICHE_PREDICT_LEDGER="$root/records/predictions/ledger.json" \
     python3 "$root/government/predict-ledger.py" verify >/dev/null 2>&1; then
    echo 'committed ledger still fails integrity verification' >&2; exit 1
fi
echo 'predict-smoke: passed'
    )
    ;;

  predict-worktree-isolation-smoke.sh)
    shift
    (
#!/bin/sh
# Act22 mutation and scoring defaults resolve relative to the invoked source,
# not the shared canonical worktree. No fixture command writes to production.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir -p "$tmp/government" "$tmp/records/predictions"
cp "$repo"/government/predict-ledger.py "$tmp/government/"
python3 - "$tmp" <<'PY'
import importlib.util, os, sys
from pathlib import Path
root=Path(sys.argv[1]).resolve()
for key in ("VICHE_TOWN_ROOT","VICHE_PREDICT_LEDGER","VICHE_PREDICT_CALIBRATION"):
 os.environ.pop(key,None)
path=root/"government/predict-ledger.py"
spec=importlib.util.spec_from_file_location("predictions",path)
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
assert module.town_root()==root
assert module.ledger_path()==root/"records/predictions/ledger.json"
assert callable(module.score_main) and callable(module.due_main)
assert module.content_hash is not module.score_content_hash
assert module.resolution_hash is not module.score_resolution_hash
os.environ["VICHE_TOWN_ROOT"]="/tmp/explicit-override"
spec=importlib.util.spec_from_file_location("due_override",root/"government/predict-ledger.py")
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
assert module.town_root()==Path("/tmp/explicit-override")
print("Act22 worktree-local paths: default isolation and explicit override passed")
PY
    )
    ;;

  proceed-by-default-smoke.sh)
    shift
    (
#!/bin/sh
# Act 30 §3: an unanswered reversible request lets the requester proceed after
# its deadline; the addressee audits afterwards; irreversible acts never proceed.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/town"
export VICHE_STATE_ROOT="$d/state"
pbd="python3 $repo/government/obligation-expiry.py proceed"
t=$d/town
ledger=$VICHE_STATE_ROOT/proceed
fails() { if "$@" >/dev/null 2>&1; then echo "expected failure: $*" >&2; exit 1; fi; }
age() { # ID HOURS_AGO: move the deadline into the past
  past=$(date -u -d "@$(( $(date +%s) - $2 * 3600 ))" +%FT%TZ)
  created=$(date -u -d "@$(( $(date +%s) - ($2+1) * 3600 ))" +%FT%TZ)
  sed -e "s/^deadline: .*/deadline: $past/" -e "s/^created: .*/created: $created/" "$ledger/$1.txt" > "$d/x" && mv "$d/x" "$ledger/$1.txt"
}

# Validation.
fails $pbd request "$t" executive judiciary 0 reversible 'x'
fails $pbd request "$t" executive judiciary 73 reversible 'x'
fails $pbd request "$t" executive judiciary 24 maybe 'x'
fails $pbd request "$t" 'bad office' judiciary 24 reversible 'x'
fails $pbd request "$t" executive judiciary 24 reversible ''

# A fresh request: addressee sees it as waiting; requester may not proceed yet.
r1=$($pbd request "$t" executive judiciary 24 reversible 'close case C-12 as duplicate')
case "$r1" in P-[0-9]*-*) : ;; *) echo "bad id $r1" >&2; exit 1 ;; esac
$pbd brief "$t" judiciary | grep -q "WAITING ON YOU"
$pbd brief "$t" judiciary | grep -q 'close case C-12 as duplicate'
test -z "$($pbd brief "$t" executive)"
fails $pbd proceed "$t" "$r1" 'going ahead early'
$pbd sweep "$t"
test "$($pbd list "$t" pending | wc -l)" -eq 1

# Deadline passes with no answer: sweep marks it due; requester may proceed.
age "$r1" 1
$pbd sweep "$t"
test "$($pbd list "$t" due | cut -f1)" = "$r1"
$pbd brief "$t" executive | grep -q 'DEADLINE PASSED, NO ANSWER'
$pbd brief "$t" executive | grep -q "obligation-expiry.py proceed proceed $t"
$pbd proceed "$t" "$r1" 'closed C-12 with evidence E'
grep -q '^status: proceeded$' "$ledger/$r1.txt"
fails $pbd proceed "$t" "$r1" 'twice'

# After the fact: addressee and the Judiciary get an audit prompt; upheld closes it.
$pbd brief "$t" judiciary | grep -q 'AWAITING YOUR AFTER-THE-FACT AUDIT'
$pbd brief "$t" judiciary | grep -q 'closed C-12 with evidence E'
test -z "$($pbd brief "$t" clerk)"
fails $pbd audit "$t" "$r1" bogus 'x'
$pbd audit "$t" "$r1" upheld 'evidence checked, fine'
grep -q '^status: audited-upheld$' "$ledger/$r1.txt"
test -z "$($pbd brief "$t" judiciary)"
fails $pbd audit "$t" "$r1" reversed 'second audit'

# Irreversible acts never proceed by default, even long after the deadline.
r2=$($pbd request "$t" executive judiciary 24 irreversible 'delete the old worktree archive')
age "$r2" 48
$pbd sweep "$t"
code=0; $pbd proceed "$t" "$r2" 'going' >/dev/null 2>&1 || code=$?
test "$code" -eq 3
test -z "$($pbd brief "$t" executive)"          # not offered as "you may proceed"
$pbd brief "$t" judiciary | grep -q 'class irreversible'

# An answer before the deadline settles it; proceeding afterwards is a no-op, not a bypass.
r3=$($pbd request "$t" recovery-steward executive 12 reversible 'rotate the stale session')
$pbd answer "$t" "$r3" declined 'keep it until the audit finishes'
grep -q '^status: declined$' "$ledger/$r3.txt"
age "$r3" 1
fails $pbd proceed "$t" "$r3" 'ignoring the refusal'
fails $pbd answer "$t" "$r3" approved 'late change of mind'

r4=$($pbd request "$t" auditor executive 6 reversible 'refresh the metrics page')
$pbd answer "$t" "$r4" approved 'yes'
age "$r4" 1
$pbd proceed "$t" "$r4" 'already approved'
grep -q '^status: approved$' "$ledger/$r4.txt"

# Reversed audits stay visible in the list.
r5=$($pbd request "$t" executive judiciary 1 reversible 'merge the docs fix')
age "$r5" 2
$pbd proceed "$t" "$r5" 'merged'
$pbd audit "$t" "$r5" reversed 'quality gate was red'
$pbd list "$t" all | awk -F '\t' -v id="$r5" '$1==id && $2=="audited-reversed" {ok=1} END {exit !ok}'

# No ledger directory: everything is quiet and succeeds.
mkdir -p "$d/empty"
VICHE_STATE_ROOT=$d/empty-state
export VICHE_STATE_ROOT
test -z "$($pbd brief "$d/empty" executive)"
$pbd sweep "$d/empty"
test -z "$($pbd list "$d/empty")"

# Legacy Git records remain readable; first update is copied to state rather
# than mutating the canonical/worktree records directory.
VICHE_STATE_ROOT=$d/legacy-state
export VICHE_STATE_ROOT
mkdir -p "$d/legacy-town/records/proceed"
printf 'id: P-legacy\nstatus: pending\nrequester: recovery-steward\naddressee: executive\nclass: reversible\ncreated: 2026-12-03T00:00:00Z\ndeadline: 2099-01-01T00:00:00Z\naction: legacy fixture\n' > "$d/legacy-town/records/proceed/P-legacy.txt"
before=$(sha256sum "$d/legacy-town/records/proceed/P-legacy.txt" | cut -d ' ' -f 1)
$pbd answer "$d/legacy-town" P-legacy approved 'migrated without editing legacy source'
after=$(sha256sum "$d/legacy-town/records/proceed/P-legacy.txt" | cut -d ' ' -f 1)
test "$after" = "$before"
grep -q '^status: approved$' "$VICHE_STATE_ROOT/proceed/P-legacy.txt"

# Canonical terminal decisions must survive empty runtime state without
# being offered for automatic replay, including previously pending requests.
mkdir -p "$d/recovered/records/proceed"
VICHE_STATE_ROOT=$d/recovered-state
export VICHE_STATE_ROOT
printf '%s\n' 'id	status	requester	addressee	class	created	deadline	source_sha256	public_action' \
 'P-recovered	approved	executive	judiciary	reversible	2026-12-03T00:00:00Z	2026-12-04T00:00:00Z	aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa	previously public action' \
 > "$d/recovered/records/proceed/terminal.tsv"
test "$($pbd list "$d/recovered" all | cut -f2)" = approved
test -z "$($pbd brief "$d/recovered" executive)"
fails $pbd proceed "$d/recovered" P-recovered 'replay'
mkdir -p "$VICHE_STATE_ROOT/proceed"
printf 'id: P-recovered\nstatus: pending\nrequester: executive\naddressee: judiciary\nclass: reversible\ncreated: 2026-12-03T00:00:00Z\ndeadline: 2026-12-04T00:00:00Z\naction: stale local copy\n' > "$VICHE_STATE_ROOT/proceed/P-recovered.txt"
fails $pbd brief "$d/recovered" executive
fails $pbd list "$d/recovered" all
# Local state may update the disposition of a legacy request, never its identity.
export VICHE_STATE_ROOT="$d/conflict-state"
mkdir -p "$VICHE_STATE_ROOT/proceed"
sed 's/^requester: recovery-steward$/requester: executive/' "$d/legacy-town/records/proceed/P-legacy.txt" > "$VICHE_STATE_ROOT/proceed/P-legacy.txt"
fails $pbd brief "$d/legacy-town" executive
fails $pbd answer "$d/legacy-town" P-legacy approved spoof
# Competing answers must not both succeed. This lock also serializes
# sweeps and default dispositions against a concurrent office response.
export VICHE_STATE_ROOT="$d/race-state"
race=$($pbd request "$t" executive judiciary 24 reversible "race fixture")
($pbd answer "$t" "$race" approved first >"$d/race1" 2>&1; echo $? >"$d/rc1") &
pid1=$!
($pbd answer "$t" "$race" declined second >"$d/race2" 2>&1; echo $? >"$d/rc2") &
pid2=$!
wait "$pid1" || :
wait "$pid2" || :
# A subshell with set -e exits on rejection, so exactly one marker exists.
[ "$(find "$d" -maxdepth 1 -name 'rc[12]' -type f | wc -l)" -eq 1 ]
fails $pbd answer "$t" '../outside' approved invalid
$pbd checkpoint "$t" > "$d/checkpoint.tsv"
[ "$(wc -l < "$d/checkpoint.tsv")" -eq 2 ]
! grep -Fq 'race fixture' "$d/checkpoint.tsv"
mkdir -p "$d/recovered-race/records/proceed"
cp "$d/checkpoint.tsv" "$d/recovered-race/records/proceed/terminal.tsv"
export VICHE_STATE_ROOT="$d/recovered-race-state"
test -z "$($pbd brief "$d/recovered-race" executive)"
fails $pbd proceed "$d/recovered-race" "$race" replay
echo 'proceed-by-default smoke passed'
    )
    ;;

  seat-liveness-smoke.sh)
    shift
    (
#!/bin/sh
# Real Act19 seat test, including three distinct managed invocation IDs,
# immutable worktree/appointment continuity and one supervisor reset.
# Old fixture wrongly counted repeated polling of one failed invocation.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
/bin/sh "$repo/tests/cases-governance.sh" appointment-recovery-integration-smoke.sh
echo 'Viche parliamentary seat liveness smoke passed'
    )
    ;;

  summons-smoke.sh)
    shift
    (
#!/bin/sh
# A summoned seat must receive concrete current work, not just a generic agenda.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/government" "$scratch/records/summons" "$scratch/state"
printf 'c1a00001\tClerk\tintake\nc1a00002\tExecutive\tdelivery\nc1a00004\tResearch\tmetrics\nc1a00005\tResource\taudit\n' > "$scratch/government/seats.tsv"
printf '%s\n' 'UNIQUE ACT 10 CGROUP ASSIGNMENT' > "$scratch/records/summons/c1a00004.md"
VICHE_TOWN_ROOT=$scratch
VICHE_TOWNHALL_ID=302
VICHE_STATE_ROOT=$scratch/state
# Constitutional boot normally appoints seats before rendering a sitting.
# Model benign managed statuses so the summons assertions test routing only.
mkdir -p "$scratch/bin"
cat > "$scratch/government/appointments.sh" <<'APPOINTMENT'
#!/bin/sh
printf 'fixture-seat\n'
APPOINTMENT
cat > "$scratch/bin/antonina" <<'ANTONINA'
#!/bin/sh
[ "$1" = agent ] && [ "$2" = status ] || exit 1
printf '{"state":"idle"}\n'
ANTONINA
cp "$repo/government/INSTITUTIONAL-MANUAL.md" "$repo/government/history.py" "$scratch/government/"
chmod +x "$scratch/government/appointments.sh" "$scratch/bin/antonina"
PATH="$scratch/bin:$PATH"; export PATH
export VICHE_TOWN_ROOT VICHE_TOWNHALL_ID VICHE_STATE_ROOT

printf '%s\n' 'UNIQUE LIVE KAWUN EXECUTIVE ASSIGNMENT' > "$scratch/records/summons/c1a00002.md"
/bin/sh "$repo/government/sitting.sh" c1a00002 > "$scratch/executive.txt"
grep -Fq 'UNIQUE LIVE KAWUN EXECUTIVE ASSIGNMENT' "$scratch/executive.txt"
grep -Fq 'You are a voting parliamentarian' "$scratch/executive.txt"
if grep -Fq 'Your ongoing job is to' "$scratch/executive.txt"; then exit 1; fi

/bin/sh "$repo/government/sitting.sh" c1a00004 > "$scratch/seat4.txt"
grep -Fq 'UNIQUE ACT 10 CGROUP ASSIGNMENT' "$scratch/seat4.txt"
grep -Fq 'Prioritize your latest specific' "$scratch/seat4.txt"
grep -Fq 'Act on this assignment' "$scratch/seat4.txt"

/bin/sh "$repo/government/sitting.sh" c1a00005 > "$scratch/seat5.txt"
grep -Fq 'No seat-specific summons file exists' "$scratch/seat5.txt"
if grep -Fq 'UNIQUE ACT 10 CGROUP ASSIGNMENT' "$scratch/seat5.txt"; then
    echo 'Leaked seat-specific task to another seat' >&2
    exit 1
fi

/bin/sh "$repo/government/sitting.sh" c1a00001 > "$scratch/clerk.txt"
grep -Fq 'records/summons/SEAT_ID.md' "$scratch/clerk.txt"
grep -Fq 'records/SUMMONED.txt' "$scratch/clerk.txt"
grep -Fq 'Executive discovery, issue prioritization' "$scratch/clerk.txt"
if grep -Fq 'At EVERY sitting inspect' "$scratch/clerk.txt"; then exit 1; fi
echo 'Summons smoke checks passed'
    )
    ;;
  tally-smoke.sh)
    shift
    (
#!/bin/sh
# Check parliamentary ballot tally under POSIX sh (no agent or network needed).
set -eu
root=$(git rev-parse --show-toplevel)
python3 - "$root/government/sitting.sh" <<'PY'
import sys
text=open(sys.argv[1]).read()
gate=text.index('Before publishing any bill for ballots, run government/tally.sh prediction-gate BILL_ID')
solicit=text.index('solicit individual ballots')
assert gate < solicit, 'Act 22 pre-ballot gate must precede ballot solicitation instruction'
PY
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' 0
git -C "$scratch" init -q
git -C "$scratch" config user.name test
git -C "$scratch" config user.email test@example.invalid
mkdir -p "$scratch/government" "$scratch/records/bills" "$scratch/records/ballots"
cp "$root/government/seats.tsv" "$scratch/government/seats.tsv"
cp "$root/government/voting.conf" "$scratch/government/voting.conf"
cp "$root/government/tally.sh" "$scratch/government/tally.sh"
cp "$root/government/predict-ledger.py" "$scratch/government/predict-ledger.py"
mkdir -p "$scratch/records/predictions"
printf 'test-1\n' > "$scratch/records/predictions/pilot.tsv"
resolution_date=$(python3 -c 'import datetime; print((datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(days=1)).strftime("%Y-%m-%d"))')
registration_time=$(($(date +%s)-60))
for author in seat-a seat-b; do
    VICHE_TOWN_ROOT=$scratch VICHE_PREDICT_NOW=$registration_time \
        python3 "$root/government/predict-ledger.py" register --bill test-1 \
        --proposition "Pilot outcome from $author" --probability 0.6 \
        --resolution-date "$resolution_date" --evidence "fixture:$author" \
        --author "$author" >/dev/null
done
printf '%s\n' "A proposed statute" > "$scratch/records/bills/test-1.md"
digest=$(sha256sum "$scratch/records/bills/test-1.md" | cut -d ' ' -f1)
tab=$(printf '\t')
# Take an explicit ballot from every current seat, irrespective of seat count.
while IFS="$tab" read -r seat title focus; do
    [ -n "$seat" ] || continue
    printf '%s\tyes\t%s\n' "$seat" "$digest"
done < "$scratch/government/seats.tsv" > "$scratch/records/ballots/test-1.tsv"
VICHE_TOWN_ROOT=$scratch; export VICHE_TOWN_ROOT
if /bin/sh "$root/government/tally.sh" test-1 >/dev/null 2>&1; then
    echo "Untracked post-registration ballot file bypassed the Act 22 time gate" >&2
    exit 1
fi
git -C "$scratch" add . && git -C "$scratch" commit -qm 'publish registered pilot ballot'
/bin/sh "$root/government/tally.sh" test-1 | grep -Fx 'PASSED'
# The tally cannot silently bypass Act 22 when the gate executable is absent.
mv "$scratch/government/tally.sh" "$scratch/government/tally.missing"
if /bin/sh "$root/government/tally.sh" test-1 >/dev/null 2>&1; then
    echo "Missing Act 22 gate executable bypassed the gate" >&2
    exit 1
fi
mv "$scratch/government/tally.missing" "$scratch/government/tally.sh"
# With the pilot registry missing, tally must invoke the gate and fail closed.
rm "$scratch/records/predictions/pilot.tsv"
if /bin/sh "$root/government/tally.sh" test-1 >/dev/null 2>&1; then
    echo "Missing Act 22 pilot registry bypassed the gate" >&2
    exit 1
fi
printf 'test-1\n' > "$scratch/records/predictions/pilot.tsv"
# The exact bill hash is binding: a revision must invalidate every old ballot.
printf '%s\n' "Unapproved new text" >> "$scratch/records/bills/test-1.md"
if /bin/sh "$root/government/tally.sh" test-1 >/dev/null 2>&1; then
    echo "Old ballots incorrectly passed a changed bill" >&2
    exit 1
fi
printf '%s\n' "Viche: votes for the original bill pass; stale ballots rejected"
    )
    ;;
# Former suite: tests/cases-operations.sh


  commit-identity-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic check of the office/seat commit-identity helper.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
town=$tmp/town
mkdir -p "$town"
git init -q -b main "$town"
git -C "$town" config user.name Fixture
git -C "$town" config user.email fixture@example.invalid
git -C "$town" config commit.gpgsign false
printf 'base\n' > "$town/f"
git -C "$town" add f
git -C "$town" commit -qm base

# Invalid contributor identities are rejected.
if VICHE_COMMIT_FIXTURE=1 /bin/sh -c \
   "python3 '$repo/government/git-workflow.py' commit --repo '$town' --subject 'bad' --contributor 'No Email' --" \
   >/dev/null 2>&1; then
    echo 'Accepted a malformed contributor identity' >&2
    exit 1
fi
if VICHE_COMMIT_FIXTURE=1 /bin/sh -c \
   "python3 '$repo/government/git-workflow.py' commit --repo '$town' --subject 'bad' --contributor 'Otto Jung <otto.jung@vauplace.com>' --" \
   >/dev/null 2>&1; then
    echo 'Accepted the shared signing identity as a co-author' >&2
    exit 1
fi

# A valid contributor is credited exactly once and survives a second run.
printf 'change\n' >> "$town/f"
git -C "$town" add f
VICHE_COMMIT_FIXTURE=1 python3 "$repo/government/git-workflow.py" commit \
    --repo "$town" --subject "valid commit" \
    --contributor "Viche Clerk <clerk@viche.local>" >/dev/null
git -C "$town" log -1 --format=%B | grep -q '^Co-authored-by: Viche Clerk <clerk@viche.local>$'
# Hook preservation: default commit runs hooks; --no-verify skips them.
printf 'hook\n' > "$town/.git/hooks/pre-commit"
chmod +x "$town/.git/hooks/pre-commit"
cat > "$town/.git/hooks/pre-commit" <<EOF
#!/bin/sh
echo ran > $tmp/hook-ran
EOF
chmod +x "$town/.git/hooks/pre-commit"
rm -f "$tmp/hook-ran"
printf 'change2\n' >> "$town/f"
git -C "$town" add f
VICHE_COMMIT_FIXTURE=1 python3 "$repo/government/git-workflow.py" commit \
    --repo "$town" --subject "hook run" \
    --contributor "Viche Clerk <clerk@viche.local>" >/dev/null
test -f "$tmp/hook-ran"

rm -f "$tmp/hook-ran"
printf 'change3\n' >> "$town/f"
git -C "$town" add f
VICHE_COMMIT_FIXTURE=1 python3 "$repo/government/git-workflow.py" commit \
    --repo "$town" --subject "hook skip" \
    --contributor "Viche Clerk <clerk@viche.local>" \
    --no-verify >/dev/null
test ! -f "$tmp/hook-ran"

echo 'Office/seat commit identity smoke passed'
    )
    ;;

  delivery-bridge-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic delivery inventory/proposal tests; only a local bare Git remote.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
town=$scratch/town
seats=$scratch/seats
state=$scratch/state
remote=$scratch/origin.git
mkdir -p "$town" "$seats" "$state"
git init --bare -q "$remote"
git -C "$town" init -q -b main
git -C "$town" config user.name Fixture
git -C "$town" config user.email fixture@example.invalid
git -C "$town" config commit.gpgsign false
git -C "$town" remote add origin "$remote"
mkdir -p "$town/tests" "$town/records"
printf 'Canonical policy\n' > "$town/AGENTS.md"
printf '#!/bin/sh\nexit 0\n' > "$town/tests/records-smoke.sh"
printf '#!/bin/sh\nexit 0\n' > "$town/tests/run-all.sh"
git -C "$town" add -A
git -C "$town" commit -qm 'baseline'
git -C "$town" push -q -u origin main
git -C "$town" fetch -q origin main

records=$seats/c1a00001
git -C "$town" worktree add -qb records-review "$records" main
mkdir -p "$records/records"
printf 'Independently reviewed audit evidence\n' > "$records/records/report.md"
git -C "$records" add -A
git -C "$records" commit -qm 'audit record'
python3 "$repo/government/git-workflow.py" inventory --repo "$town" --seats "$seats" > "$scratch/candidates.json"
jq -e '.candidate_count==1 and .candidates[0].category=="records-review" and
  .candidates[0].ahead_main==1 and .candidates[0].unpublished_commits==1 and
  (.candidates[0].dirty | length)==0' "$scratch/candidates.json" >/dev/null

(cd "$records" && VICHE_TOWN_ROOT=$town VICHE_STATE_ROOT=$state \
  /bin/sh "$repo/government/propose-delivery.sh" --office c1a00001 audited-record) >/dev/null
test "$(git -C "$remote" rev-parse refs/heads/delivery/audited-record)" = "$(git -C "$records" rev-parse HEAD)"
test "$(wc -l < "$state/delivery/proposals.tsv")" -eq 1
# Act 31: the proposing office is recorded for the integration queue.
test "$(cut -f 7 "$state/delivery/proposals.tsv")" = c1a00001
if (cd "$records" && VICHE_TOWN_ROOT=$town VICHE_STATE_ROOT=$state \
    /bin/sh "$repo/government/propose-delivery.sh" no-office) >/dev/null 2>&1; then
  echo 'A proposal without an office was accepted' >&2; exit 1
fi

# Local dirty edits cannot be hidden by an existing signed HEAD.
printf 'not-committed\n' > "$records/records/draft.md"
if (cd "$records" && VICHE_TOWN_ROOT=$town VICHE_STATE_ROOT=$state \
    /bin/sh "$repo/government/propose-delivery.sh" --office c1a00001 unsaved-record) >/dev/null 2>&1; then
  echo 'Dirty branch was proposed' >&2; exit 1
fi
if git -C "$remote" show-ref --verify --quiet refs/heads/delivery/unsaved-record; then
  echo 'Unexpected dirty delivery ref' >&2; exit 1
fi

legislative=$seats/c1a00002
git -C "$town" worktree add -qb bill-draft "$legislative" main
mkdir -p "$legislative/records/bills"
printf 'Draft only; NOT LAW\n' > "$legislative/records/bills/draft.md"
git -C "$legislative" add -A
git -C "$legislative" commit -qm draft
python3 "$repo/government/git-workflow.py" inventory --repo "$town" --seats "$seats" > "$scratch/candidates.json"
jq -e '.candidates | any(.category=="legislative-review" and
  (.needs|contains("parliamentary authority")))' "$scratch/candidates.json" >/dev/null

policy=$seats/c1a00003
git -C "$town" worktree add -qb policy-only "$policy" main
printf 'policy synchronization only\n' > "$policy/AGENTS.md"
git -C "$policy" add -A
git -C "$policy" commit -qm policy
if (cd "$policy" && VICHE_TOWN_ROOT=$town VICHE_STATE_ROOT=$state \
    /bin/sh "$repo/government/propose-delivery.sh" --office c1a00003 useless-policy) >/dev/null 2>&1; then
  echo 'Policy-only changes were proposed' >&2; exit 1
fi

test -s "$repo/government/propose-delivery.sh"
test ! -e "$repo/.github/workflows/delivery-pr.yml"
echo 'Delivery candidate inventory and guarded Git publication smoke passed'
    )
    ;;

  delivery-candidates-parallel-smoke.sh)
    shift
    (
#!/bin/sh
# Bounded parallel worktree inspection keeps the Executive delivery inventory
# inside its 300s cycle budget without changing queries, classification or output.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/bin" "$scratch/town" "$scratch/seats/branches"
for i in 1 2 3 4 5 6 7 8; do mkdir -p "$scratch/seats/branches/w$i"; done

cat > "$scratch/bin/git" <<'MOCK'
#!/bin/sh
set -eu
s=${MOCK_STATE:?}
[ "$1" = '-C' ] || { echo "unexpected git args: $*" >&2; exit 9; }
path=$2
shift 2
cmd=$1
shift || true
case "$cmd" in
  rev-parse)
    if [ "$1" = 'refs/remotes/origin/main' ]; then
      echo 1111111111111111111111111111111111111111; exit 0
    fi
    case "$1" in --verify*) echo 2222222222222222222222222222222222222222; exit 0 ;; esac
    echo 3333333333333333333333333333333333333333; exit 0 ;;
  worktree)
    for i in 1 2 3 4 5 6 7 8; do
      echo "worktree $s/seats/branches/w$i"
      echo "branch refs/heads/b$i"
      echo ''
    done
    exit 0 ;;
  symbolic-ref)
    bn=$(basename "$path")
    echo "b${bn#w}"
    exit 0 ;;
  rev-list)
    if [ "${1:-}" = '--left-right' ]; then echo '1 2'; else echo 0; fi
    exit 0 ;;
  diff) echo 'records/x.md'; exit 0 ;;
  status)
    # Count concurrent inspections with an atomic high-water mark.
    exec 9>"$s/lock"
    flock 9
    cur=0
    [ ! -f "$s/active" ] || cur=$(cat "$s/active")
    cur=$((cur + 1))
    printf '%s\n' "$cur" > "$s/active"
    max=0
    [ ! -f "$s/max" ] || max=$(cat "$s/max")
    if [ "$cur" -gt "$max" ]; then printf '%s\n' "$cur" > "$s/max"; fi
    flock -u 9
    sleep 0.3
    flock 9
    cur=$(cat "$s/active")
    cur=$((cur - 1))
    printf '%s\n' "$cur" > "$s/active"
    flock -u 9
    exit 0 ;;
  *) echo "unexpected git command: $cmd $*" >&2; exit 9 ;;
esac
MOCK
chmod +x "$scratch/bin/git"

PATH="$scratch/bin:$PATH"
MOCK_STATE="$scratch"
VICHE_DELIVERY_WORKERS=4
export PATH MOCK_STATE VICHE_DELIVERY_WORKERS

python3 "$repo/government/git-workflow.py" inventory \
  --repo "$scratch/town" --seats "$scratch/seats" > "$scratch/out4.json" 2> "$scratch/err4.txt"

max=$(cat "$scratch/max")
test "$max" -ge 2 || { echo 'FAIL: no concurrent inspections observed' >&2; exit 1; }
test "$max" -le 4 || { echo "FAIL: concurrency $max exceeded bound 4" >&2; exit 1; }
active=$(cat "$scratch/active")
test "$active" -eq 0 || { echo 'FAIL: leaked active inspections' >&2; exit 1; }
jq -e '.candidate_count == 8 and (.candidates | length) == 8' "$scratch/out4.json" >/dev/null

# Bound of 1 reproduces the historical serial behaviour and identical output.
rm -f "$scratch/max" "$scratch/active"
VICHE_DELIVERY_WORKERS=1
export VICHE_DELIVERY_WORKERS
python3 "$repo/government/git-workflow.py" inventory \
  --repo "$scratch/town" --seats "$scratch/seats" > "$scratch/out1.json" 2> "$scratch/err1.txt"
test "$(cat "$scratch/max")" -eq 1 || { echo 'FAIL: bound=1 must be serial' >&2; exit 1; }
jq -S 'del(.generated_at)' "$scratch/out1.json" > "$scratch/n1.json"
jq -S 'del(.generated_at)' "$scratch/out4.json" > "$scratch/n4.json"
cmp "$scratch/n1.json" "$scratch/n4.json" || { echo 'FAIL: parallel output differs from serial' >&2; exit 1; }

# Hostile worker values cannot create unbounded parallelism.
VICHE_DELIVERY_WORKERS=99999
python3 -c 'import importlib.util; spec=importlib.util.spec_from_file_location("dc","'"$repo"'/government/git-workflow.py"); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); assert m.WORKERS == 16'

echo 'Delivery-candidates bounded parallel inspection smoke passed'
    )
    ;;

  integrator-descendant-priority-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic wrapper: the Act 31 descendant-priority test uses only a temp git repo.
set -eu
here=$(CDPATH= cd "$(dirname "$0")" && pwd -P)
exec python3 "$here/test_governance.py" descendant-priority
    )
    ;;

  integrator-fetch-retry-smoke.sh)
    shift
    (
#!/bin/sh
# Bounded retry of the checked integrator fetch: transient faults recover,
# exhaustion fails closed. Hermetic; no live writers or git fetches.
set -eu
here=$(CDPATH= cd "$(dirname "$0")" && pwd -P)
exec python3 "$here/test_governance.py" fetch-retry
    )
    ;;

  integrator-lock-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
cd "$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)"
root=$(pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
python3 - "$root" "$scratch" <<'PY'
import fcntl
import os
from pathlib import Path
import subprocess
import sys

root, temp = map(Path, sys.argv[1:])
state=temp/"state"
lock=state/"delivery/integrator/internal.lock"
lock.parent.mkdir(parents=True, exist_ok=True)
with lock.open("a+") as handle:
    fcntl.flock(handle.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
    env=dict(os.environ,VICHE_STATE_ROOT=str(state),
             VICHE_TOWN_ROOT=str(temp/"missing-repo"))
    p=subprocess.run([sys.executable,str(root/"government/integrator.py"),"run"],
                      env=env,text=True,capture_output=True,timeout=6)
    assert p.returncode==0,(p.returncode,p.stderr)
    assert "internal lock busy" in p.stderr,p.stderr
    assert not (state/"delivery/integrator/state.json").exists()
print("integrator internal flock prevents competing workspace mutation")
PY
    )
    ;;

  integrator-slot-consumption-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic wrapper: the Act 31 slot-accounting test uses only a temp git repo.
set -eu
here=$(CDPATH= cd "$(dirname "$0")" && pwd -P)
exec python3 "$here/test_governance.py" slot-consumption
    )
    ;;

  integrator-smoke.sh)
    shift
    (
#!/bin/sh
# Act 31 integration queue, hermetic: a local bare origin, real
# propose-delivery.sh and suite-status.sh, and a fake antonina for reviewers.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
town=$tmp/town
remote=$tmp/origin.git
state=$tmp/state
mkdir -p "$town" "$state" "$tmp/bin"
git init --bare -q -b main "$remote"
git -C "$town" init -q -b main
git -C "$town" config user.name Fixture
git -C "$town" config user.email fixture@example.invalid
git -C "$town" config commit.gpgsign false
git -C "$town" remote add origin "$remote"
mkdir -p "$town/government" "$town/tests" "$town/records" "$town/constitution"
for f in suite-status.sh integrator.py propose-delivery.sh office-continuity.sh repository-limits.py; do
  cp "$repo/government/$f" "$town/government/$f"
done
# Suites: red when records/BREAK and records/ARM are both present (green on
# each side alone, red once merged); every run is counted.
cat > "$town/tests/records-smoke.sh" <<'EOF'
#!/bin/sh
echo run >> "${SUITE_COUNTER:-/dev/null}"
if [ -e records/BREAK ] && [ -e records/ARM ]; then echo 'records/BREAK with records/ARM'; exit 1; fi
EOF
cp "$town/tests/records-smoke.sh" "$town/tests/run-all.sh"
printf 'canonical policy\n' > "$town/AGENTS.md"
printf 'old line\n' > "$town/records/shared.md"
printf 'row1\n' > "$town/records/ledger.tsv"
printf '# Laws\n' > "$town/government/LAWS.md"
printf 'charter\n' > "$town/constitution/CONSTITUTION.md"
printf '#!/bin/sh\necho v1\n' > "$town/government/tool.sh"
mkdir -p "$town/records/ballots" "$town/records/bills"
printf 'c1a00001\tClerk\tfixture\nc1a00002\tA\tfixture\nc1a00003\tB\tfixture\nc1a00004\tC\tfixture\nc1a00005\tD\tfixture\n' > "$town/government/seats.tsv"
printf 'Parallel vote fixture\n' > "$town/records/bills/parallel.md"
printf 'New ballot fixture\n' > "$town/records/bills/parallel-new.md"
digest=$(sha256sum "$town/records/bills/parallel.md" | cut -d ' ' -f1)
printf 'c1a00001\tyes\t%s\n' "$digest" > "$town/records/ballots/parallel.tsv"
git -C "$town" add -A
git -C "$town" commit -qm baseline
git -C "$town" push -q -u origin main

# Fake Antonina: records calls, hands out reviewer ids, reports them running.
cat > "$tmp/bin/antonina" <<EOF
#!/bin/sh
echo "\$*" >> "$tmp/antonina.log"
case "\$1 \$2" in
  'agent new') n=\$(grep -c '^agent new' "$tmp/antonina.log"); echo "rev\$n-fixture" ;;
  'agent run') exit 0 ;;
  'agent status') echo '{"state":"running"}' ;;
esac
EOF
chmod +x "$tmp/bin/antonina"
export PATH="$tmp/bin:$PATH" VICHE_TOWN_ROOT="$town" VICHE_STATE_ROOT="$state" SUITE_COUNTER="$tmp/suite-runs"

seat() { # seat NAME: a registered worktree on a fresh branch from main
  git -C "$town" worktree add -q -b "work-$1" "$tmp/$1" main >/dev/null 2>&1
  git -C "$tmp/$1" config user.name Fixture
}
propose() { # propose WORKTREE OFFICE SLUG
  (cd "$tmp/$1" && /bin/sh "$town/government/propose-delivery.sh" --office "$2" "$3") >/dev/null
}
integrate() { python3 "$town/government/integrator.py" run 2>>"$tmp/integrator.log"; }
st() { jq -r --arg b "delivery/$1" '[.entries[] | select(.branch == $b)] | last | .status' "$state/delivery/queue.json"; }
on_main() { git -C "$remote" cat-file -e "main:$1" 2>/dev/null; }

# 1. Additive records (a new file) land without review, as candidate + carrier.
seat a
printf 'plenary outcome\n' > "$tmp/a/records/outcome.md"
git -C "$tmp/a" add -A; git -C "$tmp/a" commit -qm 'c1a00002: plenary outcome' -m 'Co-authored-by: Fixture Researcher <researcher@example.invalid>'
base=$(git -C "$remote" rev-parse main)
propose a c1a00002 outcome
integrate
test "$(st outcome)" = landed
on_main records/outcome.md
carrier=$(git -C "$remote" rev-parse main)
candidate=$(git -C "$remote" rev-parse main^)
test "$(git -C "$remote" rev-parse main^^)" = "$base"                      # single candidate on main
test "$(git -C "$remote" diff --name-only "$candidate" "$carrier")" = records/suite-status.json
git -C "$remote" show -s --format=%B "$candidate" | grep -q '^Reviewed-By: none (additive records'
git -C "$remote" show -s --format=%B "$candidate" | grep -q '^Proposed-By: c1a00002$'
test "$(git -C "$remote" show -s --format=%an "$candidate")" = "Otto Jung"
test "$(git -C "$remote" show -s --format=%cn "$candidate")" = "Otto Jung"
git -C "$remote" show -s --format=%B "$candidate" | grep -q '^Co-authored-by: Fixture Researcher <researcher@example.invalid>$'
git -C "$remote" show -s --format=%B "$carrier" | grep -q '^Co-authored-by: Viche Integrator <integrator@viche.local>$'

git -C "$remote" show "main:records/suite-status.json" | jq -e --arg c "$candidate" \
  '.commit == $c and .result == "green" and .verifier == "integrator"' >/dev/null
jq -e '[.assertions[] | select(.expected != .actual)] | length == 0' "$state/delivery/integration-$candidate.json" >/dev/null
test -s "$state/delivery/published-$candidate.json"
test "$(git -C "$town" rev-parse HEAD)" = "$carrier"                     # canonical fast-forwarded
python3 "$town/government/integrator.py" office c1a00002 | grep -q 'landed on main'
test ! -s "$tmp/antonina.log"                                             # no reviewer needed

# 2. A pure append to an existing record is additive too.
seat b
printf 'row2\n' >> "$tmp/b/records/ledger.tsv"
git -C "$tmp/b" add -A; git -C "$tmp/b" commit -qm 'append a ledger row'
propose b judiciary ledger
integrate
test "$(st ledger)" = landed
git -C "$remote" show -s --format=%B main^ | grep -q '^Co-authored-by: Viche Judiciary <judiciary@viche.local>$'

test "$(git -C "$remote" show main:records/ledger.tsv | wc -l)" -eq 2

# 3. Code needs an independent review; the integrator commissions it, ignores
#    the proposer's own approval and lands after another office approves.
seat c
printf '#!/bin/sh\necho v2\n' > "$tmp/c/government/tool.sh"
git -C "$tmp/c" add -A; git -C "$tmp/c" commit -qm 'tool v2'
before=$(wc -l < "$tmp/suite-runs")
propose c executive tool
test "$(wc -l < "$tmp/suite-runs")" -eq "$before"
test "$(tail -1 "$state/delivery/proposals.tsv" | cut -f6)" = deferred:tests/run-all.sh
head=$(git -C "$tmp/c" rev-parse HEAD)
integrate
test "$(st tool)" = reviewing
grep -q '^agent new --title Viche reviewer: delivery/tool' "$tmp/antonina.log"
grep -q '^agent run --id rev1-fixture ' "$tmp/antonina.log"
grep -q "propose-delivery.sh --review delivery/tool $head approve --office reviewer-rev1-fixture" "$tmp/antonina.log"
python3 "$town/government/integrator.py" office executive | grep -q 'under independent review'
/bin/sh "$town/government/propose-delivery.sh" --review delivery/tool "$head" approve --office executive --reason 'mine' >/dev/null
integrate
test "$(st tool)" = reviewing                                              # self-approval ignored
test "$(grep -c '^agent new' "$tmp/antonina.log")" -eq 1                   # no second reviewer yet
/bin/sh "$town/government/propose-delivery.sh" --review delivery/tool "$head" approve --office reviewer-rev1-fixture --reason 'correct' >/dev/null
integrate
test "$(st tool)" = landed
git -C "$remote" show main:government/tool.sh | grep -q v2
git -C "$remote" show -s --format=%B main^ | grep -q '^Reviewed-By: reviewer-rev1-fixture$'
git -C "$remote" show main:records/suite-status.json | jq -e '.suite == "tests/run-all.sh"' >/dev/null

# 4. A rejection stops the delivery and tells the proposer why.
seat d
printf '#!/bin/sh\necho v3\n' > "$tmp/d/government/tool.sh"
git -C "$tmp/d" add -A; git -C "$tmp/d" commit -qm 'tool v3'
propose d executive tool-v3
integrate
/bin/sh "$town/government/propose-delivery.sh" --review delivery/tool-v3 "$(git -C "$tmp/d" rev-parse HEAD)" reject \
  --office c1a00005 --reason 'breaks the v2 contract' >/dev/null
integrate
test "$(st tool-v3)" = rejected
python3 "$town/government/integrator.py" office executive | grep -q 'REJECTED by c1a00005: breaks the v2 contract'
git -C "$remote" show main:government/tool.sh | grep -q v2

# 5. A red candidate is not landed, keeps its log, and is not re-run every cycle.
seat e
printf 'x\n' > "$tmp/e/records/BREAK"
git -C "$tmp/e" add -A; git -C "$tmp/e" commit -qm 'green alone, red once merged'
SUITE_COUNTER=/dev/null propose e c1a00004 breaker
seat arm
printf 'x\n' > "$tmp/arm/records/ARM"
git -C "$tmp/arm" add -A; git -C "$tmp/arm" commit -qm 'main moves on'
git -C "$tmp/arm" push -q origin HEAD:main
: > "$tmp/suite-runs"
integrate
test "$(st breaker)" = red
if on_main records/BREAK; then echo 'a red candidate reached main' >&2; exit 1; fi
runs=$(wc -l < "$tmp/suite-runs")
test "$runs" -eq 2                                                         # flaky-red rule: two runs
integrate
test "$(wc -l < "$tmp/suite-runs")" -eq "$runs"
log=$(jq -r '[.entries[] | select(.branch == "delivery/breaker")] | last | .log' "$state/delivery/queue.json")
grep -q 'records/BREAK with records/ARM' "$log"
python3 "$town/government/integrator.py" office c1a00004 | grep -q 'RED: tests/records-smoke.sh failed twice'

# 6. A conflict with main is reported, not landed.
seat f
printf 'their line\n' > "$tmp/f/records/shared.md"
git -C "$tmp/f" add -A; git -C "$tmp/f" commit -qm 'edit shared'
seat g
printf 'main line\n' > "$tmp/g/records/shared.md"
git -C "$tmp/g" add -A; git -C "$tmp/g" commit -qm 'edit shared on main'
git -C "$tmp/g" push -q origin HEAD:main
propose f c1a00006 shared
integrate
/bin/sh "$town/government/propose-delivery.sh" --review delivery/shared "$(git -C "$tmp/f" rev-parse HEAD)" approve \
  --office c1a00007 --reason ok >/dev/null
integrate
test "$(st shared)" = conflict
python3 "$town/government/integrator.py" office c1a00006 | grep -q 'CONFLICT: conflicts with main in records/shared.md'

# 7. The Constitution is refused; law without an enactment trailer is refused.
seat h
printf 'amended\n' > "$tmp/h/constitution/CONSTITUTION.md"
git -C "$tmp/h" add -A; git -C "$tmp/h" commit -qm 'amend charter'
propose h c1a00008 charter
seat i
printf '## Act 99\n' >> "$tmp/i/government/LAWS.md"
git -C "$tmp/i" add -A; git -C "$tmp/i" commit -qm 'new act'
propose i c1a00009 law
integrate
/bin/sh "$town/government/propose-delivery.sh" --review delivery/law "$(git -C "$tmp/i" rev-parse HEAD)" approve \
  --office c1a0000a --reason ok >/dev/null
integrate
test "$(st charter)" = refused
test "$(st law)" = refused
jq -r '.entries[] | select(.branch == "delivery/law") | .reason' "$state/delivery/queue.json" | grep -q 'Enacts: BILL'

# 8. Canonical evidence is never overwritten: an untracked canonical file at
#    the same path waits; the stale generated suite record is backed up.
seat j
printf 'new report\n' > "$tmp/j/records/report.md"
git -C "$tmp/j" add -A; git -C "$tmp/j" commit -qm 'report'
printf 'unreviewed local evidence\n' > "$town/records/report.md"
printf '{"stale":true}\n' > "$town/records/suite-status.json"
propose j judiciary report
integrate
test "$(st report)" = approved
jq -r '.entries[] | select(.branch == "delivery/report") | .reason' "$state/delivery/queue.json" | grep -q 'untracked canonical file'
grep -q 'unreviewed local evidence' "$town/records/report.md"
mv "$town/records/report.md" "$tmp/kept-report.md"
integrate
test "$(st report)" = landed
ls "$state/delivery/"suite-canonical-*.json >/dev/null

# 9. An office's dispatch gate wakes when its delivery changes state.
cp "$repo/government/office-continuity.sh" "$town/government/office-continuity.sh"
echo same | /bin/sh "$town/government/office-continuity.sh" check c1a00004 >/dev/null
/bin/sh "$town/government/office-continuity.sh" commit c1a00004
if echo same | /bin/sh "$town/government/office-continuity.sh" check c1a00004 >/dev/null; then
  echo 'gate did not skip unchanged inputs' >&2; exit 1
fi
printf '[{"status":"landed"}]\n' > "$state/delivery/office/c1a00004.json"
echo same | /bin/sh "$town/government/office-continuity.sh" check c1a00004 | grep -q inputs_changed

# 10. Deferring the proposer suite cannot let red code land.
seat redcode
printf '#!/bin/sh\nexit 1\n' > "$tmp/redcode/tests/run-all.sh"
git -C "$tmp/redcode" add -A; git -C "$tmp/redcode" commit -qm 'deliberately red code'
if (cd "$tmp/redcode" && /bin/sh "$town/government/propose-delivery.sh" --office executive --verify red-source) >/dev/null 2>&1; then
  echo 'Explicit source preflight accepted red' >&2; exit 1
fi
if git -C "$remote" show-ref --verify --quiet refs/heads/delivery/red-source; then
  echo 'Failed source preflight pushed a ref' >&2; exit 1
fi
propose redcode executive red-code
test "$(tail -1 "$state/delivery/proposals.tsv" | cut -f6)" = deferred:tests/run-all.sh
integrate
test "$(st red-code)" = reviewing
/bin/sh "$town/government/propose-delivery.sh" --review delivery/red-code "$(git -C "$tmp/redcode" rev-parse HEAD)" approve \
  --office c1a00005 --reason 'fixture review' >/dev/null
base_red=$(git -C "$remote" rev-parse main)
integrate
test "$(st red-code)" = red
test "$(git -C "$remote" rev-parse main)" = "$base_red"

# 11. Distinct concurrent votes append without rewriting existing evidence.
seat vote_a
seat vote_b
printf 'c1a00002\tyes\t%s\n' "$digest" >> "$tmp/vote_a/records/ballots/parallel.tsv"
printf 'c1a00003\tno\t%s\n' "$digest" >> "$tmp/vote_b/records/ballots/parallel.tsv"
for v in vote_a vote_b; do git -C "$tmp/$v" add -A; git -C "$tmp/$v" commit -qm "$v"; done
propose vote_a c1a00002 vote-a
propose vote_b c1a00003 vote-b
integrate
test "$(st vote-a)" = landed
test "$(st vote-b)" = landed
git -C "$remote" show main:records/ballots/parallel.tsv > "$tmp/merged-ballots"
printf 'c1a00001\tyes\t%s\nc1a00002\tyes\t%s\nc1a00003\tno\t%s\n' "$digest" "$digest" "$digest" > "$tmp/expected-ballots"
cmp "$tmp/expected-ballots" "$tmp/merged-ballots"

# An add/add conflict for the first two rows is also append-only.
nd=$(sha256sum "$town/records/bills/parallel-new.md" | cut -d ' ' -f1)
seat new_a
seat new_b
printf 'c1a00002\tyes\t%s\n' "$nd" > "$tmp/new_a/records/ballots/parallel-new.tsv"
printf 'c1a00003\tno\t%s\n' "$nd" > "$tmp/new_b/records/ballots/parallel-new.tsv"
for v in new_a new_b; do git -C "$tmp/$v" add -A; git -C "$tmp/$v" commit -qm "$v"; done
propose new_a c1a00002 new-a
propose new_b c1a00003 new-b
integrate
test "$(st new-a)" = landed
test "$(st new-b)" = landed
test "$(git -C "$remote" show main:records/ballots/parallel-new.tsv | wc -l)" -eq 2

# Different votes by one seat cannot be reconciled automatically.
seat conflict_a
seat conflict_b
printf 'c1a00004\tyes\t%s\n' "$digest" >> "$tmp/conflict_a/records/ballots/parallel.tsv"
printf 'c1a00004\tno\t%s\n' "$digest" >> "$tmp/conflict_b/records/ballots/parallel.tsv"
for v in conflict_a conflict_b; do git -C "$tmp/$v" add -A; git -C "$tmp/$v" commit -qm "$v"; done
propose conflict_a c1a00004 conflict-a
propose conflict_b c1a00004 conflict-b
integrate
test "$(st conflict-a)" = landed
test "$(st conflict-b)" = conflict
test "$(git -C "$remote" show main:records/ballots/parallel.tsv | grep -c '^c1a00004')" -eq 1

# A branch attributed to another office cannot auto-resolve a new seat vote.
seat wrong_a
seat wrong_b
printf 'c1a00004\tyes\t%s\n' "$nd" >> "$tmp/wrong_a/records/ballots/parallel-new.tsv"
printf 'c1a00005\tyes\t%s\n' "$nd" >> "$tmp/wrong_b/records/ballots/parallel-new.tsv"
for v in wrong_a wrong_b; do git -C "$tmp/$v" add -A; git -C "$tmp/$v" commit -qm "$v"; done
propose wrong_a c1a00004 wrong-a
propose wrong_b c1a00002 wrong-b
integrate
test "$(st wrong-a)" = landed
test "$(st wrong-b)" = conflict

# 12. Ready short records land before expensive code, and no more than one
# full-suite candidate is attempted per pass. An aged candidate goes first.
seat long_a
seat long_b
seat short_a
printf 'a\n' > "$tmp/long_a/government/a-tool"
printf 'b\n' > "$tmp/long_b/government/b-tool"
printf 'record\n' > "$tmp/short_a/records/short-a.md"
for v in long_a long_b short_a; do git -C "$tmp/$v" add -A; git -C "$tmp/$v" commit -qm "$v"; done
propose long_a executive long-a
propose long_b executive long-b
integrate
for v in long-a long-b; do
  src=$(printf '%s' "$v" | tr - _)
  /bin/sh "$town/government/propose-delivery.sh" --review "delivery/$v" "$(git -C "$tmp/$src" rev-parse HEAD)" approve --office c1a00005 --reason 'fixture review' >/dev/null
done
propose short_a judiciary short-a
integrate
test "$(st short-a)" = landed
test "$(st long-a)" = landed
test "$(st long-b)" = approved
test "$(tail -2 "$state/delivery/landed.jsonl" | jq -r .branch | tr '\n' ' ')" = 'delivery/short-a delivery/long-a '
seat short_b
printf 'record b\n' > "$tmp/short_b/records/short-b.md"
git -C "$tmp/short_b" add -A; git -C "$tmp/short_b" commit -qm short-b
propose short_b judiciary short-b
VICHE_INTEGRATOR_NOW=$(( $(date +%s) + 3601 )) integrate
test "$(st long-b)" = landed
test "$(st short-b)" = landed
test "$(tail -2 "$state/delivery/landed.jsonl" | jq -r .branch | tr '\n' ' ')" = 'delivery/long-b delivery/short-b '

# 13. Proposals from before Act 31 (no office column) are never picked up.
printf '2026-11-10T00:00:00Z\twork-x\trefs/heads/delivery/legacy\t%s\ttree\ttests/run-all.sh\n' "$head" \
  >> "$state/delivery/proposals.tsv"
integrate
test "$(jq '[.entries[] | select(.branch == "delivery/legacy")] | length' "$state/delivery/queue.json")" -eq 0

# 14. An additive record cannot bypass the canonical size gate, even when the
# candidate's own test script is a successful stub.
seat too_large
python3 -c 'import sys; open(sys.argv[1], "wb").write(b"x" * 1000000)' "$tmp/too_large/records/oversize.md"
git -C "$tmp/too_large" add -A; git -C "$tmp/too_large" commit -qm 'oversize record'
propose too_large judiciary too-large
before=$(git -C "$remote" rev-parse main)
integrate
test "$(git -C "$remote" rev-parse main)" = "$before"
test "$(st too-large)" = approved
jq -e '[.entries[] | select(.branch == "delivery/too-large")] | last | .reason | contains("repository limits")' "$state/delivery/queue.json" >/dev/null
! on_main records/oversize.md

VICHE_INTEGRATOR=off python3 "$town/government/integrator.py" run
echo 'integrator smoke passed'
    )
    ;;

  integrator-suite-bound-default-smoke.sh)
    shift
    (
#!/bin/sh
# Act 21 gate machinery invariant: the default suite bound must accommodate a
# red-rerun under host load while staying bounded below the outer wrapper.
set -eu
here=$(CDPATH= cd "$(dirname "$0")" && pwd -P)
exec python3 "$here/test_governance.py" suite-bound-default
    )
    ;;

  integrator-suite-safety-smoke.sh)
    shift
    (
#!/bin/sh
# Exact-suite scheduling and detached fixture-monitor lifetime regressions.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)

# Act 31 verification is delivery-critical work, not speculative background
# research. Bare `nice` means +10 and starves the gate behind nice-0 research.
python3 - "$repo/government/boot.sh" <<'PY'
import re, sys
lines = open(sys.argv[1], encoding="utf-8").read().splitlines()
line = next((x for x in lines if "integrator.py" in x and " run" in x), "")
assert re.search(r'timeout\s+7200\s+python3\s+.*integrator\.py.*\srun', line), line
assert not re.search(r'\bnice(?:\s|$)', line), "integrator is still niced: " + line
PY

d=$(mktemp -d)
owner=
monitor=
cleanup() {
  if [ -n "$monitor" ]; then
    kill -KILL "-$monitor" 2>/dev/null || kill -KILL "$monitor" 2>/dev/null || :
  fi
  if [ -n "$owner" ]; then
    kill -KILL "$owner" 2>/dev/null || :
  fi
  rm -rf "$d"
}
trap cleanup EXIT HUP INT TERM
mkdir -p "$d/state/knowledge/budget/reservations"
now=$(date +%s)
cat > "$d/state/knowledge/budget/reservations/fixture.json" <<JSON
{"id":"fixture","state":"active","monitor_interval_seconds":30,"expires_at":$((now + 3600)),"agent_id":"fixture-agent","native_session_id":"sid"}
JSON

# A separate session models the setsid monitor that escaped a timed-out suite.
sleep 30 &
owner=$!
VICHE_TOWN_ROOT="$repo" VICHE_STATE_ROOT="$d/state" VICHE_SUITE_ROOT_PID="$owner" \
  setsid /bin/sh "$repo/government/knowledge-budget.sh" monitor fixture \
  9>&- </dev/null >> "$d/monitor.log" 2>&1 &
monitor=$!
sleep 0.2
kill -KILL "$owner"
wait "$owner" 2>/dev/null || :
owner=

# The production interval is 30s. The fixture-aware monitor must instead notice
# the dead suite owner and exit on its one-second ownership poll.
python3 - "$monitor" <<'PY'
import pathlib, sys, time
pid = int(sys.argv[1])
deadline = time.monotonic() + 4
while time.monotonic() < deadline:
    try:
        fields = pathlib.Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        if fields[0] == "Z":
            break
    except FileNotFoundError:
        break
    time.sleep(.05)
else:
    raise SystemExit(f"detached fixture monitor {pid} outlived its suite owner")
PY
monitor=
echo 'PASS: integrator runs at ordinary priority; detached fixture monitor exits with its suite owner'
    )
    ;;

  integrator-suite-timeout-smoke.sh)
    shift
    (
#!/bin/sh
# Act 21 gate machinery regression: a hung suite must be bounded and fail
# closed, and a completing suite must be unaffected. Hermetic; no writers.
set -eu
here=$(CDPATH= cd "$(dirname "$0")" && pwd -P)
exec python3 "$here/test_governance.py" suite-timeout
    )
    ;;

  janitor-suite-archive-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 - <<'PY'
import importlib.util,tempfile,pathlib,time,os,hashlib
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('archive','government/janitor-tools.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
with tempfile.TemporaryDirectory() as d:
 s=pathlib.Path(d);(s/'branches').mkdir();(s/'janitor').mkdir()
 p=s/'branches/suite-compliance-123.json';raw=b'{"data":"'+b'x'*100000+b'"}'
 p.write_bytes(raw);os.utime(p,(time.time()-2*m.AGE,)*2)
 fresh=s/'branches/suite-compliance-124.json';fresh.write_bytes(raw)
 q=s/'branches/unique.json';q.write_bytes(raw);os.utime(q,(time.time()-2*m.AGE,)*2)
 with patch.object(m,'clear',return_value=False):
  assert m.archive(s)['removed']==0 and p.exists()
 with patch.object(m,'clear',return_value=True):
  dry=m.archive(s,dry=True)
  assert dry['scanned']==1 and dry['removed']==0 and p.exists()
  result=m.archive(s)
  assert result['removed']==1 and not p.exists() and result['net_allocated_bytes']>0
  assert m.read_detail(s,str(p),hashlib.sha256(raw).hexdigest())==raw
  assert fresh.exists() and q.exists()
  try:m.read_detail(s,str(p),'wrong')
  except FileNotFoundError:pass
  else:raise AssertionError('wrong hash accepted')
print('suite archive: age, allowlist, live refusal, dry-run, hash and recovery passed')
PY
    )
    ;;

  policy-sync-smoke.sh)
    shift
    (
#!/bin/sh
# A stale seat receives current instructions without losing unrelated work.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
export VICHE_COMMIT_FIXTURE=1
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
town=$scratch/town
seat=$scratch/seat
mkdir -p "$town" "$scratch/state"
git init -q -b main "$town"
git -C "$town" config user.name Fixture
git -C "$town" config user.email fixture@example.invalid
git -C "$town" config commit.gpgsign false
printf 'Old instructions\n' > "$town/AGENTS.md"
git -C "$town" add AGENTS.md
git -C "$town" commit -qm initial
git -C "$town" worktree add -qb stale "$seat"
printf 'Current founder instructions\n' > "$town/AGENTS.md"
git -C "$town" commit --only -qm current -- AGENTS.md

# Other staged and untracked work must survive signed/local policy commits.
printf 'independent staged work\n' > "$seat/notes"
git -C "$seat" add notes
printf 'independent untracked work\n' > "$seat/free-note"
VICHE_TOWN_ROOT=$town VICHE_STATE_ROOT=$scratch/state \
  /bin/sh "$repo/government/appointments.sh" policy-sync "$seat"
cmp "$town/AGENTS.md" "$seat/AGENTS.md"
test "$(git -C "$seat" show HEAD:AGENTS.md)" = 'Current founder instructions'
test "$(git -C "$seat" diff --cached --name-only)" = notes
test "$(cat "$seat/free-note")" = 'independent untracked work'
old=$(git -C "$seat" rev-parse HEAD)
VICHE_TOWN_ROOT=$town VICHE_STATE_ROOT=$scratch/state \
  /bin/sh "$repo/government/appointments.sh" policy-sync "$seat"
test "$(git -C "$seat" rev-parse HEAD)" = "$old"

# Refuse to clobber genuine edits to the agent's policy draft.
printf 'Newer founder instructions\n' > "$town/AGENTS.md"
git -C "$town" commit --only -qm newest -- AGENTS.md
printf 'Agent local edit\n' > "$seat/AGENTS.md"
if VICHE_TOWN_ROOT=$town VICHE_STATE_ROOT=$scratch/state \
  /bin/sh "$repo/government/appointments.sh" policy-sync "$seat" >/dev/null 2>&1; then
  echo 'Overwrote dirty instructions' >&2
  exit 1
fi
test "$(cat "$seat/AGENTS.md")" = 'Agent local edit'
test "$(git -C "$seat" rev-parse HEAD)" = "$old"

# Reject unregistered/cloned directories even if they contain AGENTS.md.
mkdir -p "$scratch/unregistered"
printf 'Legacy\n' > "$scratch/unregistered/AGENTS.md"
if VICHE_TOWN_ROOT=$town VICHE_STATE_ROOT=$scratch/state \
  /bin/sh "$repo/government/appointments.sh" policy-sync "$scratch/unregistered" >/dev/null 2>&1; then
  echo 'Accepted an unmanaged worktree' >&2
  exit 1
fi
echo 'Canonical policy freshness and non-destructive synchronization smoke passed'
    )
    ;;

  reviewed-merge-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic reviewed-merge mechanics: exact commit, conservative policy,
# reviewer gate and signed/fast-forward Git delivery over local bare origin.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
export VICHE_COMMIT_FIXTURE=1
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
town=$tmp/town
remote=$tmp/origin.git
state=$tmp/state
mkdir -p "$town" "$state"
git init --bare -q "$remote"
git -C "$town" init -q -b main
git -C "$town" config user.name Fixture
git -C "$town" config user.email fixture@example.invalid
git -C "$town" config commit.gpgsign false
git -C "$town" remote add origin "$remote"
mkdir -p "$town/government" "$town/tests" "$town/records"
cp "$repo/government/suite-status.sh" "$repo/government/repository-limits.py" "$town/government/"
printf '#!/bin/sh\nexit 0\n' > "$town/tests/records-smoke.sh"
printf '#!/bin/sh\nexit 0\n' > "$town/tests/run-all.sh"
printf 'canonical v1\n' > "$town/AGENTS.md"
git -C "$town" add -A
git -C "$town" commit -qm 'main baseline'
git -C "$town" push -q -u origin main

jud=$tmp/judiciary
git -C "$town" worktree add -qb judiciary "$jud" main
mkdir -p "$jud/records"
printf 'withdrawn stale model policy\n' > "$jud/AGENTS.md"
printf 'Independent audit finding\n' > "$jud/records/judiciary.md"
git -C "$jud" add -A
git -C "$jud" commit -qm 'signed-looking independent report'
git -C "$jud" push -q origin HEAD:refs/heads/delivery/audit-fixture

# Concurrent canonical policy changes must win over the old branch snapshot.
printf 'canonical v2\n' > "$town/AGENTS.md"
git -C "$town" commit --only -qm 'latest founder policy' -- AGENTS.md
git -C "$town" push -q origin main
base=$(git -C "$town" rev-parse HEAD)
run() {
  VICHE_TOWN_ROOT=$town VICHE_STATE_ROOT=$state \
    /bin/sh "$repo/government/propose-delivery.sh" --merge "$@"
}

if run delivery/audit-fixture --publish >/dev/null 2>&1; then
  echo 'Published without explicit review evidence' >&2; exit 1
fi
run delivery/audit-fixture > "$tmp/review.txt"
grep -q 'CHECKED exact merge' "$tmp/review.txt"
test "$(git -C "$town" rev-parse HEAD)" = "$base"
test ! -f "$town/records/judiciary.md"

# A canonical untracked report colliding with the approved commit must be
# protected BEFORE publishing main; preserving it is more important than speed.
printf 'unreviewed canonical evidence\n' > "$town/records/judiciary.md"
if run delivery/audit-fixture --publish --verified-by clerk --reviewed-by judiciary \
    --evidence 'fixture:collision' > "$tmp/collision.log" 2>&1; then
  echo 'Published over untracked canonical evidence' >&2; exit 1
fi
test "$(cat "$town/records/judiciary.md")" = 'unreviewed canonical evidence'
test "$(git -C "$remote" rev-parse refs/heads/main)" = "$base"
test ! -s "$state/delivery/review-authorizations.tsv"
rm "$town/records/judiciary.md"

run delivery/audit-fixture --publish --verified-by clerk --reviewed-by judiciary \
  --evidence 'fixture:independent-check' > "$tmp/review.txt"
grep -q 'PUBLISHED signed candidate' "$tmp/review.txt"
test -f "$town/records/judiciary.md"
test "$(cat "$town/AGENTS.md")" = 'canonical v2'
test "$(git -C "$town" rev-parse HEAD)" = "$(git -C "$remote" rev-parse refs/heads/main)"
jq -e '.result=="green" and .incident==false' "$town/records/suite-status.json" >/dev/null
test -s "$state/delivery/review-authorizations.tsv"
published=$(git -C "$town" rev-parse HEAD)
test -s "$state/delivery/published-$published.json"
jq -e --arg sha "$published" \
  '.generated_by=="government/reviewed-merge.sh" and .commit==$sha and (.published_at_ns|type)=="number" and (.receipt_sha256|test("^[0-9a-f]{64}$"))' \
  "$state/delivery/published-$published.json" >/dev/null

# An authorized research branch cannot bypass the legislative law/ballot gate.
law=$tmp/law
git -C "$town" worktree add -qb draft "$law" main
mkdir -p "$law/records/bills"
printf 'This is a draft, not law\n' > "$law/records/bills/new-draft.md"
git -C "$law" add -A
git -C "$law" commit -qm 'unvoted draft'
git -C "$law" push -q origin HEAD:refs/heads/delivery/unvoted-draft
if run delivery/unvoted-draft >/dev/null 2>&1; then
  echo 'Accepted a bill through technical merge gate' >&2; exit 1
fi
# Explicit review cannot bypass the canonical file-size limit.
large=$tmp/large
git -C "$town" worktree add -qb large "$large" main
python3 -c 'import sys; open(sys.argv[1], "wb").write(b"x" * 1000000)' "$large/records/too-large.md"
git -C "$large" add -A
git -C "$large" commit -qm 'too large'
git -C "$large" push -q origin HEAD:refs/heads/delivery/too-large
if run delivery/too-large --publish --verified-by clerk --reviewed-by judiciary \
    --evidence 'fixture:oversize' > "$tmp/oversize.log" 2>&1; then
    echo 'Published oversized record through reviewed merge' >&2; exit 1
fi
grep -q 'Repository limits reject' "$tmp/oversize.log"
test "$(git -C "$remote" rev-parse main)" = "$published"
echo 'Exact-merge preview, explicit approval and git publication smoke passed'
    )
    ;;

  suite-compliance-act26-record-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic Act 26 source tests for government/suite-compliance-check.sh.
# Builds a synthetic Git history and state directory; no network, no live town.
set -eu
root=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
git -C "$tmp" init -q -b main
git -C "$tmp" config user.name test
git -C "$tmp" config user.email test@example.invalid
mkdir -p "$tmp/government" "$tmp/tests" "$tmp/records"
export VICHE_STATE_ROOT=$tmp/state
mkdir -p "$VICHE_STATE_ROOT/delivery"
run_hash=$(printf 'fixture output\n' | sha256sum | cut -d ' ' -f1)

commit_at() {
    when=$1
    message=$2
    GIT_AUTHOR_DATE="@$when +0000" GIT_COMMITTER_DATE="@$when +0000" \
        git -C "$tmp" commit -qm "$message"
}

# write_act26 <path> <commit> <tree> <created-epoch> <parent> <mode>
# mode: valid | noassert | noverdict | nodigest
write_act26() {
    python3 - "$@" <<'PY'
import datetime, hashlib, json, sys
path, commit, tree, created, parent, mode = sys.argv[1:7]
stamp = datetime.datetime.fromtimestamp(int(created), datetime.timezone.utc)
record = {
    'schema': 'act26-prelanding-record/v1',
    'reviewer': 'c1-test-reviewer',
    'independence_basis': 'synthetic non-sponsor, non-Clerk reviewer',
    'phase': 'synthetic phase',
    'bill_id': 'synthetic-bill',
    'commit': commit,
    'tree': tree,
    'parent': parent,
    'main_at_verification': parent,
    'commands': [{'command': 'sh tests/run-all.sh (synthetic)', 'exit': 0}],
    'content_assertions': [{
        'claim': 'synthetic claim',
        'expected': 'the candidate contains the expected content',
        'actual': 'the candidate contains the expected content',
        'basis': 'synthetic diff',
        'method': 'inspection',
    }],
    'verdict': 'pass',
    'status': 'verified',
    'landing_authorisation': 'fast_forward_main_to_this_exact_commit_only',
    'created_at': stamp.strftime('%Y-%m-%dT%H:%M:%SZ'),
    'board_pin': {'author': 'c1-test-reviewer',
                  'message_id': 'sha256:synthetic-pin',
                  'server_timestamp': stamp.strftime('%Y-%m-%dT%H:%M:%SZ')},
}
if mode == 'noassert':
    del record['content_assertions']
if mode == 'noverdict':
    del record['verdict']
if mode == 'noreviewer':
    del record['reviewer']
if mode == 'nopin':
    del record['board_pin']
if mode == 'nocmd':
    del record['commands']
if mode == 'nobasis':
    del record['content_assertions'][0]['basis']
    del record['content_assertions'][0]['method']
if mode == 'backdated':
    record['created_at'] = stamp.strftime('%Y-%m-%dT%H:%M:%SZ')
    record['board_pin']['server_timestamp'] = '2020-01-01T00:00:00Z'
if mode != 'nodigest':
    body = {k: v for k, v in record.items() if k not in ('sha256','board_pin')}
    canonical = json.dumps(body, sort_keys=True, separators=(',', ':'),
                           ensure_ascii=True).encode('utf-8')
    digest = hashlib.sha256(canonical).hexdigest()
with open(path, 'w', encoding='utf-8') as f:
    f.write(json.dumps(record, indent=1) + '\n')
if mode != 'nodigest':
    with open(path + '.sha256', 'w', encoding='utf-8') as f:
        f.write(digest + '\n')
PY
}

# T0 base.
printf 'base\n' > "$tmp/government/base"
git -C "$tmp" add .
commit_at 1700000000 base

# C1: a valid Act 26 record must make this change compliant.
printf 'valid act26\n' > "$tmp/tests/act26-valid"
git -C "$tmp" add .
commit_at 1700000100 'change with valid act26 record'
c1=$(git -C "$tmp" rev-parse HEAD)
c1_tree=$(git -C "$tmp" rev-parse HEAD^{tree})
printf 'boundary one\n' > "$tmp/README.md"
git -C "$tmp" add .
commit_at 1700000200 'boundary after valid change'
write_act26 "$VICHE_STATE_ROOT/delivery/act26-valid.json" \
    "$c1" "$c1_tree" 1700000150 "$(git -C "$tmp" rev-parse "$c1^")" valid

# C2: a record whose tree does not match the change is not evidence.
printf 'tree mismatch\n' > "$tmp/tests/tree-mismatch"
git -C "$tmp" add .
commit_at 1700000300 'change with mismatched act26 tree'
c2=$(git -C "$tmp" rev-parse HEAD)
c2_parent=$(git -C "$tmp" rev-parse HEAD~1)
c2_wrong_tree=$(git -C "$tmp" rev-parse HEAD~1^{tree})
printf 'boundary two\n' > "$tmp/README.md"
git -C "$tmp" add .
commit_at 1700000400 'boundary after mismatched change'
write_act26 "$VICHE_STATE_ROOT/delivery/act26-tree-mismatch.json" \
    "$c2" "$c2_wrong_tree" 1700000350 "$c2_parent" valid

# A suite-status record committed after the change still cannot satisfy the
# existing Git-record ordering rule (the change is already in first-parent
# history, so the record does not precede it).
c2_tree=$(git -C "$tmp" rev-parse "$c2^{tree}")
printf '{"generated_by":"government/suite-status.sh","suite":"tests/run-all.sh","result":"green","commit":"%s","tree":"%s","runs":[{"run":1,"result":"green","exit":0,"output_sha256":"%s"}]}\n' \
    "$c2" "$c2_tree" "$run_hash" > "$tmp/records/suite-status.json"
git -C "$tmp" add .
commit_at 1700000450 'post-change git suite record'

# C3: a record created after the landing is not evidence. The landing is
# bounded above by the first-parent commit after the change.
printf 'late record\n' > "$tmp/tests/late-record"
git -C "$tmp" add .
commit_at 1700000500 'change with late act26 record'
c3=$(git -C "$tmp" rev-parse HEAD)
c3_tree=$(git -C "$tmp" rev-parse HEAD^{tree})
c3_parent=$(git -C "$tmp" rev-parse HEAD~1)
printf 'boundary three\n' > "$tmp/README.md"
git -C "$tmp" add .
commit_at 1700000600 'boundary after late change'
write_act26 "$VICHE_STATE_ROOT/delivery/act26-late.json" \
    "$c3" "$c3_tree" 1700000700 "$c3_parent" valid

# C4: records missing content_assertions, verdict or the canonical sha256 are
# not records, even when every other field matches.
printf 'missing fields\n' > "$tmp/tests/missing-fields"
git -C "$tmp" add .
commit_at 1700000700 'change with incomplete act26 records'
c4=$(git -C "$tmp" rev-parse HEAD)
c4_tree=$(git -C "$tmp" rev-parse HEAD^{tree})
c4_parent=$(git -C "$tmp" rev-parse HEAD~1)
printf 'boundary four\n' > "$tmp/README.md"
git -C "$tmp" add .
commit_at 1700000800 'boundary after incomplete change'
write_act26 "$VICHE_STATE_ROOT/delivery/act26-no-assertions.json" \
    "$c4" "$c4_tree" 1700000750 "$c4_parent" noassert
write_act26 "$VICHE_STATE_ROOT/delivery/act26-no-verdict.json" \
    "$c4" "$c4_tree" 1700000750 "$c4_parent" noverdict
write_act26 "$VICHE_STATE_ROOT/delivery/act26-no-digest.json" \
    "$c4" "$c4_tree" 1700000750 "$c4_parent" nodigest
write_act26 "$VICHE_STATE_ROOT/delivery/act26-no-reviewer.json" \
    "$c4" "$c4_tree" 1700000750 "$c4_parent" noreviewer
write_act26 "$VICHE_STATE_ROOT/delivery/act26-no-pin.json" \
    "$c4" "$c4_tree" 1700000750 "$c4_parent" nopin
write_act26 "$VICHE_STATE_ROOT/delivery/act26-no-commands.json" \
    "$c4" "$c4_tree" 1700000750 "$c4_parent" nocmd
write_act26 "$VICHE_STATE_ROOT/delivery/act26-no-basis.json" \
    "$c4" "$c4_tree" 1700000750 "$c4_parent" nobasis
write_act26 "$VICHE_STATE_ROOT/delivery/act26-backdated.json" \
    "$c4" "$c4_tree" 1700000750 "$c4_parent" backdated
wrong_parent=$(git -C "$tmp" rev-parse "$c4_parent^")
write_act26 "$VICHE_STATE_ROOT/delivery/act26-wrong-parent.json" \
    "$c4" "$c4_tree" 1700000750 "$wrong_parent" valid

# C5: the existing reviewed-merge receipt route must remain a positive control.
printf 'receipt change\n' > "$tmp/tests/receipt-change"
git -C "$tmp" add .
commit_at 1700000900 'change with pre-push receipt'
c5=$(git -C "$tmp" rev-parse HEAD)
c5_tree=$(git -C "$tmp" rev-parse HEAD^{tree})
printf '{"generated_by":"government/suite-status.sh","suite":"tests/run-all.sh","result":"green","commit":"%s","tree":"%s","recorded_at":1000,"runs":[{"run":1,"result":"green","exit":0,"output_sha256":"%s"}]}\n' \
    "$c5" "$c5_tree" "$run_hash" > "$VICHE_STATE_ROOT/delivery/verified-$c5.json"
receipt_digest=$(sha256sum "$VICHE_STATE_ROOT/delivery/verified-$c5.json" | cut -d ' ' -f1)
printf '{"generated_by":"government/reviewed-merge.sh","commit":"%s","published_at_ns":1001000000000,"receipt_sha256":"%s"}\n' \
    "$c5" "$receipt_digest" > "$VICHE_STATE_ROOT/delivery/published-$c5.json"

# The authoritative post-landing Git copy must bind to the independently
# authored state receipt; test invalid receipts with matching copies too.
mkdir -p "$tmp/records/investigations"
cp "$VICHE_STATE_ROOT"/delivery/*.json "$tmp/records/investigations/"
for f in "$VICHE_STATE_ROOT"/delivery/*.json.sha256; do
    [ -e "$f" ] || continue
    cp "$f" "$tmp/records/investigations/"
done
git -C "$tmp" add records/investigations
commit_at 1700000950 'postlanding evidence archive'

out=$(/bin/sh "$root/government/suite-compliance-check.sh" "$tmp")

# (i) valid canonical Act 26 record: compliant, with the record file as source.
printf '%s' "$out" | python3 -c '
import json, sys
x = json.load(sys.stdin)
row = next(r for r in x["per_change"] if r["commit"] == sys.argv[1])
assert row["status"] == "compliant", row
assert row["source"] == "act26-valid.json", row
assert "act26-prelanding-record" in row["source_labels"], row
assert "act26-prelanding-record" in row["reason"], row
' "$c1"

# (ii) tree mismatch: unreadable, even though commit/parent/digest are valid.
printf '%s' "$out" | python3 -c '
import json, sys
x = json.load(sys.stdin)
row = next(r for r in x["per_change"] if r["commit"] == sys.argv[1])
assert row["status"] == "unreadable", row
' "$c2"

# (iii) record created after the landing: unreadable.
printf '%s' "$out" | python3 -c '
import json, sys
x = json.load(sys.stdin)
row = next(r for r in x["per_change"] if r["commit"] == sys.argv[1])
assert row["status"] == "unreadable", row
' "$c3"

# (iv) missing content_assertions / verdict / sha256: unreadable.
printf '%s' "$out" | python3 -c '
import json, sys
x = json.load(sys.stdin)
row = next(r for r in x["per_change"] if r["commit"] == sys.argv[1])
assert row["status"] == "unreadable", row
' "$c4"

# (v) existing receipt path still yields a positive result.
printf '%s' "$out" | python3 -c '
import json, sys
x = json.load(sys.stdin)
row = next(r for r in x["per_change"] if r["commit"] == sys.argv[1])
assert row["status"] == "compliant", row
assert row["status"] == "compliant", row
assert "pre-push-receipt" in row["reason"], row
' "$c5"

# No synthetic violation or red episode exists in this fixture.
printf '%s' "$out" | python3 -c '
import json, sys
x = json.load(sys.stdin)
assert x["violations"] == 0, x
assert x["main_red_episodes"] == 0, x
assert x["compliant"] == 2, x
'

# Retire immutable Git copies into an exact history index. The independent
# prelanding state receipt must still match, and missing state is not a pass.
python3 - "$tmp" <<'PYARCHIVE'
from pathlib import Path
import hashlib,subprocess,sys
town=Path(sys.argv[1])
anchor=subprocess.check_output(["git","-C",str(town),"rev-parse","HEAD"],text=True).strip()
rows=["path\tcommit\tsha256\tbytes\tcategory\ttitle"]
for p in sorted((town/"records/investigations").glob("act26-*")):
 raw=p.read_bytes()
 rows.append("\t".join([str(p.relative_to(town)),anchor,hashlib.sha256(raw).hexdigest(),str(len(raw)),"fixture historical receipt",p.name]))
 p.unlink()
(town/"records/history.tsv").write_text("\n".join(rows)+"\n")
PYARCHIVE
git -C "$tmp" add records
commit_at 1700001000 'retire exact immutable receipt copies'
out=$(/bin/sh "$root/government/suite-compliance-check.sh" "$tmp")
printf '%s' "$out" | python3 -c '
import json,sys
x=json.load(sys.stdin)
assert x["compliant"]==2,x
assert next(r for r in x["per_change"] if r["commit"]==sys.argv[1])["source"]=="act26-valid.json"
' "$c1"
# Uncommitted catalog edits cannot invalidate or authorize historical records.
printf '\n' >> "$tmp/records/history.tsv"
out=$(/bin/sh "$root/government/suite-compliance-check.sh" "$tmp")
printf '%s' "$out" | python3 -c 'import json,sys;assert json.load(sys.stdin)["compliant"]==2'
# An exact Git copy alone is insufficient evidence of an independent receipt.
rm "$VICHE_STATE_ROOT/delivery/act26-valid.json"
out=$(/bin/sh "$root/government/suite-compliance-check.sh" "$tmp")
printf '%s' "$out" | python3 -c '
import json,sys
x=json.load(sys.stdin)
assert next(r for r in x["per_change"] if r["commit"]==sys.argv[1])["status"]=="unreadable",x
' "$c1"
echo 'suite-compliance-act26-record-smoke: passed (valid Act 26 record compliant with source; tree mismatch, late/backdated record, missing required fields, missing pin/commands/basis and wrong parent unreadable; receipt control green)'
    )
    ;;

  suite-status-smoke.sh)
    shift
    (
#!/bin/sh
# Act 21 exact-revision verifier: hermetic POSIX smoke test.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
town=$scratch/town
mkdir -p "$town/government" "$town/records" "$town/tests"
cp "$repo/government/suite-status.sh" "$town/government/"
git -C "$town" init -q -b main
git -C "$town" config user.email fixture@example.invalid
git -C "$town" config user.name Fixture
git -C "$town" config commit.gpgsign false

cat > "$town/tests/green.sh" <<'EOF'
#!/bin/sh
exit 0
EOF
cat > "$town/tests/isolation.sh" <<'EOF'
#!/bin/sh
set -eu
[ "$HOME" != "$ORIGINAL_HOME" ]
[ "$VICHE_TOWN_ROOT" = "$(pwd -P)" ]
[ -z "${VICHE_BUDGET_STATE:-}" ]
[ "$XDG_CONFIG_HOME" != "$ORIGINAL_HOME/config" ]
[ "$VICHE_STATE_ROOT" != "$ORIGINAL_HOME/state" ]
[ "$PNP_STATE_ROOT" = "$VICHE_STATE_ROOT/pnp" ]
[ -d "$PNP_STATE_ROOT" ]
[ "$PNP_STATE_ROOT" != "$ORIGINAL_HOME/pnp" ]
[ -z "${ANTONINA_HOST_XDG_CONFIG_HOME:-}" ]
[ -z "${VICHE_ANTONINA_CONFIG:-}" ]
[ "$JANITOR_ROOTS" = "$VICHE_STATE_ROOT $VICHE_SEATS_ROOT $HOME" ]
[ "$JANITOR_FILE_ROOTS" = "$JANITOR_ROOTS" ]
[ "$JANITOR_SCRATCH_DIR" = "$(dirname "$HOME")" ]
! antonina agent status --id dummy
! opencode models
EOF
cat > "$town/tests/red.sh" <<'EOF'
#!/bin/sh
echo boom
exit 1
EOF
cat > "$town/tests/flaky.sh" <<'EOF'
#!/bin/sh
n=$(cat "$SUITE_STATUS_SMOKE_COUNTER" 2>/dev/null || echo 0)
n=$((n + 1))
printf '%s\n' "$n" > "$SUITE_STATUS_SMOKE_COUNTER"
[ "$n" -ge 2 ]
EOF
SUITE_STATUS_SMOKE_COUNTER=$scratch/flaky.count
export SUITE_STATUS_SMOKE_COUNTER
git -C "$town" add -A
git -C "$town" commit -qm 'committed gate and fixtures'

run() {
  VICHE_TOWN_ROOT=$town /bin/sh "$town/government/suite-status.sh" "$@"
}
check_result() {
  jq -e --arg expected "$1" '.result == $expected' "$town/records/suite-status.json" >/dev/null
}

export ORIGINAL_HOME="$HOME"
ANTONINA_HOST_XDG_CONFIG_HOME="$HOME/config" VICHE_ANTONINA_CONFIG="$HOME/config/antonina.json" \
  VICHE_STATE_ROOT="$HOME/state" PNP_STATE_ROOT="$HOME/pnp" VICHE_BUDGET_STATE="$HOME/budget" run --suite tests/isolation.sh >/dev/null
check_result green
run --suite tests/green.sh >/dev/null
check_result green
jq -e --arg commit "$(git -C "$town" rev-parse HEAD)" \
  --arg tree "$(git -C "$town" rev-parse HEAD^{tree})" \
  '.commit==$commit and .tree==$tree' "$town/records/suite-status.json" >/dev/null

if run --suite tests/red.sh >/dev/null 2>&1; then
  echo "FAIL: committed red suite must block" >&2; exit 1
fi
check_result red
jq -e '.incident == true and (.runs|length)==2' "$town/records/suite-status.json" >/dev/null

run --suite tests/flaky.sh >/dev/null
check_result green
jq -e '.runs|map(.result)==["red","green"]' "$town/records/suite-status.json" >/dev/null

run --suite tests/green.sh --ci red >/dev/null
jq -e '.ci_reconciliation=="disagree" and .incident==true' "$town/records/suite-status.json" >/dev/null

# Important regression: HEAD vs --commit vs dirty worktree must never mix.
printf '#!/bin/sh\nexit 0\n' > "$town/tests/probe.sh"
git -C "$town" add tests/probe.sh
git -C "$town" commit -qm 'green revision'
good=$(git -C "$town" rev-parse HEAD)
printf '#!/bin/sh\necho intentional-failure; exit 1\n' > "$town/tests/probe.sh"
git -C "$town" add tests/probe.sh
git -C "$town" commit -qm 'red revision'
bad=$(git -C "$town" rev-parse HEAD)

# Deliberately fool the old implementation: current working file green,
# specified revision red. The updated verifier must report the red commit.
printf '#!/bin/sh\nexit 0\n' > "$town/tests/probe.sh"
if run --suite tests/probe.sh --commit "$bad" >/dev/null 2>&1; then
  echo "FAIL: dirty current checkout masqueraded as red commit" >&2; exit 1
fi
check_result red
jq -e --arg sha "$bad" --arg tree "$(git -C "$town" rev-parse "$bad^{tree}")" \
  '.commit==$sha and .tree==$tree' "$town/records/suite-status.json" >/dev/null

# Conversely, verifying an older green commit remains green despite HEAD red.
run --suite tests/probe.sh --commit "$good" >/dev/null
check_result green
jq -e --arg sha "$good" '.commit==$sha' "$town/records/suite-status.json" >/dev/null

# Invalid suites and suites absent at the target revision must fail closed.
if run --suite tests/../government/suite-status.sh >/dev/null 2>&1; then
  echo "FAIL: accepted traversal" >&2; exit 1
fi
if run --suite tests/probe.sh --commit HEAD~2 >/dev/null 2>&1; then
  echo "FAIL: accepted test absent from verified commit" >&2; exit 1
fi

test "$(git -C "$town" worktree list --porcelain | grep -c '^worktree ')" -eq 1
test "$(git -C "$town" status --porcelain -- tests/probe.sh)" = ' M tests/probe.sh'
echo 'Exact-commit quality-gate, flaky-red and isolation smoke passed'
    )
    ;;
  suite-compliance-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
root=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
git -C "$tmp" init -q -b main
git -C "$tmp" config user.name test
git -C "$tmp" config user.email test@example.invalid
mkdir -p "$tmp/government" "$tmp/tests" "$tmp/records"
run_hash=$(printf 'fixture output\n' | sha256sum | cut -d ' ' -f1)
export VICHE_STATE_ROOT=$tmp/state
mkdir -p "$VICHE_STATE_ROOT/delivery"
write_publication() {
    commit=$1 published_at=$2 receipt=$3
    digest=$(sha256sum "$receipt" | cut -d ' ' -f1)
    published_at_ns=$((published_at * 1000000000))
    printf '{"generated_by":"government/reviewed-merge.sh","commit":"%s","published_at_ns":%s,"receipt_sha256":"%s"}\n' \
        "$commit" "$published_at_ns" "$digest" > "$VICHE_STATE_ROOT/delivery/published-$commit.json"
}
printf 'fixture\n' > "$tmp/government/base"
git -C "$tmp" add . && git -C "$tmp" commit -qm base
base=$(git -C "$tmp" rev-parse HEAD)
# Record a green verification of main, then introduce a change. The record
# precedes the change but its tree necessarily differs from the resulting tree.
main_base=$(git -C "$tmp" rev-parse HEAD)
base_tree=$(git -C "$tmp" rev-parse HEAD^{tree})
printf '{"generated_by":"government/suite-status.sh","suite":"tests/run-all.sh","result":"green","commit":"%s","tree":"%s","runs":[{"run":1,"result":"green","exit":0,"output_sha256":"%s"}]}\n' "$main_base" "$base_tree" "$run_hash" > "$tmp/records/suite-status.json"
git -C "$tmp" add . && git -C "$tmp" commit -qm green-record
# Construct a realistic merge commit: the receipt must name the final merged
# commit/tree, not merely its feature-branch parent.
git -C "$tmp" checkout -qb code-change HEAD
printf 'changed\n' > "$tmp/government/base"
git -C "$tmp" add . && git -C "$tmp" commit -qm candidate
git -C "$tmp" checkout -qb merge-candidate main
git -C "$tmp" merge --no-ff -q -m 'merge candidate' code-change
green_change=$(git -C "$tmp" rev-parse HEAD)
green_tree=$(git -C "$tmp" rev-parse HEAD^{tree})
printf '{"generated_by":"government/suite-status.sh","suite":"tests/records-smoke.sh","result":"green","commit":"%s","tree":"%s","recorded_at":1000,"runs":[{"run":1,"result":"green","exit":0,"output_sha256":"%s"}]}\n' \
    "$green_change" "$green_tree" "$run_hash" > "$VICHE_STATE_ROOT/delivery/verified-wrong-suite.json"
git -C "$tmp" checkout -q main
git -C "$tmp" merge --ff-only -q merge-candidate
# A green record for the wrong suite does not satisfy the code-change gate.
out=$(/bin/sh "$root/government/suite-compliance-check.sh" "$tmp")
printf '%s' "$out" | python3 -c 'import json,sys;x=json.load(sys.stdin); assert x["compliant"]==0; assert x["unreadable"]>0'
# Matching identity fields without a generated successful run are not evidence.
printf '{"generated_by":"government/suite-status.sh","suite":"tests/run-all.sh","result":"green","commit":"%s","tree":"%s","recorded_at":1000,"runs":[{"run":1,"result":"green","exit":0,"output_sha256":"%s"},{"run":2,"result":"red","exit":1,"output_sha256":"%s"}]}\n' \
    "$green_change" "$green_tree" "$run_hash" "$run_hash" > "$VICHE_STATE_ROOT/delivery/verified-malformed.json"
out=$(/bin/sh "$root/government/suite-compliance-check.sh" "$tmp")
printf '%s' "$out" | python3 -c 'import json,sys;x=json.load(sys.stdin); assert x["compliant"]==0; assert x["unreadable"]>0'
# JSON booleans are not valid integer run IDs/exits in suite-status evidence.
printf '{"generated_by":"government/suite-status.sh","suite":"tests/run-all.sh","result":"green","commit":"%s","tree":"%s","recorded_at":1000,"runs":[{"run":true,"result":"green","exit":false,"output_sha256":"%s"}]}\n' \
    "$green_change" "$green_tree" "$run_hash" > "$VICHE_STATE_ROOT/delivery/verified-bool.json"
out=$(/bin/sh "$root/government/suite-compliance-check.sh" "$tmp")
printf '%s' "$out" | python3 -c 'import json,sys;x=json.load(sys.stdin); assert x["compliant"]==0; assert x["unreadable"]>0'
printf '{"generated_by":"government/suite-status.sh","suite":"tests/run-all.sh","result":"green","commit":"%s","tree":"%s","recorded_at":1000,"runs":[{"run":1,"result":"green","exit":0,"output_sha256":"%s"}]}\n' \
    "$green_change" "$green_tree" "$run_hash" > "$VICHE_STATE_ROOT/delivery/verified-$green_change.json"
write_publication "$green_change" 1001 "$VICHE_STATE_ROOT/delivery/verified-$green_change.json"
out=$(/bin/sh "$root/government/suite-compliance-check.sh" "$tmp")
printf '%s' "$out" | python3 -c 'import json,sys;x=json.load(sys.stdin); assert x["compliant"]==1'
# A main change with no matching prior verification is unreadable.
printf 'unverified\n' > "$tmp/tests/unverified"
git -C "$tmp" add . && git -C "$tmp" commit -qm unverified-change
unverified_commit=$(git -C "$tmp" rev-parse HEAD)
unverified_tree=$(git -C "$tmp" rev-parse HEAD^{tree})
# A receipt timestamp after its publication event is not pre-change evidence.
printf '{"generated_by":"government/suite-status.sh","suite":"tests/run-all.sh","result":"green","commit":"%s","tree":"%s","recorded_at":true,"runs":[{"run":1,"result":"green","exit":0,"output_sha256":"%s"}]}\n' \
    "$unverified_commit" "$unverified_tree" "$run_hash" > "$VICHE_STATE_ROOT/delivery/verified-$unverified_commit.json"
write_publication "$unverified_commit" 1001 "$VICHE_STATE_ROOT/delivery/verified-$unverified_commit.json"
out=$(/bin/sh "$root/government/suite-compliance-check.sh" "$tmp")
printf '%s' "$out" | python3 -c 'import json,sys;x=json.load(sys.stdin); row=next(r for r in x["per_change"] if r["commit"]==sys.argv[1]); assert row["status"]=="unreadable",row' "$unverified_commit"
# Even an integer timestamp fails if it is later than the publication event.
printf '{"generated_by":"government/suite-status.sh","suite":"tests/run-all.sh","result":"green","commit":"%s","tree":"%s","recorded_at":2000,"runs":[{"run":1,"result":"green","exit":0,"output_sha256":"%s"}]}\n' \
    "$unverified_commit" "$unverified_tree" "$run_hash" > "$VICHE_STATE_ROOT/delivery/verified-$unverified_commit.json"
write_publication "$unverified_commit" 1001 "$VICHE_STATE_ROOT/delivery/verified-$unverified_commit.json"
out=$(/bin/sh "$root/government/suite-compliance-check.sh" "$tmp")
printf '%s' "$out" | python3 -c 'import json,sys;x=json.load(sys.stdin); row=next(r for r in x["per_change"] if r["commit"]==sys.argv[1]); assert row["status"]=="unreadable",row' "$unverified_commit"
# A red pre-push verification on the exact merge commit is a genuine violation.
git -C "$tmp" checkout -qb red-code HEAD
printf 'red\n' > "$tmp/tests/red"
git -C "$tmp" add . && git -C "$tmp" commit -qm red-change
git -C "$tmp" checkout -qb red-merge main
git -C "$tmp" merge --no-ff -q -m 'merge red candidate' red-code
red_commit=$(git -C "$tmp" rev-parse HEAD)
red_tree=$(git -C "$tmp" rev-parse HEAD^{tree})
printf '{"generated_by":"government/suite-status.sh","suite":"tests/run-all.sh","result":"red","commit":"%s","tree":"%s","recorded_at":1001,"runs":[{"run":1,"result":"red","exit":1,"output_sha256":"%s"},{"run":2,"result":"red","exit":1,"output_sha256":"%s"},{"run":3,"result":"green","exit":0,"output_sha256":"%s"}]}\n' \
    "$red_commit" "$red_tree" "$run_hash" "$run_hash" "$run_hash" > "$VICHE_STATE_ROOT/delivery/verified-malformed-red.json"
git -C "$tmp" checkout -q main
git -C "$tmp" merge --ff-only -q red-merge
# A red/red/green sequence is neither a valid flaky-red resolution nor a
# red-main receipt, and cannot create a violation.
out=$(/bin/sh "$root/government/suite-compliance-check.sh" "$tmp")
printf '%s' "$out" | python3 -c 'import json,sys;x=json.load(sys.stdin); assert x["violations"]==0; assert x["main_red_episodes"]==0'
printf '{"generated_by":"government/suite-status.sh","suite":"tests/run-all.sh","result":"red","commit":"%s","tree":"%s","recorded_at":1002,"runs":[{"run":1,"result":"red","exit":1,"output_sha256":"%s"},{"run":2,"result":"red","exit":1,"output_sha256":"%s"}]}\n' \
    "$red_commit" "$red_tree" "$run_hash" "$run_hash" > "$VICHE_STATE_ROOT/delivery/verified-red-$red_commit.json"
write_publication "$red_commit" 1003 "$VICHE_STATE_ROOT/delivery/verified-red-$red_commit.json"
printf '{"generated_by":"government/suite-status.sh","suite":"tests/run-all.sh","result":"red","commit":"%s","tree":"%s","runs":[{"run":1,"result":"red","exit":1,"output_sha256":"%s"},{"run":2,"result":"red","exit":1,"output_sha256":"%s"}]}\n' \
    "$red_commit" "$red_tree" "$run_hash" "$run_hash" > "$tmp/records/suite-status.json"
git -C "$tmp" add . && git -C "$tmp" commit -qm red-record
out=$(/bin/sh "$root/government/suite-compliance-check.sh" "$tmp")
printf '%s' "$out" | python3 -c 'import json,sys;x=json.load(sys.stdin); assert x["status"]=="measured"; assert x["compliant"]==1; assert x["unreadable"]>0; assert x["main_red_episodes"]==1; assert x["violations"]==1'
echo 'suite-compliance-smoke: passed (pre-push chronology required; boolean/late/missing unreadable; red violation)'
    )
    ;;
# Former suite: tests/cases-operations.sh


  act19-office-continuity-smoke.sh)
    shift
    (
#!/bin/sh
# Act19 integration: actually exercise appointments, distinct invocation
# identities, fractional finished timestamps and legal reset/cooldown.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
/bin/sh "$repo/tests/cases-governance.sh" appointment-recovery-integration-smoke.sh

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
cp "$repo/government/INSTITUTIONAL-MANUAL.md" "$repo/government/history.py" "$d2/town/government/"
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
dash "$repo/tests/cases-governance.sh" --appointment-stub > "$d2/town/government/appointments.sh"
chmod +x "$d2/town/government/appointments.sh"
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
python3 "$repo/government/measurements.py" judiciary >/dev/null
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

DIGEST_PATH="$repo/government/founder-incidents.py" python3 "$d/check.py"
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

PATH="$d/bin:$PATH" DIGEST_PATH="$repo/government/founder-incidents.py" \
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
cp "$repo/government/obligation-expiry.py" "$repo/government/founder-incidents.py" "$d/town/government/"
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
python3 "$d/town/government/founder-incidents.py" digest > "$d/out"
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
BOARD_DOWN=yes python3 "$d/town/government/founder-incidents.py" digest > "$d/out2"
test "$(wc -l < "$d/out2")" -eq 10
grep -Fq 'Shipped (elsewhere): unavailable' "$d/out2"
# Every model cooling is something only the Founder can fix.
printf '{"model":"p/beam","reason":"quota_exhausted","until":%s}\n' "$((now + 7200))" > "$d/xdg-state/antonina/model-cooldowns/p@beam.json"
python3 "$d/town/government/founder-incidents.py" digest | grep -Fq 'every configured model is rate-limited or out of quota'
# The knowledge offices launch only from their own free-only allowlist. When
# every entry there is cooling, the digest must say so even though the global
# ladder still has a usable route; otherwise a repeated identical refusal never
# changes an input and stays invisible for days.
mkdir -p "$d/state/knowledge/free-allowlist/antonina"
printf '{"models":[{"model":"p/luna"},{"model":"p/beam"}]}\n' > "$d/state/knowledge/free-allowlist/antonina/config.json"
python3 "$d/town/government/founder-incidents.py" digest > "$d/out3"
grep -Fq 'knowledge offices blocked: all 2 free-only models cooling' "$d/out3"
grep -Fq 'knowledge free-only 0/2 usable' "$d/out3"
rm -f "$d/xdg-state/antonina/model-cooldowns/p@beam.json"
python3 "$d/town/government/founder-incidents.py" digest > "$d/out4"
if grep -Fq 'knowledge offices blocked' "$d/out4"; then
  echo 'a partially usable knowledge allowlist must not be reported as fully blocked' >&2; exit 1
fi
# Posting: not before the configured hour, then once per UTC day.
noon=$(( (now / 86400) * 86400 + 16 * 3600 ))
VICHE_DIGEST_HOUR=17 python3 "$d/town/government/founder-incidents.py" digest --post --now "$noon" >/dev/null
test ! -e "$d/comments"
VICHE_DIGEST_HOUR=15 python3 "$d/town/government/founder-incidents.py" digest --post --now "$noon" >/dev/null
test "$(grep -c 'board comment --id 302 --author Viche daily digest' "$d/comments")" -eq 1
test -s "$d/state/digest/$(date -u -d "@$noon" +%F).md"
VICHE_DIGEST_HOUR=15 python3 "$d/town/government/founder-incidents.py" digest --post --now "$((noon + 600))" >/dev/null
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
cp "$repo/government/INSTITUTIONAL-MANUAL.md" "$repo/government/history.py" "$scratch/town/government/"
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
dash "$repo/tests/cases-governance.sh" --appointment-stub > "$scratch/town/government/appointments.sh"
chmod +x "$scratch/town/government/appointments.sh"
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
cp "$repo/government/INSTITUTIONAL-MANUAL.md" "$repo/government/history.py" "$scratch/town/government/"
cp "$repo/government/git-workflow.py" "$scratch/town/government/git-workflow.py"
dash "$repo/tests/cases-governance.sh" --appointment-stub > "$scratch/town/government/appointments.sh"
chmod +x "$scratch/town/government/appointments.sh"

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
/bin/sh "$repo/tests/cases-governance.sh" appointment-recovery-integration-smoke.sh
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
python3 -c "compile(open('$root/government/economy.py').read(), 'economy.py', 'exec')"

# Load-aware inventory budget: scales with load, hard ceiling, other modes fixed.
python3 - "$root/government/economy.py" <<'PY'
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

# Bounded maintenance window: a mutating pass waits for a live lock to be
# released instead of returning busy after a few seconds, records the wait,
# and gives up at the configured bound without disturbing the live owner.
printf 'lock_wait_seconds=4\n' >> "$d/town/government/janitor.conf"
mkdir -p "$d/state/janitor/lock"
printf '%s\n' "$$" > "$d/state/janitor/lock/pid"
( sleep 2; rm -rf "$d/state/janitor/lock" ) &
releaser=$!
start=$(date +%s)
VICHE_TOWN_ROOT="$d/town" VICHE_STATE_ROOT="$d/state" VICHE_SEATS_ROOT="$d/seats" \
    /bin/sh "$d/town/government/janitor.sh" classify >/dev/null 2>&1
elapsed=$(( $(date +%s) - start ))
wait "$releaser" 2>/dev/null || :
[ "$elapsed" -ge 2 ] || { echo "bounded wait returned too early: ${elapsed}s" >&2; exit 1; }
grep -q 'lock-wait acquired waited_s=' "$d/state/janitor/actions.log"
[ ! -d "$d/state/janitor/lock" ] || { echo 'bounded wait did not release its lock' >&2; exit 1; }

# Timeout path: a live owner is never displaced; the pass returns within the
# bound and records the timeout.
printf 'lock_wait_seconds=2\n' >> "$d/town/government/janitor.conf"
mkdir -p "$d/state/janitor/lock"
printf '%s\n' "$$" > "$d/state/janitor/lock/pid"
start=$(date +%s)
VICHE_TOWN_ROOT="$d/town" VICHE_STATE_ROOT="$d/state" VICHE_SEATS_ROOT="$d/seats" \
    /bin/sh "$d/town/government/janitor.sh" classify >/dev/null 2>&1
elapsed=$(( $(date +%s) - start ))
[ "$elapsed" -lt 10 ] || { echo "bounded wait overran: ${elapsed}s" >&2; exit 1; }
grep -q 'lock-wait timeout waited_s=' "$d/state/janitor/actions.log"
[ -d "$d/state/janitor/lock" ] && [ "$(cat "$d/state/janitor/lock/pid")" = "$$" ] \
    || { echo 'live lock was disturbed' >&2; exit 1; }
rm -rf "$d/state/janitor/lock"

# Unremovable stale lock: a dead owner whose lock directory cannot be removed
# (read-only directory here; other owner/erroring fs/immutable entry in
# production) must fail closed with a precise diagnostic instead of logging
# false removals forever. The outer timeout turns the pre-fix unbounded loop
# into a deterministic failure (rc=124) rather than a hung suite.
if [ "$(id -u)" -eq 0 ]; then
    echo 'janitor inventory recovery smoke: unremovable-lock case skipped as root'
else
    printf 'lock_wait_seconds=4\n' >> "$d/town/government/janitor.conf"
    rm -rf "$d/state/janitor/lock"
    mkdir -p "$d/state/janitor/lock"
    /bin/sh -c 'exit 0' &
    unremovable_dead=$!
    wait "$unremovable_dead" 2>/dev/null || :
    printf '%s\n' "$unremovable_dead" > "$d/state/janitor/lock/pid"
    chmod 500 "$d/state/janitor/lock"
    log_start=$(wc -l < "$d/state/janitor/actions.log" 2>/dev/null || printf '0')
    start=$(date +%s)
    rc=0
    timeout 15 env VICHE_TOWN_ROOT="$d/town" VICHE_STATE_ROOT="$d/state" VICHE_SEATS_ROOT="$d/seats" \
        /bin/sh "$d/town/government/janitor.sh" classify >/dev/null 2>&1 || rc=$?
    elapsed=$(( $(date +%s) - start ))
    chmod 700 "$d/state/janitor/lock"
    [ "$rc" -ne 124 ] || { echo 'unremovable stale lock looped past the bound' >&2; exit 1; }
    [ "$elapsed" -lt 15 ] || { echo "unremovable stale lock overran: ${elapsed}s" >&2; exit 1; }
    new_log=$(tail -n +"$((log_start + 1))" "$d/state/janitor/actions.log")
    printf '%s\n' "$new_log" | grep -q 'lock-stale unremovable dead_owner_pid=' \
        || { echo 'missing unremovable-lock diagnostic' >&2; exit 1; }
    if printf '%s\n' "$new_log" | grep -q 'lock-stale removed'; then
        echo 'unremovable stale lock was falsely logged as removed' >&2
        exit 1
    fi
    [ "$(printf '%s\n' "$new_log" | grep -c 'lock-stale unremovable')" -eq 1 ] \
        || { echo 'unremovable stale lock was retried instead of failing closed' >&2; exit 1; }
    [ -d "$d/state/janitor/lock" ] \
        && [ "$(cat "$d/state/janitor/lock/pid")" = "$unremovable_dead" ] \
        || { echo 'unremovable stale lock changed unexpectedly' >&2; exit 1; }
    rm -rf "$d/state/janitor/lock"
fi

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
cp "$repo/government/executive-cycle.sh" "$d/town/government/executive-cycle.sh"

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
    /bin/sh "$d/town/government/executive-cycle.sh" missions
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
    /bin/sh "$d/town/government/executive-cycle.sh" missions executive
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
watch() { VICHE_MODEL_WATCH_NOW=$now python3 "$repo/government/measurements.py" model-outage 2>> "$d/log"; }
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
python3 tests/test_knowledge.py PostGuardTest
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
cp "$project/government/post.py" "$tmp/town/government/"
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
              innovation-centre-cycle.sh \
              recovery-steward-service.sh; do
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
python3 tests/test_knowledge.py PostTest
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
cp "$repo/government/INSTITUTIONAL-MANUAL.md" "$d/town/government/"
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
cp "$repo/government/INSTITUTIONAL-MANUAL.md" "$repo/government/history.py" "$d/town/government/"
cp "$repo/government/git-workflow.py" "$d/town/government/git-workflow.py"
cp "$repo/government/office-continuity.sh" "$d/town/government/office-continuity.sh"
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
sh "$repo/government/recovery-steward-service.sh" --once
test "$(cat "$d/mock/registry")" = new-agent
test "$(wc -l < "$d/mock/replacements")" -eq 1
grep -Fq 'Fresh recovery investigator' "$d/mock/replacements"
grep -Fq 'general-purpose' "$d/mock/runs"
grep -Fq 'test-authoritative-charter' "$d/mock/runs"
test -d "$d/seats/branches/recovery-steward"
sh "$repo/government/recovery-steward-service.sh" --once
test "$(wc -l < "$d/mock/replacements")" -eq 1
test "$(grep -cx 'agent' "$d/mock/runs")" -eq 1
# After an ordinary dispatch, an unsafe-hold triggers this SAME capable
# investigator at its existing incident cadence, but never renews the held
# appointment, clears the evidence, or duplicates a recent dispatch.
mkdir -p "$d/state/liveness/unsafe-holds"
printf 'innovation-centre\tstopped-id\tunknown-intent\n' > "$d/state/liveness/unsafe-holds/innovation-centre"
now=$(date +%s)
printf '%s\n' "$((now - 601))" > "$d/state/recovery-steward/last-dispatch"
sh "$repo/government/recovery-steward-service.sh" --once
test "$(grep -cx 'agent' "$d/mock/runs")" -eq 2
test -s "$d/state/liveness/unsafe-holds/innovation-centre"
grep -Fq 'Unsafe appointment holds (O1 standing investigation duty)' "$d/mock/runs"
sh "$repo/government/recovery-steward-service.sh" --once
test "$(grep -cx 'agent' "$d/mock/runs")" -eq 2
test "$(wc -l < "$d/mock/replacements")" -eq 1
# An empty hold is not an incident and does not accelerate the schedule.
: > "$d/state/liveness/unsafe-holds/innovation-centre"
printf '%s\n' "$((now - 601))" > "$d/state/recovery-steward/last-dispatch"
sh "$repo/government/recovery-steward-service.sh" --once
test "$(grep -cx 'agent' "$d/mock/runs")" -eq 2
# Finished healthy session gets the next independent recovery cycle without
# replacing the appointment or replaying a prior invocation.
rm "$d/state/recovery-steward/last-dispatch"
sh "$repo/government/recovery-steward-service.sh" --once
test "$(wc -l < "$d/mock/replacements")" -eq 1
test "$(grep -cx 'agent' "$d/mock/runs")" -eq 3
# Explicit or ambiguous human stops must never be auto-renewed, even for
# the Recovery Steward itself. The existing investigator cannot replay itself.
printf 'old-agent\n' > "$d/mock/registry"
printf '{"state":"stopped","intent":"stop","alive":false,"active_runner":false,"invocation_id":"human-stop"}\n' > "$d/mock/terminal-status"
if sh "$repo/government/recovery-steward-service.sh" --once >/dev/null 2>&1; then
    echo 'Intentional stop was automatically renewed' >&2
    exit 1
fi
test "$(cat "$d/mock/registry")" = old-agent
test "$(wc -l < "$d/mock/replacements")" -eq 1
grep -Fq 'human-stop' "$d/state/liveness/unsafe-holds/recovery-steward"
printf '{"state":"killed","intent":null,"alive":false,"active_runner":false,"invocation_id":"unexplained-kill"}\n' > "$d/mock/terminal-status"
if sh "$repo/government/recovery-steward-service.sh" --once >/dev/null 2>&1; then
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

# 11b. Quarantine is compiled-only too: stage .lake/build reversibly while
#      preserving .lake/packages for every worktree that shares it by symlink.
qd=$d/qwork
qorigin=$d/qorigin.git
git init -q --bare "$qorigin"
git init -q "$qd"
git -C "$qd" config user.email t@t
git -C "$qd" config user.name t
printf '.lake/\n' > "$qd/.gitignore"
printf 'q\n' > "$qd/q"
git -C "$qd" add .gitignore q
git -C "$qd" commit -qm init
git -C "$qd" remote add origin "$qorigin"
git -C "$qd" push -q -u origin HEAD
mkdir -p "$qd/.lake/build" "$qd/.lake/packages"
printf 'olean\n' > "$qd/.lake/build/olean"
printf 'shared dependency\n' > "$qd/.lake/packages/dep"
touch -d '40 days ago' "$qd/.lake/build" "$qd/.lake/packages" "$qd/.lake"
qmtime=$(stat -c %Y "$qd/.lake")
{
    printf 'ts\thost\tpath\tsize_kb\tmtime\tage_days\tis_git\tuncommitted\tunpushed\tclass\n'
    printf '2026-01-01T00:00:00Z\t%s\t%s\t2097152\t%s\t40\t0\t0\t0\tquarantine-candidate\n' "$host" "$qd/.lake" "$qmtime"
} > "$state/janitor/inventory.tsv"
/bin/sh "$town/government/janitor.sh" quarantine
[ ! -d "$qd/.lake/build" ] || { echo "quarantine did not stage compiled output"; exit 1; }
[ -f "$qd/.lake/packages/dep" ] || { echo "quarantine moved shared package store"; exit 1; }
grep -q "action=quarantine src=$qd/.lake/build" "$state/janitor/actions.log" || { echo "quarantine row is not compiled-only"; exit 1; }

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
mkdir -p "$ibox/parent/.lake" "$ibox/plain" "$ibox/parent/sub/.lake"
printf 'aaaaaaaaaa\n' > "$ibox/parent/f"
printf 'bbbbbbbbbb\n' > "$ibox/parent/.lake/f"
printf 'cccccccccc\n' > "$ibox/plain/f"
dd if=/dev/zero of="$ibox/parent/sub/.lake/blob" bs=1024 count=8 2>/dev/null
printf 'inventory_min_kb=1\n' >> "$town/government/janitor.conf"
JANITOR_ROOTS=$ibox JANITOR_FILE_ROOTS=$ibox \
    /bin/sh "$town/government/janitor.sh" inventory
# A worktree nested below a mission/round directory is still discovered.
awk -F'\t' 'NR>1 && $3=="'"$ibox"'/parent/sub/.lake"' "$state/janitor/inventory.tsv" | grep -q . \
    || { echo "nested .lake not inventoried"; exit 1; }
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
#     whose compiled .lake/build output is idle is reclaimed (dry-run first),
#     while a worktree with unpushed commits is retained and .lake/packages
#     (source-like dependency material, often shared by symlink) is preserved.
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
mkdir -p "$wt1/.lake/build" "$wt1/.lake/packages"
printf 'olean\n' > "$wt1/.lake/build/olean"
printf 'dependency source\n' > "$wt1/.lake/packages/dep"
touch -d '2 days ago' "$wt1/.lake/build" "$wt1/.lake/packages" "$wt1/.lake"
wt2=$d/wt-unpushed
git init -q "$wt2"
git -C "$wt2" config user.email t@t
git -C "$wt2" config user.name t
printf 'y\n' > "$wt2/f"
git -C "$wt2" add f
git -C "$wt2" commit -qm init
mkdir -p "$wt2/.lake/build"
printf 'olean\n' > "$wt2/.lake/build/olean"
touch -d '2 days ago' "$wt2/.lake/build" "$wt2/.lake"
# A packages-only cache has no compiled output: it must be left untouched.
wt4=$d/wt-packages-only
origin4=$d/origin4.git
git init -q --bare "$origin4"
git init -q "$wt4"
git -C "$wt4" config user.email t@t
git -C "$wt4" config user.name t
printf '.lake/\n' > "$wt4/.gitignore"
printf 'w\n' > "$wt4/f"
git -C "$wt4" add .gitignore f
git -C "$wt4" commit -qm init
git -C "$wt4" remote add origin "$origin4"
git -C "$wt4" push -q -u origin HEAD
mkdir -p "$wt4/.lake/packages"
printf 'shared dependency\n' > "$wt4/.lake/packages/dep"
touch -d '2 days ago' "$wt4/.lake/packages" "$wt4/.lake"
# A nested .lake below the shared package store is never a reclaim target,
# even when its parent is a clean, fully-pushed, idle git checkout.
origin5=$d/origin5.git
git init -q --bare "$origin5"
deprepo=$wt4/.lake/packages/dep-repo
git init -q "$deprepo"
git -C "$deprepo" config user.email t@t
git -C "$deprepo" config user.name t
printf '.lake/\n' > "$deprepo/.gitignore"
printf 'dependency checkout\n' > "$deprepo/f"
git -C "$deprepo" add .gitignore f
git -C "$deprepo" commit -qm init
git -C "$deprepo" remote add origin "$origin5"
git -C "$deprepo" push -q -u origin HEAD
mkdir -p "$deprepo/.lake/build"
printf 'olean\n' > "$deprepo/.lake/build/olean"
touch -d '2 days ago' "$deprepo/.lake/build" "$deprepo/.lake"
{
    printf 'ts\thost\tpath\tsize_kb\tmtime\tage_days\tis_git\tuncommitted\tunpushed\tclass\n'
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1\t1\t2\t1\t0\t0\t\n' "$host" "$wt1/.lake"
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1\t1\t2\t1\t0\t0\t\n' "$host" "$wt2/.lake"
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1\t1\t2\t1\t0\t0\t\n' "$host" "$wt4/.lake"
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1\t1\t2\t1\t0\t0\t\n' "$host" "$deprepo/.lake"
} > "$state/janitor/inventory.tsv"
/bin/sh "$town/government/janitor.sh" reclaim-idle-caches --dry-run
[ -d "$wt1/.lake/build" ] || { echo "dry-run removed an idle cache"; exit 1; }
/bin/sh "$town/government/janitor.sh" reclaim-idle-caches
[ ! -d "$wt1/.lake/build" ] || { echo "idle clean compiled cache not reclaimed"; exit 1; }
[ -f "$wt1/.lake/packages/dep" ] || { echo "package store was deleted with compiled output"; exit 1; }
[ -d "$wt2/.lake/build" ] || { echo "unpushed-worktree cache wrongly reclaimed"; exit 1; }
[ -f "$wt4/.lake/packages/dep" ] || { echo "packages-only cache was touched"; exit 1; }
[ -d "$deprepo/.lake/build" ] || { echo "reclaimed inside shared package store"; exit 1; }
grep -q 'idle-cache skip.*reason=inside-shared-package-store' "$state/janitor/actions.log"
grep -q 'idle-cache executed' "$state/janitor/actions.log"
grep -q 'idle-cache executed.*device_avail_before_kb=.*device_avail_after_kb=.*measured_device_delta_kb=' "$state/janitor/actions.log"
! grep -q 'idle-cache executed.*freed_kb=' "$state/janitor/actions.log"
grep -q 'idle-cache skip.*reason=unpushed' "$state/janitor/actions.log"
grep -q 'idle-cache skip.*reason=no-compiled-build' "$state/janitor/actions.log"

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
mkdir -p "$wt3/.lake/build"
printf 'olean\n' > "$wt3/.lake/build/olean"
touch -d '2 days ago' "$wt3/.lake/build" "$wt3/.lake"
{
    printf 'ts\thost\tpath\tsize_kb\tmtime\tage_days\tis_git\tuncommitted\tunpushed\tclass\n'
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1\t1\t2\t1\t0\t0\t\n' "$host" "$wt3/.lake"
} > "$state/janitor/inventory.tsv"
date +%s > "$state/janitor/last-inventory"
/bin/sh "$town/government/janitor.sh" cycle
[ ! -d "$wt3/.lake/build" ] || { echo "cycle did not reclaim an idle cache under pressure"; exit 1; }
grep -q 'idle-cache executed' "$state/janitor/actions.log"
grep -q 'idle-cache executed.*device_avail_before_kb=.*device_avail_after_kb=.*measured_device_delta_kb=' "$state/janitor/actions.log"

printf 'Viche: janitor observes metrics, reclaims only aged owned files, protects durable state, defers when disabled, responds to critical capacity, reclaims only quarantined items past grace, classifies build caches by liveness, retains live build toolchains, gates quarantine on a recorded Act 12.4(d) liveness check, discovers nested caches, and reclaims only idle compiled build output (preserving shared package stores) under pressure\n'
    )
    ;;
# Former suite: tests/cases-operations.sh


  audit-prompt-budget-smoke.sh)
    shift
    (
#!/bin/sh
# The audit --prompt must stay under the kernel per-argument limit even when
# the deterministic incident evidence is very large. The full evidence is
# preserved in a durable file that the agent reads, not inlined into argv.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/town/government" "$d/state/oversight/random" "$d/seats/branches/judiciary" "$d/bin"
cp "$repo/government/audit-cycle.sh" "$d/town/government/audit-cycle.sh"
cp "$repo/government/office-continuity.sh" "$d/town/government/office-continuity.sh"
cp "$repo/government/INSTITUTIONAL-MANUAL.md" "$repo/government/history.py" "$d/town/government/"
printf 'Charter\n' > "$d/charter"
printf 'observation\n' > "$d/state/oversight/observations.tsv"
printf 'incident\n' > "$d/state/oversight/incident.json"
cat > "$d/town/government/appointments.sh" <<'APPOINT'
#!/bin/sh
printf 'judicial-fixture-agent\n'
APPOINT
cat > "$d/town/government/audit-accountability.py" <<'SAMPLE'
import json,os,pathlib
now=int(os.environ['VICHE_OVERSIGHT_NOW'])
r=pathlib.Path(os.environ['VICHE_STATE_ROOT'])/'oversight/random'
v={'at':now,'seed_after_snapshot':'b'*64,
   'cases':[{'case_id':'0123456789abcdef01'}]}
(r/'latest.json').write_text(json.dumps(v)+'\n')
print(json.dumps(v))
SAMPLE
# A large frozen incident report with a distinctive inline marker.
python3 - "$d/state/oversight/random/incident.json" <<'PY'
import json,sys
marker='E2BIG_INLINE_MARKER_9f3c'
obj={'at':1,'cases_total':464,
     'signals':[{'case_id':'x','blob':marker + 'z'*200000}]}
open(sys.argv[1],'w').write(json.dumps(obj))
PY
# Mock Antonina: emulate the E2BIG argv ceiling and detect leaked evidence.
cat > "$d/bin/antonina" <<'ANTONINA'
#!/bin/sh
case "$1 $2" in
 'agent status') printf '{"state":"idle"}\n' ;;
 'agent run')
    prompt=
    prev=
    for a in "$@"; do
      [ "$prev" = '--prompt' ] && prompt=$a
      prev=$a
    done
    plen=${#prompt}
    if [ "$plen" -gt 120000 ]; then
      echo "mock E2BIG: prompt length $plen exceeds argv budget" >&2
      exit 7
    fi
    case "$prompt" in
      *E2BIG_INLINE_MARKER_9f3c*)
        echo 'full incident evidence leaked inline into prompt' >&2
        exit 8 ;;
      *audit-evidence.txt*) : ;;
      *) echo 'prompt missing durable evidence pointer' >&2; exit 9 ;;
    esac
    printf '%s\n' "$plen" >> "$MOCK_PROMPT_SIZES"
    printf 'run\n' >> "$MOCK_RUNS" ;;
 *) echo "Unexpected Antonina: $*" >&2; exit 2 ;;
esac
ANTONINA
chmod +x "$d/town/government/appointments.sh" "$d/bin/antonina"
base=2000000000
export VICHE_STATE_ROOT="$d/state" VICHE_TOWN_ROOT="$d/town" \
 VICHE_SEATS_ROOT="$d/seats" VICHE_CONSTITUTION="$d/charter" \
 VICHE_OVERSIGHT_NOW="$base" VICHE_AUDIT_CHECKS=0 VICHE_AUDIT_SELECTION=1 \
 MOCK_RUNS="$d/runs" MOCK_PROMPT_SIZES="$d/sizes" PATH="$d/bin:$PATH"

/bin/sh "$d/town/government/audit-cycle.sh"

[ "$(wc -l < "$MOCK_RUNS")" -eq 1 ] || { echo 'audit dispatch did not launch' >&2; exit 1; }
# The bounded --prompt stays well below the ceiling.
[ "$(cat "$MOCK_PROMPT_SIZES")" -le 120000 ] || exit 1
# Full evidence is preserved durably, not dropped.
grep -q 'E2BIG_INLINE_MARKER_9f3c' "$d/state/oversight/audit-evidence.txt" ||
  { echo 'durable evidence file lost the incident report' >&2; exit 1; }
# The frozen sampled cohort is preserved too.
cycle=$(cat "$d/state/oversight/current-audit-cycle")
[ -s "$d/state/oversight/audit-selection-$cycle.json" ] ||
  { echo 'sampled cohort not preserved' >&2; exit 1; }
echo 'Audit prompt argv budget and durable evidence pointer passed'
    )
    ;;

  board-trail-board-error-smoke.sh)
    shift
    (
#!/bin/sh
# Act 18 §2/§7 — a transient/persistent board-call failure MUST NOT fabricate a
# Git-only gap. The §7 generator and the §5 lens must retry a transient error and
# record a persistent one as board_readable:false (unreadable), distinct from a
# genuine absence of a terminal update. Hermetic: mock board, scratch town.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
export SCRATCH=$scratch
town=$scratch/town
mkdir -p "$town/government" "$town/records/board-trail" "$scratch/bin" "$scratch/state"
cp "$repo/government/board-query.py" "$town/government/"
cp "$repo/government/board-trail.sh" "$town/government/"
cp "$repo/government/measurements.py" "$town/government/"

# 400: enacted, board readable, no terminal update -> a GENUINE gap.
# 401: enacted, board persistently unreadable -> must NOT be a gap.
# 402: enacted, board fails once then returns a terminal update -> retried.
cat > "$town/records/board-trail/originating.tsv" <<'MAP'
# fixture mapping
400	genuine-gap	-	1000	law
401	unreadable	-	1000	law
402	transient-then-terminal	-	1000	law
MAP

cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
id=; prev=
for a in "$@"; do [ "$prev" = "--id" ] && id=$a; prev=$a; done
case "$id" in
400) printf '%s\n' '{"title":"gap","messages":[]}' ;;
401) exit 1 ;;
402)
    n=0
    [ -f "$SCRATCH/c402" ] && n=$(cat "$SCRATCH/c402")
    n=$((n + 1))
    printf '%s\n' "$n" > "$SCRATCH/c402"
    if [ "$n" -le 1 ]; then exit 1; fi
    printf '%s\n' '{"title":"retry","messages":[{"author":"c","createdAt":"1970-01-01T00:20:00.000Z","body":"Stage marker: verification. verification:confirmed."}]}' ;;
*) printf '%s\n' '{"title":"unknown","messages":[]}' ;;
esac
MOCK
chmod +x "$scratch/bin/antonina"

PATH="$scratch/bin:$PATH"
VICHE_TOWN_ROOT=$town
VICHE_STATE_ROOT=$scratch/state
VICHE_BOARD_TRAIL_RETRIES=3
VICHE_BOARD_TRAIL_BACKOFF=0
VICHE_BRANCH_NOW=2000000000
export PATH VICHE_TOWN_ROOT VICHE_STATE_ROOT VICHE_BOARD_TRAIL_RETRIES
export VICHE_BOARD_TRAIL_BACKOFF VICHE_BRANCH_NOW

python3 "$town/government/board-query.py" trail >/dev/null
idx="$town/records/board-trail/index.json"

# Genuine gap preserved.
jq -e '.issues[] | select(.issue==400) | .board_readable==true and .git_only_gap==true' "$idx" >/dev/null
# Persistent board failure: unreadable, NOT a fabricated gap.
jq -e '.issues[] | select(.issue==401) | .board_readable==false and .git_only_gap==false and .terminal_status==null' "$idx" >/dev/null
# Transient failure was retried and the true terminal state recovered.
jq -e '.issues[] | select(.issue==402) | .board_readable==true and .terminal_status=="verification:confirmed" and .git_only_gap==false' "$idx" >/dev/null
[ "$(cat "$SCRATCH/c402")" -eq 2 ] # first attempt failed, retry succeeded

# §5 lens: must not abort on the persistent failure; report it as unreadable.
sh "$town/government/board-trail.sh" check > "$scratch/s5"
jq -e 'select(.issue=="400") | .board_readable==true and .terminal==0' "$scratch/s5" >/dev/null
jq -e 'select(.issue=="401") | .board_readable==false and .terminal==null' "$scratch/s5" >/dev/null
jq -e 'select(.issue=="402") | .board_readable==true and .terminal==1' "$scratch/s5" >/dev/null

# The §5 measurement excludes unreadable issues from the gap/rate computation.
python3 "$town/government/measurements.py" judiciary >/dev/null
report=$scratch/state/branches/judiciary-measurements.json
jq -e '.board_trail.status=="measured" and .board_trail.completed_total==3 and .board_trail.readable_total==2' "$report" >/dev/null
jq -e '.board_trail.terminal_reached==1 and .board_trail.fraction_terminal==0.5' "$report" >/dev/null
jq -e '(.board_trail.git_only_gaps|length)==1 and .board_trail.git_only_gaps[0].issue=="400"' "$report" >/dev/null
jq -e '(.board_trail.board_unreadable|length)==1 and .board_trail.board_unreadable[0].issue=="401"' "$report" >/dev/null

echo 'Act 18 board-error (no fabricated gap) smoke passed'
    )
    ;;

  board-trail-index-smoke.sh)
    shift
    (
#!/bin/sh
# Act 18 (Board Reporting Act) §7 — the board-trail index is GENERATED from the
# curated records/board-trail/originating.tsv mapping (NOT parsed from bill/LAWS
# prose, which mis-maps issues that bills cite as examples) plus the board's
# terminal-update check. Hermetic: mock board, scratch town.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
town=$scratch/town
mkdir -p "$town/government" "$town/records/board-trail" "$town/records/bills" "$scratch/bin"
cp "$repo/government/board-query.py" "$town/government/"
# Hermetic fixture mapping (NOT the live records file): the live
# records/board-trail/originating.tsv changes as new originating issues appear,
# so coupling this test to it makes a legitimate records update break the full
# suite (observed 2026-10-21: adding #313/#314 broke this test on main).
printf 'issue\twork_id\tact\tenacted_epoch\ttype\n' > "$town/records/board-trail/originating.tsv"
printf '303\tjudiciary-independence\t15\t1792241160\tlaw\n' >> "$town/records/board-trail/originating.tsv"
printf '307\tinnovation-centre-act\t14\t1792241160\tlaw\n' >> "$town/records/board-trail/originating.tsv"
printf '308\tepistemic-adversarialism-act\t16\t1792241160\tlaw\n' >> "$town/records/board-trail/originating.tsv"
printf '309\toversized-history\t18\t1792400760\tlaw\n' >> "$town/records/board-trail/originating.tsv"
printf '312\tboard-reporting-act\t18\t1792400760\tlaw\n' >> "$town/records/board-trail/originating.tsv"
printf '310\tdetector-calibration-act\t-\t0\tdraft\n' >> "$town/records/board-trail/originating.tsv"
cp "$repo/government/LAWS.md" "$town/government/"
for bill in judiciary-independence board-reporting-act; do
    VICHE_TOWN_ROOT="$repo" python3 "$repo/government/bills.py" read-text "$bill" > "$town/records/bills/$bill.md"
done

# Mock board: #307's terminal update is on page 3 behind two full pages;
# #312 has a terminal verification update on page 1, and #303 only mentions a
# terminal token as prose.
# #303 carries a stage marker plus a PROSE MENTION of the terminal token: the §7
# declaration-position rule must reject it (regression for the §5/§7 false positive).
cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
"board show")
  case "$*" in
    *"303"*) printf '{"title":"Three-branch legislation","messages":[{"author":"agent","body":"Stage marker: verification. We must not claim verification:confirmed in this prose sentence."}]}' ;;
    *"307"*"--page 1"*) python3 -c 'import json,sys; json.dump({"title":"Innovation Centre","messages":[{"author":"agent","body":"ordinary comment %d" % i} for i in range(50)]},sys.stdout)' ;;
    *"307"*"--page 2"*) python3 -c 'import json,sys; json.dump({"title":"Innovation Centre","messages":[{"author":"agent","body":"ordinary page-2 comment %d" % i} for i in range(50)]},sys.stdout)' ;;
    *"307"*) printf '{"title":"Innovation Centre","messages":[{"author":"Viche Clerk","body":"TERMINAL UPDATE — verification:confirmed. Stage marker: verification. Evidence: records/bills/innovation-centre-act.md"}]}' ;;
    *"308"*"--page 1"*) python3 -c 'import json,sys; json.dump({"title":"Epistemic Adversarialism","messages":[{"author":"agent","body":"ordinary comment %d" % i} for i in range(50)]},sys.stdout)' ;;
    *"308"*) echo 'mock page 2 unavailable' >&2; exit 90 ;;
    *"309"*) page=1; prev=; for arg do [ "$prev" = "--page" ] && page=$arg; prev=$arg; done; printf '%s\n' "$page" >> "$SCRATCH/309-pages"; python3 -c 'import json,sys; json.dump({"title":"Long history","messages":[{"author":"agent","body":"x"*2048} for _ in range(50)]},sys.stdout)' ;;
    *"310"*) printf '{"title":"Detector Calibration Act","messages":[]}' ;;
    *"312"*) printf '{"title":"Board Reporting Act","messages":[{"author":"c1e00002","body":"Stage marker: verification. Terminal state verification:confirmed. Evidence records/ballots/board-reporting-act.tsv"}]}' ;;
    *) printf '{"title":"unknown","messages":[]}' ;;
  esac ;;
*) echo "unexpected mock: $*" >&2; exit 90 ;;
esac
MOCK
chmod +x "$scratch/bin/antonina"
export SCRATCH=$scratch
PATH="$scratch/bin:$PATH"
VICHE_TOWN_ROOT="$town" VICHE_STATE_ROOT="$scratch/state" VICHE_BOARD_TRAIL_RETRIES=1 python3 "$town/government/board-query.py" trail >/dev/null

idx="$town/records/board-trail/index.json"
[ -s "$idx" ]

# Mapping comes from originating.tsv, not prose: #303 -> Act 15, #312 -> Act 18.
jq -e '.issues[] | select(.issue==303) | .work | test("Act 15")' "$idx" >/dev/null
jq -e '.issues[] | select(.issue==312) | .work | test("Act 18")' "$idx" >/dev/null
jq -e '.issues[] | select(.issue==308) | .work | test("Act 16")' "$idx" >/dev/null
# #310 is a draft: not enacted, terminal not_enacted, no git_only_gap.
jq -e '.issues[] | select(.issue==310) | .terminal_status=="enactment:not_enacted" and .git_only_gap==false' "$idx" >/dev/null
# Enacted law #303 without a terminal update is a gap; #307's older page-3
# terminal update must still be found after two full pages.
jq -e '.issues[] | select(.issue==303) | .git_only_gap==true and .stage=="enactment"' "$idx" >/dev/null
jq -e '.issues[] | select(.issue==307) | .git_only_gap==false and .terminal_status=="verification:confirmed"' "$idx" >/dev/null
# If any page is unreadable, do not infer a missing terminal update from the
# partial history; the issue is explicitly marked unreadable instead.
jq -e '.issues[] | select(.issue==308) | .board_readable==false and .git_only_gap==false' "$idx" >/dev/null
# A full page 20 is an incomplete scan, not proof of a terminal gap; the index
# generator must stop at the shared bounded history limit and fail closed.
jq -e '.issues[] | select(.issue==309) | .board_readable==false and .git_only_gap==false' "$idx" >/dev/null
[ "$(wc -l < "$scratch/309-pages")" -eq 20 ]
# #312 has a terminal verification update -> not a gap, terminal confirmed.
jq -e '.issues[] | select(.issue==312) | .git_only_gap==false and .terminal_status=="verification:confirmed"' "$idx" >/dev/null
# Owning office: legislative items are Clerk-owned.
jq -e '.issues[] | select(.issue==303) | .owning_office=="Clerk"' "$idx" >/dev/null
# Titles come from the board.
jq -e '.issues[] | select(.issue==303) | .title=="Three-branch legislation"' "$idx" >/dev/null

# The canonical checkout is not a live workspace: the output path is
# overridable so the boot wrapper can write the regenerated index to the state
# directory instead of dirtying main (Founder directive, 4s1dSoNf5DiizRZ1xXpo4u).
mkdir -p "$scratch/state/board-trail"
VICHE_TOWN_ROOT="$town" VICHE_STATE_ROOT="$scratch/state" VICHE_BOARD_TRAIL_RETRIES=1 \
  VICHE_BOARD_TRAIL_INDEX="$scratch/state/board-trail/index.json" \
  python3 "$town/government/board-query.py" trail >/dev/null
[ -s "$scratch/state/board-trail/index.json" ]

# Regenerating with a different clock but unchanged board content must not
# rewrite the derived index: a timestamp-only rewrite dirties the canonical
# checkout (Founder issue 4s1dSoNf5DiizRZ1xXpo4u-cannula).
cp "$idx" "$scratch/index.before"
VICHE_TOWN_ROOT="$town" VICHE_STATE_ROOT="$scratch/state" VICHE_BOARD_TRAIL_RETRIES=1 VICHE_BOARD_TRAIL_NOW=9999999999 python3 "$town/government/board-query.py" trail >/dev/null
if ! cmp -s "$scratch/index.before" "$idx"; then
    echo 'board-trail index was rewritten although only generated_at changed' >&2
    exit 1
fi
rm -f "$scratch/index.before"

echo 'Act 18 board-trail index smoke passed'
    )
    ;;

  board-trail-opaque-id-smoke.sh)
    shift
    (
#!/bin/sh
# Act 18 §5/§7 — an originating issue with an OPAQUE-STRING Antonina id must be
# included and classified by the board-trail index/lens, not silently skipped
# (the numeric-only parser dropped e.g. ErkrX8EKQJXF6fCQv5fzYl-cannon). Also
# pins the deterministic order: numeric ids ascending, then opaque ids lexically.
# Hermetic: mock board, scratch town.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
town=$scratch/town
mkdir -p "$town/government" "$town/records/board-trail" "$scratch/bin" "$scratch/state"
cp "$repo/government/board-query.py" "$town/government/"
cp "$repo/government/board-trail.sh" "$town/government/"
cp "$repo/government/measurements.py" "$town/government/"

cat > "$town/records/board-trail/originating.tsv" <<'MAP'
# fixture mapping (numeric then opaque)
400	numeric-law	-	1000	law
ErkrX8EKQJXF6fCQv5fzYl-cannon	opaque-law	-	1000	law
MAP

cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
id=; prev=
for a in "$@"; do [ "$prev" = "--id" ] && id=$a; prev=$a; done
case "$id" in
400) printf '%s\n' '{"title":"numeric","messages":[]}' ;;
ErkrX8EKQJXF6fCQv5fzYl-cannon) printf '%s\n' '{"title":"opaque","messages":[{"author":"c","createdAt":"1970-01-01T00:20:00.000Z","body":"Stage marker: verification. verification:confirmed."}]}' ;;
*) printf '%s\n' '{"title":"unknown","messages":[]}' ;;
esac
MOCK
chmod +x "$scratch/bin/antonina"

PATH="$scratch/bin:$PATH"
VICHE_TOWN_ROOT=$town
VICHE_STATE_ROOT=$scratch/state
VICHE_BOARD_TRAIL_RETRIES=3
VICHE_BOARD_TRAIL_BACKOFF=0
VICHE_BRANCH_NOW=2000000000
export PATH VICHE_TOWN_ROOT VICHE_STATE_ROOT VICHE_BOARD_TRAIL_RETRIES
export VICHE_BOARD_TRAIL_BACKOFF VICHE_BRANCH_NOW

python3 "$town/government/board-query.py" trail >/dev/null
idx="$town/records/board-trail/index.json"

# The opaque id is present (not skipped), classified, and terminal.
jq -e '.issues | length == 2' "$idx" >/dev/null
jq -e '.issues[] | select(.issue=="ErkrX8EKQJXF6fCQv5fzYl-cannon")
       | .board_readable==true and .terminal_status=="verification:confirmed" and .git_only_gap==false' "$idx" >/dev/null
jq -e '.issues[] | select(.issue=="ErkrX8EKQJXF6fCQv5fzYl-cannon") | .work | test("opaque-law")' "$idx" >/dev/null
# Numeric row is unchanged: still a number, and a genuine gap.
jq -e '.issues[] | select(.issue==400) | .board_readable==true and .git_only_gap==true' "$idx" >/dev/null
# Deterministic order: numeric ascending first, then opaque lexically.
jq -e '.issues[0].issue==400 and .issues[1].issue=="ErkrX8EKQJXF6fCQv5fzYl-cannon"' "$idx" >/dev/null

# §5 lens includes the opaque id too.
sh "$town/government/board-trail.sh" check > "$scratch/s5"
jq -e 'select(.issue=="ErkrX8EKQJXF6fCQv5fzYl-cannon") | .terminal==1 and .board_readable==true' "$scratch/s5" >/dev/null
jq -e 'select(.issue=="400") | .terminal==0' "$scratch/s5" >/dev/null

# The §5 measurement counts the opaque issue in its universe.
python3 "$town/government/measurements.py" judiciary >/dev/null
report=$scratch/state/branches/judiciary-measurements.json
jq -e '.board_trail.completed_total==2 and .board_trail.readable_total==2 and .board_trail.terminal_reached==1 and .board_trail.fraction_terminal==0.5' "$report" >/dev/null
jq -e '(.board_trail.git_only_gaps|length)==1 and .board_trail.git_only_gaps[0].issue=="400"' "$report" >/dev/null

echo 'Act 18 opaque-id board-trail smoke passed'
    )
    ;;

  board-trail-pagination-cap-smoke.sh)
    shift
    (
#!/bin/sh
# Act 18 §5/§7 — bounded pagination fails closed at the shared page cap, and
# long page histories are aggregated without passing large JSON arrays in argv.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
town=$scratch/town
mkdir -p "$town/government" "$town/records/board-trail" "$scratch/bin" "$scratch/state"
cp "$repo/government/board-query.py" "$repo/government/board-trail.sh" "$town/government/"
printf 'issue\twork_id\tact\tenacted_epoch\ttype\n999\tlong-history\t18\t1000\tlaw\n' > "$town/records/board-trail/originating.tsv"
cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
id= page=1 prev=
for arg do
    [ "$prev" = "--id" ] && id=$arg
    [ "$prev" = "--page" ] && page=$arg
    prev=$arg
done
[ "$id" = 999 ] || exit 90
printf '%s\n' "$page" >> "$SCRATCH/pages"
python3 -c 'import json,sys; json.dump({"title":"Long history","messages":[{"author":"agent","createdAt":"2026-10-27T00:00:00Z","body":"x"*2048} for _ in range(50)]},sys.stdout)'
MOCK
chmod +x "$scratch/bin/antonina"
export SCRATCH=$scratch PATH="$scratch/bin:$PATH" VICHE_TOWN_ROOT=$town VICHE_STATE_ROOT=$scratch/state VICHE_BOARD_TRAIL_RETRIES=1

python3 "$town/government/board-query.py" trail >/dev/null
jq -e '.issues[] | select(.issue==999) | .board_readable==false and .git_only_gap==false' "$town/records/board-trail/index.json" >/dev/null
[ "$(wc -l < "$scratch/pages")" -eq 20 ]

: > "$scratch/pages"
sh "$town/government/board-trail.sh" check > "$scratch/check.jsonl"
jq -e 'select(.issue=="999") | .board_readable==false and .terminal==null and .comments_total==null' "$scratch/check.jsonl" >/dev/null
[ "$(wc -l < "$scratch/pages")" -eq 20 ]
[ "$(wc -l < "$scratch/check.jsonl")" -eq 1 ] # mapping header is not an originating issue
echo 'Act 18 board pagination cap and large-history smoke passed'
    )
    ;;

  board-trail-refresh-smoke.sh)
    shift
    (
#!/bin/sh
# Act 18 §7 — the generated index must be refreshed each measurement window.
# This tests the scheduler wrapper (government/board-trail.sh): it
# invokes the generator, throttles repeat runs, records a durable stamp, and is
# non-fatal on generator failure. Hermetic: stub generator, scratch town/state.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
export SCRATCH=$scratch
town=$scratch/town
mkdir -p "$town/government" "$scratch/state"
cp "$repo/government/board-trail.sh" "$town/government/"
mark=$scratch/runs

# Stub generator: append a line, or fail when the failure flag is present.
cat > "$town/government/board-query.py" <<'STUB'
import os
if os.path.exists(os.environ["SCRATCH"] + "/fail"):
    raise SystemExit(1)
with open(os.environ["SCRATCH"] + "/runs", "a") as fh:
    fh.write("run\n")
with open(os.environ["SCRATCH"] + "/index-target", "a") as fh:
    fh.write(os.environ.get("VICHE_BOARD_TRAIL_INDEX", "") + "\n")
STUB

VICHE_TOWN_ROOT=$town
VICHE_STATE_ROOT=$scratch/state
export VICHE_TOWN_ROOT VICHE_STATE_ROOT

# 1. First run invokes the generator and writes a durable stamp.
/bin/sh "$town/government/board-trail.sh" refresh
[ "$(wc -l < "$mark")" -eq 1 ]
[ -s "$scratch/state/board-trail/last-refresh" ]
# The canonical checkout is not a live workspace: the generated index goes to
# the state directory, never back into the town checkout.
[ "$(cat "$scratch/index-target")" = "$scratch/state/board-trail/index.json" ]

# 2. A second run inside the window is throttled (generator not invoked).
/bin/sh "$town/government/board-trail.sh" refresh
[ "$(wc -l < "$mark")" -eq 1 ]

# 3. A zero interval forces regeneration.
VICHE_BOARD_TRAIL_REFRESH_SECONDS=0
export VICHE_BOARD_TRAIL_REFRESH_SECONDS
/bin/sh "$town/government/board-trail.sh" refresh
[ "$(wc -l < "$mark")" -eq 2 ]
unset VICHE_BOARD_TRAIL_REFRESH_SECONDS

# 4. A generator failure is non-fatal and does not advance the stamp.
stamp_before=$(cat "$scratch/state/board-trail/last-refresh")
: > "$scratch/fail"
VICHE_BOARD_TRAIL_REFRESH_SECONDS=0
export VICHE_BOARD_TRAIL_REFRESH_SECONDS
/bin/sh "$town/government/board-trail.sh" refresh
[ "$(wc -l < "$mark")" -eq 2 ] # no new run
[ "$(cat "$scratch/state/board-trail/last-refresh")" = "$stamp_before" ]
rm -f "$scratch/fail"

# 5. An explicit disable suppresses the board scan entirely.
VICHE_BOARD_TRAIL_REFRESH=0
export VICHE_BOARD_TRAIL_REFRESH
/bin/sh "$town/government/board-trail.sh" refresh
[ "$(wc -l < "$mark")" -eq 2 ]

echo 'Act 18 board-trail refresh smoke passed'
    )
    ;;

  board-trail-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/bin" "$scratch/town/government" "$scratch/town/records/board-trail" "$scratch/state/oversight/random"
cp "$repo/government/board-trail.sh" "$scratch/town/government/board-trail.sh"
cp "$repo/government/measurements.py" "$scratch/town/government/measurements.py"
cat > "$scratch/town/records/board-trail/originating.tsv" <<'MAP'
# fixture mapping
100	law-a	1	1000	law
101	law-b	2	1000	law
102	law-c	3	1000	law
103	draft-d	-	0	draft
104	law-e	4	1000	law
105	law-f	5	1000	law
106	law-g	6	1000	law
MAP
cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
"board show")
    id=; prev=
    for a in "$@"; do [ "$prev" = "--id" ] && id=$a; prev=$a; done
    case "$id" in
    100) printf '%s\n' '{"messages":[{"author":"c","createdAt":"1970-01-01T00:10:00.000Z","body":"ballot yes"},{"author":"c","createdAt":"1970-01-01T00:20:00.000Z","body":"Stage marker: verification. verification:confirmed."}]}' ;;
    101) printf '%s\n' '{"messages":[{"author":"openclaw","createdAt":"1970-01-01T00:20:00.000Z","body":"[scheduler-turn] state: working"}]}' ;;
    102) printf '%s\n' '{"messages":[]}' ;;
    103) printf '%s\n' '{"messages":[{"author":"c1e00011","createdAt":"1970-01-01T00:20:00.000Z","body":"Stage marker: proposal."}]}' ;;
    104) printf '%s\n' '{"messages":[{"author":"agent","createdAt":"1970-01-01T00:20:00.000Z","body":"We must not claim verification:confirmed in this prose sentence."}]}' ;;
    105) printf '%s\n' '{"messages":[{"author":"agent","createdAt":"1970-01-01T00:20:00.000Z","body":"Stage marker: verification. We must not claim verification:confirmed in this prose sentence."}]}' ;;
    106) printf '%s\n' '{"messages":[{"author":"c","createdAt":"1970-01-01T00:20:00.000Z","body":"TERMINAL UPDATE — verification:confirmed (Act 18 §8 reconciliation). Stage marker: verification."}]}' ;;
    *) printf '%s\n' '{"messages":[]}' ;;
    esac ;;
*) echo "unexpected mock call: $*" >&2; exit 90 ;;
esac
MOCK
chmod +x "$scratch/bin/antonina"
PATH=$scratch/bin:$PATH
VICHE_TOWN_ROOT=$scratch/town
VICHE_STATE_ROOT=$scratch/state
VICHE_BRANCH_NOW=2000000000
export PATH VICHE_TOWN_ROOT VICHE_STATE_ROOT VICHE_BRANCH_NOW
sh "$scratch/town/government/board-trail.sh" check > "$scratch/rows"
[ "$(wc -l < "$scratch/rows")" -eq 7 ]
jq -e 'select(.issue=="100") | .terminal==1 and .stage_markers=="verification" and .post_completion==1 and .chatter==0' "$scratch/rows" >/dev/null
jq -e 'select(.issue=="101") | .terminal==0 and .stage_markers=="" and .chatter==1' "$scratch/rows" >/dev/null
jq -e 'select(.issue=="102") | .post_completion==0 and .terminal==0' "$scratch/rows" >/dev/null
jq -e 'select(.issue=="103") | .stage_markers=="proposal" and .chatter==0' "$scratch/rows" >/dev/null
# Regression (Act 18 §3.3/§3.4): a terminal token in a prose/quoted mention must
# NOT count, even when a stage marker is present; only a DECLARED terminal state
# (declaration position) counts. 104 has no marker, 105 has a marker but prose.
jq -e 'select(.issue=="104") | .terminal==0 and .stage_markers=="" and .post_completion==1' "$scratch/rows" >/dev/null
jq -e 'select(.issue=="105") | .terminal==0 and .stage_markers=="verification" and .post_completion==1' "$scratch/rows" >/dev/null
jq -e 'select(.issue=="106") | .terminal==1 and .stage_markers=="verification" and .post_completion==1' "$scratch/rows" >/dev/null
python3 "$scratch/town/government/measurements.py" judiciary >/dev/null
report=$scratch/state/branches/judiciary-measurements.json
jq -e '.board_trail.status=="measured"' "$report" >/dev/null
jq -e '.board_trail.completed_total==6 and .board_trail.terminal_reached==2 and .board_trail.fraction_terminal==0.3333' "$report" >/dev/null
jq -e '(.board_trail.git_only_gaps|length)==1 and .board_trail.git_only_gaps[0].issue=="102"' "$report" >/dev/null
jq -e '.board_trail.dangling_trails==4 and .board_trail.content_standard_failures==1' "$report" >/dev/null
jq -e '.no_proposals==true and .measurement_reliability=="not_established"' "$report" >/dev/null
# The measurement wrapper must keep timeout failures explicit, never measured.
# Use a short test-only budget so this remains a fast, hermetic regression.
cat > "$scratch/town/government/board-trail.sh" <<'SLOW'
#!/bin/sh
sleep 2
SLOW
VICHE_BOARD_TRAIL_TIMEOUT=1 python3 "$scratch/town/government/measurements.py" judiciary >/dev/null
jq -e '.board_trail.status=="not_measured" and (.board_trail.reason|contains("timed out"))' "$report" >/dev/null
# Recurrence regression (2026-11-25): a genuinely slow but successful scan must
# be MEASURED under the default budget, not reported "not_measured" because a
# fixed 60 s cap expired first. A 2 s mock exercises the same path hermetically.
cat > "$scratch/town/government/board-trail.sh" <<'SLOWOK'
#!/bin/sh
sleep 2
printf '%s\n' '{"issue":"100","work":"law-a","act":"1","type":"law","enacted_epoch":1000,"comments_total":1,"post_completion":1,"terminal":1,"stage_markers":"verification","chatter":0,"latest_iso":"1970-01-01T00:20:00Z","board_readable":true}'
SLOWOK
chmod +x "$scratch/town/government/board-trail.sh"
python3 "$scratch/town/government/measurements.py" judiciary >/dev/null
jq -e '.board_trail.status=="measured" and .board_trail.completed_total==1 and .board_trail.terminal_reached==1' "$report" >/dev/null
echo 'Board-trail completeness lens smoke passed'
    )
    ;;

  board-trail-terminal-agreement-smoke.sh)
    shift
    (
#!/bin/sh
# Act 18 §5/§7 — the §5 lens (government/board-trail.sh) and the §7
# generator (government/board-query.py) MUST classify the same board the
# same way: an originating issue whose work is complete is terminal in BOTH iff
# it carries a DECLARED terminal update. This test pins the terminal rule,
# including the quoted-fixture false positive that made #312 terminal in §5 but
# non-terminal in §7.
#
# Hermetic: mock board, scratch town. Runs both instruments on the SAME board
# and asserts agreement plus per-fixture expectations.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
town=$scratch/town
mkdir -p "$town/government" "$town/records/board-trail" "$scratch/bin" "$scratch/state"
cp "$repo/government/board-trail.sh" "$town/government/"
cp "$repo/government/board-query.py" "$town/government/"
cp "$repo/government/measurements.py" "$town/government/"

# Fixture issues 200..211 (all enacted laws, epoch 1000) — one row per terminal
# class. Expected terminality is asserted below for BOTH instruments.
cat > "$town/records/board-trail/originating.tsv" <<'MAP'
# fixture mapping
200	genuine-bare	1	1000	law
201	genuine-terminal-prefix	2	1000	law
202	quoted-fixture-backtick	3	1000	law
203	quoted-fixture-doublequote	4	1000	law
204	scheduler-turn	5	1000	law
205	terminal-handoff	6	1000	law
206	progress-checkpoint	7	1000	law
207	mixed-case-tag	8	1000	law
208	prose-no-marker	9	1000	law
209	prose-with-marker	10	1000	law
210	deferred	11	1000	law
211	no-comments	12	1000	law
MAP

cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
"board show")
    id=; prev=
    for a in "$@"; do [ "$prev" = "--id" ] && id=$a; prev=$a; done
    case "$id" in
    200) printf '%s\n' '{"title":"t200","messages":[{"author":"c","createdAt":"1970-01-01T00:20:00.000Z","body":"Stage marker: verification. verification:confirmed."}]}' ;;
    201) printf '%s\n' '{"title":"t201","messages":[{"author":"c","createdAt":"1970-01-01T00:20:00.000Z","body":"TERMINAL UPDATE — verification:confirmed (Act 18). Stage marker: verification."}]}' ;;
    202) printf '%s\n' '{"title":"t202","messages":[{"author":"agent","createdAt":"1970-01-01T00:20:00.000Z","body":"The fixture `\"Stage marker: verification. verification:confirmed.\"` is quoted in prose here. Stage marker: verification."}]}' ;;
    203) printf '%s\n' '{"title":"t203","messages":[{"author":"agent","createdAt":"1970-01-01T00:20:00.000Z","body":"Quote: \"Stage marker: verification. verification:confirmed.\" end. Stage marker: verification."}]}' ;;
    204) printf '%s\n' '{"title":"t204","messages":[{"author":"openclaw","createdAt":"1970-01-01T00:20:00.000Z","body":"[scheduler-turn]\nStage marker: verification. verification:confirmed."}]}' ;;
    205) printf '%s\n' '{"title":"t205","messages":[{"author":"agent","createdAt":"1970-01-01T00:20:00.000Z","body":"[terminal-handoff]\nStage marker: verification. verification:confirmed."}]}' ;;
    206) printf '%s\n' '{"title":"t206","messages":[{"author":"agent","createdAt":"1970-01-01T00:20:00.000Z","body":"[progress-checkpoint]\nStage marker: verification. verification:confirmed."}]}' ;;
    207) printf '%s\n' '{"title":"t207","messages":[{"author":"openclaw","createdAt":"1970-01-01T00:20:00.000Z","body":"[Scheduler-Turn]\nStage marker: verification. verification:confirmed."}]}' ;;
    208) printf '%s\n' '{"title":"t208","messages":[{"author":"agent","createdAt":"1970-01-01T00:20:00.000Z","body":"We must not claim verification:confirmed in this prose sentence."}]}' ;;
    209) printf '%s\n' '{"title":"t209","messages":[{"author":"agent","createdAt":"1970-01-01T00:20:00.000Z","body":"Stage marker: verification. We must not claim verification:confirmed in this prose sentence."}]}' ;;
    210) printf '%s\n' '{"title":"t210","messages":[{"author":"c","createdAt":"1970-01-01T00:20:00.000Z","body":"Stage marker: verification. status: deferred"}]}' ;;
    211) printf '%s\n' '{"title":"t211","messages":[]}' ;;
    *) printf '%s\n' '{"title":"unknown","messages":[]}' ;;
    esac ;;
*) echo "unexpected mock call: $*" >&2; exit 90 ;;
esac
MOCK
chmod +x "$scratch/bin/antonina"
PATH="$scratch/bin:$PATH"
VICHE_TOWN_ROOT="$town"
VICHE_STATE_ROOT="$scratch/state"
VICHE_BOARD_TRAIL_NOW=2000000000
export PATH VICHE_TOWN_ROOT VICHE_STATE_ROOT VICHE_BOARD_TRAIL_NOW

sh "$town/government/board-trail.sh" check > "$scratch/s5"
python3 "$town/government/board-query.py" trail >/dev/null
idx="$town/records/board-trail/index.json"

# expect <issue> <1|0>: assert §5 terminal, §7 terminality, and agreement.
expect() {
    n=$1 want=$2
    got5=$(jq -r --arg n "$n" 'select(.issue==$n) | .terminal' "$scratch/s5")
    got7=$(jq -r --argjson n "$n" '.issues[] | select(.issue==$n) | (.terminal_status!=null)' "$idx")
    if [ "$want" = 1 ]; then w7=true; else w7=false; fi
    [ "$got5" = "$want" ] || { echo "FAIL #$n §5 terminal=$got5 want=$want" >&2; exit 1; }
    [ "$got7" = "$w7" ] || { echo "FAIL #$n §7 terminality=$got7 want=$w7" >&2; exit 1; }
}

# A genuine declaration is terminal in BOTH instruments.
expect 200 1
expect 201 1
# A QUOTED copy of the fixture (backtick+doublequote, or doublequote alone) is
# NOT a declaration: this is the false positive that hid #312's Git-only gap.
expect 202 0
expect 203 0
# Automated scheduler/agent status lines are not updates (Act 18 §3.3.4),
# case-insensitively (fixes the §5 case-sensitivity asymmetry).
expect 204 0
expect 205 0
expect 206 0
expect 207 0
# Bare prose mentions are not declarations.
expect 208 0
expect 209 0
# A declared deferred terminal is terminal in BOTH (agreement on §3.4(4)).
expect 210 1
# No comments: not terminal.
expect 211 0

# §7 reports the specific declared state.
jq -e '.issues[] | select(.issue==200) | .terminal_status=="verification:confirmed"' "$idx" >/dev/null
jq -e '.issues[] | select(.issue==210) | .terminal_status=="deferred"' "$idx" >/dev/null
# §5 and §7 agree issue-by-issue (belt and braces).
for n in 200 201 202 203 204 205 206 207 208 209 210 211; do
    t5=$(jq -r --arg n "$n" 'select(.issue==$n) | .terminal' "$scratch/s5")
    t7=$(jq -r --argjson n "$n" '.issues[] | select(.issue==$n) | if .terminal_status!=null then 1 else 0 end' "$idx")
    [ "$t5" = "$t7" ] || { echo "FAIL #$n §5=$t5 §7=$t7 disagree" >&2; exit 1; }
done

echo 'Act 18 §5/§7 terminal agreement smoke passed'
    )
    ;;

  founder-incidents-smoke.sh)
    shift
    (
#!/bin/sh
# Act 35 §7(4): the Founder-found incident ledger counts an incident once under
# its first durable record, keeps it until an independent disposition, and
# reports each open incident plus the trend. Reporting only, never a gate.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
export VICHE_STATE_ROOT="$d/state"
tool="$repo/government/founder-incidents.py"
now=$(date +%s)

python3 "$tool" report --json | python3 -c '
import json,sys
x=json.load(sys.stdin)
assert x["open"] == [], x
assert x["trend"]["opened"] == 0 and x["trend"]["closed"] == 0, x
'

# An incident is recorded once even if the same report is recorded again.
python3 "$tool" record --id found-1 --source 'board:302/comment/abc' \
  --summary 'knowledge offices stopped unnoticed' --owner executive \
  --found-at 2026-12-03T18:30:00Z
python3 "$tool" record --id found-1 --source 'board:302/comment/abc' \
  --summary 'duplicate report' --owner executive >/dev/null
test "$(grep -c '"id": "found-1"' "$d/state/liveness/founder-found-incidents.jsonl")" -eq 1

python3 "$tool" report --json | python3 -c '
import json,sys
x=json.load(sys.stdin)
assert x["open"] == ["found-1"], x
assert x["errors"] == [], x
'
python3 "$tool" report --digest | grep -Fq 'Founder-found: 1 open [found-1], 30d +1/-0'

# A disposition needs an independent record and does not erase the opening.
python3 "$tool" dispose --id found-1 --disposition confirmed \
  --evidence 'records/JUDICIARY-x.md' --by judiciary
python3 "$tool" report --json | python3 -c '
import json,sys
x=json.load(sys.stdin)
assert x["open"] == [], x
assert x["trend"]["opened"] == 1 and x["trend"]["closed"] == 1, x
'
# A second disposition for the same incident is refused.
if python3 "$tool" dispose --id found-1 --disposition withdrawn \
     --evidence other --by clerk 2>/dev/null; then
  echo 'a second disposition must be refused' >&2; exit 1
fi
# An unknown incident is refused, not invented.
if python3 "$tool" dispose --id nope --disposition withdrawn \
     --evidence other --by clerk 2>/dev/null; then
  echo 'an unknown incident must be refused' >&2; exit 1
fi

# A corrupt ledger row is an error, never silently dropped or shown as clean.
printf 'not json\n' >> "$d/state/liveness/founder-found-incidents.jsonl"
python3 "$tool" report --json | python3 -c '
import json,sys
x=json.load(sys.stdin)
assert x["errors"], x
'
python3 "$tool" report --digest | grep -Fq 'ledger unreadable'
echo 'founder-incidents smoke: ok'
    )
    ;;

  outcome-metrics-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
root=$(CDPATH= cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir -p "$tmp/state/branches" "$tmp/bin"
cat > "$tmp/bin/antonina" <<'EOF'
#!/bin/sh
case "$*" in
  "agent list --finished --page 1 --limit 500 --json")
    printf '%s\n' '{"agents":[{"title":"Viche: Clerk","state":"clearexit","finished_at":1792774800},{"title":"SoringP1 proof attempt","state":"failed","finished_at":1792774800}],"unreadable":[]}' ;;
  "board list --state open --page 1 --json")
    printf '%s\n' '[{"title":"Viche: unfinished mandate"},{"title":"SoringP1: theorem remains open"}]' ;;
  *) echo "unexpected test call: $*" >&2; exit 2 ;;
esac
EOF
chmod +x "$tmp/bin/antonina"
printf '%s\n' '{"branch":"legislature","readiness":"running","observed_at":1792774800}' > "$tmp/state/branches/legislature.json"
printf '%s\n' '{"branch":"executive","readiness":"ready","observed_at":1792774800}' > "$tmp/state/branches/executive.json"
printf '%s\n' '{"branch":"judiciary","readiness":"running","observed_at":1792774800}' > "$tmp/state/branches/judiciary.json"
VICHE_METRICS_NOW=1792774900 VICHE_TOWN_ROOT="$root" \
VICHE_STATE_ROOT="$tmp/state" VICHE_METRICS_ANTONINA="$tmp/bin/antonina" \
python3 "$root/government/measurements.py" outcomes > "$tmp/output"
python3 - "$tmp/state/institutional-outcomes/latest.json" <<'PY'
import json,sys
x=json.load(open(sys.argv[1]))
assert x['agents']['total']==2,x['agents']
assert x['agents']['by_process_outcome']=={'failed':1,'clearexit':1}
assert x['agents']['caveat'].find('NOT prove')>=0
assert x['board']['open_by_project']=={'Viche':1,'SoringP1':1}
assert x['branches']['legislature']['readiness']=='running'
assert x['delivery_verified_by_this_probe'] is False
assert x['no_prescriptive_quota'] is True
PY
# Unavailable agent inventory cannot silently become a green zero.
printf '#!/bin/sh\nexit 1\n' > "$tmp/bin/antonina"
VICHE_METRICS_NOW=1792774961 VICHE_TOWN_ROOT="$root" \
VICHE_STATE_ROOT="$tmp/state" VICHE_METRICS_ANTONINA="$tmp/bin/antonina" \
python3 "$root/government/measurements.py" outcomes > "$tmp/output"
python3 - "$tmp/state/institutional-outcomes/latest.json" <<'PY'
import json,sys
x=json.load(open(sys.argv[1]))
assert x['agents']['telemetry']=='unavailable',x['agents']
assert 'outcome_measurement_incomplete' in x['signals_for_inquiry_not_verdicts']
PY
echo 'Viche outcome feedback smoke passed'
    )
    ;;

  oversight-release-signal-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic test for the CA-M delivery-age signal (oversight incident 1792107382).
#
# The watchdog's delivery signal must reflect the NEWEST commit across
# origin/main AND every origin/release/* ref, not origin/main alone. This proves:
#   (A) a fresh commit on origin/release/* suppresses the false positive even
#       when origin/main is stale (the 1792107382 measurement artifact);
#   (B) a genuinely idle repo (main AND release both stale) still triggers;
#   (C) origin/main alone is still measured (stale main, no release refs -> signal;
#       fresh main, no release refs -> no signal).
#
# POSIX /bin/sh only; no bashisms. Uses the same mock-antonina pattern as
# tests/oversight-smoke.sh.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM

mkdir -p "$scratch/bin" "$scratch/town/records" "$scratch/state"

# --- mock antonina (board list + agent status) ---
cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
"board list") printf '%s\n' "$MOCK_BOARD" ;;
"agent status") printf '{"state":"running","last_activity_at":%s,"backend_error":{"classification":"none"}}\n' "$LAST" ;;
*) exit 90 ;;
esac
MOCK
chmod +x "$scratch/bin/antonina"

VICHE_OVERSIGHT_ISSUE_PATTERN=Kawun
MOCK_BOARD='[{"number":1,"title":"Kawun: delivery"}]'
LAST=2000000000
PATH=$scratch/bin:$PATH
export PATH MOCK_BOARD LAST

NOW=2000000000
VICHE_OVERSIGHT_NOW=$NOW
mkdir -p "$scratch/town/government"
dash "$repo/tests/cases-governance.sh" --appointment-stub > "$scratch/town/government/appointments.sh"
chmod +x "$scratch/town/government/appointments.sh"
VICHE_TOWN_ROOT=$scratch/town
VICHE_STATE_ROOT=$scratch/state
VICHE_OVERSIGHT_REPO=$scratch/kawun
VICHE_TOWNHALL_ID=302
VICHE_OVERSIGHT_FETCH=0
export VICHE_OVERSIGHT_NOW VICHE_TOWN_ROOT VICHE_STATE_ROOT VICHE_OVERSIGHT_REPO
export VICHE_TOWNHALL_ID VICHE_OVERSIGHT_FETCH

kawun=$scratch/kawun
incident=$scratch/state/oversight/incident.json

# build_case <main_epoch> <release_epoch|empty>
# Creates a Kawun-like repo. The release commit is a child of the main commit,
# mirroring the real repo where the release line is ahead of main.
build_case() {
    rm -rf "$kawun"
    git init -q "$kawun"
    GIT_AUTHOR_DATE="@$1 +0000" GIT_COMMITTER_DATE="@$1 +0000" \
        git -C "$kawun" -c user.email=t@t -c user.name=t commit -q --allow-empty -m m
    main_sha=$(git -C "$kawun" rev-parse HEAD)
    git -C "$kawun" update-ref refs/remotes/origin/main "$main_sha"
    if [ -n "${2:-}" ]; then
        GIT_AUTHOR_DATE="@$2 +0000" GIT_COMMITTER_DATE="@$2 +0000" \
            git -C "$kawun" -c user.email=t@t -c user.name=t commit -q --allow-empty -m r
        rel_sha=$(git -C "$kawun" rev-parse HEAD)
        git -C "$kawun" update-ref refs/remotes/origin/release/along-long-namespace "$rel_sha"
    fi
}

run_watch() {
    rm -rf "$scratch/state/oversight"
    /bin/sh "$repo/government/board-trail.sh" watch >/dev/null 2>&1
}

DAY=86400

# (A) fresh release line, stale main -> false positive SUPPRESSED.
#     main ~2.3 days old, release 60s old. delivery_age=60 (<DAY), main_age>DAY.
build_case $((NOW - 200000)) $((NOW - 60))
run_watch
if [ -e "$incident" ]; then
    echo "FAIL (A): fresh release line must suppress no_recent_main_commit" >&2
    exit 1
fi
echo "PASS (A): fresh origin/release/* commit suppresses the false positive"

# (B) genuinely idle: main AND release both stale -> still triggers.
#     main ~4.6 days, release ~2.3 days (newer than main, still >DAY).
build_case $((NOW - 400000)) $((NOW - 200000))
run_watch
jq -e --argjson now "$NOW" '.signals | index("no_recent_main_commit")' "$incident" >/dev/null
jq -e --argjson now "$NOW" '.local_delivery_commit_age_seconds >= 86400' "$incident" >/dev/null
echo "PASS (B): idle repo (main+release stale) still triggers; delivery_age>=86400"

# (C1) origin/main alone, stale, no release refs -> still triggers (no weakening).
build_case $((NOW - 400000)) ""
run_watch
jq -e '.signals | index("no_recent_main_commit")' "$incident" >/dev/null
jq -e '.local_main_commit_age_seconds >= 86400' "$incident" >/dev/null
echo "PASS (C1): stale origin/main with no release refs still triggers"

# (C2) origin/main alone, fresh, no release refs -> no signal.
build_case $((NOW - 60)) ""
run_watch
if [ -e "$incident" ]; then
    echo "FAIL (C2): fresh origin/main must not trigger" >&2
    exit 1
fi
echo "PASS (C2): fresh origin/main with no release refs does not trigger"

echo 'Oversight release-signal smoke checks passed'
    )
    ;;

  randomized-audit-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/bin" "$scratch/state/oversight" "$scratch/seats/branches/judiciary" "$scratch/town/records"
printf 'charter fixture\n' > "$scratch/charter"
printf 'observation\n' > "$scratch/state/oversight/observations.tsv"
: > "$scratch/town/records/SUMMONED.txt"
cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
"board list")
  case "$*" in
    *"--state closed"*) echo '[{"number":8,"title":"Claimed completed work"}]' ;;
    *"--page 1"*) echo '[{"number":301,"title":"SoringP1"},{"number":155,"title":"Kawun"},{"number":66,"title":"Other task"},{"number":302,"title":"Town Hall"}]' ;;
    *) echo '[]' ;;
  esac ;;
"board show")
  echo '{"body":"Execution host: billy-dev. Independent task.","messages":[{"author":"Vitalik","body":"Carry out assigned work."}]}' ;;
"agent list")
  echo '{"agents":[{"id":"c1e00008"}],"unreadable":0}' ;;
"agent status")
  echo '{"state":"idle","model":"test-provider/example","variant":"low"}' ;;
"agent new")
  printf "generated-audit-agent-1\n" ;;
"agent run")
  printf 'invoked\n' >> "$DISPATCHES" ;;
*) echo "unexpected mock call: $*" >&2; exit 90 ;;
esac
MOCK
chmod +x "$scratch/bin/antonina"
PATH=$scratch/bin:$PATH
VICHE_STATE_ROOT=$scratch/state
VICHE_TOWN_ROOT=$repo
VICHE_SEATS_ROOT=$scratch/seats
VICHE_CONSTITUTION=$scratch/charter
VICHE_OVERSIGHT_NOW=2000000000
VICHE_AUDIT_EVIDENCE_DEADLINE=7200
DISPATCHES=$scratch/dispatches
export PATH VICHE_STATE_ROOT VICHE_TOWN_ROOT VICHE_SEATS_ROOT VICHE_CONSTITUTION VICHE_OVERSIGHT_NOW VICHE_AUDIT_EVIDENCE_DEADLINE DISPATCHES
python3 "$repo/government/audit-accountability.py" select > "$scratch/sample"
jq -e '.universe.ignored_work==4 and .universe.claimed_delivery==1 and .universe.government_decision>0 and (.cases|length)==4 and ([.cases[].case_id]|unique|length)==4' "$scratch/sample" > /dev/null
jq -e '([.cases[].population]|sort)==["claimed_delivery","government_decision","ignored_work","ignored_work"]' "$scratch/sample" >/dev/null
# All selections happen from board, independent of executive supplied task claims.
[ "$(find "$scratch/state/oversight/random/cases" -type f | wc -l)" -eq 4 ]
/bin/sh "$repo/government/audit-cycle.sh"
[ "$(wc -l < "$DISPATCHES")" -eq 1 ]
# Both ordinary oversight and randomized findings are linked to evidence.
id=$(jq -r '.cases[0].case_id' "$scratch/sample")
python3 "$repo/government/audit-accountability.py" report --case "$id" --verdict finding --evidence "commit:abc" >/dev/null
python3 "$repo/government/audit-accountability.py" check > "$scratch/check"
jq -e '[.signals[].type]|index("unresolved_finding")' "$scratch/check" >/dev/null
python3 "$repo/government/audit-accountability.py" report --case "$id" --verdict verified_fixed --evidence "commit:def" >/dev/null
python3 "$repo/government/audit-accountability.py" check > "$scratch/check"
jq -e '(.signals|length==0)' "$scratch/check" >/dev/null
VICHE_OVERSIGHT_NOW=2000010000
export VICHE_OVERSIGHT_NOW
python3 "$repo/government/audit-accountability.py" check > "$scratch/check"
jq -e '[.signals[].type]|index("unreported_sample")' "$scratch/check" >/dev/null
[ -s "$scratch/state/oversight/random/incident.json" ]
echo 'Randomized audit selection and accountability smoke passed'
    )
    ;;
  *) echo "Usage: $0 --list | TEST-NAME" >&2; exit 2 ;;
esac
