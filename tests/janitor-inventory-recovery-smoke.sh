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
python3 -c "compile(open('$root/government/economy-resources.py').read(), 'economy-resources.py', 'exec')"

# Load-aware inventory budget: scales with load, hard ceiling, other modes fixed.
python3 - "$root/government/economy-resources.py" <<'PY'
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

echo 'janitor inventory recovery smoke passed'
