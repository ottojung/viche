#!/bin/sh
# Hermetic acceptance test for the PROTOTYPE hold reader.
# Not production code. Each case builds an isolated registry under a temp dir.
# Exit status of hold_is_active: 0 blocked, 1 not blocked, 2 fail-safe blocked.

set -u
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
. "$HERE/hold-reader.sh"

BASE=${TMPDIR:-/tmp/opencode}/hold-reader-test-$$
mkdir -p "$BASE" || exit 1
trap 'rm -rf "$BASE"' EXIT PIPE HUP INT TERM

pass=0; fail=0
now=$(date +%s)
future=$((now + 3600))
past=$((now - 3600))

mk() { # mk ROOT OFFICE ID then key=value lines on stdin
  _root=$1; _office=$2; _id=$3
  mkdir -p "$_root/$_office"
  cat > "$_root/$_office/$_id.hold"
}

check() { # check NAME EXPECTED_EXIT EXPECTED_SUBSTRING OFFICE ROOT
  _name=$1; _want=$2; _sub=$3; _office=$4; _root=$5
  _out=$(hold_is_active "$_office" "$_root"; echo "EXIT=$?")
  _got=$(printf '%s\n' "$_out" | sed -n 's/^EXIT=//p')
  if [ "$_got" = "$_want" ] && printf '%s' "$_out" | grep -q -- "$_sub"; then
    pass=$((pass + 1)); printf 'PASS %s (exit %s)\n' "$_name" "$_got"
  else
    fail=$((fail + 1)); printf 'FAIL %s: want exit %s and %s, got: %s\n' "$_name" "$_want" "$_sub" "$_out"
  fi
}

# 1. valid hold blocks
R=$BASE/1; mk "$R" statistics h1 <<EOF
owner=statistics-owner
reason=migration
start=$now
expiry=$future
enforcement=appointments.sh
EOF
check "valid hold blocks" 0 "HOLD-BLOCK" statistics "$R"

# 2. missing owner is void, does not block
R=$BASE/2; mk "$R" statistics h1 <<EOF
reason=migration
start=$now
expiry=$future
enforcement=appointments.sh
EOF
check "missing owner is void" 1 "HOLD-VOID" statistics "$R"

# 3. missing expiry is void, does not block
R=$BASE/3; mk "$R" statistics h1 <<EOF
owner=statistics-owner
reason=migration
start=$now
enforcement=appointments.sh
EOF
check "missing expiry is void" 1 "HOLD-VOID" statistics "$R"

# 4. past-expiry administrative hold does not block
R=$BASE/4; mk "$R" statistics h1 <<EOF
owner=statistics-owner
reason=migration
start=$past
expiry=$past
enforcement=appointments.sh
EOF
check "expired administrative hold" 1 "HOLD-EXPIRED" statistics "$R"

# 5. past-expiry protected control with a competent determination still blocks
R=$BASE/5; mk "$R" statistics h1 <<EOF
owner=judiciary
reason=court-order
start=$past
expiry=$past
enforcement=dispatch-gate.sh
protected=1
protected_by=judiciary
EOF
check "protected control blocks past expiry" 0 "protected-by=judiciary" statistics "$R"

# 6. self-declared protection by the enforcing office is only administrative
R=$BASE/6; mk "$R" statistics h1 <<EOF
owner=statistics-owner
reason=review
start=$now
expiry=$future
enforcement=dispatch-gate.sh
protected=1
protected_by=statistics
EOF
_out=$(hold_is_active statistics "$R"; echo "EXIT=$?")
if [ "${_out##*EXIT=}" = 0 ] && printf '%s' "$_out" | grep -q "HOLD-BLOCK" && ! printf '%s' "$_out" | grep -q "protected-by"; then
  pass=$((pass + 1)); echo "PASS self-declared protection is administrative"
else
  fail=$((fail + 1)); echo "FAIL self-declared protection: $_out"
fi

# 7. two holds, one valid one void: the valid one governs
R=$BASE/7; mk "$R" statistics h1 <<EOF
owner=statistics-owner
reason=migration
start=$now
expiry=$future
enforcement=appointments.sh
EOF
mk "$R" statistics h2 <<EOF
reason=no-owner
start=$now
expiry=$future
enforcement=appointments.sh
EOF
check "one valid among void holds" 0 "HOLD-BLOCK" statistics "$R"

# 8a. registry path exists but is not a readable directory: fail safe
R=$BASE/8a; mkdir -p "$R"; : > "$R/statistics"
check "registry not a directory fails safe" 2 "HOLD-FAIL-SAFE" statistics "$R"

# 8b. malformed record (non-numeric expiry): fail safe, never silent dispatch
R=$BASE/8b; mk "$R" statistics h1 <<EOF
owner=statistics-owner
reason=migration
start=$now
expiry=soon
enforcement=appointments.sh
EOF
check "malformed record fails safe" 2 "HOLD-CORRUPT" statistics "$R"

# 9. cleared hold does not block and its bytes remain
R=$BASE/9; mk "$R" statistics h1 <<EOF
owner=statistics-owner
reason=resolved
start=$past
expiry=$future
enforcement=appointments.sh
status=cleared
EOF
check "cleared hold does not block" 1 "" statistics "$R"
[ -s "$R/statistics/h1.hold" ] || { fail=$((fail + 1)); echo "FAIL cleared hold bytes were not preserved"; }

# 10. no registry at all: no hold
R=$BASE/10; mkdir -p "$R"
check "no office directory" 1 "" statistics "$R"

# 11. non-active status does not block
R=$BASE/11; mk "$R" statistics h1 <<EOF
owner=statistics-owner
reason=replaced
start=$past
expiry=$future
enforcement=appointments.sh
status=replaced
EOF
check "replaced hold does not block" 1 "" statistics "$R"

# 12. legacy 3-field hold dropped into the registry: void, loud, does not block
R=$BASE/12; mkdir -p "$R/statistics"
printf 'statistics\t8M844sEr4uLxHnzzv3o90y-growled\t1796605671.193\n' > "$R/statistics/statistics"
check "legacy hold is void and surfaced" 1 "HOLD-VOID-LEGACY" statistics "$R"

# 13. nested directory in a flat registry: fail safe, never dispatch
R=$BASE/13; mkdir -p "$R/statistics/nested"
check "nested directory fails safe" 2 "unexpected-directory" statistics "$R"

# 14. empty registry: the negative acceptance test passes VACUOUSLY.
# This is correct behaviour, but shows that a reader-only implementation with
# no writer also "passes" the Act 35 §6(4) negative test. A positive control
# (case 1 above) must be part of any acceptance test.
R=$BASE/14; mkdir -p "$R/statistics"
check "empty registry is indistinguishable from no hold" 1 "" statistics "$R"

printf '\n%s passed, %s failed\n' "$pass" "$fail"
[ "$fail" = 0 ]
