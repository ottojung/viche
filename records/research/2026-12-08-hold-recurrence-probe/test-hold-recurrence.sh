#!/bin/sh
# Probe: can a cleared hold be raised again under the same id?
# Companion to records/research/2026-12-08-hold-recurrence-after-clear.md.
# Hermetic: sources the canonical helper; all state lives in one mktemp dir.
set -u
repo=$(CDPATH= cd "$(dirname "$0")/../../.." && pwd -P)
. "$repo/government/office-continuity.sh"

BASE=$(mktemp -d "${TMPDIR:-/tmp/opencode}/hold-recur-probe-XXXXXX") || exit 1
trap 'rm -rf "$BASE"' EXIT PIPE HUP INT TERM
L=$BASE/liveness
mkdir -p "$L"

pass=0; fail=0
ok()  { pass=$((pass + 1)); printf 'PASS %s\n' "$1"; }
bad() { fail=$((fail + 1)); printf 'FAIL %s: %s\n' "$1" "$2"; }

# Positive control: a live hold blocks.
oc_record_hold "$L" o h1 owner "first unsafe invocation" dispatch-gate.sh 3600
hold_blocks o "$L" >/dev/null; rc=$?
[ "$rc" = 0 ] && ok "an active hold blocks" || bad "an active hold blocks" "exit $rc"

# Clear it.
oc_clear_hold "$L" o h1 owner "reviewed and cleared"
hold_blocks o "$L" >/dev/null; rc=$?
[ "$rc" = 1 ] && ok "the clear retires the hold" || bad "the clear retires the hold" "exit $rc"

# Re-record the same id: the writer returns success but cannot re-raise it.
oc_record_hold "$L" o h1 owner "the condition returned" dispatch-gate.sh 3600
rr=$?
out=$(hold_blocks o "$L"); rc=$?
if [ "$rr" = 0 ] && [ "$rc" = 0 ]; then
  ok "re-recording the same id raises the hold again"
else
  bad "re-recording the same id raises the hold again" \
    "record rc=$rr, hold_blocks rc=$rc (1 = still clear) out=$out"
fi

# Even a later active record with the same id under a new filename is retired
# by the older clear event.
cp "$L/holds/o/h1.hold" "$L/holds/o/h1.gen2.hold"
out=$(hold_blocks o "$L"); rc=$?
if [ "$rc" = 0 ]; then
  ok "a later same-id generation blocks"
else
  bad "a later same-id generation blocks" "exit $rc out=$out"
fi

# Positive control: a new id is honoured.
oc_record_hold "$L" o h2 owner "recurrence with a new id" dispatch-gate.sh 3600
out=$(hold_blocks o "$L"); rc=$?
[ "$rc" = 0 ] && ok "a new id blocks (id-scoped, not a general failure)" \
  || bad "a new id blocks" "exit $rc out=$out"

printf '\n%d passed, %d failed\n' "$pass" "$fail"
[ "$fail" = 0 ]
