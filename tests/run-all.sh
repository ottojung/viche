#!/bin/sh
# Run every Viche test from one local or CI command.
set -eu
cd "$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)"

python3 government/repository-limits.py --self-test
if base=$(git rev-parse --verify HEAD^ 2>/dev/null); then
    python3 government/repository-limits.py --transition-base "$base"
else
    python3 government/repository-limits.py
fi

echo 'Checking shell syntax and constitutional roster'
for script in constitution/*.sh government/*.sh tests/*.sh deploy/s6/viche/run deploy/s6/viche-intake/run; do
    /bin/sh -n "$script"
    dash -n "$script"
done
! grep -Fiq 'sole permitted AI model' constitution/CONSTITUTION.md
# The founder removed Viche's model pin. Guard against accidental reintroduction
# anywhere in current law, source, scripts or operational documentation.
retired_model=$(printf '%s%s' long cat)
if grep -RiF "$retired_model" AGENTS.md README.md constitution government deploy; then
  echo 'Viche model pin regression in active policy/code' >&2; exit 1
fi
test -s government/seats.tsv
awk -F '\t' 'NF != 3 || $1 !~ /^[0-9a-f]+$/ { exit 1 }' government/seats.tsv
test "$(cut -f1 government/seats.tsv | sort -u | wc -l)" -eq "$(wc -l < government/seats.tsv)"

printf '\nRunning tests/audit-act27-legacy-smoke.py\n'
python3 tests/audit-act27-legacy-smoke.py

printf '\nRunning tests/test_knowledge.py (source scope, budget and phase verifier)\n'
python3 tests/test_knowledge.py SpySourceTest BudgetTests PhaseVerifierTest

# Preserve the formerly excluded Economy 399k token regression in every
# exact-candidate suite, not just as a separately run characterization test.
printf '\nRunning tests/knowledge-budget-admit-negative-20261122.sh\n'
dash tests/knowledge-budget-admit-negative-20261122.sh

# Discover standalone and grouped cases, retain the original lexical case
# order, and fail on duplicate names rather than silently losing coverage.
manifest_dir=$(mktemp -d "${TMPDIR:-/tmp}/viche-test-manifest.XXXXXXXX")
trap 'rm -rf "$manifest_dir"' 0
trap 'exit 130' 1 2 15
manifest=$manifest_dir/cases.tsv
tab=$(printf '\t')
for script in tests/*-smoke.sh; do
    [ -f "$script" ] || continue
    printf '%s\t%s\n' "${script##*/}" "$script" >> "$manifest"
done
for script in tests/cases-*.sh; do
    [ -f "$script" ] || continue
    dash "$script" --list > "$manifest_dir/group"
    while IFS= read -r name; do
        case "$name" in
            *-smoke.sh) ;;
            *) echo "Invalid test case name: $name" >&2; exit 1 ;;
        esac
        printf '%s\t%s\t%s\n' "$name" "$script" "$name" >> "$manifest"
    done < "$manifest_dir/group"
done
LC_ALL=C sort -t "$tab" -k1,1 "$manifest" > "$manifest_dir/sorted"
[ -z "$(cut -f1 "$manifest_dir/sorted" | uniq -d)" ] || {
    echo 'Duplicate test case name' >&2; exit 1;
}
while IFS="$tab" read -r name script arg; do
    printf '\nRunning tests/%s\n' "$name"
    if [ -n "$arg" ]; then
        dash "$script" "$arg"
    else
        dash "$script"
    fi
done < "$manifest_dir/sorted"
printf '\nRunning tests/ballot-integrity.sh\n'
dash tests/ballot-integrity.sh
echo 'All Viche tests passed'
