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
