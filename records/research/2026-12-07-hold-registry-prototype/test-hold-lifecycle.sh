#!/bin/sh
# Act 35 §6(4) hold registry: can a hold's lifecycle be exercised?
#
# The reader understands status=active|cleared|expired|renewed|replaced and the
# writer can create an active record. This test asks the next question: can any
# shipped program move an existing record out of active before it expires, or
# record the renewal/approval §6(2) describes?
#
# It sources the canonical helper rather than re-implementing the reader, so it
# tests the landed code. It is hermetic: every record lives under a mktemp dir.
set -u
repo=$(CDPATH= cd "$(dirname "$0")/../../.." && pwd -P)
. "$repo/government/office-continuity.sh"

BASE=$(mktemp -d "${TMPDIR:-/tmp/opencode}/hold-lifecycle-XXXXXX") || exit 1
trap 'rm -rf "$BASE"' EXIT PIPE HUP INT TERM
L=$BASE/liveness
mkdir -p "$L"

pass=0; fail=0
ok()  { pass=$((pass + 1)); printf 'PASS %s\n' "$1"; }
bad() { fail=$((fail + 1)); printf 'FAIL %s: %s\n' "$1" "$2"; }

now=$(date +%s)

# 1. The writer creates a complete record and the reader blocks on it.
oc_record_hold "$L" demo h1 demo-owner "first reason" "dispatch-gate.sh" 3600 || bad "writer exits 0" "oc_record_hold failed"
rec=$L/holds/demo/h1.hold
missing=
for field in office id owner reason start expiry enforcement status; do
  grep -q "^$field=" "$rec" 2>/dev/null || missing="$missing $field"
done
[ -z "$missing" ] && ok "writer records office/id/owner/reason/start/expiry/enforcement/status" \
  || bad "writer records every field" "missing:$missing"
out=$(hold_blocks demo "$L"); rc=$?
[ "$rc" = 0 ] && ok "positive control: complete record blocks (exit 0)" \
  || bad "positive control" "exit $rc: $out"

# 2. Re-writing the same hold id cannot change its state: the writer is
#    idempotent and returns success without touching the record.
before=$(cksum < "$rec")
oc_record_hold "$L" demo h1 demo-owner "SECOND REASON" "dispatch-gate.sh" 60
after=$(cksum < "$rec")
[ "$before" = "$after" ] && ok "writer is idempotent: same id is not rewritten" \
  || bad "writer is idempotent" "record changed"
grep -q '^reason=first reason$' "$rec" && ok "idempotent write kept the original reason" \
  || bad "idempotent write kept the original reason" "$(cat "$rec")"

# 3. The reader supports cleared/expired/renewed/replaced, but nothing shipped
#    produces those states. If a future helper appears, update the note.
for fn in oc_clear_hold oc_renew_hold oc_expire_hold oc_archive_hold; do
  if command -v "$fn" >/dev/null 2>&1; then
    bad "no lifecycle helper $fn" "found $fn; the note's finding may be fixed"
  else
    ok "no lifecycle helper named $fn"
  fi
done

# 4. A cleared record for the same office does NOT unblock the still-active one.
printf 'office=demo\nid=h1-cleared\nowner=demo-owner\nreason=resolved\nstart=%s\nexpiry=%s\nenforcement=none\nstatus=cleared\n' \
  "$now" "$((now + 3600))" > "$L/holds/demo/h1-cleared.hold"
out=$(hold_blocks demo "$L"); rc=$?
[ "$rc" = 0 ] && ok "a cleared sibling record does not unblock an active hold" \
  || bad "cleared sibling" "exit $rc: $out"

# 5. At expiry the hold stops blocking by wall clock, but the durable record
#    still says active: no program transitions it to expired/cleared.
oc_record_hold "$L" short h2 short-owner "short" "dispatch-gate.sh" 1
sleep 2
out=$(hold_blocks short "$L"); rc=$?
[ "$rc" = 1 ] && ok "expired administrative hold stops blocking (exit 1)" \
  || bad "expired administrative hold" "exit $rc: $out"
printf '%s' "$out" | grep -q HOLD-EXPIRED && ok "expired hold is still reported as expired" \
  || bad "expired hold reported" "$out"
grep -q '^status=active$' "$L/holds/short/h2.hold" && ok "expired record is still status=active (no transition)" \
  || bad "expired record status" "$(cat "$L/holds/short/h2.hold")"

# 6. The only way to retire a record early is to move it by hand: there is no
#    exported archive operation. Demonstrate that the move is what unblocks.
mv "$L/holds/demo/h1.hold" "$BASE/h1.archived"
out=$(hold_blocks demo "$L"); rc=$?
[ "$rc" = 1 ] && ok "manual move out of the registry is the only early retirement" \
  || bad "manual move" "exit $rc: $out"

printf '\n%d passed, %d failed\n' "$pass" "$fail"
[ "$fail" = 0 ]
