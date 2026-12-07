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
