#!/bin/sh
# Act 35 §6(4): the shared durable hold registry.
# Negative acceptance test: a void hold does not block dispatch. Positive
# control: a valid hold does. A malformed registry fails safe (blocks).
set -u
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
. "$repo/government/office-continuity.sh"

BASE=$(mktemp -d "${TMPDIR:-/tmp/opencode}/hold-registry-XXXXXX") || exit 1
trap 'rm -rf "$BASE"' EXIT PIPE HUP INT TERM

pass=0; fail=0
now=$(date +%s)
future=$((now + 3600))
past=$((now - 3600))

mk() { # mk LIVENESS OFFICE ID, record lines on stdin
  mkdir -p "$1/holds/$2"
  cat > "$1/holds/$2/$3.hold"
}

check() { # check NAME EXPECTED_EXIT EXPECTED_SUBSTRING OFFICE LIVENESS
  _name=$1; _want=$2; _sub=$3; _office=$4; _live=$5
  _rc=0
  _out=$(hold_blocks "$_office" "$_live") || _rc=$?
  if [ -z "$_sub" ]; then _match=yes; elif printf '%s' "$_out" | grep -q -- "$_sub"; then _match=yes; else _match=no; fi
  if [ "$_rc" = "$_want" ] && [ "$_match" = yes ]; then
    pass=$((pass + 1)); printf 'PASS %s (exit %s)\n' "$_name" "$_rc"
  else
    fail=$((fail + 1)); printf 'FAIL %s: want exit %s and %s, got exit %s: %s\n' \
      "$_name" "$_want" "$_sub" "$_rc" "$_out"
  fi
}

L=$BASE/liveness
mkdir -p "$L"

# 1. positive control: a complete, unexpired hold blocks.
mk "$L" statistics h1 <<EOF
office=statistics
owner=statistics-owner
reason=migration
start=$now
expiry=$future
enforcement=appointments.sh
EOF
check "valid hold blocks (positive control)" 0 HOLD-BLOCK statistics "$L"

# 2/3. void records: missing owner or expiry does not block, but is reported.
mk "$L" foresight h1 <<EOF
office=foresight
reason=migration
start=$now
expiry=$future
enforcement=appointments.sh
EOF
check "missing owner is void, not blocking" 1 HOLD-VOID foresight "$L"
mk "$L" strategy h1 <<EOF
office=strategy
owner=strategy-owner
reason=migration
start=$now
enforcement=appointments.sh
EOF
check "missing expiry is void, not blocking" 1 HOLD-VOID strategy "$L"

# 4. expired administrative hold does not block.
mk "$L" spying h1 <<EOF
office=spying
owner=spying-owner
reason=migration
start=$past
expiry=$past
enforcement=dispatch-gate.sh
EOF
check "expired administrative hold does not block" 1 HOLD-EXPIRED spying "$L"

# 5. expired PROTECTED control with a competent recorded determination blocks.
mk "$L" treasury h1 <<EOF
office=treasury
owner=judiciary
reason=court-order
start=$past
expiry=$past
enforcement=sitting.sh
protected=1
protected_by=judiciary
EOF
# The enforcing office is treasury, so the Judiciary's recorded
# determination is competent and the expired control still blocks.
check "protected control blocks past expiry" 0 'protected-by=judiciary' treasury "$L"

# 6a. self-declared protection (enforcer names itself) is only administrative:
# unexpired it still blocks, but it is not reported as protected.
mk "$L" executive h1 <<EOF
office=executive
owner=executive
reason=self-review
start=$now
expiry=$future
enforcement=dispatch-gate.sh
protected=1
protected_by=executive
EOF
check "self-declared protection is not final" 0 'HOLD-BLOCK.*owner=executive' executive "$L"
_rc=0; _out=$(hold_blocks executive "$L") || _rc=$?
if [ "$_rc" = 0 ] && ! printf '%s' "$_out" | grep -q 'protected-by'; then
  pass=$((pass + 1)); echo "PASS self-declared protection is administrative"
else
  fail=$((fail + 1)); echo "FAIL self-declared protection: $_out"
fi
# 6b. the same self-declared protection past expiry does not block.
mk "$L" commerce h1 <<EOF
office=commerce
owner=commerce
reason=self-review
start=$past
expiry=$past
enforcement=dispatch-gate.sh
protected=1
protected_by=commerce
EOF
check "self-declared protection expires as administrative" 1 HOLD-EXPIRED commerce "$L"

# 7. malformed registry fails safe: non-numeric expiry must block (exit 2).
mk "$L" clerk h1 <<EOF
office=clerk
owner=clerk
reason=migration
start=$now
expiry=soon
enforcement=clerk-liveness.sh
EOF
check "malformed record fails safe" 2 HOLD-CORRUPT clerk "$L"

# 8. legacy 3-field line: preserved, surfaced as void, never blocks silently.
mkdir -p "$L/unsafe-holds"
printf 'innovation-centre\t8M844sEr4uLxHnzzv3o90y-growled\t1796605671.193\n' \
  > "$L/unsafe-holds/innovation-centre"
check "legacy 3-field hold is void-with-reason" 1 HOLD-VOID-LEGACY innovation-centre "$L"
[ -s "$L/unsafe-holds/innovation-centre" ] || { fail=$((fail + 1)); echo "FAIL legacy bytes removed"; }

# 9. cleared hold does not block, and its original bytes remain.
mk "$L" economy h1 <<EOF
office=economy
owner=economy
reason=resolved
start=$past
expiry=$future
enforcement=appointments.sh
status=cleared
EOF
check "cleared hold does not block" 1 '' economy "$L"
[ -s "$L/holds/economy/h1.hold" ] || { fail=$((fail + 1)); echo "FAIL cleared bytes removed"; }

# 9b. a clear event retires the named active hold append-only, retires no
# other hold, and is not duplicated by a repeated clear.
mk "$L" education-e2 h1 <<EOF
office=education-e2
id=h1
owner=owner
reason=open
start=$now
expiry=$future
enforcement=dispatch-gate.sh
EOF
mk "$L" education-e2 h2 <<EOF
office=education-e2
id=h2
owner=owner
reason=open
start=$now
expiry=$future
enforcement=dispatch-gate.sh
EOF
check "two active holds block" 0 HOLD-BLOCK education-e2 "$L"
oc_clear_hold "$L" education-e2 h1 education-e2 resolved
check "clear event retires only the named hold" 0 HOLD-BLOCK education-e2 "$L"
oc_clear_hold "$L" education-e2 h2 education-e2 resolved
check "clear events retire both holds" 1 '' education-e2 "$L"
[ -s "$L/holds/education-e2/h1.hold" ] || { fail=$((fail + 1)); echo "FAIL clear deleted original bytes"; }
cleared=$(ls "$L/holds/education-e2" | grep -c 'cleared')
[ "$cleared" = 2 ] || { fail=$((fail + 1)); echo "FAIL expected 2 clear events, got $cleared"; }
oc_clear_hold "$L" education-e2 h1 education-e2 repeated
cleared=$(ls "$L/holds/education-e2" | grep -c 'cleared')
[ "$cleared" = 2 ] || { fail=$((fail + 1)); echo "FAIL repeated clear was duplicated ($cleared)"; }

# 9c. Act 35 §6(5): a protected control is cleared only by the competent
# office named in protected_by. The enforcer and an unrelated office cannot.
mk "$L" courts h1 <<EOF
office=courts
id=h1
owner=courts
reason=court-order
start=$now
expiry=$future
enforcement=dispatch-gate.sh
protected=1
protected_by=judiciary
EOF
check "protected control blocks" 0 'protected-by=judiciary' courts "$L"
oc_clear_hold "$L" courts h1 courts self-clear
check "enforcer cannot clear a protected control" 0 'protected-by=judiciary' courts "$L"
oc_clear_hold "$L" courts h1 treasury unrelated-clear
check "unrelated office cannot clear a protected control" 0 'protected-by=judiciary' courts "$L"
# A hand-written clear event by an incompetent office is also ignored.
cat > "$L/holds/courts/h1.999.cleared.hold" <<EOF
office=courts
id=h1.999.cleared
owner=treasury
reason=forged
start=$now
expiry=$now
enforcement=hold_blocks
status=cleared
supersedes=h1
EOF
check "reader ignores an incompetent clear event" 0 'protected-by=judiciary' courts "$L"
[ -s "$L/holds/courts/h1.hold" ] || { fail=$((fail + 1)); echo "FAIL protected bytes removed"; }
oc_clear_hold "$L" courts h1 judiciary competent-clear
check "competent office clears the protected control" 1 '' courts "$L"

# 10. absence is not a defect.
check "no hold directory" 1 '' education "$L"

# 11. one valid among void holds still blocks.
mk "$L" pnp h1 <<EOF
office=pnp
owner=pnp
reason=valid
start=$now
expiry=$future
enforcement=dispatch-gate.sh
EOF
mk "$L" pnp h2 <<EOF
office=pnp
reason=no-owner
start=$now
expiry=$future
enforcement=dispatch-gate.sh
EOF
check "valid hold governs among void records" 0 HOLD-BLOCK pnp "$L"

# 12. registry path exists but is not a directory: fail safe.
mkdir -p "$BASE/notdir/holds"
: > "$BASE/notdir/holds/banking"
check "registry not a directory fails safe" 2 HOLD-FAIL-SAFE banking "$BASE/notdir"

# 13. population check: every office in a mixed population gets the decision
# its own record requires (5 valid, 2 void, 1 expired admin, 1 protected).
pop="$BASE/population"
mkdir -p "$pop"
i=1
while [ "$i" -le 5 ]; do
  mk "$pop" "office$i" h <<EOF
office=office$i
owner=owner$i
reason=population
start=$now
expiry=$future
enforcement=dispatch-gate.sh
EOF
  i=$((i + 1))
done
mk "$pop" void-owner h <<EOF
office=void-owner
reason=population
start=$now
expiry=$future
enforcement=dispatch-gate.sh
EOF
mk "$pop" void-expiry h <<EOF
office=void-expiry
owner=owner
reason=population
start=$now
enforcement=dispatch-gate.sh
EOF
mk "$pop" expired-admin h <<EOF
office=expired-admin
owner=owner
reason=population
start=$past
expiry=$past
enforcement=dispatch-gate.sh
EOF
mk "$pop" protected h <<EOF
office=protected
owner=judiciary
reason=court-order
start=$past
expiry=$past
enforcement=dispatch-gate.sh
protected=1
protected_by=judiciary
EOF
pop_expect='office1 0
office2 0
office3 0
office4 0
office5 0
void-owner 1
void-expiry 1
expired-admin 1
protected 0'
pop_got=$(
  for k in office1 office2 office3 office4 office5 void-owner void-expiry expired-admin protected; do
    rc=0; hold_blocks "$k" "$pop" >/dev/null 2>&1 || rc=$?
    printf '%s %s\n' "$k" "$rc"
  done
)
if [ "$pop_expect" = "$pop_got" ]; then
  pass=$((pass + 1)); echo "PASS population check"
else
  fail=$((fail + 1)); printf 'FAIL population check:\nwant:\n%s\ngot:\n%s\n' "$pop_expect" "$pop_got"
fi

# 14. integration: dispatch-gate consults the registry, not mere presence.
G=$BASE/gate
mkdir -p "$G/state"
gate="/bin/sh $repo/government/dispatch-gate.sh"
gate_rc=0; gate_out=$(printf x | VICHE_STATE_ROOT="$G/state" $gate check exec 7200) || gate_rc=$?
[ "$gate_rc" = 0 ] && [ "$gate_out" = first_pass ] || { fail=$((fail + 1)); echo "FAIL gate baseline: $gate_rc $gate_out"; }
mkdir -p "$G/state/liveness/holds/exec"
cat > "$G/state/liveness/holds/exec/h1.hold" <<EOF
office=exec
owner=exec
reason=integration
start=$now
expiry=$future
enforcement=dispatch-gate.sh
EOF
gate_rc=0; gate_out=$(printf x | VICHE_STATE_ROOT="$G/state" $gate check exec 7200) || gate_rc=$?
if [ "$gate_rc" = 0 ] && [ "$gate_out" = unresolved_hold ]; then
  pass=$((pass + 1)); echo "PASS dispatch-gate blocks a valid hold"
else
  fail=$((fail + 1)); echo "FAIL dispatch-gate valid hold: $gate_rc $gate_out"
fi
# Make it void: the negative acceptance test.
cat > "$G/state/liveness/holds/exec/h1.hold" <<EOF
office=exec
reason=integration
start=$now
expiry=$future
enforcement=dispatch-gate.sh
EOF
gate_rc=0; gate_out=$(printf x | VICHE_STATE_ROOT="$G/state" $gate check exec 7200) || gate_rc=$?
if [ "$gate_rc" = 0 ] && [ "$gate_out" != unresolved_hold ]; then
  pass=$((pass + 1)); echo "PASS dispatch-gate does not block a void hold"
else
  fail=$((fail + 1)); echo "FAIL dispatch-gate void hold: $gate_rc $gate_out"
fi

printf '\n%s passed, %s failed\n' "$pass" "$fail"
[ "$fail" = 0 ]
