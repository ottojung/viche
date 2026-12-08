#!/bin/sh
# Coherent governance test cases. Each case runs in an isolated subshell.
# Run one by name, or --list for the canonical runner. No unpacking.
case "${1:-}" in
  --list)
    printf "%s\n" \
      'ballot-completeness-smoke.sh' \
      'bills-smoke.sh' \
      'clerk-liveness-smoke.sh' \
      'clerk-sitting-prompt-budget-smoke.sh' \
      'daily-sitting-smoke.sh' \
      'innovation-legislature-dialogue-smoke.sh' \
      'predict-clock-production-smoke.sh' \
      'predict-due-coverage-smoke.sh' \
      'predict-due-smoke.sh' \
      'predict-smoke.sh' \
      'predict-worktree-isolation-smoke.sh' \
      'proceed-by-default-smoke.sh' \
      'seat-liveness-smoke.sh' \
      'summons-smoke.sh'
    printf '%s\n' 'tally-smoke.sh'
    ;;

  ballot-completeness-smoke.sh)
    shift
    (
#!/bin/sh
# ballot-completeness.sh smoke test (hermetic; POSIX /bin/sh).
# Proves the consolidation audit re-fetches and reports an origin ballot branch
# whose seat line is absent from the durable ballot record (the 2026-10-21 Act 22
# defect), and passes when every origin branch is counted.
set -eu

repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT

origin=$scratch/origin.git
town=$scratch/town
git init -q --bare "$origin"
git clone -q "$origin" "$town"
mkdir -p "$town/government" "$town/records/ballots"
cp "$repo/government/ballot-completeness.sh" "$town/government/"
git -C "$town" config user.email t@t
git -C "$town" config user.name t
echo seed > "$town/seed"
git -C "$town" add -A
git -C "$town" commit -qm init
git -C "$town" push -q origin HEAD:main
git -C "$town" branch -q main 2>/dev/null || true

for seat in c1a00001 c1a00002; do
    git -C "$town" checkout -q -b "ballot/$seat-b"
    mkdir -p "$town/records/ballots"
    printf '%s\tyes\tdeadbeef\n' "$seat" > "$town/records/ballots/b.tsv"
    git -C "$town" add -A
    git -C "$town" commit -qm "$seat ballot"
    git -C "$town" push -q origin "ballot/$seat-b"
    git -C "$town" checkout -q main
done

# Durable record counts only c1a00001 -> c1a00002 must be reported missing.
mkdir -p "$town/records/ballots"
printf 'c1a00001\tyes\tdeadbeef\n' > "$town/records/ballots/b.tsv"
if VICHE_TOWN_ROOT=$town /bin/sh "$town/government/ballot-completeness.sh" b; then
    echo "FAIL: expected a missing-ballot failure"; exit 1
fi

# Count c1a00002 too -> complete.
mkdir -p "$town/records/ballots"
printf 'c1a00001\tyes\tdeadbeef\nc1a00002\tyes\tdeadbeef\n' > "$town/records/ballots/b.tsv"
VICHE_TOWN_ROOT=$town /bin/sh "$town/government/ballot-completeness.sh" b >/dev/null

echo "ballot-completeness smoke passed"
    )
    ;;

  bills-smoke.sh)
    shift
    (
#!/bin/sh
# Act 31 §8: a bill's state comes from the records that decide it, never from
# its own (often stale) header or from file times.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
t=$d/town
mkdir -p "$t/government" "$t/records/bills" "$t/records/ballots"
git -C "$t" init -q -b main
git -C "$t" config user.name Fixture
git -C "$t" config user.email fixture@example.invalid
git -C "$t" config commit.gpgsign false
printf 'c1a00001\tClerk\tx\nc1a00002\tA\tx\nc1a00003\tB\tx\n' > "$t/government/seats.tsv"
# Enacted bills keep a stale "DRAFT ... NOT ENACTED" header; the law decides.
printf '# DRAFT — Old Act (NOT ENACTED)\n' > "$t/records/bills/old-act.md"
printf '# Laws\n## Act 3 — Old Act (enacted by recorded vote on bill old-act)\n' > "$t/government/LAWS.md"
printf '# DRAFT — Gate Act (NOT ENACTED)\n' > "$t/records/bills/gate-act.md"
printf '*`government/tally.sh gate-act` PASSED.*\n' >> "$t/government/LAWS.md"
# Withdrawn by its sponsor even though ballots were once solicited.
printf '# WITHDRAWN — Bad Act\n' > "$t/records/bills/bad-act.md"
printf 'vote\n' > "$t/records/ballots/bad-act-vote-instructions.md"
# A draft nobody solicited ballots for is not vote business.
printf '# DRAFT — Idea\n' > "$t/records/bills/idea.md"
# An open bill: solicited; one seat voted on the current text, one on an old text.
printf '# Live Act\n' > "$t/records/bills/live-act.md"
printf 'vote\n' > "$t/records/ballots/live-act-vote-instructions.md"
digest=$(sha256sum "$t/records/bills/live-act.md" | cut -d ' ' -f 1)
printf 'c1a00002\tyes\t%s\nc1a00003\tno\tstale\n' "$digest" > "$t/records/ballots/live-act.tsv"
# Versions: v1 is superseded by a solicited v2; the old upper-case marker counts.
printf '# Twin Act\n' > "$t/records/bills/twin-act.md"
printf 'vote\n' > "$t/records/ballots/twin-act-vote-instructions.md"
printf '# Twin Act v2\n' > "$t/records/bills/twin-act-v2.md"
printf 'vote\n' > "$t/records/ballots/TWIN-ACT-V2-VOTE.md"
# Lapsed: solicited, then nothing for more than 14 days (by commit time).
printf '# Stale Act\n' > "$t/records/bills/stale-act.md"
printf 'vote\n' > "$t/records/ballots/stale-act-vote-instructions.md"
git -C "$t" add records/bills/stale-act.md records/ballots/stale-act-vote-instructions.md
GIT_COMMITTER_DATE='2026-10-01T00:00:00Z' GIT_AUTHOR_DATE='2026-10-01T00:00:00Z' git -C "$t" commit -qm stale
git -C "$t" add -A
git -C "$t" commit -qm rest
touch "$t/records/bills/stale-act.md"          # a fresh file time must not reopen it

export VICHE_TOWN_ROOT="$t" VICHE_BILLS_NOW
VICHE_BILLS_NOW=$(date -u -d 2026-11-18T12:00:00Z +%s)
b() { python3 "$repo/government/bills.py" "$@"; }
state() { b status "$1" | jq -r .state; }
test "$(state old-act)" = enacted
test "$(state gate-act)" = enacted
test "$(state bad-act)" = withdrawn
test "$(state idea)" = draft
test "$(state live-act)" = open
test "$(state twin-act)" = superseded
test "$(state twin-act-v2)" = open
test "$(state stale-act)" = lapsed
b status live-act | jq -e '.voted == ["c1a00002"] and .not_voted == ["c1a00001","c1a00003"]' >/dev/null
test "$(b open --json | jq -r '[.[].id] | join(" ")')" = 'live-act twin-act-v2'
if b status no-such-bill >/dev/null 2>&1; then echo 'unknown bill accepted' >&2; exit 1; fi
echo 'bills smoke passed'
    )
    ;;

  clerk-liveness-smoke.sh)
    shift
    (
#!/bin/sh
# Clerk integration coverage is part of the real appointment/office fixture,
# not repeated sightings of a single failed invocation.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
/bin/sh "$repo/tests/cases-continuity.sh" appointment-recovery-integration-smoke.sh
echo 'Viche Clerk liveness smoke passed (real appointment and safety gates)'
    )
    ;;

  clerk-sitting-prompt-budget-smoke.sh)
    shift
    (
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
    )
    ;;

  daily-sitting-smoke.sh)
    shift
    (
#!/bin/sh
# Act 30 §6 as amended by Act 31 §8: Parliament sits once per UTC day, summons
# only the seats that owe a ballot on an open bill (government/bills.py), never
# touches the Clerk's own summonses, releases the seats it added once they have
# sat, and summons nobody when there is no business.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/town/government" "$d/town/records/bills" "$d/town/records/ballots" "$d/state"
cp "$repo/government/bills.py" "$d/town/government/bills.py"
for n in 1 2 3 4 5 6 7 8 9 10; do
  printf 'c1a%05d\tSeat %s\tx\n' "$n" "$n"
done > "$d/town/government/seats.tsv"
printf '# Laws\n' > "$d/town/government/LAWS.md"
export VICHE_TOWN_ROOT="$d/town" VICHE_STATE_ROOT="$d/state"
no() { if grep -q "$@"; then echo "unexpected match: $*" >&2; exit 1; fi; }
ds() { python3 "$repo/government/daily-sitting.py" "$@"; }
at() { date -u -d "$1" +%s; }
summoned=$d/state/SUMMONED.txt
record() { cat "$d/state/parliament/daily/$1.json"; }

# Before inauguration nothing happens.
VICHE_DAILY_NOW=$(at 2026-11-16T18:00:00Z) ds run 2>/dev/null
test ! -e "$summoned"
touch "$d/state/inaugurated"

# Before the sitting hour: nothing.
VICHE_DAILY_NOW=$(at 2026-11-16T16:59:00Z) ds run 2>/dev/null
test ! -e "$summoned"

# B1 is open (ballots solicited) and seat 4 already voted on its current text.
# B2 was withdrawn and B3 never solicited: neither is business, however recent.
printf '# B1\n' > "$d/town/records/bills/B1.md"
printf 'vote\n' > "$d/town/records/ballots/B1-vote-instructions.md"
printf 'c1a00004\tyes\t%s\n' "$(sha256sum "$d/town/records/bills/B1.md" | cut -d ' ' -f 1)" > "$d/town/records/ballots/B1.tsv"
printf '# WITHDRAWN — B2\n' > "$d/town/records/bills/B2.md"
printf 'vote\n' > "$d/town/records/ballots/B2-vote-instructions.md"
printf '# DRAFT — B3\n' > "$d/town/records/bills/B3.md"
# The Clerk had already summoned seat 3 for specific work.
printf 'c1a00003\n' > "$summoned"
mkdir -p "$d/state/summons"
printf 'Specific assignment from the Clerk.\n' > "$d/state/summons/c1a00003.md"

# Sitting: the eight non-Clerk seats that owe a ballot (all but seat 4).
VICHE_DAILY_NOW=$(at 2026-11-16T17:00:00Z) ds run 2>/dev/null
test "$(wc -l < "$summoned")" -eq 8
# The Founder-controlled bootstrap still greps the legacy town file to decide
# dispatch, so the durable state list must be mirrored there too.
test "$(cat "$d/town/records/SUMMONED.txt")" = "$(cat "$summoned")"
no '^c1a00001$' "$summoned"
no '^c1a00004$' "$summoned"
agenda=$d/state/parliament/daily/plenary-agenda.md
grep -q 'B1 (records/bills/B1.md)' "$agenda"
no 'B2' "$agenda"
no 'B3' "$agenda"
grep -q 'propose-delivery.sh --office' "$agenda"
no 'Then stop' "$agenda"
grep -q 'daily-plenary' "$d/state/summons/c1a00002.md"
grep -q 'Your ballot is owed on: B1' "$d/state/summons/c1a00002.md"
grep -q '^Specific assignment from the Clerk.$' "$d/state/summons/c1a00003.md"
record 2026-11-16 | jq -e '.convened == true and (.added | length) == 7 and .clerk == "c1a00001"
  and .bills_listed == ["B1"] and .owed.c1a00002 == ["B1"]' >/dev/null

# Once per day: running again adds nothing.
VICHE_DAILY_NOW=$(at 2026-11-16T17:05:00Z) ds run 2>/dev/null
test "$(wc -l < "$summoned")" -eq 8

# Seats that sat are released; seat 3 (the Clerk's own summons) is not ours.
for n in 02 05 06; do VICHE_DAILY_NOW=$(at 2026-11-16T17:10:00Z) ds dispatched c1a000$n; done
VICHE_DAILY_NOW=$(at 2026-11-16T17:10:00Z) ds dispatched c1a00003     # not in "added": ignored
VICHE_DAILY_NOW=$(at 2026-11-16T17:12:00Z) ds run 2>/dev/null
no '^c1a00002$' "$summoned"
grep -q '^c1a00003$' "$summoned"
grep -q '^c1a00007$' "$summoned"
test "$(wc -l < "$summoned")" -eq 5
record 2026-11-16 | jq -e '(.dispatched | length) == 3 and (.released | length) == 3' >/dev/null

# Seats that never sat are released after six hours (no wedged summonses).
VICHE_DAILY_NOW=$(at 2026-11-16T23:30:00Z) ds run 2>/dev/null
test "$(cat "$summoned")" = c1a00003

# The seat limit still applies to the seats that owe a ballot.
VICHE_PARLIAMENT_SEATS=3 VICHE_DAILY_NOW=$(at 2026-11-17T17:30:00Z) ds run 2>/dev/null
record 2026-11-17 | jq -e '.added == ["c1a00002"]' >/dev/null          # seats 2-4; 3 present, 4 voted
VICHE_DAILY_NOW=$(at 2026-11-17T17:31:00Z) ds status | jq -e '.day == "2026-11-17"' >/dev/null

# No business: every seat has voted, so nobody is summoned and that is recorded.
for n in 1 2 3 5 6 7 8 9 10; do
  printf 'c1a%05d\tyes\t%s\n' "$n" "$(sha256sum "$d/town/records/bills/B1.md" | cut -d ' ' -f 1)"
done >> "$d/town/records/ballots/B1.tsv"
printf 'c1a00003\n' > "$summoned"
VICHE_DAILY_NOW=$(at 2026-11-18T17:30:00Z) ds run 2>&1 | grep -q convened && { echo 'convened without business' >&2; exit 1; }
test "$(cat "$summoned")" = c1a00003
record 2026-11-18 | jq -e '.convened == false and .added == [] and .owed == {}' >/dev/null
grep -q 'No seat owes a ballot' "$agenda"

# Unreadable bill state convenes nobody and is retried (no record written).
mv "$d/town/government/bills.py" "$d/town/government/bills.py.off"
VICHE_DAILY_NOW=$(at 2026-11-19T17:30:00Z) ds run 2>/dev/null
test ! -e "$d/state/parliament/daily/2026-11-19.json"
mv "$d/town/government/bills.py.off" "$d/town/government/bills.py"

# The switch turns it off.
VICHE_DAILY_SITTING=off VICHE_DAILY_NOW=$(at 2026-11-20T18:00:00Z) ds run 2>/dev/null
test ! -e "$d/state/parliament/daily/2026-11-20.json"

echo 'daily sitting smoke passed'
    )
    ;;

  innovation-legislature-dialogue-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic check that BOTH existing offices receive the same durable dialogue.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/bin" "$scratch/town/government" "$scratch/town/records" \
    "$scratch/state" "$scratch/seats/branches/innovation-office"
: > "$scratch/seats/branches/innovation-office/.git"
printf 'Founder charter fixture\n' > "$scratch/charter"
printf 'c1a00001\tClerk\tlegislature\nc1a00002\tExecutive\tlegislature\n' \
    > "$scratch/town/government/seats.tsv"
cat > "$scratch/town/government/LAWS.md" <<'LAWS'
## Act 25 — Executive Innovation Office Act (re-enacted in fixture)
LAWS
printf 'Founder reports policy fixture\n' \
    > "$scratch/town/government/AGENT-REPORTING-POLICY.md"
cp "$repo/government/INNOVATION-LEGISLATURE-DIALOGUE.md" "$scratch/town/government/"
cp "$repo/government/INSTITUTIONAL-MANUAL.md" "$scratch/town/government/"
cat > "$scratch/town/government/branch.sh" <<'SH'
#!/bin/sh
exit 0
SH
cat > "$scratch/town/government/appointments.sh" <<'SH'
#!/bin/sh
printf 'test-agent-id\n'
SH
cat > "$scratch/town/government/terminal-continuity.sh" <<'SH'
#!/bin/sh
echo 'No recovery holds in fixture'
SH
cat > "$scratch/bin/antonina" <<'SH'
#!/bin/sh
set -eu
case "$1 $2" in
 "agent status") echo '{"state":"idle","alive":false}' ;;
 "agent run")
    printf '%s\n' "$@" > "$PROMPT_LOG"
    echo 'started' ;;
 *) echo "Unexpected command: $*" >&2; exit 1 ;;
esac
SH
chmod +x "$scratch/bin/antonina" "$scratch/town/government/"*.sh
PATH=$scratch/bin:$PATH
VICHE_TOWN_ROOT=$scratch/town
VICHE_STATE_ROOT=$scratch/state
VICHE_SEATS_ROOT=$scratch/seats
VICHE_CONSTITUTION=$scratch/charter
VICHE_TOWNHALL_ID=302
PROMPT_LOG=$scratch/invocation.txt
export PATH VICHE_TOWN_ROOT VICHE_STATE_ROOT VICHE_SEATS_ROOT VICHE_CONSTITUTION VICHE_TOWNHALL_ID PROMPT_LOG
/bin/sh "$repo/government/executive-innovation-cycle.sh"
grep -Fq 'GT2QzYsFG4t92DvJkE4Wuk-lodge' "$PROMPT_LOG"
grep -Fq 'parallel, orthogonal' "$PROMPT_LOG"
grep -Fq 'do NOT originate or sponsor' "$PROMPT_LOG"
grep -Fq 'current problems AND unrealized opportunities' "$PROMPT_LOG"
grep -Fq 'Judiciary independently investigates violations' "$PROMPT_LOG"
grep -Fq 'Executive implements only measures authorized' "$PROMPT_LOG"
jq -e '.controlled_by=="executive" and .quality_verified==false' \
    "$scratch/state/executive/innovation-office/health.json" >/dev/null
/bin/sh "$repo/government/sitting.sh" c1a00001 > "$scratch/clerk.txt"
grep -Fq 'GT2QzYsFG4t92DvJkE4Wuk-lodge' "$scratch/clerk.txt"
grep -Fq 'only voting members may' "$scratch/clerk.txt"
grep -Fq 'Neither a question nor a dialogue comment changes' "$scratch/clerk.txt"
/bin/sh "$repo/government/sitting.sh" c1a00002 > "$scratch/member.txt"
grep -Fq 'GT2QzYsFG4t92DvJkE4Wuk-lodge' "$scratch/member.txt"
# A law naming new Post offices is NOT evidence of independently accepted
# migration; the established two-way channel must still be visible.
printf '%s\n' '## Act 32 — Institutional Knowledge and Communications Act (enacted fixture)' \
    >> "$scratch/town/government/LAWS.md"
rm -f "$scratch/state/executive/innovation-office/last-dispatch"
 /bin/sh "$repo/government/executive-innovation-cycle.sh"
grep -Fq 'GT2QzYsFG4t92DvJkE4Wuk-lodge' "$PROMPT_LOG"
/bin/sh "$repo/government/sitting.sh" c1a00001 > "$scratch/enacted-clerk.txt"
grep -Fq 'GT2QzYsFG4t92DvJkE4Wuk-lodge' "$scratch/enacted-clerk.txt"
# Private/sensitive blockers must not be automatically rerouted to PUBLIC Post.
grep -Fq 'mailbox remains the operational path' \
    "$repo/government/AGENT-REPORTING-POLICY.md"
echo 'Innovation–Legislature dialogue survives knowledge-Act enactment; public Post cannot replace protected mailbox automatically'
    )
    ;;

  predict-clock-production-smoke.sh)
    shift
    (
#!/bin/sh
# Live time cannot be overridden on a Git worktree. Fixture time remains
# supported only with a separately selected scratch town and local ledger.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
script="$repo/government/predict-ledger.py"
# A malicious caller cannot bypass the check by selecting an /tmp ledger
# while retaining the real code checkout as its town root.
if VICHE_TOWN_ROOT="$repo" VICHE_PREDICT_LEDGER="$tmp/live.json" \
   VICHE_PREDICT_NOW=90 python3 "$script" register \
   --bill fake --proposition 'Old event' --probability .8 \
   --resolution-date 1970-01-02 --evidence fake --author seat >/dev/null 2>&1; then
  echo "Production clock override accepted" >&2; exit 1
fi
test ! -e "$tmp/live.json"
# An override must not escape an otherwise harmless scratch fixture root.
if VICHE_TOWN_ROOT="$tmp" VICHE_PREDICT_LEDGER="$repo/records/predictions/ledger.json" \
   VICHE_PREDICT_NOW=90 python3 "$script" register \
   --bill fake --proposition 'Old event' --probability .8 \
   --resolution-date 1970-01-02 --evidence fake --author seat >/dev/null 2>&1; then
  echo "Scratch root redirected synthetic-clock write to production" >&2; exit 1
fi
# Synthetic fixture still works: legacy tests depend on deterministic clock.
VICHE_TOWN_ROOT="$tmp" VICHE_PREDICT_NOW=90 python3 "$script" register \
    --bill fixture --proposition 'Fixture event' --probability .8 \
    --resolution-date 1970-01-02 --evidence fixture --author seat > /dev/null
VICHE_TOWN_ROOT="$tmp" python3 "$script" verify > /dev/null
python3 - "$tmp/records/predictions/ledger.json" <<'PY'
import json,sys
a=json.load(open(sys.argv[1]))
assert len(a["entries"])==1 and a["entries"][0]["registered_at"]==90
PY
echo "Act22 production/test clock boundary passed"
    )
    ;;

  predict-due-coverage-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
cd "$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)"
repo=$(pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir -p "$tmp/records/predictions" "$tmp/government"
cp government/predict-ledger.py "$tmp/government/"
export VICHE_TOWN_ROOT="$tmp" VICHE_PREDICT_LEDGER="$tmp/records/predictions/ledger.json"
export VICHE_PREDICT_CALIBRATION="$tmp/records/predictions/calibration.json"
VICHE_PREDICT_NOW=90 python3 "$tmp/government/predict-ledger.py" register \
 --bill due --proposition 'An independently visible event' \
 --probability 0.6 --resolution-date 1970-01-02 --evidence audit:event \
 --author seat1 >/dev/null
VICHE_PREDICT_NOW=90 python3 "$tmp/government/predict-ledger.py" register \
 --bill later --proposition 'A future observation' \
 --probability 0.4 --resolution-date 1970-01-04 --evidence audit:future \
 --author seat2 >/dev/null
VICHE_PREDICT_NOW=90000 python3 "$tmp/government/predict-ledger.py" resolve \
 --id due-registration-1 --outcome unresolved --resolver audit \
 --evidence audit:event#unavailable --reason 'Evidence genuinely unavailable' >/dev/null
python3 "$tmp/government/predict-ledger.py" score --now 90001 >/dev/null
jq -e '.counts.due==1 and .counts.due_resolved==1 and
       .counts.due_scored==0 and .coverage==0.5 and
       .due_resolution_coverage==1.0 and .due_scored_coverage==0.0 and
       .act32_calibration_minimum_gate.eligible==false and
       (.per_author[]|select(.author=="seat1")|.due_resolution_coverage)==1.0' \
 "$VICHE_PREDICT_CALIBRATION" >/dev/null
# A second due case provides a true/false score but there is still only
# one scored event, so a calibration claim is impossible.
VICHE_PREDICT_NOW=90 python3 "$tmp/government/predict-ledger.py" register \
 --bill due2 --proposition 'A second independently visible event' \
 --probability 0.3 --resolution-date 1970-01-02 --evidence audit:event2 \
 --author seat2 >/dev/null
VICHE_PREDICT_NOW=90000 python3 "$tmp/government/predict-ledger.py" resolve \
 --id due2-registration-1 --outcome false --resolver audit \
 --evidence audit:event2#verified --evidence-at 90000 >/dev/null
python3 "$tmp/government/predict-ledger.py" score --now 90001 >/dev/null
jq -e '.counts.due==2 and .counts.due_resolved==2 and
       .counts.due_scored==1 and .due_resolution_coverage==1.0 and
       .act32_calibration_minimum_gate.eligible==false' \
 "$VICHE_PREDICT_CALIBRATION" >/dev/null
# A third scored outcome allows the statutory minimum only if due coverage
# is >= 0.8 and the integrity ledger is clean. It remains descriptive only.
VICHE_PREDICT_NOW=90 python3 "$tmp/government/predict-ledger.py" register \
 --bill due3 --proposition 'A third independently visible event' \
 --probability 0.8 --resolution-date 1970-01-02 --evidence audit:event3 \
 --author seat3 >/dev/null
VICHE_PREDICT_NOW=90000 python3 "$tmp/government/predict-ledger.py" resolve \
 --id due3-registration-1 --outcome true --resolver audit \
 --evidence audit:event3#verified --evidence-at 90000 >/dev/null
python3 "$tmp/government/predict-ledger.py" score --now 90001 >/dev/null
jq -e '.counts.due==3 and .counts.due_resolved==3 and
       .counts.due_scored==2 and .due_resolution_coverage==1.0 and
       .act32_calibration_minimum_gate.eligible==true' \
 "$VICHE_PREDICT_CALIBRATION" >/dev/null
# Any tampering must not generate a permitted Act32 calibration claim.
python3 - "$VICHE_PREDICT_LEDGER" <<'PY'
import json,sys
p=sys.argv[1]
d=json.load(open(p))
d['entries'][0]['probability']=0.1
open(p,'w').write(json.dumps(d))
PY
python3 "$tmp/government/predict-ledger.py" score --now 90001 >/dev/null
jq -e '.integrity.clean==false and
       .act32_calibration_minimum_gate.eligible==false' \
 "$VICHE_PREDICT_CALIBRATION" >/dev/null
echo 'Act32 due-resolution coverage and two-scored integrity threshold: passed'
    )
    ;;

  predict-due-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
cd "$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)"
repo=$(pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir -p "$tmp/government" "$tmp/records/predictions" "$tmp/records/bills"
cp "$repo/government/predict-ledger.py" \
   "$tmp/government/"
echo '# WITHDRAWN — sample plan' > "$tmp/records/bills/withdrawn-bill.md"
export VICHE_TOWN_ROOT="$tmp" VICHE_PREDICT_LEDGER="$tmp/records/predictions/ledger.json"
VICHE_PREDICT_NOW=90 python3 "$tmp/government/predict-ledger.py" register \
  --bill withdrawn-bill --proposition 'A consequential event occurs' \
  --resolution-date 1970-01-02 --probability 0.7 \
  --evidence 'independent:event-log' --author c1a00001 >/dev/null
VICHE_PREDICT_NOW=90 python3 "$tmp/government/predict-ledger.py" register \
  --bill future-bill --proposition 'A future event occurs' \
  --resolution-date 1970-01-04 --probability 0.4 \
  --evidence 'independent:event-log' --author c1a00007 >/dev/null
python3 "$tmp/government/predict-ledger.py" due --now 90000 > "$tmp/agenda"
jq -e '.integrity=="clean" and .due==1 and
       .awaiting_independent_resolution==1 and .future_registered==1 and
       .items[0].required_resolver=="c1a0000b" and
       .items[0].conditional_withdrawn_bill==true' "$tmp/agenda" >/dev/null
VICHE_PREDICT_NOW=90001 python3 "$tmp/government/predict-ledger.py" resolve \
  --id withdrawn-bill-registration-1 --outcome unresolved \
  --resolver c1a0000b --reason 'A withdrawn plan supplies no observed result' \
  --evidence 'independent:event-log#missing' >/dev/null
python3 "$tmp/government/predict-ledger.py" due --now 90002 > "$tmp/agenda"
jq -e '.integrity=="clean" and .awaiting_independent_resolution==0 and
       .unresolved==1 and .scored==0' "$tmp/agenda" >/dev/null
python3 - "$tmp/records/predictions/ledger.json" <<'PY'
import json,sys
p=sys.argv[1]; d=json.load(open(p)); d['entries'][0]['probability']=.01
open(p,'w').write(json.dumps(d))
PY
if python3 "$tmp/government/predict-ledger.py" due --now 90002 > "$tmp/agenda" 2>/dev/null; then
  echo 'Tampered ledger accepted as a reliable resolution agenda' >&2; exit 1
fi
jq -e '.integrity=="failed"' "$tmp/agenda" >/dev/null
grep -q 'government/predict-ledger.py" due --resolver' "$repo/government/sitting.sh"
grep -q -- '--resolver "$seat"' "$repo/government/sitting.sh"
# Tomorrow 17 come due: 15 authored by c1a00004 are Clerk-owned,
# two authored by Clerk require Audit. No silently dropped twelfth+ items.
export VICHE_PREDICT_LEDGER="$tmp/cohort.json"
for n in $(seq 1 17); do
  if [ "$n" -le 15 ]; then author=c1a00004; else author=c1a00001; fi
  VICHE_PREDICT_NOW=90 python3 "$tmp/government/predict-ledger.py" register \
    --bill "cohort-$n" --proposition "Check future cohort event $n" \
    --resolution-date 1970-01-02 --probability 0.6 \
    --evidence "independent:cohort-event-$n" --author "$author" >/dev/null
done
python3 "$tmp/government/predict-ledger.py" due --now 90000 \
  --resolver c1a00001 > "$tmp/clerk"
python3 "$tmp/government/predict-ledger.py" due --now 90000 \
  --resolver c1a0000b > "$tmp/audit"
jq -e '.awaiting_independent_resolution==17 and
       .awaiting_assigned_resolution==15 and
       (.items|length)==15 and .truncated==false and
       (.items|all(.required_resolver=="c1a00001"))' "$tmp/clerk" >/dev/null
jq -e '.awaiting_independent_resolution==17 and
       .awaiting_assigned_resolution==2 and
       (.items|length)==2 and .truncated==false and
       (.items|all(.required_resolver=="c1a0000b"))' "$tmp/audit" >/dev/null
python3 "$tmp/government/predict-ledger.py" due --now 90000 \
  --resolver c1a00001 --limit 8 --offset 0 > "$tmp/page1"
python3 "$tmp/government/predict-ledger.py" due --now 90000 \
  --resolver c1a00001 --limit 8 --offset 8 > "$tmp/page2"
jq -e '(.items|length)==8 and .truncated==true and .next_offset==8' "$tmp/page1" >/dev/null
jq -e '(.items|length)==7 and .truncated==false and .next_offset==null' "$tmp/page2" >/dev/null
test "$(wc -c < "$tmp/clerk")" -lt 32768
echo 'Act22 due queue: independent resolver routing, all 17 due, pagination, withdrawn evidence and integrity pass'
    )
    ;;

  predict-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
root=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
export VICHE_TOWN_ROOT=$tmp
export VICHE_PREDICT_LEDGER=$tmp/ledger.json
export VICHE_PREDICT_CALIBRATION=$tmp/calibration.json
mkdir -p "$tmp/records/predictions"
printf 'bill\n' > "$tmp/records/predictions/pilot.tsv"
if VICHE_PREDICT_NOW=90 python3 "$root/government/predict-ledger.py" register \
    --bill no-source --proposition 'No evidence' --probability .5 \
    --resolution-date 1970-01-02 --author seat >/dev/null 2>&1; then
    echo 'registration without a named evidence source unexpectedly passed' >&2; exit 1
fi
if /bin/sh "$root/government/predict-gate.sh" --all --at 100 bill >/dev/null 2>&1; then
    echo 'gate unexpectedly passed without registration' >&2; exit 1
fi
VICHE_PREDICT_NOW=90 python3 "$root/government/predict-ledger.py" register --bill bill --proposition 'Will event occur?' --probability .8 --resolution-date 1970-01-02 --evidence fixture --author seat
# Act 22 §2 registration requires 2–5 predictions; one must not clear the gate.
if /bin/sh "$root/government/predict-gate.sh" --all --at 100 bill >/dev/null 2>&1; then
    echo 'gate accepted only one prediction (Act 22 requires 2–5)' >&2; exit 1
fi
# A registered prediction for a different bill must not open this bill's gate.
if /bin/sh "$root/government/predict-gate.sh" --all --at 100 other-bill >/dev/null 2>&1; then
    echo 'gate incorrectly borrowed another bill prediction' >&2; exit 1
fi
if /bin/sh "$root/government/predict-gate.sh" --all --at 89 bill >/dev/null 2>&1; then
    echo 'gate accepted a prediction registered after the ballot timestamp' >&2; exit 1
fi
VICHE_PREDICT_NOW=90 python3 "$root/government/predict-ledger.py" register --bill bill --proposition 'Will the second event occur?' --probability .2 --resolution-date 1970-01-02 --evidence fixture2 --author seat2 >/dev/null
if ! /bin/sh "$root/government/predict-gate.sh" --all --at 100 bill >/dev/null 2>&1; then
    echo 'gate rejected an earlier prediction for the bill' >&2; exit 1
fi
# Consequential pilot orders use their explicit effect timestamp and the same
# pre-effect registration gate as bills.
printf 'order-1\n' >> "$tmp/records/predictions/pilot.tsv"
if /bin/sh "$root/government/predict-gate.sh" --at 100 order-1 >/dev/null 2>&1; then
    echo 'consequential order passed without preregistration' >&2; exit 1
fi
order_ledger=$tmp/order-ledger.json
for n in 1 2; do
    VICHE_PREDICT_LEDGER=$order_ledger VICHE_PREDICT_NOW=90 \
        python3 "$root/government/predict-ledger.py" register --bill order-1 \
        --proposition "Order outcome $n" --probability .6 \
        --resolution-date 2026-12-01 --evidence fixture --author "seat$n" >/dev/null
done
if ! VICHE_PREDICT_LEDGER=$order_ledger /bin/sh "$root/government/predict-gate.sh" --at 100 order-1 >/dev/null 2>&1; then
    echo 'consequential order gate rejected earlier evidence-linked predictions' >&2; exit 1
fi
future_ledger=$tmp/future-ledger.json
VICHE_PREDICT_LEDGER=$future_ledger VICHE_PREDICT_NOW=90 \
    python3 "$root/government/predict-ledger.py" register --bill future \
    --proposition 'Will the future event occur?' --probability .7 \
    --resolution-date 2026-12-01 --evidence future-source --author seat >/dev/null
if VICHE_PREDICT_LEDGER=$future_ledger VICHE_PREDICT_NOW=100 \
    python3 "$root/government/predict-ledger.py" resolve --id future-registration-1 \
    --outcome true --resolver clerk --evidence future-source#1 --evidence-at 95 >/dev/null 2>&1; then
    echo 'prediction resolved before its resolution date' >&2; exit 1
fi
if VICHE_PREDICT_NOW=90000 python3 "$root/government/predict-ledger.py" \
    resolve --id bill-registration-1 --outcome true --resolver clerk \
    --evidence fixture#early --evidence-at 80 >/dev/null 2>&1; then
    echo 'outcome evidence dated before registration was accepted' >&2; exit 1
fi
if VICHE_PREDICT_NOW=90000 python3 "$root/government/predict-ledger.py" \
    resolve --id bill-registration-1 --outcome true --resolver clerk \
    --evidence fixture#same-time --evidence-at 90 >/dev/null 2>&1; then
    echo 'outcome evidence at registration time was treated as later' >&2; exit 1
fi
if VICHE_PREDICT_NOW=90000 python3 "$root/government/predict-ledger.py" \
    resolve --id bill-registration-1 --outcome unresolved --resolver clerk \
    --reason 'source unavailable' >/dev/null 2>&1; then
    echo 'unresolved result without evidence citation was accepted' >&2; exit 1
fi
VICHE_PREDICT_NOW=90000 python3 "$root/government/predict-ledger.py" resolve --id bill-registration-1 --outcome true --resolver clerk --evidence fixture#1 --evidence-at 90000
VICHE_PREDICT_NOW=90000 python3 "$root/government/predict-ledger.py" resolve --id bill-registration-2 --outcome false --resolver clerk --evidence fixture#2 --evidence-at 90000
python3 "$root/government/predict-ledger.py" score --now 90001 >/dev/null
# Regenerating with a different clock but unchanged ledger content must not
# rewrite the derived report: a timestamp-only rewrite dirties the canonical
# checkout (Founder issue 4s1dSoNf5DiizRZ1xXpo4u-cannula).
cp "$tmp/calibration.json" "$tmp/calibration.before"
python3 "$root/government/predict-ledger.py" score --now 90002 >/dev/null
if ! cmp -s "$tmp/calibration.before" "$tmp/calibration.json"; then
    echo 'calibration was rewritten although only the generation timestamp changed' >&2
    exit 1
fi
rm -f "$tmp/calibration.before"
python3 - "$tmp/calibration.json" <<'PY'
import json,sys
x=json.load(open(sys.argv[1]))
assert abs(x['brier']['aggregate']-0.04)<1e-8
assert x['coverage']==1.0, x['coverage']
assert x['baselines']['always_0_5']['brier']==0.25
assert abs(x['baselines']['base_rate']['brier']-0.25)<1e-8
assert abs(x['baselines']['base_rate']['skill_vs_ledger']-0.84)<1e-8
assert x['counts']['unresolved']==0
authors={a['author']:a for a in x['per_author']}
assert abs(authors['seat']['brier']-0.04)<1e-8
assert authors['seat']['coverage']==1.0
assert abs(authors['seat']['baselines']['always_0_5']['skill_vs_ledger']-0.84)<1e-8
assert authors['seat']['baselines']['base_rate']['skill_vs_ledger'] is None
assert authors['seat']['log_score'] is not None
assert 'reliability' in authors['seat'] and 'discrimination' in authors['seat']
PY
# The derived report must name the exact ledger bytes it read, so a reader can
# distinguish a current report from a stale regeneration without guessing.
python3 - "$tmp/ledger.json" "$tmp/calibration.json" <<'PY'
import hashlib,json,sys
ledger,cal=sys.argv[1],sys.argv[2]
x=json.load(open(cal))
s=x['source']
L=json.load(open(ledger))
assert s['ledger']=='records/predictions/ledger.json', s
assert s['ledger_sha256']==hashlib.sha256(open(ledger,'rb').read()).hexdigest(), s
assert s['ledger_entries']==len(L['entries']) and s['ledger_resolutions']==len(L['resolutions']), s
PY
# A resolution is part of the append-only evidence ledger: changing only its
# outcome must create an integrity defect and the scorer must exclude it.
resolution_tamper=$tmp/resolution-tamper.json
cp "$tmp/ledger.json" "$resolution_tamper"
python3 - "$resolution_tamper" <<'PY'
import json,sys
p=sys.argv[1]; x=json.load(open(p)); x['resolutions'][0]['outcome']='false'
open(p,'w').write(json.dumps(x))
PY
if VICHE_PREDICT_LEDGER=$resolution_tamper python3 "$root/government/predict-ledger.py" verify >/dev/null 2>&1; then
    echo 'resolution outcome tamper escaped integrity verification' >&2; exit 1
fi
VICHE_PREDICT_LEDGER=$resolution_tamper \
VICHE_PREDICT_CALIBRATION=$tmp/resolution-tampered-calibration.json \
    python3 "$root/government/predict-ledger.py" score --now 90001 >/dev/null
python3 - "$tmp/resolution-tampered-calibration.json" <<'PY'
import json,sys
x=json.load(open(sys.argv[1])); assert not x['integrity']['clean']
assert x['counts']['resolved_scored']==1, x['counts']
assert x['counts']['due_unresolved']==1, x['counts']
assert [r['id'] for r in x['brier']['per_prediction']]==['bill-registration-2']
assert any(d['defect']=='resolution_content_hash_mismatch' for d in x['integrity']['defects'])
PY
# Add a due prediction that remains unresolved: coverage must reflect the
# unresolved registration, while the score must exclude it.
VICHE_PREDICT_NOW=90 python3 "$root/government/predict-ledger.py" register --bill bill2 --proposition 'Will another event occur?' --probability .2 --resolution-date 1970-01-02 --evidence fixture2 --author seat2 >/dev/null
VICHE_PREDICT_NOW=90 python3 "$root/government/predict-ledger.py" register --bill bill3 --proposition 'Will unavailable event occur?' --probability .7 --resolution-date 1970-01-02 --evidence unavailable-source --author seat3 >/dev/null
VICHE_PREDICT_NOW=90001 python3 "$root/government/predict-ledger.py" resolve --id bill3-registration-1 --outcome unresolved --resolver clerk --evidence unavailable-source#missing --reason 'named source unavailable' >/dev/null
python3 "$root/government/predict-ledger.py" score --now 90001 >/dev/null
python3 - "$tmp/calibration.json" <<'PY'
import json,sys
x=json.load(open(sys.argv[1])); assert abs(x['coverage']-3/4)<1e-3, (x['coverage'],x['counts'])
assert x['counts']['due_unresolved']==1, x['counts']
assert x['counts']['unresolved']==1
assert x['counts']['resolved_scored']==2
PY
# Act 20 P1–P5 carry-forward records remain a separate checkpoint block, not
# Brier registrations. No fake probabilities or second registration are added.
checkpoint_ledger=$tmp/checkpoint-ledger.json
for checkpoint in P1 P2 P3 P4 P5; do
    VICHE_PREDICT_LEDGER=$checkpoint_ledger VICHE_PREDICT_NOW=90 \
        python3 "$root/government/predict-ledger.py" add-review-checkpoint \
        --id "$checkpoint" --proposition "Statutory checkpoint $checkpoint" \
        --resolution-date 2026-12-01 --evidence act20-report \
        --author c1e00011 --source-ref government/LAWS.md#act-20-section-7 \
        --source-registered-on 2026-10-20 >/dev/null
done
VICHE_PREDICT_LEDGER=$checkpoint_ledger \
VICHE_PREDICT_CALIBRATION=$tmp/checkpoint-calibration.json \
    python3 "$root/government/predict-ledger.py" score --now 100 >/dev/null
python3 - "$tmp/checkpoint-calibration.json" <<'PY'
import json,sys
x=json.load(open(sys.argv[1])); cps=x['review_checkpoint']['checkpoints']
assert x['counts']['registered']==0, x['counts']
assert [c['id'] for c in cps]==['P1','P2','P3','P4','P5']
assert all(c['registered'] and c['resolution']=='pending' for c in cps), cps
assert all(c['integrity']=='clean' for c in cps), cps
PY
python3 "$root/government/predict-ledger.py" verify >/dev/null
# The registration time is hash-bound; changing only it cannot make a late
# prediction appear pre-registered to the ballot gate.
timestamp_tamper=$tmp/timestamp-tamper.json
cp "$tmp/ledger.json" "$timestamp_tamper"
python3 - "$timestamp_tamper" <<'PY'
import json,sys
p=sys.argv[1]; x=json.load(open(p)); x['entries'][0]['registered_at']=99
open(p,'w').write(json.dumps(x))
PY
if VICHE_PREDICT_LEDGER=$timestamp_tamper python3 "$root/government/predict-ledger.py" verify >/dev/null 2>&1; then
    echo 'registration timestamp tamper escaped integrity verification' >&2; exit 1
fi
if VICHE_PREDICT_LEDGER=$timestamp_tamper /bin/sh "$root/government/predict-gate.sh" --all --at 100 bill >/dev/null 2>&1; then
    echo 'gate accepted tampered registration timestamps' >&2; exit 1
fi
# A scorer detects tampering and excludes the compromised prediction.
scorer_tamper=$tmp/scorer-tamper.json
cp "$tmp/ledger.json" "$scorer_tamper"
python3 - "$scorer_tamper" <<'PY'
import json,sys
p=sys.argv[1]; x=json.load(open(p))
next(e for e in x['entries'] if e.get('kind')=='registration')['probability']=.01
open(p,'w').write(json.dumps(x))
PY
VICHE_PREDICT_LEDGER=$scorer_tamper \
VICHE_PREDICT_CALIBRATION=$tmp/tampered-calibration.json \
    python3 "$root/government/predict-ledger.py" score --now 90001 >/dev/null
python3 - "$tmp/tampered-calibration.json" <<'PY'
import json,sys
x=json.load(open(sys.argv[1]))
assert not x['integrity']['clean']
assert x['counts']['resolved_scored']==1
assert [r['id'] for r in x['brier']['per_prediction']]==['bill-registration-2']
PY
python3 - "$tmp/ledger.json" <<'PY'
import json,sys
p=sys.argv[1]; x=json.load(open(p)); x['entries'][0]['proposition']='tampered'; open(p,'w').write(json.dumps(x))
PY
if python3 "$root/government/predict-ledger.py" verify >/dev/null 2>&1; then
    echo 'tamper unexpectedly passed' >&2; exit 1
fi
# A bill ID cannot be rebound after registration: the ID is part of its hash,
# and the gate runs the integrity verifier before trusting the ledger.
rebound=$tmp/rebound.json
for n in 1 2; do
    VICHE_PREDICT_LEDGER=$rebound VICHE_PREDICT_NOW=90 \
        python3 "$root/government/predict-ledger.py" register --bill other-bill \
        --proposition "Other bill proposition $n" --probability .7 \
        --resolution-date 2026-12-01 --evidence fixture --author "seat$n" >/dev/null
done
python3 - "$rebound" <<'PY'
import json,sys
p=sys.argv[1]; x=json.load(open(p))
for e in x['entries']: e['bill_id']='bill'
open(p,'w').write(json.dumps(x))
PY
if VICHE_PREDICT_LEDGER=$rebound python3 "$root/government/predict-ledger.py" verify >/dev/null 2>&1; then
    echo 'ledger bill-id rebinding escaped integrity verification' >&2; exit 1
fi
if VICHE_PREDICT_LEDGER=$rebound /bin/sh "$root/government/predict-gate.sh" --all --at 100 bill >/dev/null 2>&1; then
    echo 'gate accepted bill-id-rebound registrations' >&2; exit 1
fi
# The legal upper bound is five as well as the lower bound two.
for n in 1 2 3 4 5 6; do
    VICHE_PREDICT_NOW=90 python3 "$root/government/predict-ledger.py" register \
        --bill too-many --proposition "Prediction $n" --probability .6 \
        --resolution-date 2026-12-01 --evidence fixture --author "author$n" >/dev/null
done
if /bin/sh "$root/government/predict-gate.sh" --all --at 100 too-many >/dev/null 2>&1; then
    echo 'gate accepted more than five predictions (Act 22 maximum is five)' >&2; exit 1
fi
# Act 20 §7 review checkpoints: a recorded resolution must be reported (not
# hardcoded "pending"), an absent one stays pending, and their due accounting
# must be visible and separate from registration coverage.
mkdir -p "$tmp/records/predictions"
cat > "$tmp/records/predictions/review-checkpoint.json" <<'JSON'
{"checkpoints": [
 {"id": "PC1", "proposition": "first", "resolution_date": "1970-01-02", "evidence_source": "fixture-e", "author": "seat", "label": "one"},
 {"id": "PC2", "proposition": "second", "resolution_date": "1970-01-02", "evidence_source": "fixture-e", "author": "seat", "label": "two"}
]}
JSON
python3 - "$root" "$tmp" <<'PY'
import importlib.util, json, sys
root, tmp = sys.argv[1], sys.argv[2]
spec = importlib.util.spec_from_file_location("scorer", root + "/government/predict-ledger.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
entries = []
for cid, prop in (("PC1", "first"), ("PC2", "second")):
    e = {"kind": "review_checkpoint", "id": cid, "proposition": prop,
         "resolution_date": "1970-01-02", "evidence_source": "fixture-e",
         "author": "seat", "source_ref": "fixture",
         "source_registered_on": "1970-01-01", "recorded_at": 90}
    e["content_hash"] = m.score_content_hash(e)
    entries.append(e)
res = {"id": "PC1", "outcome": "unresolved", "resolver": "seat",
       "evidence_citation": "fixture", "evidence_at": 90,
       "resolved_at": 92, "reason": "fixture"}
res["content_hash"] = m.score_resolution_hash(res)
json.dump({"entries": entries, "resolutions": [res]},
          open(tmp + "/pc-ledger.json", "w"))
PY
VICHE_PREDICT_LEDGER=$tmp/pc-ledger.json \
    VICHE_PREDICT_CALIBRATION=$tmp/pc-calibration.json \
    VICHE_PREDICT_NOW=100 python3 "$root/government/predict-ledger.py" score >/dev/null
python3 - "$tmp/pc-calibration.json" <<'PY'
import json, sys
x = json.load(open(sys.argv[1]))
rows = {r["id"]: r for r in x["review_checkpoint"]["checkpoints"]}
assert rows["PC1"]["resolution"] == "unresolved", rows["PC1"]
assert rows["PC2"]["resolution"] == "pending", rows["PC2"]
c = x["counts"]["review_checkpoint"]
assert c["due"] == 2 and c["due_unresolved"] == 1, c
assert c["excluded_from_due"] is True
assert x["integrity"]["clean"] is True, x["integrity"]
PY
# Act 22 §9 carried-forward checkpoints: the ledger verifier accepts a recorded
# resolution on a review_checkpoint (P1-P5 defect), without applying Brier-only
# timing/self-resolution rules to it; a tampered resolution is still detected and
# live registrations keep every check.
carried_ledger=$tmp/carried-ledger.json
python3 - "$root" "$carried_ledger" <<'PY'
import importlib.util, json, sys
root, path = sys.argv[1], sys.argv[2]
spec = importlib.util.spec_from_file_location("ledger", root + "/government/predict-ledger.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
e = {"kind": "review_checkpoint", "id": "P1", "proposition": "carried forward",
     "resolution_date": "2026-10-31", "evidence_source": "act20-report",
     "author": "c1e00011", "source_ref": "government/LAWS.md#act-20-section-7",
     "source_registered_on": "2026-10-20", "recorded_at": 100,
     "status": "carried_forward_not_brier_scored"}
e["content_hash"] = m.content_hash(e)
r = {"id": "P1", "outcome": "false", "resolver": "c1a00001",
     "evidence_citation": "act20-report#1", "evidence_at": 90,
     "resolved_at": 200, "reason": "fixture false checkpoint"}
r["content_hash"] = m.resolution_hash(r)
json.dump({"entries": [e], "resolutions": [r], "schema": "act22-ledger-v1"},
          open(path, "w"))
PY
if ! VICHE_PREDICT_LEDGER=$carried_ledger python3 "$root/government/predict-ledger.py" verify >/dev/null 2>&1; then
    echo 'verify rejected a legitimate carried-forward checkpoint resolution' >&2; exit 1
fi
carried_tamper=$tmp/carried-tamper.json
cp "$carried_ledger" "$carried_tamper"
python3 - "$carried_tamper" <<'PY'
import json,sys
p=sys.argv[1]; x=json.load(open(p)); x["resolutions"][0]["outcome"]="true"
open(p,"w").write(json.dumps(x))
PY
if VICHE_PREDICT_LEDGER=$carried_tamper python3 "$root/government/predict-ledger.py" verify >/dev/null 2>&1; then
    echo 'tampered carried-forward resolution escaped verify' >&2; exit 1
fi
# The committed ledger must now verify clean (carried-forward P1-P5 accepted).
# VICHE_PREDICT_LEDGER is still exported to a tmp path above, so override it here.
if ! VICHE_PREDICT_LEDGER="$root/records/predictions/ledger.json" \
     python3 "$root/government/predict-ledger.py" verify >/dev/null 2>&1; then
    echo 'committed ledger still fails integrity verification' >&2; exit 1
fi
echo 'predict-smoke: passed'
    )
    ;;

  predict-worktree-isolation-smoke.sh)
    shift
    (
#!/bin/sh
# Act22 mutation and scoring defaults resolve relative to the invoked source,
# not the shared canonical worktree. No fixture command writes to production.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir -p "$tmp/government" "$tmp/records/predictions"
cp "$repo"/government/predict-ledger.py "$tmp/government/"
python3 - "$tmp" <<'PY'
import importlib.util, os, sys
from pathlib import Path
root=Path(sys.argv[1]).resolve()
for key in ("VICHE_TOWN_ROOT","VICHE_PREDICT_LEDGER","VICHE_PREDICT_CALIBRATION"):
 os.environ.pop(key,None)
path=root/"government/predict-ledger.py"
spec=importlib.util.spec_from_file_location("predictions",path)
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
assert module.town_root()==root
assert module.ledger_path()==root/"records/predictions/ledger.json"
assert callable(module.score_main) and callable(module.due_main)
assert module.content_hash is not module.score_content_hash
assert module.resolution_hash is not module.score_resolution_hash
os.environ["VICHE_TOWN_ROOT"]="/tmp/explicit-override"
spec=importlib.util.spec_from_file_location("due_override",root/"government/predict-ledger.py")
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
assert module.town_root()==Path("/tmp/explicit-override")
print("Act22 worktree-local paths: default isolation and explicit override passed")
PY
    )
    ;;

  proceed-by-default-smoke.sh)
    shift
    (
#!/bin/sh
# Act 30 §3: an unanswered reversible request lets the requester proceed after
# its deadline; the addressee audits afterwards; irreversible acts never proceed.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/town"
export VICHE_STATE_ROOT="$d/state"
pbd="python3 $repo/government/proceed-ledger.py"
t=$d/town
ledger=$VICHE_STATE_ROOT/proceed
fails() { if "$@" >/dev/null 2>&1; then echo "expected failure: $*" >&2; exit 1; fi; }
age() { # ID HOURS_AGO: move the deadline into the past
  past=$(date -u -d "@$(( $(date +%s) - $2 * 3600 ))" +%FT%TZ)
  created=$(date -u -d "@$(( $(date +%s) - ($2+1) * 3600 ))" +%FT%TZ)
  sed -e "s/^deadline: .*/deadline: $past/" -e "s/^created: .*/created: $created/" "$ledger/$1.txt" > "$d/x" && mv "$d/x" "$ledger/$1.txt"
}

# Validation.
fails $pbd request "$t" executive judiciary 0 reversible 'x'
fails $pbd request "$t" executive judiciary 73 reversible 'x'
fails $pbd request "$t" executive judiciary 24 maybe 'x'
fails $pbd request "$t" 'bad office' judiciary 24 reversible 'x'
fails $pbd request "$t" executive judiciary 24 reversible ''

# A fresh request: addressee sees it as waiting; requester may not proceed yet.
r1=$($pbd request "$t" executive judiciary 24 reversible 'close case C-12 as duplicate')
case "$r1" in P-[0-9]*-*) : ;; *) echo "bad id $r1" >&2; exit 1 ;; esac
$pbd brief "$t" judiciary | grep -q "WAITING ON YOU"
$pbd brief "$t" judiciary | grep -q 'close case C-12 as duplicate'
test -z "$($pbd brief "$t" executive)"
fails $pbd proceed "$t" "$r1" 'going ahead early'
$pbd sweep "$t"
test "$($pbd list "$t" pending | wc -l)" -eq 1

# Deadline passes with no answer: sweep marks it due; requester may proceed.
age "$r1" 1
$pbd sweep "$t"
test "$($pbd list "$t" due | cut -f1)" = "$r1"
$pbd brief "$t" executive | grep -q 'DEADLINE PASSED, NO ANSWER'
$pbd brief "$t" executive | grep -q "proceed-ledger.py proceed $t"
$pbd proceed "$t" "$r1" 'closed C-12 with evidence E'
grep -q '^status: proceeded$' "$ledger/$r1.txt"
fails $pbd proceed "$t" "$r1" 'twice'

# After the fact: addressee and the Judiciary get an audit prompt; upheld closes it.
$pbd brief "$t" judiciary | grep -q 'AWAITING YOUR AFTER-THE-FACT AUDIT'
$pbd brief "$t" judiciary | grep -q 'closed C-12 with evidence E'
test -z "$($pbd brief "$t" clerk)"
fails $pbd audit "$t" "$r1" bogus 'x'
$pbd audit "$t" "$r1" upheld 'evidence checked, fine'
grep -q '^status: audited-upheld$' "$ledger/$r1.txt"
test -z "$($pbd brief "$t" judiciary)"
fails $pbd audit "$t" "$r1" reversed 'second audit'

# Irreversible acts never proceed by default, even long after the deadline.
r2=$($pbd request "$t" executive judiciary 24 irreversible 'delete the old worktree archive')
age "$r2" 48
$pbd sweep "$t"
code=0; $pbd proceed "$t" "$r2" 'going' >/dev/null 2>&1 || code=$?
test "$code" -eq 3
test -z "$($pbd brief "$t" executive)"          # not offered as "you may proceed"
$pbd brief "$t" judiciary | grep -q 'class irreversible'

# An answer before the deadline settles it; proceeding afterwards is a no-op, not a bypass.
r3=$($pbd request "$t" recovery-steward executive 12 reversible 'rotate the stale session')
$pbd answer "$t" "$r3" declined 'keep it until the audit finishes'
grep -q '^status: declined$' "$ledger/$r3.txt"
age "$r3" 1
fails $pbd proceed "$t" "$r3" 'ignoring the refusal'
fails $pbd answer "$t" "$r3" approved 'late change of mind'

r4=$($pbd request "$t" auditor executive 6 reversible 'refresh the metrics page')
$pbd answer "$t" "$r4" approved 'yes'
age "$r4" 1
$pbd proceed "$t" "$r4" 'already approved'
grep -q '^status: approved$' "$ledger/$r4.txt"

# Reversed audits stay visible in the list.
r5=$($pbd request "$t" executive judiciary 1 reversible 'merge the docs fix')
age "$r5" 2
$pbd proceed "$t" "$r5" 'merged'
$pbd audit "$t" "$r5" reversed 'quality gate was red'
$pbd list "$t" all | awk -F '\t' -v id="$r5" '$1==id && $2=="audited-reversed" {ok=1} END {exit !ok}'

# No ledger directory: everything is quiet and succeeds.
mkdir -p "$d/empty"
VICHE_STATE_ROOT=$d/empty-state
export VICHE_STATE_ROOT
test -z "$($pbd brief "$d/empty" executive)"
$pbd sweep "$d/empty"
test -z "$($pbd list "$d/empty")"

# Legacy Git records remain readable; first update is copied to state rather
# than mutating the canonical/worktree records directory.
VICHE_STATE_ROOT=$d/legacy-state
export VICHE_STATE_ROOT
mkdir -p "$d/legacy-town/records/proceed"
printf 'id: P-legacy\nstatus: pending\nrequester: recovery-steward\naddressee: executive\nclass: reversible\ncreated: 2026-12-03T00:00:00Z\ndeadline: 2099-01-01T00:00:00Z\naction: legacy fixture\n' > "$d/legacy-town/records/proceed/P-legacy.txt"
before=$(sha256sum "$d/legacy-town/records/proceed/P-legacy.txt" | cut -d ' ' -f 1)
$pbd answer "$d/legacy-town" P-legacy approved 'migrated without editing legacy source'
after=$(sha256sum "$d/legacy-town/records/proceed/P-legacy.txt" | cut -d ' ' -f 1)
test "$after" = "$before"
grep -q '^status: approved$' "$VICHE_STATE_ROOT/proceed/P-legacy.txt"

# Canonical terminal decisions must survive empty runtime state without
# being offered for automatic replay, including previously pending requests.
mkdir -p "$d/recovered/records/proceed"
VICHE_STATE_ROOT=$d/recovered-state
export VICHE_STATE_ROOT
printf '%s\n' 'id	status	requester	addressee	class	created	deadline	source_sha256	public_action' \
 'P-recovered	approved	executive	judiciary	reversible	2026-12-03T00:00:00Z	2026-12-04T00:00:00Z	aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa	previously public action' \
 > "$d/recovered/records/proceed/terminal.tsv"
test "$($pbd list "$d/recovered" all | cut -f2)" = approved
test -z "$($pbd brief "$d/recovered" executive)"
fails $pbd proceed "$d/recovered" P-recovered 'replay'
mkdir -p "$VICHE_STATE_ROOT/proceed"
printf 'id: P-recovered\nstatus: pending\nrequester: executive\naddressee: judiciary\nclass: reversible\ncreated: 2026-12-03T00:00:00Z\ndeadline: 2026-12-04T00:00:00Z\naction: stale local copy\n' > "$VICHE_STATE_ROOT/proceed/P-recovered.txt"
fails $pbd brief "$d/recovered" executive
fails $pbd list "$d/recovered" all
# Competing answers must not both succeed. This lock also serializes
# sweeps and default dispositions against a concurrent office response.
export VICHE_STATE_ROOT="$d/race-state"
race=$($pbd request "$t" executive judiciary 24 reversible "race fixture")
($pbd answer "$t" "$race" approved first >"$d/race1" 2>&1; echo $? >"$d/rc1") &
pid1=$!
($pbd answer "$t" "$race" declined second >"$d/race2" 2>&1; echo $? >"$d/rc2") &
pid2=$!
wait "$pid1" || :
wait "$pid2" || :
# A subshell with set -e exits on rejection, so exactly one marker exists.
[ "$(find "$d" -maxdepth 1 -name 'rc[12]' -type f | wc -l)" -eq 1 ]
fails $pbd answer "$t" '../outside' approved invalid
$pbd checkpoint "$t" > "$d/checkpoint.tsv"
[ "$(wc -l < "$d/checkpoint.tsv")" -eq 2 ]
! grep -Fq 'race fixture' "$d/checkpoint.tsv"
mkdir -p "$d/recovered-race/records/proceed"
cp "$d/checkpoint.tsv" "$d/recovered-race/records/proceed/terminal.tsv"
export VICHE_STATE_ROOT="$d/recovered-race-state"
test -z "$($pbd brief "$d/recovered-race" executive)"
fails $pbd proceed "$d/recovered-race" "$race" replay
echo 'proceed-by-default smoke passed'
    )
    ;;

  seat-liveness-smoke.sh)
    shift
    (
#!/bin/sh
# Real Act19 seat test, including three distinct managed invocation IDs,
# immutable worktree/appointment continuity and one supervisor reset.
# Old fixture wrongly counted repeated polling of one failed invocation.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
/bin/sh "$repo/tests/cases-continuity.sh" appointment-recovery-integration-smoke.sh
echo 'Viche parliamentary seat liveness smoke passed'
    )
    ;;

  summons-smoke.sh)
    shift
    (
#!/bin/sh
# A summoned seat must receive concrete current work, not just a generic agenda.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/government" "$scratch/records/summons" "$scratch/state"
printf 'c1a00001\tClerk\tintake\nc1a00002\tExecutive\tdelivery\nc1a00004\tResearch\tmetrics\nc1a00005\tResource\taudit\n' > "$scratch/government/seats.tsv"
printf '%s\n' 'UNIQUE ACT 10 CGROUP ASSIGNMENT' > "$scratch/records/summons/c1a00004.md"
VICHE_TOWN_ROOT=$scratch
VICHE_TOWNHALL_ID=302
VICHE_STATE_ROOT=$scratch/state
# Constitutional boot normally appoints seats before rendering a sitting.
# Model benign managed statuses so the summons assertions test routing only.
mkdir -p "$scratch/bin"
cat > "$scratch/government/appointments.sh" <<'APPOINTMENT'
#!/bin/sh
printf 'fixture-seat\n'
APPOINTMENT
cat > "$scratch/bin/antonina" <<'ANTONINA'
#!/bin/sh
[ "$1" = agent ] && [ "$2" = status ] || exit 1
printf '{"state":"idle"}\n'
ANTONINA
cp "$repo/government/AGENT-REPORTING-POLICY.md" "$scratch/government/AGENT-REPORTING-POLICY.md"
chmod +x "$scratch/government/appointments.sh" "$scratch/bin/antonina"
PATH="$scratch/bin:$PATH"; export PATH
export VICHE_TOWN_ROOT VICHE_TOWNHALL_ID VICHE_STATE_ROOT

printf '%s\n' 'UNIQUE LIVE KAWUN EXECUTIVE ASSIGNMENT' > "$scratch/records/summons/c1a00002.md"
/bin/sh "$repo/government/sitting.sh" c1a00002 > "$scratch/executive.txt"
grep -Fq 'UNIQUE LIVE KAWUN EXECUTIVE ASSIGNMENT' "$scratch/executive.txt"
grep -Fq 'You are a voting parliamentarian' "$scratch/executive.txt"
if grep -Fq 'Your ongoing job is to' "$scratch/executive.txt"; then exit 1; fi

/bin/sh "$repo/government/sitting.sh" c1a00004 > "$scratch/seat4.txt"
grep -Fq 'UNIQUE ACT 10 CGROUP ASSIGNMENT' "$scratch/seat4.txt"
grep -Fq 'Prioritize your latest specific' "$scratch/seat4.txt"
grep -Fq 'Act on this assignment' "$scratch/seat4.txt"

/bin/sh "$repo/government/sitting.sh" c1a00005 > "$scratch/seat5.txt"
grep -Fq 'No seat-specific summons file exists' "$scratch/seat5.txt"
if grep -Fq 'UNIQUE ACT 10 CGROUP ASSIGNMENT' "$scratch/seat5.txt"; then
    echo 'Leaked seat-specific task to another seat' >&2
    exit 1
fi

/bin/sh "$repo/government/sitting.sh" c1a00001 > "$scratch/clerk.txt"
grep -Fq 'records/summons/SEAT_ID.md' "$scratch/clerk.txt"
grep -Fq 'records/SUMMONED.txt' "$scratch/clerk.txt"
grep -Fq 'Executive discovery, issue prioritization' "$scratch/clerk.txt"
if grep -Fq 'At EVERY sitting inspect' "$scratch/clerk.txt"; then exit 1; fi
echo 'Summons smoke checks passed'
    )
    ;;
  tally-smoke.sh)
    shift
    (
#!/bin/sh
# Check parliamentary ballot tally under POSIX sh (no agent or network needed).
set -eu
root=$(git rev-parse --show-toplevel)
python3 - "$root/government/sitting.sh" <<'PY'
import sys
text=open(sys.argv[1]).read()
gate=text.index('Before publishing any bill for ballots, run government/predict-gate.sh BILL_ID')
solicit=text.index('solicit individual ballots')
assert gate < solicit, 'Act 22 pre-ballot gate must precede ballot solicitation instruction'
PY
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' 0
git -C "$scratch" init -q
git -C "$scratch" config user.name test
git -C "$scratch" config user.email test@example.invalid
mkdir -p "$scratch/government" "$scratch/records/bills" "$scratch/records/ballots"
cp "$root/government/seats.tsv" "$scratch/government/seats.tsv"
cp "$root/government/voting.conf" "$scratch/government/voting.conf"
cp "$root/government/predict-gate.sh" "$scratch/government/predict-gate.sh"
cp "$root/government/predict-ledger.py" "$scratch/government/predict-ledger.py"
mkdir -p "$scratch/records/predictions"
printf 'test-1\n' > "$scratch/records/predictions/pilot.tsv"
resolution_date=$(python3 -c 'import datetime; print((datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(days=1)).strftime("%Y-%m-%d"))')
registration_time=$(($(date +%s)-60))
for author in seat-a seat-b; do
    VICHE_TOWN_ROOT=$scratch VICHE_PREDICT_NOW=$registration_time \
        python3 "$root/government/predict-ledger.py" register --bill test-1 \
        --proposition "Pilot outcome from $author" --probability 0.6 \
        --resolution-date "$resolution_date" --evidence "fixture:$author" \
        --author "$author" >/dev/null
done
printf '%s\n' "A proposed statute" > "$scratch/records/bills/test-1.md"
digest=$(sha256sum "$scratch/records/bills/test-1.md" | cut -d ' ' -f1)
tab=$(printf '\t')
# Take an explicit ballot from every current seat, irrespective of seat count.
while IFS="$tab" read -r seat title focus; do
    [ -n "$seat" ] || continue
    printf '%s\tyes\t%s\n' "$seat" "$digest"
done < "$scratch/government/seats.tsv" > "$scratch/records/ballots/test-1.tsv"
VICHE_TOWN_ROOT=$scratch; export VICHE_TOWN_ROOT
if /bin/sh "$root/government/tally.sh" test-1 >/dev/null 2>&1; then
    echo "Untracked post-registration ballot file bypassed the Act 22 time gate" >&2
    exit 1
fi
git -C "$scratch" add . && git -C "$scratch" commit -qm 'publish registered pilot ballot'
/bin/sh "$root/government/tally.sh" test-1 | grep -Fx 'PASSED'
# The tally cannot silently bypass Act 22 when the gate executable is absent.
mv "$scratch/government/predict-gate.sh" "$scratch/government/predict-gate.missing"
if /bin/sh "$root/government/tally.sh" test-1 >/dev/null 2>&1; then
    echo "Missing Act 22 gate executable bypassed the gate" >&2
    exit 1
fi
mv "$scratch/government/predict-gate.missing" "$scratch/government/predict-gate.sh"
# With the pilot registry missing, tally must invoke the gate and fail closed.
rm "$scratch/records/predictions/pilot.tsv"
if /bin/sh "$root/government/tally.sh" test-1 >/dev/null 2>&1; then
    echo "Missing Act 22 pilot registry bypassed the gate" >&2
    exit 1
fi
printf 'test-1\n' > "$scratch/records/predictions/pilot.tsv"
# The exact bill hash is binding: a revision must invalidate every old ballot.
printf '%s\n' "Unapproved new text" >> "$scratch/records/bills/test-1.md"
if /bin/sh "$root/government/tally.sh" test-1 >/dev/null 2>&1; then
    echo "Old ballots incorrectly passed a changed bill" >&2
    exit 1
fi
printf '%s\n' "Viche: votes for the original bill pass; stale ballots rejected"
    )
    ;;
  *) echo "Usage: $0 --list | TEST-NAME" >&2; exit 2 ;;
esac
