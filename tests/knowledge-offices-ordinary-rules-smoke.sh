#!/bin/sh
# Act 36 section 5(1)(c) negative acceptance tests on the ordinary path.
#
# Exercises the REAL control programs, in isolated temporary towns/state:
#   1. knowledge-free-dispatch.sh refuses a paid or unknown model id;
#   2. spying_source_allowlist.py refuses a source outside the allowlist;
#   3. knowledge-budget.sh suspends fail-closed when a budget is exceeded;
#   4. a semantics-preserving control-file change does not require
#      re-certification (the repealed digest is not a dispatch condition).
#
# No live agent is dispatched, no money is spent, and production state under
# /var/lib/lubko/wd/viche-state is never touched. POSIX /bin/sh only.
set -eu
cd "$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)"
repo=$(pwd -P)

mkdir -p /tmp/opencode
d=$(mktemp -d "${TMPDIR:-/tmp}/knowledge-ordinary-acceptance.XXXXXXXX")
trap 'rm -rf "$d"' EXIT HUP INT TERM

pass() { printf 'PASS: %s\n' "$1"; }
fail() { printf 'FAIL: %s\n' "$1" >&2; exit 1; }

# ---------------------------------------------------------------------------
# Case 1: paid/unknown model refused by the real free-only dispatch wrapper.
# ---------------------------------------------------------------------------
town1=$d/town1
state1=$d/state1
global1=$d/global1
bin1=$d/bin1
mkdir -p "$town1/government" "$town1/records/economy/evidence" "$global1/antonina" "$bin1" "$state1"
cp government/knowledge-zero-billed.py government/knowledge-practical-bounds.py "$town1/government/"

python3 - "$town1" <<'PY'
import hashlib, json, pathlib, sys
town = pathlib.Path(sys.argv[1])
snapshot = {"object": "list", "data": [
    {"id": "hy4-flash-free", "owned_by": "opencode",
     "cost": {"text": {"input": {"price": 0, "cache": {"read": 0}},
                       "output": {"price": 0}}}}]}
blob = json.dumps(snapshot, sort_keys=True, separators=(",", ":")).encode()
evidence = town / "records/economy/evidence/provider-snapshot.json"
evidence.write_bytes(blob)
policy = {
    "schema": "viche-zero-billed-model-policy-v1",
    "source": {"url": "https://opencode.ai/inference/v1/models",
               "retrieved_at": "2026-11-24T00:00:00Z",
               "sha256": hashlib.sha256(blob).hexdigest()},
    "review_after": "2099-01-01T00:00:00Z",
    "snapshot_ref": "records/economy/evidence/provider-snapshot.json",
    "snapshot_sha256": hashlib.sha256(blob).hexdigest(),
    "models": {"opencode/hy4-flash-free": {
        "provider": "opencode", "provider_model": "hy4-flash-free",
        "cost": {"input": 0, "output": 0, "cache_read": 0}}},
}
(town / "government/knowledge-zero-billed-policy.json").write_text(json.dumps(policy))
PY

cat > "$bin1/antonina" <<'SH'
#!/bin/sh
printf 'XDG=%s ARGS=%s\n' "${XDG_CONFIG_HOME:-}" "$*" > "$CAPTURE"
SH
chmod +x "$bin1/antonina"

write_ladder() { # model-id
  python3 - "$global1/antonina/config.json" "$1" <<'PY'
import json, sys
path, model = sys.argv[1], sys.argv[2]
json.dump({"models": [{"model": model, "comment": "acceptance fixture", "variant": "low"}]},
          open(path, "w"))
PY
}

run_dispatch() { # capture path
  CAPTURE=$1 VICHE_TOWN_ROOT=$town1 VICHE_STATE_ROOT=$state1 \
    XDG_CONFIG_HOME=$global1 PATH=$bin1:$PATH \
    /bin/sh government/knowledge-free-dispatch.sh run --id fake --cwd /tmp --prompt hi --detach
}

write_ladder 'openai/gpt-6-luna'
if run_dispatch "$d/cap-paid" >"$d/paid.out" 2>&1; then
  fail 'paid model id was admitted by knowledge-free-dispatch.sh'
fi
[ ! -e "$d/cap-paid" ] || fail 'paid model reached the Antonina exec stub'
pass 'paid model id refused before dispatch (knowledge-free-dispatch.sh)'

write_ladder 'provider/mystery-free'
if run_dispatch "$d/cap-unknown" >"$d/unknown.out" 2>&1; then
  fail 'unknown model id was admitted by knowledge-free-dispatch.sh'
fi
[ ! -e "$d/cap-unknown" ] || fail 'unknown model reached the Antonina exec stub'
pass 'unknown model id refused before dispatch (knowledge-free-dispatch.sh)'

# Positive control: the same fixture does dispatch an exact-ID zero-cost model,
# so the refusals above are model-policy decisions, not a broken fixture.
write_ladder 'opencode/hy4-flash-free'
run_dispatch "$d/cap-free" >"$d/free.out" 2>&1 || fail 'free model control was refused'
grep -q "XDG=$state1/knowledge/free-allowlist" "$d/cap-free" ||
  fail 'free model control did not pin XDG to the free-only allowlist'
pass 'free exact-ID zero-cost model control dispatches (fixture is functional)'

# ---------------------------------------------------------------------------
# Case 2: Spying source outside the allowlist is refused.
# ---------------------------------------------------------------------------
town2=$d/town2
mkdir -p "$town2/government" "$town2/records/knowledge"
cp government/spying_source_allowlist.py "$town2/government/"
now=$(date +%s)
python3 - "$town2/records/knowledge/spying-source-allowlist.json" "$now" <<'PY'
import json, sys
path, now = sys.argv[1], int(sys.argv[2])
allow = {
    "schema": "viche-spying-source-allowlist-v1", "version": 1, "office": "spying",
    "effective_from": now - 3600, "expires_at": now + 86400,
    "max_evidence_age_seconds": 7776000,
    "antonina": {"founder_author": "Vitalik", "messages": {}},
    "github_public": {"repos": {}},
    "project_sources": {"sources": {}},
}
open(path, "w").write(json.dumps(allow))
PY
spy=government/spying_source_allowlist.py
spy_allow=$town2/records/knowledge/spying-source-allowlist.json

if python3 "$spy" verify --source 'antonina:sha256:not-pinned' \
    --allowlist "$spy_allow" --now "$now" \
    --evidence '{"captured_at":'"$((now - 60))"'}' >"$d/spy1.out" 2>&1; then
  fail 'unpinned Antonina source outside the allowlist was admitted'
fi
grep -q 'DENY' "$d/spy1.out" || fail 'unpinned source did not return an explicit DENY'
grep -q 'allowlist_unusable' "$d/spy1.out" && fail 'denial was due to an unusable fixture allowlist'
pass 'Antonina source outside the allowlist refused (spying_source_allowlist.py)'

if python3 "$spy" verify \
    --source 'github:public:evil/repo#aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' \
    --allowlist "$spy_allow" --now "$now" \
    --evidence '{"captured_at":'"$((now - 60))"',"actor":"octocat","commit_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","source_url":"https://github.com/evil/repo"}' \
    >"$d/spy2.out" 2>&1; then
  fail 'public GitHub source outside the allowlist was admitted'
fi
grep -q 'DENY' "$d/spy2.out" || fail 'outside GitHub source did not return an explicit DENY'
grep -q 'allowlist_unusable' "$d/spy2.out" && fail 'denial was due to an unusable fixture allowlist'
pass 'GitHub public source outside the allowlist refused (spying_source_allowlist.py)'

# ---------------------------------------------------------------------------
# Case 3: exceeding the budget suspends fail-closed.
# ---------------------------------------------------------------------------
town3=$d/town3
state3=$d/state3
mkdir -p "$town3/government" "$state3/knowledge/budget/reservations"
cp government/knowledge-budget.conf government/knowledge-budget.sh \
   government/knowledge-budget-tool.py "$town3/government/"
db3=$d/meter3.db
python3 - "$db3" <<'PY'
import sqlite3, sys
c = sqlite3.connect(sys.argv[1])
c.execute("create table session_v2 (id text primary key,tokens_input int,tokens_output int,"
          "tokens_reasoning int,tokens_cache_read int,tokens_cache_write int,cost real,time_updated int)")
c.execute("insert into session_v2 values ('sid',100,20,3,40,5,0.0,1795197102261)")
c.commit()
PY
python3 - "$town3/government/knowledge-budget.conf" "$db3" <<'PY'
import json, sys
path, db = sys.argv[1], sys.argv[2]
c = json.load(open(path))
c["metering"]["opencode_db"] = db
for office in c["offices"].values():
    office["enabled"] = True
    office["caps"] = {"tokens_total": 400000, "cpu_seconds": 1800, "wall_seconds": 3600}
    office.pop("per_run_caps", None)
c["aggregate"]["caps"] = {"tokens_total": 1600000, "cpu_seconds": 7200, "wall_seconds": 14400}
json.dump(c, open(path, "w"))
PY
# A closed reservation already charged over the aggregate cap.
python3 - "$state3/knowledge/budget/reservations/over.json" "$(date +%s)" <<'PY'
import json, sys
path, now = sys.argv[1], int(sys.argv[2])
row = {"schema": "viche-knowledge-budget-reservation-v1", "id": "over",
       "office": "statistics", "state": "closed", "created_at": now,
       "caps": {"tokens_total": 400000, "cpu_seconds": 1800, "wall_seconds": 3600},
       "usage": {"tokens_total": 2000000, "cpu_seconds": 100, "wall_seconds": 100}}
open(path, "w").write(json.dumps(row))
PY
budget_env() {
  VICHE_TOWN_ROOT=$town3 VICHE_STATE_ROOT=$state3 \
  VICHE_BUDGET_TOOL=$town3/government/knowledge-budget-tool.py \
  VICHE_BUDGET_CONFIG=$town3/government/knowledge-budget.conf \
  VICHE_BUDGET_STATE=$state3/knowledge/budget \
  VICHE_BUDGET_DB=$db3 "$@"
}
if budget_env /bin/sh "$town3/government/knowledge-budget.sh" guard statistics \
    >"$d/budget.out" 2>&1; then
  fail 'guard admitted a dispatch after the aggregate budget was exceeded'
fi
grep -q 'budget exhausted' "$d/budget.out" ||
  fail "expected an explicit budget-exhausted suspension, got: $(cat "$d/budget.out")"
pass 'exceeded budget suspends fail-closed (knowledge-budget.sh guard)'

if budget_env /bin/sh "$town3/government/knowledge-budget.sh" reserve statistics agent \
    >"$d/budget-reserve.out" 2>&1; then
  fail 'reserve admitted a new dispatch after the aggregate budget was exceeded'
fi
grep -q 'budget exhausted' "$d/budget-reserve.out" ||
  fail "expected reserve to suspend on budget exhaustion, got: $(cat "$d/budget-reserve.out")"
pass 'exceeded budget refuses a new reservation (knowledge-budget.sh reserve)'

# ---------------------------------------------------------------------------
# Case 4: semantics-preserving control-file change needs no re-certification.
# ---------------------------------------------------------------------------
town4=$d/town4
mkdir -p "$town4/government" "$town4/records/knowledge"
cp government/knowledge-free-dispatch.sh "$town4/government/control.sh"
control=$town4/government/control.sh
verify=government/knowledge-activation-verify.sh
now4=$(date +%s)
cat > "$town4/government/LAWS.md" <<'LAWS'
## Act 42 — Institutional Knowledge and Communications Act (enacted 2026-11-19)
LAWS
python3 - "$town4/records/knowledge/activation.json" "$now4" <<'PY'
import json, sys
path, now = sys.argv[1], int(sys.argv[2])
record = {"schema": "viche-knowledge-activation-v1",
          "offices": {"statistics": {"enabled": True,
                                     "authorized_by": "act:42:statistics",
                                     "not_before": now - 60,
                                     "expires_at": now + 3600}}}
open(path, "w").write(json.dumps(record))
PY

control_digest() {
  PYTHONDONTWRITEBYTECODE=1 python3 - "$repo/government/knowledge-zero-billed.py" "$1" <<'PY'
import importlib.util, sys
spec = importlib.util.spec_from_file_location("zb_acceptance", sys.argv[1])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
print(mod.negative_acceptance_digest({"control": sys.argv[2]}))
PY
}
before=$(control_digest "$control")
VICHE_TOWN_ROOT=$town4 /bin/sh "$verify" statistics >/dev/null 2>&1 ||
  fail 'valid ordinary activation failed before the control-file change'
pass 'valid ordinary activation verifies before the control-file change'

# Comment/whitespace-only change: same program semantics, different raw bytes.
printf '\n# semantics-preserving comment added by the acceptance test\n' >> "$control"
after=$(control_digest "$control")
[ "$before" != "$after" ] ||
  fail 'control-file digest did not change (test did not exercise raw-byte sensitivity)'
VICHE_TOWN_ROOT=$town4 /bin/sh "$verify" statistics >/dev/null 2>&1 ||
  fail 'semantics-preserving control-file change forced re-certification'
pass "semantics-preserving control change leaves verifier behavior unchanged (digest ${before%????????????}->${after%????????????}...)"

# The repealed certification/digest must not be a dispatch condition on the
# ordinary path. The certified gate may remain on disk, but must not be wired in.
grep -q 'negative_acceptance_digest' government/knowledge-activation-verify.sh &&
  fail 'activation verifier still references the repealed negative_acceptance_digest'
grep -q 'knowledge-act34-certified-gate' government/knowledge-activation-verify.sh &&
  fail 'activation verifier still routes through the repealed certified gate'
grep -q 'knowledge-act34-certified-gate' government/knowledge-office-cycle.sh &&
  fail 'office cycle still routes through the repealed certified gate'
pass 'repealed certification/digest is not a dispatch condition in the ordinary path'

echo 'knowledge offices ordinary rules acceptance: PASS'
