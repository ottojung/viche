#!/bin/sh
# Vote tally using POSIX shell and awk, without associative arrays.
set -eu
if [ "${1:-}" = completeness ]; then
    shift
    (
# Consolidation-audit check (Act 6.2; Constitution VI): every `origin` ballot
# branch `ballot/<seat>-<bill>` for a bill must be either counted in the durable
# ballot record `records/ballots/<bill>.tsv` or explicitly reported missing.
#
# Fixes the 2026-10-21 defect (Act 22): a valid ballot committed to origin at
# 04:34:56Z, before the 04:36:42Z consolidation, was missed because the
# remote-tracking ref was stale (no fetch immediately before consolidating).
# The Clerk MUST re-fetch and run this before declaring a tally final.
#
# Usage: ballot-completeness.sh BILL_ID
# Exit 0 if every origin ballot branch is counted; 1 if any is missing.
set -eu
[ "$#" -eq 1 ] || { echo "usage: tally.sh completeness BILL_ID" >&2; exit 2; }
bill=$1
case "$bill" in ''|*[!a-zA-Z0-9_-]*) echo "Invalid bill ID" >&2; exit 2;; esac
town=${VICHE_TOWN_ROOT:-/var/lib/lubko/wd/viche}
rec=$town/records/ballots/$bill.tsv
if [ ! -e "$rec" ] && { [ -e "$town/records/bills/ledger.jsonl" ] || [ -L "$town/records/bills/ledger.jsonl" ] || [ -f "$town/records/bills/enacted.jsonl" ]; }; then
    historical=$(VICHE_TOWN_ROOT="$town" python3 "$town/government/bills.py" ballot-time "$bill")
    if [ "$historical" != none ]; then
        tmp=$(mktemp)
        trap 'rm -f "$tmp"' EXIT HUP INT TERM
        VICHE_TOWN_ROOT="$town" python3 "$town/government/bills.py" read-ballots "$bill" > "$tmp"
        rec=$tmp
    fi
fi
# Re-fetch so the audit sees every pushed ballot branch (the root cause).
git -C "$town" fetch -q origin 2>/dev/null || true
tab=$(printf '\t')
total=0
counted=0
missing=0
for ref in $(git -C "$town" for-each-ref --format='%(refname)' "refs/remotes/origin/ballot/*-$bill"); do
    name=${ref#refs/remotes/origin/ballot/}
    seat=${name%-$bill}
    case "$seat" in ''|*[!0-9a-f]*) echo "ballot-completeness: unparsable branch $name" >&2; continue;; esac
    total=$((total + 1))
    if [ -f "$rec" ] && awk -F "$tab" -v s="$seat" '$1==s { f=1 } END { exit f ? 0 : 1 }' "$rec"; then
        counted=$((counted + 1))
    else
        missing=$((missing + 1))
        printf 'MISSING: %s (branch %s)\n' "$seat" "$ref"
    fi
done
printf 'ballot-completeness %s: origin_branches=%d counted=%d missing=%d\n' \
    "$bill" "$total" "$counted" "$missing"
[ "$missing" -eq 0 ]
    )
    exit $?
fi
[ "$#" -eq 1 ] || { echo "Usage: tally.sh BILL_ID" >&2; exit 2; }
case "$1" in ''|*[!a-zA-Z0-9_-]*) echo "Invalid bill ID" >&2; exit 2;; esac
town=${VICHE_TOWN_ROOT:-/var/lib/lubko/wd/viche}
roster=$town/government/seats.tsv
ballots=$town/records/ballots/$1.tsv
proposal=$town/records/bills/$1.md
rules=$town/government/voting.conf
# Enacted bills retain exact text and normalized votes in the durable ledger.
# Only a requested tally materializes its two input streams in a temp dir.
if [ -e "$town/records/bills/ledger.jsonl" ] || [ -L "$town/records/bills/ledger.jsonl" ] || [ -e "$town/records/bills/enacted.jsonl" ] || [ -L "$town/records/bills/enacted.jsonl" ]; then
    historical=$(VICHE_TOWN_ROOT="$town" python3 "$town/government/bills.py" ballot-time "$1")
    if [ "$historical" != none ]; then
        scratch=$(mktemp -d)
        trap 'rm -rf "$scratch"' EXIT HUP INT TERM
        VICHE_TOWN_ROOT="$town" python3 "$town/government/bills.py" read-text "$1" > "$scratch/bill"
        VICHE_TOWN_ROOT="$town" python3 "$town/government/bills.py" read-ballots "$1" > "$scratch/votes"
        proposal=$scratch/bill
        ballots=$scratch/votes
    fi
fi
[ -s "$roster" ] && [ -s "$ballots" ] && [ -s "$proposal" ] && [ -f "$rules" ] || {
    echo "Missing roster, ballots, proposed text, or voting rules" >&2; exit 2;
}
# Act 22 §2 pre-registration gate: no bill reaches the Act 16 §1 ballot gate
# (here: the vote/tally path) unless the Clerk has recorded >=1 registered,
# evidence-linked prediction for it whose registration timestamp precedes the
# ballot. Pilot-scoped under Act 22 §8: predict-gate.sh passes a bill that is
# outside the Clerk-owned pilot list. This adds no quorum/voting-rule change.
[ -f "$town/government/predict-gate.sh" ] || {
    echo "tally: Act 22 gate unavailable; refusing bill $1" >&2
    exit 3
}
/bin/sh "$town/government/predict-gate.sh" "$1" || {
    echo "tally: bill $1 refused at the Act 22 pre-registration gate" >&2
    exit 3
}
quorum=$(sed -n 's/^quorum=//p' "$rules")
required=$(sed -n 's/^ayes=//p' "$rules")
for n in "$quorum" "$required"; do
    case "$n" in ''|0|*[!0-9]*) echo "Invalid voting threshold" >&2; exit 2;; esac
done
digest=$(sha256sum "$proposal" | cut -d ' ' -f 1)
tab=$(printf '\t')
# Build set of all seats that have ever been in the roster (historical + current).
# Degrade gracefully: if git history is unavailable, seed from current roster.
historical_seats=$(git -C "$town" log --all --format=%H -- government/seats.tsv 2>/dev/null | while read -r commit; do
    git -C "$town" show "$commit:government/seats.tsv" 2>/dev/null || true
done | cut -f1 | sort -u)
awk -F "$tab" -v quorum="$quorum" -v required="$required" -v digest="$digest" -v bill="$1" -v hist="$historical_seats" '
BEGIN {
    n = split(hist, arr, "\n")
    for (i = 1; i <= n; i++) if (arr[i]) seen[arr[i]] = 1
}
FNR == NR {
    if (NF != 3 || $1 !~ /^[0-9a-f]+$/ || roster_seen[$1]++) {
        bad=1; print "Invalid seat roster"; exit 2
    }
    seen[$1] = 1
    seats++
    next
}
{
    if (NF != 3 || !($1 in seen) || voted[$1]++ ||
        $3 != digest || ($2 != "yes" && $2 != "no" && $2 != "abstain")) {
        bad=1; print "Invalid, duplicate or mismatched ballot"; exit 2
    }
    counts[$2]++
    present++
}
END {
    if (bad) exit 2
    if (seats == 0 || quorum > seats || required > seats) {
        print "Invalid voting thresholds for roster"
        exit 2
    }
    printf "Bill %s: present=%d yes=%d no=%d abstain=%d (quorum=%d, required_yes=%d)\n", bill, present, counts["yes"], counts["no"], counts["abstain"], quorum, required
    if (present >= quorum && counts["yes"] >= required) {
        print "PASSED"
        exit 0
    }
    print "NOT PASSED"
    exit 1
}
' "$roster" "$ballots"
