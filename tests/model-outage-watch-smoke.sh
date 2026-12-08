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
