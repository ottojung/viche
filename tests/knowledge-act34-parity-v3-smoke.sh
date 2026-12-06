#!/bin/sh
# Hermetic Act 36 knowledge-office dispatch smoke suite.
# Act 36 repealed the Act 34 shared certification and raw-byte control
# repetition as dispatch conditions. These cases assert that certification-only
# defects no longer stop dispatch, that preserved controls still do, and that a
# semantics-preserving control repair needs no re-certification.
# Every town, board, appointment and codification below is synthetic and lives
# in a temp directory. No live law, permit, attestation, board action or
# activation is touched. Mock antonina is read-only, as in the legacy smoke.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/bin"
FIXTURE_NOW=$(date +%s)
export ACT34_FIXTURE_NOW="$FIXTURE_NOW"

cat > "$d/bin/antonina" <<'EOF'
#!/bin/sh
set -eu
case "$1 $2" in
  'board show')
    shift 2
    [ "$1" = --id ] || exit 2
    cat "$VICHE_STATE_ROOT/board/$2.json"
    ;;
  'agent status')
    shift 2
    [ "$1" = --id ] || exit 2
    printf '{"id":"%s","state":"idle"}\n' "$2"
    ;;
  *) exit 2;;
esac
EOF
chmod +x "$d/bin/antonina"

# The dispatch gate, wrapper and shared controls must not be mutated by a test.
legacy_files='government/knowledge-act34-gate.py tests/knowledge-act34-adaptive-smoke.sh government/knowledge-free-dispatch.sh tests/knowledge-free-dispatch-smoke.sh government/knowledge-practical-bounds.py government/knowledge-zero-billed-policy.json government/knowledge-zero-billed.py government/knowledge-office-cycle.sh records/economy/evidence/2026-11-24-provider-models.json records/economy/evidence/2026-11-24-go-provider-models.json'
(cd "$repo" && sha256sum $legacy_files) > "$d/legacy-before"

check_case() {
  variant=$1; expect=$2; marker=$3
  case_dir="$d/case-$variant"
  mkdir -p "$case_dir"
  python3 "$repo/tests/knowledge-act34-parity-v3-fixture.py" \
    "$repo" "$case_dir/town" "$case_dir/state" "$variant" > "$case_dir/facts.json"
  for office in statistics foresight strategy spying; do
    log="$case_dir/$office.log"
    if VICHE_TOWN_ROOT="$case_dir/town" VICHE_STATE_ROOT="$case_dir/state" \
       PATH="$d/bin:$PATH" XDG_CONFIG_HOME="$case_dir/global" \
       /bin/sh "$case_dir/town/government/knowledge-activation-verify.sh" "$office" \
       > "$log" 2>&1; then rc=0; else rc=$?; fi
    if [ "$expect" = pass ]; then
      [ "$rc" -eq 0 ] || { echo "FAIL $variant/$office expected PASS: $(cat "$log")" >&2; exit 1; }
    else
      [ "$rc" -ne 0 ] || { echo "FAIL $variant/$office expected fail-closed" >&2; exit 1; }
      if [ -n "$marker" ] && ! grep -q "$marker" "$log"; then
        echo "FAIL $variant/$office wrong refusal reason: $(cat "$log")" >&2; exit 1
      fi
    fi
  done
  echo "PASS: $variant ($expect)"
}

# Act 36: the Act 34 shared certification and raw-byte control repetition are
# no longer dispatch conditions. A refusal based only on those repealed grounds
# must not stop dispatch.
check_case pre-enactment pass ''
check_case valid pass ''
check_case canonical-evidence pass ''
check_case conflicting-evidence pass ''
# A comment-only control repair is semantics-preserving: no re-certification.
check_case repair pass ''
python3 - "$d/case-valid/facts.json" "$d/case-repair/facts.json" <<'PY'
import json,sys
a=json.load(open(sys.argv[1])); b=json.load(open(sys.argv[2]))
assert a['permits']==b['permits'], 'permit SHA256 changed across comment-only control refresh'
print('PASS: four permit SHA256 values unchanged across one semantics-preserving refresh')
PY
# Preserved free-only control: a policy that admits a nonzero-cost model dies.
check_case policy-bytes fail 'nonzero provider cost'
# A source-note-only change is semantics-preserving and needs no re-certification.
check_case policy-digest pass ''
# Certification authenticity, freshness and identity are repealed grounds.
check_case missing-cert pass ''
check_case stale-cert pass ''
check_case wrong-cert-schema pass ''
check_case forged-board pass ''
# Preserved identity and spending controls still stop dispatch.
check_case wrong-identity fail 'permit'
check_case wrong-signer fail 'budget'
check_case wrong-caps fail 'budget'
check_case wrong-per-run-caps fail 'budget'
check_case hold fail 'HOLD'
check_case hold-committed-deletion fail 'same-permit Judiciary disposition was deleted'
check_case no-review-48h fail '48h'
# Within the 48-hour after-start window, no filed disposition is not yet a stop.
check_case hold-local-missing pass ''
# Host/mission fields belonged to the repealed Act 34 permit/certification lane.
check_case wrong-host pass ''
check_case wrong-mission pass ''

# The canonical tests/run-all.sh loop already executes
# tests/knowledge-act34-adaptive-smoke.sh on every exact candidate. Running it
# here as well was a duplicate execution of the identical hermetic test: no
# extra assertion, only extra wall-clock inside the Act 21 bound. Keep the one
# canonical execution; this script's own 21 certified cases and legacy byte
# comparison remain fully in force.
(cd "$repo" && sha256sum $legacy_files) > "$d/legacy-after"
cmp "$d/legacy-before" "$d/legacy-after" || { echo 'FAIL: legacy bound bytes changed' >&2; exit 1; }
echo 'PASS: dispatch gate, test, wrapper and controls unchanged during the suite'
echo 'PASS: Act 36 knowledge-office dispatch hermetic suite'
