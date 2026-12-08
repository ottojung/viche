#!/bin/sh
# A periodic reconcile may hold the budget lock for a while. An office must
# wait out a bounded holder instead of being stranded, and a real timeout must
# be logged with a reason rather than looking like an unexplained refusal.
set -eu
cd "$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)"
ENGINE=$(pwd -P)/government/knowledge-budget.sh
TOOL=$(pwd -P)/government/knowledge-budget-tool.py
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/state/knowledge/budget/reservations" "$d/town/government"
cp government/knowledge-budget.conf "$d/town/government/"
export VICHE_TOWN_ROOT="$d/town" VICHE_STATE_ROOT="$d/state" VICHE_BUDGET_TOOL="$TOOL"

fail() { echo "FAIL: $*" >&2; exit 1; }

lock=$d/state/knowledge/budget/lock
holder=
# Hold the budget lock for N seconds; wait until it is actually held.
hold() {
  rm -f "$d/held"
  ( exec 9>>"$lock"; flock -x 9; : >"$d/held"; sleep "$1" ) &
  holder=$!
  i=0
  while [ ! -e "$d/held" ] && [ "$i" -lt 10 ]; do i=$((i+1)); sleep 1; done
  [ -e "$d/held" ] || fail "could not acquire the test lock"
}

# 1. A short holder is waited out when the configured wait is longer.
hold 3
start=$(date +%s)
VICHE_BUDGET_LOCK_WAIT=20 /bin/sh "$ENGINE" reconcile >/dev/null 2>&1 ||
  fail "reconcile gave up while the lock was still held"
elapsed=$(( $(date +%s) - start ))
[ "$elapsed" -ge 2 ] || fail "reconcile did not actually wait (${elapsed}s)"
wait "$holder"

# 2. A real timeout refuses with an explicit, logged reason.
hold 4
if VICHE_BUDGET_LOCK_WAIT=1 /bin/sh "$ENGINE" reconcile >/dev/null 2>"$d/err"; then
  fail "reconcile succeeded despite a held lock"
fi
grep -q "budget lock unavailable" "$d/err" ||
  fail "lock timeout was not explained: $(cat "$d/err")"
wait "$holder"

echo "knowledge-budget lock wait smoke: PASS"
