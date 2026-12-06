#!/bin/sh
# The Clerk's sitting prompt must stay under the kernel per-argument limit even
# when the randomized-audit incident is very large. The complete incident is
# preserved at its durable path; only a bounded index is inlined. Regression:
# the founder bootstrap passes the prompt as ONE argv string, so E2BIG made
# every Clerk dispatch fail while the dispatch gate had already been committed.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/town/government" "$d/state/oversight/random" "$d/bin"
printf 'c1a00001\tClerk\tintake\nc1a00002\tExecutive\tdelivery\n' > "$d/town/government/seats.tsv"
cp "$repo/government/AGENT-REPORTING-POLICY.md" "$d/town/government/AGENT-REPORTING-POLICY.md"
cat > "$d/town/government/appointments.sh" <<'APPOINT'
#!/bin/sh
printf 'fixture-seat\n'
APPOINT
cat > "$d/bin/antonina" <<'ANTONINA'
#!/bin/sh
case "$1 $2" in
 'agent status') printf '{"state":"idle"}\n' ;;
 *) echo "Unexpected Antonina: $*" >&2; exit 2 ;;
esac
ANTONINA
chmod +x "$d/town/government/appointments.sh" "$d/bin/antonina"
# A large incident with a distinctive blob marker that must not be inlined.
python3 - "$d/state/oversight/random/incident.json" <<'PY'
import json,sys
marker='E2BIG_INLINE_MARKER_9f3c'
signals=[{'case_id':'case%04d'%i,'type':'unresolved_finding','blob':marker+'z'*1200}
         for i in range(200)]
obj={'at':1796542063,'cases_total':680,'cases_unreported_overdue':0,
     'finding_count':200,'signals':signals}
open(sys.argv[1],'w').write(json.dumps(obj))
PY
PATH="$d/bin:$PATH"
export PATH VICHE_TOWN_ROOT="$d/town" VICHE_STATE_ROOT="$d/state" VICHE_TOWNHALL_ID=302

/bin/sh "$repo/government/sitting.sh" c1a00001 > "$d/clerk.txt"

size=$(wc -c < "$d/clerk.txt")
[ "$size" -le 120000 ] || { echo "Clerk prompt too large: $size bytes" >&2; exit 1; }
grep -Fq "$d/state/oversight/random/incident.json" "$d/clerk.txt" ||
    { echo 'durable incident pointer missing from prompt' >&2; exit 1; }
grep -Fq 'case0199' "$d/clerk.txt" ||
    { echo 'bounded index lost the case ids' >&2; exit 1; }
if grep -Fq 'E2BIG_INLINE_MARKER_9f3c' "$d/clerk.txt"; then
    echo 'full incident evidence leaked inline into the prompt' >&2
    exit 1
fi
grep -Fq 'E2BIG_INLINE_MARKER_9f3c' "$d/state/oversight/random/incident.json" ||
    { echo 'durable incident evidence was lost' >&2; exit 1; }
echo "Clerk sitting prompt budget passed ($size bytes)"
