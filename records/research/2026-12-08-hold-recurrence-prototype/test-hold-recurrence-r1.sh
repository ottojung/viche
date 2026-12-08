#!/bin/sh
# Prototype probe for R1 (temporal generation) in office-continuity-r1.sh.
# Companion to records/research/2026-12-08-hold-recurrence-prototype/RESULTS.md
# Hermetic: sources the patched copy; all state in one mktemp dir.
# Cases mirror the original recurrence probe, with case 2 (hand-copied bytes)
# reclassified: identical bytes/start are indistinguishable from the original
# record, so R1 must retire them; the writer path (case 3) is the real test.
set -u
here=$(CDPATH= cd "$(dirname "$0")" && pwd -P)
. "$here/office-continuity-r1.sh"
BASE=$(mktemp -d "${TMPDIR:-/tmp/opencode}/hold-r1-probe-XXXXXX") || exit 1
trap 'rm -rf "$BASE"' EXIT PIPE HUP INT TERM
L=$BASE/liveness; mkdir -p "$L"
pass=0; fail=0
ok() { pass=$((pass+1)); printf 'PASS %s\n' "$1"; }
bad() { fail=$((fail+1)); printf 'FAIL %s: %s\n' "$1" "$2"; }
chk() { # name expected_rc
  out=$(hold_blocks o "$L"); rc=$?
  if [ "$rc" = "$2" ]; then ok "$1"; else bad "$1" "exit $rc want $2 out=$out"; fi
}

oc_record_hold "$L" o h1 owner "first unsafe invocation" dispatch-gate.sh 3600
chk "an active hold blocks" 0

oc_clear_hold "$L" o h1 owner "reviewed and cleared"
chk "the clear retires the hold" 1

sleep 2
oc_record_hold "$L" o h1 owner "the condition returned" dispatch-gate.sh 3600
chk "re-recording the same id after the clear blocks again (R1)" 0

oc_clear_hold "$L" o h1 owner "reviewed and cleared again"
chk "a second clear retires the recurrence" 1

# Idempotence without a clear: second record must not duplicate or extend.
sleep 1
oc_record_hold "$L" o h2 owner "steady" dispatch-gate.sh 3600
n1=$(ls "$L/holds/o" | grep -c '^h2\.hold$')
oc_record_hold "$L" o h2 owner "steady again" dispatch-gate.sh 3600
chk "an un-cleared hold still blocks (idempotent writer)" 0
[ "$n1" = 1 ] && ok "idempotent writer wrote exactly one h2 record" || bad "idempotent writer" "n=$n1"

# Protected control: clear by non-competent office must not retire (canonical rule preserved).
oc_record_hold "$L" o hp owner "protected thing" dispatch-gate.sh 3600 1 judiciary
oc_clear_hold "$L" o hp stranger "bogus clear" 2>/dev/null || true
out=$(hold_blocks o "$L"); rc=$?
[ "$rc" = 0 ] && ok "non-competent clear does not retire a protected hold" || bad "protected clear guard" "exit $rc out=$out"

# Positive control: new id honoured.
oc_record_hold "$L" o h3 owner "fresh" dispatch-gate.sh 3600
chk "a new id blocks" 0

# Legacy compat: a hand-written clear event with no start retires any generation.
oc_record_hold "$L" o2 x1 owner "legacy target" dispatch-gate.sh 3600
printf 'office=o2\nid=legacy-clear\nowner=owner\nsupersedes=x1\n' > "$L/holds/o2/legacy.hold"
out=$(hold_blocks o2 "$L"); rc=$?
[ "$rc" = 1 ] && ok "legacy start-less clear event retires the hold" || bad "legacy clear" "exit $rc out=$out"

printf '\n%d passed, %d failed\n' "$pass" "$fail"
[ "$fail" = 0 ]
