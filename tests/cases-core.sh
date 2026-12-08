#!/bin/sh
# Coherent core test cases. Each case runs in an isolated subshell.
# Run one by name, or --list for the canonical runner. No unpacking.
case "${1:-}" in
  --list)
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
      'unknown-status-transient-smoke.sh'
    printf '%s\n' 'boot-smoke.sh'
    printf '%s\n' 'resource-safety-smoke.sh'
    ;;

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
# surfaced instead of hidden. Unit test of government/agent-state.sh.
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
. "$repo/government/agent-state.sh"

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
    (government/"branch-liveness.sh").write_text(
        "#!/bin/sh\n"
        "if [ \"$1\" = legislature ]; then exit 0; fi\n"
        "sleep 8\nexit 7\n")
    (government/"oversight-watch.sh").write_text("#!/bin/sh\nsleep 8\nexit 9\n")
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
target=$here/digest-needs-supersession.py
# The regression test lands with the daily-digest fix in the separate delivery
# digest-needs-supersession-20261128. Until that delivery is on main, the pure
# helpers the test asserts do not exist there and running it would fail against
# the unfixed renderer, turning the canonical suite red (Act 21 section 1).
# Skip cleanly in that ordering; once the fix lands, the test runs on every pass.
if [ ! -f "$target" ]; then
    printf 'SKIP: %s not present (digest fix not yet landed)\n' "$target"
    exit 0
fi
exec python3 "$target"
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
gate="/bin/sh $repo/government/dispatch-gate.sh"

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
cp "$repo/government/appointments.sh" "$repo/government/handover.sh" \
  "$repo/government/terminal-appointment-evidence.sh" "$d/town/government/"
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
shown=$(/bin/sh "$d/town/government/handover.sh" show c1a00001 fresh-1)
printf '%s\n' "$shown" | grep -Fq 'HANDOVER NOTE (fresh session)'
printf '%s\n' "$shown" | grep -Fq 'NOT authority'
if printf '%s\n' "$shown" | grep -Fq 'successor:'; then echo 'note header leaked into prompt' >&2; exit 1; fi
test -z "$(/bin/sh "$d/town/government/handover.sh" show c1a00001 old-clerk)"
printf '{"state":"running","prompts":1}\n' > "$d/mock/fresh-1.json"
test -z "$(/bin/sh "$d/town/government/handover.sh" show c1a00001 fresh-1)"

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
gate="/bin/sh $repo/government/dispatch-gate.sh"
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
cat > "$scratch/town/government/branch-bootstrap.sh" <<'BOOT'
#!/bin/sh
mkdir -p "$VICHE_SEATS_ROOT/branches/innovation-centre"
BOOT
chmod +x "$scratch/town/government/branch-bootstrap.sh"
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
cp "$repo/tests/appointment-id-stub.sh" "$scratch/town/government/appointments.sh"
cp "$repo/government/AGENT-REPORTING-POLICY.md" "$scratch/town/government/AGENT-REPORTING-POLICY.md"
cp "$repo/government/git-workflow.py" "$scratch/town/government/git-workflow.py"
cp "$repo/government/agent-state.sh" "$scratch/town/government/agent-state.sh"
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
cp "$repo/government/INSTITUTIONAL-MANUAL.md" "$scratch/town/government/INSTITUTIONAL-MANUAL.md"
cp "$repo/government/AGENT-REPORTING-POLICY.md" "$scratch/town/government/AGENT-REPORTING-POLICY.md"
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
/bin/sh "$repo/government/branch-health.sh"
rm "$scratch/state/legislature/innovation-centre/health.json"
if /bin/sh "$repo/government/branch-health.sh" 2>/dev/null; then exit 1; fi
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
    python3 "$repo/government/institution-registry-reconcile.py" --print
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
cp "$repo/government/obligation-expiry.py" "$repo/government/terminal-continuity.sh" \
  "$repo/government/handoff-queue.sh" "$d/town/government/"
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
test "$(/bin/sh "$d/town/government/handoff-queue.sh" list-open "$d/town" | cut -f2)" = H-2-bbbb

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
/bin/sh "$repo/records/research/sample-metrics.sh" no-running-agents > "$scratch/sample"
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
/bin/sh "$repo/records/research/sample-metrics.sh" pgrep-unavailable > "$scratch/sample"
awk -F '\t' '
    NR == 1 { if (NF != 15) exit 1 }
    NR == 2 { if (NF != 15 || $6 != "0") exit 1 }
    END { if (NR != 2) exit 1 }
' "$scratch/sample"
echo 'Sampler empty-process checks passed'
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
cp "$repo/government/appointments.sh" "$repo/government/branch-bootstrap.sh" \
  "$repo/government/branch-liveness.sh" "$repo/government/executive-cycle.sh" \
  "$repo/government/office-continuity.sh" "$repo/government/handoff-queue.sh" \
  "$repo/government/predict-ledger.py" "$repo/government/board-query.py" \
  "$repo/government/git-workflow.py" "$repo/government/AGENT-REPORTING-POLICY.md" \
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
out=$(/bin/sh "$d/town/government/branch-liveness.sh" executive 2>&1) || {
  echo "$out" >&2
  echo "transient unknown marked the executive branch unhealthy" >&2
  exit 1
}
jq -e '.readiness=="ready" and .cycle_accepted==true' \
  "$d/state/branches/executive.json" >/dev/null

# 4. Persistent unknown in the supervisor: still unhealthy and no dispatch.
before=$(runs)
unknown_samples 99
if /bin/sh "$d/town/government/branch-liveness.sh" executive >/dev/null 2>&1; then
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
cp "$root/government/resource-safety.sh" "$town/government/resource-safety.sh"
cp "$root/government/sitting.sh" "$town/government/sitting.sh"
cp "$root/government/seats.tsv" "$town/government/seats.tsv"
# sitting.sh requires the Founder reporting policy; stage it or the integration
# step fails with "mandatory Founder agent policy missing".
cp "$root/government/AGENT-REPORTING-POLICY.md" "$town/government/AGENT-REPORTING-POLICY.md"

export VICHE_TOWN_ROOT=$town
export VICHE_STATE_ROOT=$state
export RESOURCE_SAFETY_CGROUP_DIR=$cgroup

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
/bin/sh "$town/government/resource-safety.sh" c1a00003
[ ! -f "$state/resource-safety/deferrals.log" ]

# 1b. Large reclaimable page cache does NOT defer (the bug being fixed).
printf 'anon 1073741824\nslab 0\nkernel_stack 0\nsock 0\nfile 6442450944\n' > "$cgroup/memory.stat"
printf '7516192768\n' > "$cgroup/memory.current"   # current shows only ~1 GiB free
/bin/sh "$town/government/resource-safety.sh" c1a00003   # must PASS (7 GiB unreclaimable-free)
[ ! -f "$state/resource-safety/deferrals.log" ]

# 2. Unreclaimable headroom below floor (1.5 GiB) -> defer (exit 1), low logged.
set_cgroup "$MAX" 6979321856            # headroom 1.5 GiB
if /bin/sh "$town/government/resource-safety.sh" c1a00003; then
    echo "Viche: FAIL - low headroom did not defer" >&2; exit 1
fi
[ -f "$state/resource-safety/deferrals.log" ]
grep -q 'seat=c1a00003' "$state/resource-safety/deferrals.log"
grep -q 'level=low' "$state/resource-safety/deferrals.log"

# 3. Headroom below critical (0.5 GiB) -> defer (exit 1), critical logged.
set_cgroup "$MAX" 8053063680            # headroom 0.5 GiB
if /bin/sh "$town/government/resource-safety.sh" c1a00003; then
    echo "Viche: FAIL - critical headroom did not defer" >&2; exit 1
fi
grep -q 'level=critical' "$state/resource-safety/deferrals.log"

# 4. No cgroup limit (memory.max = max) -> convene (exit 0), no new deferral.
before=$(wc -l < "$state/resource-safety/deferrals.log")
printf 'max\n' > "$cgroup/memory.max"
/bin/sh "$town/government/resource-safety.sh" c1a00003
[ "$(wc -l < "$state/resource-safety/deferrals.log")" -eq "$before" ]

# 5. Unreadable cgroup -> fail open (exit 0), no deferral.
rm -f "$cgroup/memory.max" "$cgroup/memory.current" "$cgroup/memory.stat"
/bin/sh "$town/government/resource-safety.sh" c1a00003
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

printf 'Viche: resource-safety guard defers below floor, passes when adequate, fails open on unreadable cgroup, and sitting.sh enforces it\n'
    )
    ;;
  *) echo "Usage: $0 --list | TEST-NAME" >&2; exit 2 ;;
esac
