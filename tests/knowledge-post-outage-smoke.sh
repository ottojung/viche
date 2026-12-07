#!/bin/sh
set -eu
cd "$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)"
repo=$(pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/town/government" "$d/town/records/knowledge" \
  "$d/seats/branches/statistics" "$d/state" "$d/bin" "$d/failing-post"
: > "$d/seats/branches/statistics/.git"
printf 'Synthetic charter fixture\n' > "$d/charter"
printf 'Synthetic reporting policy fixture\n' > "$d/town/government/AGENT-REPORTING-POLICY.md"
printf 'Synthetic governance fixture\n' > "$d/town/government/KNOWLEDGE-OFFICES.md"
printf '## Act 32 — Institutional Knowledge and Communications Act (enacted for test)\n' > "$d/town/government/LAWS.md"
printf 'Synthetic frozen baseline\n' > "$d/town/records/knowledge/baseline-20261119.json"
cp "$repo/government/post.py" "$repo/government/post_guard.py" "$repo/government/post-inbox-brief.sh" \
   "$repo/government/knowledge-activation-verify.sh" "$d/town/government/"
# Statistics dispatch now also requires a ready, source-attested preflight.
# Supply a green fixture so this test keeps checking its intended property
# (Post-outage independence), not the comparator gate itself.
cp "$repo/government/statistics-preflight.sh" \
   "$repo/government/statistics-evidence.py" "$d/town/government/"
mkdir -p "$d/town/records/knowledge/statistics-preflight-20261120-sources"
printf 'ready fixture\n' > "$d/town/records/knowledge/statistics-preflight-20261120-sources/src.json"
sha=$(sha256sum "$d/town/records/knowledge/statistics-preflight-20261120-sources/src.json" | cut -d' ' -f1)
size=$(stat -c %s "$d/town/records/knowledge/statistics-preflight-20261120-sources/src.json")
python3 - "$sha" "$size" > "$d/town/records/knowledge/statistics-trial-preflight-20261120.json" <<'PY'
import json, sys
sha, size = sys.argv[1], int(sys.argv[2])
gates = {k: {"status": "green", "owner": "independent-owner",
             "evidence_ref": "sha256:fixture"} for k in (
    "verified_numerator", "frozen_resource_denominator", "source_attestation",
    "budget_cap_enforcement", "executive_order", "judiciary_determination")}
json.dump({
    "schema": "viche-statistics-trial-preflight-1", "office": "statistics",
    "readiness": "ready", "gates": gates,
    "candidate_outcome": "x",
    "numerator": {"verified": True, "independent_verifier": "judiciary-fixture"},
    "denominator_statistical": "x",
    "negative_controls": ["x"], "observation_windows": "x", "comparison": "x",
    "falsifiers": ["x"], "missingness": ["x"],
    "denominator_resource": {
        "meter_available": True, "units": "usd", "tokens": 1,
        "machine_time": 1, "wall_time": 1, "reproducible": True,
        "source_snapshot": "src.json", "measured_at": "2026-11-20T00:00:00Z",
        "method": "fixture meter",
        "values": {"tokens": 1, "machine_time": 1, "wall_time": 1}},
    "sources": [{"snapshot": "src.json", "sha256": sha, "size_bytes": size}],
}, sys.stdout, sort_keys=True)
PY
cat > "$d/town/government/branch-bootstrap.sh" <<'SH'
#!/bin/sh
exit 0
SH
cat > "$d/town/government/appointments.sh" <<'SH'
#!/bin/sh
printf '%s\n' test-appointed-statistics
SH
cat > "$d/town/government/terminal-continuity.sh" <<'SH'
#!/bin/sh
echo 'Synthetic continuity: no holds'
SH
cat > "$d/bin/antonina" <<'SH'
#!/bin/sh
set -eu
case "$1 $2" in
  'agent status') echo '{"state":"idle","alive":false}' ;;
  'agent run') printf '%s\n' "$@" > "$MOCK_RUN_LOG"
                [ "${MOCK_RUN_FAIL:-0}" != 1 ] || exit 1 ;;
  *) exit 5 ;;
esac
SH
# This fixture tests Post independence, not free-model selection. Mock the
# mandatory dispatch wrapper explicitly; production must never bypass it.
cat > "$d/town/government/knowledge-free-dispatch.sh" <<'SH'
#!/bin/sh
[ "$1" = run ] || exit 2
shift
antonina agent run "$@"
SH
chmod +x "$d/town/government/knowledge-free-dispatch.sh"
chmod +x "$d/bin/antonina"
now=$(date +%s)
jq -n --argjson now "$now" '{
  schema:"viche-knowledge-activation-v1",
  offices:{statistics:{
    enabled:true,authorized_by:"act:32:statistics",
    not_before:($now-30),expires_at:($now+3600)
  }}}' > "$d/town/records/knowledge/activation.json"
export PATH="$d/bin:$PATH"
export VICHE_TOWN_ROOT="$d/town" VICHE_STATE_ROOT="$d/state"
export VICHE_SEATS_ROOT="$d/seats" VICHE_CONSTITUTION="$d/charter"
export VICHE_POST_DB="$d/failing-post" MOCK_RUN_LOG="$d/run.txt"
# The Post DB is a DIRECTORY, not a usable sqlite database. Core work must
# still dispatch, and the public preview must declare its uncertainty.
/bin/sh "$repo/government/knowledge-office-cycle.sh" statistics
test -s "$MOCK_RUN_LOG"
grep -Fq 'Post temporarily unavailable' "$MOCK_RUN_LOG"
jq -e '.status=="dispatched" and .verification=="not_established"' \
  "$d/state/knowledge/offices/statistics/health.json" > /dev/null
# A failed dispatch backs off instead of creating and rolling back a fresh
# reservation on every boot tick. The first failure is attempted; the second
# tick inside the backoff window does not launch anything.
rm -f "$d/state/knowledge/offices/statistics/last-dispatch"
: > "$MOCK_RUN_LOG"
MOCK_RUN_FAIL=1 /bin/sh "$repo/government/knowledge-office-cycle.sh" statistics || :
test -s "$MOCK_RUN_LOG"
test -s "$d/state/knowledge/offices/statistics/dispatch-backoff-until"
: > "$MOCK_RUN_LOG"
MOCK_RUN_FAIL=1 /bin/sh "$repo/government/knowledge-office-cycle.sh" statistics || :
test ! -s "$MOCK_RUN_LOG"
rm -f "$d/state/knowledge/offices/statistics/dispatch-backoff-until"
# A broken/forged communication channel cannot authorize an office; no law
# still means zero dispatches even when activation.json remains true.
: > "$MOCK_RUN_LOG"
printf '# No Act enacted\n' > "$d/town/government/LAWS.md"
rm -f "$d/state/knowledge/offices/statistics/last-dispatch"
/bin/sh "$repo/government/knowledge-office-cycle.sh" statistics
test ! -s "$MOCK_RUN_LOG"
echo 'knowledge office liveness independent of failed Post; enactment still required'
