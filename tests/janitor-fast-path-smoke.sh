#!/bin/sh
set -eu
root=$(git rev-parse --show-toplevel)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
mkdir -p "$d/town" "$d/state/janitor" "$d/seats" "$d/bin"
export VICHE_TOWN_ROOT="$d/town" VICHE_STATE_ROOT="$d/state" VICHE_SEATS_ROOT="$d/seats"
export JANITOR_CONF="$root/government/janitor.conf"
printf '#!/bin/sh\necho unexpected-du >&2\nexit 42\n' > "$d/bin/du"
chmod +x "$d/bin/du"
printf 'ts\thost\tpath\tsize_kb\tmtime\tage_days\tis_git\tuncommitted\tunpushed\tclass\nnow\tfake\t%s\t12345\t0\t0\t0\t0\t0\tretain\n' "$d/state" > "$d/state/janitor/inventory.tsv"
PATH="$d/bin:$PATH" /bin/sh "$root/government/janitor.sh" observe
grep -q '12345' "$d/state/janitor/observations.tsv"
mkdir "$d/state/janitor/lock"
printf '%s\n' "$$" > "$d/state/janitor/lock/pid"
touch -d '1 hour ago' "$d/state/janitor/lock"
rm "$d/state/janitor/pressure-status"
PATH="$d/bin:$PATH" /bin/sh "$root/government/janitor.sh" observe
grep -q "avail_kb=" "$d/state/janitor/pressure-status"
test "$(cat "$d/state/janitor/lock/pid")" = "$$"
test -d "$d/state/janitor/lock"
echo 'janitor fast-path smoke: PASS'
