#!/bin/sh
# Independent probe of the hold clear lifecycle after the 2026-12-08 deliveries
# (main 891a6a2e: hold-clear-lifecycle 4685dff7, hold-clear-competence a70ca2b5).
#
# Companion to records/research/2026-12-07-hold-registry-lifecycle-gap.md, whose
# O1 (append-only clear) has since been adopted by the Recovery Steward. This
# probe asks what the adopted lifecycle covers, and whether the remaining edge
# cases behave as the reader's comments claim. Hermetic: sources the canonical
# helper; every record lives under one mktemp dir.
set -u
repo=$(CDPATH= cd "$(dirname "$0")/../../.." && pwd -P)
. "$repo/government/office-continuity.sh"

BASE=$(mktemp -d "${TMPDIR:-/tmp/opencode}/hold-clear-probe-XXXXXX") || exit 1
trap 'rm -rf "$BASE"' EXIT PIPE HUP INT TERM
L=$BASE/liveness
mkdir -p "$L"

pass=0; fail=0
ok()  { pass=$((pass + 1)); printf 'PASS %s\n' "$1"; }
bad() { fail=$((fail + 1)); printf 'FAIL %s: %s\n' "$1" "$2"; }
now=$(date +%s)

# 1. Positive control for the adopted O1 lifecycle: clear retires the hold,
#    keeps the original bytes, and a repeated clear is not duplicated.
oc_record_hold "$L" lifecycle h1 lifecycle-owner "needs migration" dispatch-gate.sh 3600 || bad "writer succeeds" "oc_record_hold failed"
before=$(cksum < "$L/holds/lifecycle/h1.hold")
oc_clear_hold "$L" lifecycle h1 lifecycle-owner "migration done" || bad "clear exits 0" "oc_clear_hold failed"
out=$(hold_blocks lifecycle "$L"); rc=$?
[ "$rc" = 1 ] && ok "clear event retires the active hold" || bad "clear event retires the active hold" "exit $rc: $out"
after=$(cksum < "$L/holds/lifecycle/h1.hold")
[ "$before" = "$after" ] && ok "clear preserves the original record byte-for-byte" || bad "clear preserves original bytes" "record changed"
oc_clear_hold "$L" lifecycle h1 lifecycle-owner "repeated"
n=$(ls "$L/holds/lifecycle" | grep -c 'cleared')
[ "$n" = 1 ] && ok "repeated clear by the same owner is idempotent" || bad "repeated clear is idempotent" "found $n clear events"

# 2. protected_by equal to the holding office: the reader skips the
#    competence check (`pb != office`), so any clearer retires the control.
oc_record_hold "$L" selfprot h1 selfprot-owner "protected self" dispatch-gate.sh 3600 1 selfprot
cat > "$L/holds/selfprot/h1.$now.cleared.hold" <<EOF
office=selfprot
id=h1.$now.cleared
owner=unrelated-office
reason=unrelated hand-written clear
start=$now
expiry=$now
enforcement=hold_blocks
status=cleared
supersedes=h1
EOF
out=$(hold_blocks selfprot "$L"); rc=$?
if printf '%s' "$out" | grep -q 'HOLD-BLOCK'; then
  ok "protected_by==office: unrelated clear is ignored (hold still blocks)"
else
  bad "protected_by==office: unrelated clear is ignored" "exit $rc: $out"
fi

# 3. Two clearers in the same second: the clear event name is
#    <id>.<epoch>.cleared, so the second write replaces the first.
oc_record_hold "$L" race h2 race-owner "race" dispatch-gate.sh 3600
oc_clear_hold "$L" race h2 clearer-one "first"
oc_clear_hold "$L" race h2 clearer-two "second"
n=$(ls "$L/holds/race" | grep -c 'cleared')
[ "$n" = 2 ] && ok "two clearers in one second leave two durable events" \
  || bad "two clearers in one second leave two durable events" "found $n: $(ls "$L/holds/race")"

# 4. A superseding record that is itself void still retires its target.
oc_record_hold "$L" mal h3 mal-owner "target" dispatch-gate.sh 3600
printf 'office=mal\nid=bad-event\nsupersedes=h3\n' > "$L/holds/mal/bad-event.hold"
out=$(hold_blocks mal "$L")
if printf '%s' "$out" | grep -q 'HOLD-BLOCK'; then
  ok "a void superseding record does not retire an active hold"
else
  bad "a void superseding record does not retire an active hold" "target retired; output: $out"
fi

# 5. Renewal/expiry/archive: still no shipped writer for these states.
for fn in oc_renew_hold oc_expire_hold oc_archive_hold; do
  if command -v "$fn" >/dev/null 2>&1; then
    bad "no shipped $fn" "found $fn; the lifecycle note should be superseded"
  else
    ok "no shipped $fn"
  fi
done

# 6. A hand-written renewed event retires the old hold exactly like a clear:
#    the reader keys on supersedes=, not on status, so renewal has no distinct
#    effect and leaves no approval evidence.
oc_record_hold "$L" renew h4 renew-owner "renew me" dispatch-gate.sh 60
printf 'office=renew\nid=h4.renewed\nowner=renew-owner\nreason=renewal 1\nstart=%s\nexpiry=%s\nenforcement=hold_blocks\nstatus=renewed\nsupersedes=h4\n' \
  "$now" "$((now + 3600))" > "$L/holds/renew/h4.renewed.hold"
out=$(hold_blocks renew "$L"); rc=$?
[ "$rc" = 1 ] && ok "a renewed event retires the old record (same effect as clear)" \
  || bad "renewed event retires the old record" "exit $rc: $out"
grep -q 'approved_by' "$L/holds/renew/h4.renewed.hold" && ok "renewal records approval" \
  || bad "renewal records approval" "no approved_by field exists"

printf '\n%d passed, %d failed\n' "$pass" "$fail"
[ "$fail" = 0 ]
