#!/bin/sh
# Vote tally using POSIX shell and awk, without associative arrays.
set -eu
if [ "${1:-}" = prediction-gate ]; then
    shift
    (
# Act 22 §2 — pre-registration gate (POSIX /bin/sh; no Bash).
#
# No bill may reach the Act 16 §1 ballot gate, and no consequential order may
# take effect, unless the Clerk has recorded 2–5 registered, evidence-linked
# predictions whose registration timestamps precede the ballot/order timestamp.
# This is the deterministic gate the bill->vote path calls; it reports facts and
# exits non-zero on a refusal. It does not change quorum or voting rules.
#
# Scope (Act 22 §8 pilot): for the first measurement window the Act applies only
# to a named pilot subset — bills sponsored by the Innovation Centre and the
# Clerk, and the consequential orders the Clerk lists. The Clerk-owned list
# records/predictions/pilot.tsv names that subset. A bill not in the pilot list
# is out of scope and the gate passes ("not_exercised"); --all enforces the gate
# universally (for the post-pilot decision). If pilot.tsv is absent the gate
# fails closed (enforces every bill) so an unlisted bill cannot silently bypass
# the Act.
#
# Usage: tally.sh prediction-gate [--all] [--at EPOCH] ID
#   --all       enforce for every bill/order, ignoring the pilot list
#   --at EPOCH  use EPOCH as the ballot/order timestamp (for consequential
#               orders with no ballots/<id>.tsv); default derives it from the
#               first commit that added records/ballots/ID.tsv, else now
#
# Exit: 0 pass (2–5 valid predictions precede the ballot/order, or out of
#       pilot scope); 1 refuse (no qualifying prediction); 2 usage error.
set -eu

town=${VICHE_TOWN_ROOT:-/var/lib/lubko/wd/viche}
ledger=${VICHE_PREDICT_LEDGER:-$town/records/predictions/ledger.json}
ledger_tool=$(dirname "$0")/predict-ledger.py
pilot=$town/records/predictions/pilot.tsv

all=0
at=""
while [ "$#" -gt 0 ]; do
    case "$1" in
        --all) all=1; shift ;;
        --at) [ "$#" -ge 2 ] || { echo "predict-gate: --at needs a value" >&2; exit 2; }; at=$2; shift 2 ;;
        -h|--help) echo "usage: tally.sh prediction-gate [--all] [--at EPOCH] ID" >&2; exit 0 ;;
        --) shift; break ;;
        -*) echo "predict-gate: unknown option: $1" >&2; exit 2 ;;
        *) break ;;
    esac
done
[ "$#" -eq 1 ] || { echo "usage: tally.sh prediction-gate [--all] [--at EPOCH] ID" >&2; exit 2; }
id=$1
case "$id" in ''|*[!a-zA-Z0-9_.-]*) echo "predict-gate: invalid id: $id" >&2; exit 2 ;; esac

# --- pilot scope ---------------------------------------------------------
if [ "$all" -eq 0 ] && [ -f "$pilot" ]; then
    if ! awk -v want="$id" '!/^[[:space:]]*#/ && $0==want { found=1 } END { exit found?0:1 }' "$pilot"; then
        echo "predict-gate: PASS (not_exercised) $id — outside Act 22 §8 pilot scope"
        exit 0
    fi
fi
if [ "$all" -eq 0 ] && [ ! -f "$pilot" ]; then
    echo "predict-gate: REFUSE $id — pilot scope list missing" >&2
    exit 1
fi

# --- ballot/order timestamp ---------------------------------------------
if [ -n "$at" ]; then
    case "$at" in ''|*[!0-9]*) echo "predict-gate: invalid --at: $at" >&2; exit 2 ;; esac
    ballot_ts=$at
elif [ -f "$town/records/ballots/$id.tsv" ]; then
    ballot_ts=$(git -C "$town" log --diff-filter=A --format=%ct -- "records/ballots/$id.tsv" 2>/dev/null | awk 'NR==1 { print; exit }')
    case "$ballot_ts" in
        ''|*[!0-9]*)
            echo "predict-gate: REFUSE $id — existing ballot file has no trustworthy Git timestamp" >&2
            exit 1
            ;;
    esac
elif [ -e "$town/records/bills/ledger.jsonl" ] || [ -L "$town/records/bills/ledger.jsonl" ] || [ -f "$town/records/bills/enacted.jsonl" ]; then
    ballot_ts=$(VICHE_TOWN_ROOT="$town" python3 "$town/government/bills.py" ballot-time "$id") || {
        echo "predict-gate: REFUSE $id — historical ballot ledger unreadable" >&2
        exit 1
    }
    case "$ballot_ts" in
        none) ballot_ts=$(date +%s);;
        ''|*[!0-9]*) echo "predict-gate: REFUSE $id — invalid historical ballot timestamp" >&2; exit 1;;
    esac
else
    ballot_ts=$(date +%s)
fi

[ -f "$ledger" ] || {
    echo "predict-gate: REFUSE $id — no ledger ($ledger); 0 registered predictions" >&2
    exit 1
}
[ -f "$ledger_tool" ] || {
    echo "predict-gate: REFUSE $id — ledger integrity verifier unavailable" >&2
    exit 1
}
if ! VICHE_TOWN_ROOT="$town" VICHE_PREDICT_LEDGER="$ledger" \
     python3 "$ledger_tool" verify >/dev/null 2>&1; then
    echo "predict-gate: REFUSE $id — ledger integrity verification failed" >&2
    exit 1
fi

# --- qualifying registered predictions ----------------------------------
# Qualifying predictions must have valid content hashes (verified above), a
# named evidence source and a registration timestamp strictly before the
# ballot/order timestamp. Act 22 §2 requires 2–5 per covered item.
count=$(jq --arg id "$id" --argjson ts "$ballot_ts" '
    [ .entries[]
      | select(.kind=="registration")
      | select(.status=="registered")
      | select(.bill_id==$id)
      | select((.evidence_source // "") != "")
      | select((.registered_at // 0) < $ts)
    ] | length' "$ledger" 2>/dev/null) || {
    echo "predict-gate: REFUSE $id — ledger unreadable" >&2; exit 1
}
case "$count" in ''|*[!0-9]*) echo "predict-gate: REFUSE $id — ledger unreadable" >&2; exit 1 ;; esac

if [ "$count" -ge 2 ] && [ "$count" -le 5 ]; then
    echo "predict-gate: PASS $id — $count registered evidence-linked predictions precede $ballot_ts"
    exit 0
fi
echo "predict-gate: REFUSE $id — $count registered evidence-linked predictions precede the ballot/order; Act 22 §2 requires 2–5 ($ballot_ts)" >&2
exit 1

    )
    exit $?
fi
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
[ -f "$town/government/tally.sh" ] || {
    echo "tally: Act 22 gate unavailable; refusing bill $1" >&2
    exit 3
}
/bin/sh "$town/government/tally.sh" prediction-gate "$1" || {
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
