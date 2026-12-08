#!/bin/sh
# Coherent oversight test cases. Each case runs in an isolated subshell.
# Run one by name, or --list for the canonical runner. No unpacking.
case "${1:-}" in
  --list)
    printf "%s\n" \
      'audit-prompt-budget-smoke.sh' \
      'board-trail-board-error-smoke.sh' \
      'board-trail-index-smoke.sh' \
      'board-trail-opaque-id-smoke.sh' \
      'board-trail-pagination-cap-smoke.sh' \
      'board-trail-refresh-smoke.sh' \
      'board-trail-smoke.sh' \
      'board-trail-terminal-agreement-smoke.sh' \
      'founder-incidents-smoke.sh' \
      'outcome-metrics-smoke.sh' \
      'oversight-release-signal-smoke.sh' \
      'randomized-audit-smoke.sh'
    ;;

  audit-prompt-budget-smoke.sh)
    shift
    (
#!/bin/sh
# The audit --prompt must stay under the kernel per-argument limit even when
# the deterministic incident evidence is very large. The full evidence is
# preserved in a durable file that the agent reads, not inlined into argv.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/town/government" "$d/state/oversight/random" "$d/seats/branches/judiciary" "$d/bin"
cp "$repo/government/audit-cycle.sh" "$d/town/government/audit-cycle.sh"
cp "$repo/government/agent-state.sh" "$d/town/government/agent-state.sh"
cp "$repo/government/AGENT-REPORTING-POLICY.md" "$d/town/government/AGENT-REPORTING-POLICY.md"
printf 'Charter\n' > "$d/charter"
printf 'observation\n' > "$d/state/oversight/observations.tsv"
printf 'incident\n' > "$d/state/oversight/incident.json"
cat > "$d/town/government/appointments.sh" <<'APPOINT'
#!/bin/sh
printf 'judicial-fixture-agent\n'
APPOINT
cat > "$d/town/government/audit-selection.py" <<'SAMPLE'
import json,os,pathlib
now=int(os.environ['VICHE_OVERSIGHT_NOW'])
r=pathlib.Path(os.environ['VICHE_STATE_ROOT'])/'oversight/random'
v={'at':now,'seed_after_snapshot':'b'*64,
   'cases':[{'case_id':'0123456789abcdef01'}]}
(r/'latest.json').write_text(json.dumps(v)+'\n')
print(json.dumps(v))
SAMPLE
# A large frozen incident report with a distinctive inline marker.
python3 - "$d/state/oversight/random/incident.json" <<'PY'
import json,sys
marker='E2BIG_INLINE_MARKER_9f3c'
obj={'at':1,'cases_total':464,
     'signals':[{'case_id':'x','blob':marker + 'z'*200000}]}
open(sys.argv[1],'w').write(json.dumps(obj))
PY
# Mock Antonina: emulate the E2BIG argv ceiling and detect leaked evidence.
cat > "$d/bin/antonina" <<'ANTONINA'
#!/bin/sh
case "$1 $2" in
 'agent status') printf '{"state":"idle"}\n' ;;
 'agent run')
    prompt=
    prev=
    for a in "$@"; do
      [ "$prev" = '--prompt' ] && prompt=$a
      prev=$a
    done
    plen=${#prompt}
    if [ "$plen" -gt 120000 ]; then
      echo "mock E2BIG: prompt length $plen exceeds argv budget" >&2
      exit 7
    fi
    case "$prompt" in
      *E2BIG_INLINE_MARKER_9f3c*)
        echo 'full incident evidence leaked inline into prompt' >&2
        exit 8 ;;
      *audit-evidence.txt*) : ;;
      *) echo 'prompt missing durable evidence pointer' >&2; exit 9 ;;
    esac
    printf '%s\n' "$plen" >> "$MOCK_PROMPT_SIZES"
    printf 'run\n' >> "$MOCK_RUNS" ;;
 *) echo "Unexpected Antonina: $*" >&2; exit 2 ;;
esac
ANTONINA
chmod +x "$d/town/government/appointments.sh" "$d/bin/antonina"
base=2000000000
export VICHE_STATE_ROOT="$d/state" VICHE_TOWN_ROOT="$d/town" \
 VICHE_SEATS_ROOT="$d/seats" VICHE_CONSTITUTION="$d/charter" \
 VICHE_OVERSIGHT_NOW="$base" VICHE_AUDIT_CHECKS=0 VICHE_AUDIT_SELECTION=1 \
 MOCK_RUNS="$d/runs" MOCK_PROMPT_SIZES="$d/sizes" PATH="$d/bin:$PATH"

/bin/sh "$d/town/government/audit-cycle.sh"

[ "$(wc -l < "$MOCK_RUNS")" -eq 1 ] || { echo 'audit dispatch did not launch' >&2; exit 1; }
# The bounded --prompt stays well below the ceiling.
[ "$(cat "$MOCK_PROMPT_SIZES")" -le 120000 ] || exit 1
# Full evidence is preserved durably, not dropped.
grep -q 'E2BIG_INLINE_MARKER_9f3c' "$d/state/oversight/audit-evidence.txt" ||
  { echo 'durable evidence file lost the incident report' >&2; exit 1; }
# The frozen sampled cohort is preserved too.
cycle=$(cat "$d/state/oversight/current-audit-cycle")
[ -s "$d/state/oversight/audit-selection-$cycle.json" ] ||
  { echo 'sampled cohort not preserved' >&2; exit 1; }
echo 'Audit prompt argv budget and durable evidence pointer passed'
    )
    ;;

  board-trail-board-error-smoke.sh)
    shift
    (
#!/bin/sh
# Act 18 §2/§7 — a transient/persistent board-call failure MUST NOT fabricate a
# Git-only gap. The §7 generator and the §5 lens must retry a transient error and
# record a persistent one as board_readable:false (unreadable), distinct from a
# genuine absence of a terminal update. Hermetic: mock board, scratch town.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
export SCRATCH=$scratch
town=$scratch/town
mkdir -p "$town/government" "$town/records/board-trail" "$scratch/bin" "$scratch/state"
cp "$repo/government/board-trail-index.py" "$town/government/"
cp "$repo/government/board-trail-check.sh" "$town/government/"
cp "$repo/government/judiciary-measurements.py" "$town/government/"

# 400: enacted, board readable, no terminal update -> a GENUINE gap.
# 401: enacted, board persistently unreadable -> must NOT be a gap.
# 402: enacted, board fails once then returns a terminal update -> retried.
cat > "$town/records/board-trail/originating.tsv" <<'MAP'
# fixture mapping
400	genuine-gap	-	1000	law
401	unreadable	-	1000	law
402	transient-then-terminal	-	1000	law
MAP

cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
id=; prev=
for a in "$@"; do [ "$prev" = "--id" ] && id=$a; prev=$a; done
case "$id" in
400) printf '%s\n' '{"title":"gap","messages":[]}' ;;
401) exit 1 ;;
402)
    n=0
    [ -f "$SCRATCH/c402" ] && n=$(cat "$SCRATCH/c402")
    n=$((n + 1))
    printf '%s\n' "$n" > "$SCRATCH/c402"
    if [ "$n" -le 1 ]; then exit 1; fi
    printf '%s\n' '{"title":"retry","messages":[{"author":"c","createdAt":"1970-01-01T00:20:00.000Z","body":"Stage marker: verification. verification:confirmed."}]}' ;;
*) printf '%s\n' '{"title":"unknown","messages":[]}' ;;
esac
MOCK
chmod +x "$scratch/bin/antonina"

PATH="$scratch/bin:$PATH"
VICHE_TOWN_ROOT=$town
VICHE_STATE_ROOT=$scratch/state
VICHE_BOARD_TRAIL_RETRIES=3
VICHE_BOARD_TRAIL_BACKOFF=0
VICHE_BRANCH_NOW=2000000000
export PATH VICHE_TOWN_ROOT VICHE_STATE_ROOT VICHE_BOARD_TRAIL_RETRIES
export VICHE_BOARD_TRAIL_BACKOFF VICHE_BRANCH_NOW

python3 "$town/government/board-trail-index.py" >/dev/null
idx="$town/records/board-trail/index.json"

# Genuine gap preserved.
jq -e '.issues[] | select(.issue==400) | .board_readable==true and .git_only_gap==true' "$idx" >/dev/null
# Persistent board failure: unreadable, NOT a fabricated gap.
jq -e '.issues[] | select(.issue==401) | .board_readable==false and .git_only_gap==false and .terminal_status==null' "$idx" >/dev/null
# Transient failure was retried and the true terminal state recovered.
jq -e '.issues[] | select(.issue==402) | .board_readable==true and .terminal_status=="verification:confirmed" and .git_only_gap==false' "$idx" >/dev/null
[ "$(cat "$SCRATCH/c402")" -eq 2 ] # first attempt failed, retry succeeded

# §5 lens: must not abort on the persistent failure; report it as unreadable.
sh "$town/government/board-trail-check.sh" > "$scratch/s5"
jq -e 'select(.issue=="400") | .board_readable==true and .terminal==0' "$scratch/s5" >/dev/null
jq -e 'select(.issue=="401") | .board_readable==false and .terminal==null' "$scratch/s5" >/dev/null
jq -e 'select(.issue=="402") | .board_readable==true and .terminal==1' "$scratch/s5" >/dev/null

# The §5 measurement excludes unreadable issues from the gap/rate computation.
python3 "$town/government/judiciary-measurements.py" >/dev/null
report=$scratch/state/branches/judiciary-measurements.json
jq -e '.board_trail.status=="measured" and .board_trail.completed_total==3 and .board_trail.readable_total==2' "$report" >/dev/null
jq -e '.board_trail.terminal_reached==1 and .board_trail.fraction_terminal==0.5' "$report" >/dev/null
jq -e '(.board_trail.git_only_gaps|length)==1 and .board_trail.git_only_gaps[0].issue=="400"' "$report" >/dev/null
jq -e '(.board_trail.board_unreadable|length)==1 and .board_trail.board_unreadable[0].issue=="401"' "$report" >/dev/null

echo 'Act 18 board-error (no fabricated gap) smoke passed'
    )
    ;;

  board-trail-index-smoke.sh)
    shift
    (
#!/bin/sh
# Act 18 (Board Reporting Act) §7 — the board-trail index is GENERATED from the
# curated records/board-trail/originating.tsv mapping (NOT parsed from bill/LAWS
# prose, which mis-maps issues that bills cite as examples) plus the board's
# terminal-update check. Hermetic: mock board, scratch town.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
town=$scratch/town
mkdir -p "$town/government" "$town/records/board-trail" "$town/records/bills" "$scratch/bin"
cp "$repo/government/board-trail-index.py" "$town/government/"
# Hermetic fixture mapping (NOT the live records file): the live
# records/board-trail/originating.tsv changes as new originating issues appear,
# so coupling this test to it makes a legitimate records update break the full
# suite (observed 2026-10-21: adding #313/#314 broke this test on main).
printf 'issue\twork_id\tact\tenacted_epoch\ttype\n' > "$town/records/board-trail/originating.tsv"
printf '303\tjudiciary-independence\t15\t1792241160\tlaw\n' >> "$town/records/board-trail/originating.tsv"
printf '307\tinnovation-centre-act\t14\t1792241160\tlaw\n' >> "$town/records/board-trail/originating.tsv"
printf '308\tepistemic-adversarialism-act\t16\t1792241160\tlaw\n' >> "$town/records/board-trail/originating.tsv"
printf '309\toversized-history\t18\t1792400760\tlaw\n' >> "$town/records/board-trail/originating.tsv"
printf '312\tboard-reporting-act\t18\t1792400760\tlaw\n' >> "$town/records/board-trail/originating.tsv"
printf '310\tdetector-calibration-act\t-\t0\tdraft\n' >> "$town/records/board-trail/originating.tsv"
cp "$repo/government/LAWS.md" "$town/government/"
for bill in judiciary-independence board-reporting-act; do
    VICHE_TOWN_ROOT="$repo" python3 "$repo/government/bills.py" read-text "$bill" > "$town/records/bills/$bill.md"
done

# Mock board: #307's terminal update is on page 3 behind two full pages;
# #312 has a terminal verification update on page 1, and #303 only mentions a
# terminal token as prose.
# #303 carries a stage marker plus a PROSE MENTION of the terminal token: the §7
# declaration-position rule must reject it (regression for the §5/§7 false positive).
cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
"board show")
  case "$*" in
    *"303"*) printf '{"title":"Three-branch legislation","messages":[{"author":"agent","body":"Stage marker: verification. We must not claim verification:confirmed in this prose sentence."}]}' ;;
    *"307"*"--page 1"*) python3 -c 'import json,sys; json.dump({"title":"Innovation Centre","messages":[{"author":"agent","body":"ordinary comment %d" % i} for i in range(50)]},sys.stdout)' ;;
    *"307"*"--page 2"*) python3 -c 'import json,sys; json.dump({"title":"Innovation Centre","messages":[{"author":"agent","body":"ordinary page-2 comment %d" % i} for i in range(50)]},sys.stdout)' ;;
    *"307"*) printf '{"title":"Innovation Centre","messages":[{"author":"Viche Clerk","body":"TERMINAL UPDATE — verification:confirmed. Stage marker: verification. Evidence: records/bills/innovation-centre-act.md"}]}' ;;
    *"308"*"--page 1"*) python3 -c 'import json,sys; json.dump({"title":"Epistemic Adversarialism","messages":[{"author":"agent","body":"ordinary comment %d" % i} for i in range(50)]},sys.stdout)' ;;
    *"308"*) echo 'mock page 2 unavailable' >&2; exit 90 ;;
    *"309"*) page=1; prev=; for arg do [ "$prev" = "--page" ] && page=$arg; prev=$arg; done; printf '%s\n' "$page" >> "$SCRATCH/309-pages"; python3 -c 'import json,sys; json.dump({"title":"Long history","messages":[{"author":"agent","body":"x"*2048} for _ in range(50)]},sys.stdout)' ;;
    *"310"*) printf '{"title":"Detector Calibration Act","messages":[]}' ;;
    *"312"*) printf '{"title":"Board Reporting Act","messages":[{"author":"c1e00002","body":"Stage marker: verification. Terminal state verification:confirmed. Evidence records/ballots/board-reporting-act.tsv"}]}' ;;
    *) printf '{"title":"unknown","messages":[]}' ;;
  esac ;;
*) echo "unexpected mock: $*" >&2; exit 90 ;;
esac
MOCK
chmod +x "$scratch/bin/antonina"
export SCRATCH=$scratch
PATH="$scratch/bin:$PATH"
VICHE_TOWN_ROOT="$town" VICHE_STATE_ROOT="$scratch/state" VICHE_BOARD_TRAIL_RETRIES=1 python3 "$town/government/board-trail-index.py" >/dev/null

idx="$town/records/board-trail/index.json"
[ -s "$idx" ]

# Mapping comes from originating.tsv, not prose: #303 -> Act 15, #312 -> Act 18.
jq -e '.issues[] | select(.issue==303) | .work | test("Act 15")' "$idx" >/dev/null
jq -e '.issues[] | select(.issue==312) | .work | test("Act 18")' "$idx" >/dev/null
jq -e '.issues[] | select(.issue==308) | .work | test("Act 16")' "$idx" >/dev/null
# #310 is a draft: not enacted, terminal not_enacted, no git_only_gap.
jq -e '.issues[] | select(.issue==310) | .terminal_status=="enactment:not_enacted" and .git_only_gap==false' "$idx" >/dev/null
# Enacted law #303 without a terminal update is a gap; #307's older page-3
# terminal update must still be found after two full pages.
jq -e '.issues[] | select(.issue==303) | .git_only_gap==true and .stage=="enactment"' "$idx" >/dev/null
jq -e '.issues[] | select(.issue==307) | .git_only_gap==false and .terminal_status=="verification:confirmed"' "$idx" >/dev/null
# If any page is unreadable, do not infer a missing terminal update from the
# partial history; the issue is explicitly marked unreadable instead.
jq -e '.issues[] | select(.issue==308) | .board_readable==false and .git_only_gap==false' "$idx" >/dev/null
# A full page 20 is an incomplete scan, not proof of a terminal gap; the index
# generator must stop at the shared bounded history limit and fail closed.
jq -e '.issues[] | select(.issue==309) | .board_readable==false and .git_only_gap==false' "$idx" >/dev/null
[ "$(wc -l < "$scratch/309-pages")" -eq 20 ]
# #312 has a terminal verification update -> not a gap, terminal confirmed.
jq -e '.issues[] | select(.issue==312) | .git_only_gap==false and .terminal_status=="verification:confirmed"' "$idx" >/dev/null
# Owning office: legislative items are Clerk-owned.
jq -e '.issues[] | select(.issue==303) | .owning_office=="Clerk"' "$idx" >/dev/null
# Titles come from the board.
jq -e '.issues[] | select(.issue==303) | .title=="Three-branch legislation"' "$idx" >/dev/null

# The canonical checkout is not a live workspace: the output path is
# overridable so the boot wrapper can write the regenerated index to the state
# directory instead of dirtying main (Founder directive, 4s1dSoNf5DiizRZ1xXpo4u).
mkdir -p "$scratch/state/board-trail"
VICHE_TOWN_ROOT="$town" VICHE_STATE_ROOT="$scratch/state" VICHE_BOARD_TRAIL_RETRIES=1 \
  VICHE_BOARD_TRAIL_INDEX="$scratch/state/board-trail/index.json" \
  python3 "$town/government/board-trail-index.py" >/dev/null
[ -s "$scratch/state/board-trail/index.json" ]

# Regenerating with a different clock but unchanged board content must not
# rewrite the derived index: a timestamp-only rewrite dirties the canonical
# checkout (Founder issue 4s1dSoNf5DiizRZ1xXpo4u-cannula).
cp "$idx" "$scratch/index.before"
VICHE_TOWN_ROOT="$town" VICHE_STATE_ROOT="$scratch/state" VICHE_BOARD_TRAIL_RETRIES=1 VICHE_BOARD_TRAIL_NOW=9999999999 python3 "$town/government/board-trail-index.py" >/dev/null
if ! cmp -s "$scratch/index.before" "$idx"; then
    echo 'board-trail index was rewritten although only generated_at changed' >&2
    exit 1
fi
rm -f "$scratch/index.before"

echo 'Act 18 board-trail index smoke passed'
    )
    ;;

  board-trail-opaque-id-smoke.sh)
    shift
    (
#!/bin/sh
# Act 18 §5/§7 — an originating issue with an OPAQUE-STRING Antonina id must be
# included and classified by the board-trail index/lens, not silently skipped
# (the numeric-only parser dropped e.g. ErkrX8EKQJXF6fCQv5fzYl-cannon). Also
# pins the deterministic order: numeric ids ascending, then opaque ids lexically.
# Hermetic: mock board, scratch town.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
town=$scratch/town
mkdir -p "$town/government" "$town/records/board-trail" "$scratch/bin" "$scratch/state"
cp "$repo/government/board-trail-index.py" "$town/government/"
cp "$repo/government/board-trail-check.sh" "$town/government/"
cp "$repo/government/judiciary-measurements.py" "$town/government/"

cat > "$town/records/board-trail/originating.tsv" <<'MAP'
# fixture mapping (numeric then opaque)
400	numeric-law	-	1000	law
ErkrX8EKQJXF6fCQv5fzYl-cannon	opaque-law	-	1000	law
MAP

cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
id=; prev=
for a in "$@"; do [ "$prev" = "--id" ] && id=$a; prev=$a; done
case "$id" in
400) printf '%s\n' '{"title":"numeric","messages":[]}' ;;
ErkrX8EKQJXF6fCQv5fzYl-cannon) printf '%s\n' '{"title":"opaque","messages":[{"author":"c","createdAt":"1970-01-01T00:20:00.000Z","body":"Stage marker: verification. verification:confirmed."}]}' ;;
*) printf '%s\n' '{"title":"unknown","messages":[]}' ;;
esac
MOCK
chmod +x "$scratch/bin/antonina"

PATH="$scratch/bin:$PATH"
VICHE_TOWN_ROOT=$town
VICHE_STATE_ROOT=$scratch/state
VICHE_BOARD_TRAIL_RETRIES=3
VICHE_BOARD_TRAIL_BACKOFF=0
VICHE_BRANCH_NOW=2000000000
export PATH VICHE_TOWN_ROOT VICHE_STATE_ROOT VICHE_BOARD_TRAIL_RETRIES
export VICHE_BOARD_TRAIL_BACKOFF VICHE_BRANCH_NOW

python3 "$town/government/board-trail-index.py" >/dev/null
idx="$town/records/board-trail/index.json"

# The opaque id is present (not skipped), classified, and terminal.
jq -e '.issues | length == 2' "$idx" >/dev/null
jq -e '.issues[] | select(.issue=="ErkrX8EKQJXF6fCQv5fzYl-cannon")
       | .board_readable==true and .terminal_status=="verification:confirmed" and .git_only_gap==false' "$idx" >/dev/null
jq -e '.issues[] | select(.issue=="ErkrX8EKQJXF6fCQv5fzYl-cannon") | .work | test("opaque-law")' "$idx" >/dev/null
# Numeric row is unchanged: still a number, and a genuine gap.
jq -e '.issues[] | select(.issue==400) | .board_readable==true and .git_only_gap==true' "$idx" >/dev/null
# Deterministic order: numeric ascending first, then opaque lexically.
jq -e '.issues[0].issue==400 and .issues[1].issue=="ErkrX8EKQJXF6fCQv5fzYl-cannon"' "$idx" >/dev/null

# §5 lens includes the opaque id too.
sh "$town/government/board-trail-check.sh" > "$scratch/s5"
jq -e 'select(.issue=="ErkrX8EKQJXF6fCQv5fzYl-cannon") | .terminal==1 and .board_readable==true' "$scratch/s5" >/dev/null
jq -e 'select(.issue=="400") | .terminal==0' "$scratch/s5" >/dev/null

# The §5 measurement counts the opaque issue in its universe.
python3 "$town/government/judiciary-measurements.py" >/dev/null
report=$scratch/state/branches/judiciary-measurements.json
jq -e '.board_trail.completed_total==2 and .board_trail.readable_total==2 and .board_trail.terminal_reached==1 and .board_trail.fraction_terminal==0.5' "$report" >/dev/null
jq -e '(.board_trail.git_only_gaps|length)==1 and .board_trail.git_only_gaps[0].issue=="400"' "$report" >/dev/null

echo 'Act 18 opaque-id board-trail smoke passed'
    )
    ;;

  board-trail-pagination-cap-smoke.sh)
    shift
    (
#!/bin/sh
# Act 18 §5/§7 — bounded pagination fails closed at the shared page cap, and
# long page histories are aggregated without passing large JSON arrays in argv.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
town=$scratch/town
mkdir -p "$town/government" "$town/records/board-trail" "$scratch/bin" "$scratch/state"
cp "$repo/government/board-trail-index.py" "$repo/government/board-trail-check.sh" "$town/government/"
printf 'issue\twork_id\tact\tenacted_epoch\ttype\n999\tlong-history\t18\t1000\tlaw\n' > "$town/records/board-trail/originating.tsv"
cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
id= page=1 prev=
for arg do
    [ "$prev" = "--id" ] && id=$arg
    [ "$prev" = "--page" ] && page=$arg
    prev=$arg
done
[ "$id" = 999 ] || exit 90
printf '%s\n' "$page" >> "$SCRATCH/pages"
python3 -c 'import json,sys; json.dump({"title":"Long history","messages":[{"author":"agent","createdAt":"2026-10-27T00:00:00Z","body":"x"*2048} for _ in range(50)]},sys.stdout)'
MOCK
chmod +x "$scratch/bin/antonina"
export SCRATCH=$scratch PATH="$scratch/bin:$PATH" VICHE_TOWN_ROOT=$town VICHE_STATE_ROOT=$scratch/state VICHE_BOARD_TRAIL_RETRIES=1

python3 "$town/government/board-trail-index.py" >/dev/null
jq -e '.issues[] | select(.issue==999) | .board_readable==false and .git_only_gap==false' "$town/records/board-trail/index.json" >/dev/null
[ "$(wc -l < "$scratch/pages")" -eq 20 ]

: > "$scratch/pages"
sh "$town/government/board-trail-check.sh" > "$scratch/check.jsonl"
jq -e 'select(.issue=="999") | .board_readable==false and .terminal==null and .comments_total==null' "$scratch/check.jsonl" >/dev/null
[ "$(wc -l < "$scratch/pages")" -eq 20 ]
[ "$(wc -l < "$scratch/check.jsonl")" -eq 1 ] # mapping header is not an originating issue
echo 'Act 18 board pagination cap and large-history smoke passed'
    )
    ;;

  board-trail-refresh-smoke.sh)
    shift
    (
#!/bin/sh
# Act 18 §7 — the generated index must be refreshed each measurement window.
# This tests the scheduler wrapper (government/board-trail-refresh.sh): it
# invokes the generator, throttles repeat runs, records a durable stamp, and is
# non-fatal on generator failure. Hermetic: stub generator, scratch town/state.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
export SCRATCH=$scratch
town=$scratch/town
mkdir -p "$town/government" "$scratch/state"
cp "$repo/government/board-trail-refresh.sh" "$town/government/"
mark=$scratch/runs

# Stub generator: append a line, or fail when the failure flag is present.
cat > "$town/government/board-trail-index.py" <<'STUB'
import os
if os.path.exists(os.environ["SCRATCH"] + "/fail"):
    raise SystemExit(1)
with open(os.environ["SCRATCH"] + "/runs", "a") as fh:
    fh.write("run\n")
with open(os.environ["SCRATCH"] + "/index-target", "a") as fh:
    fh.write(os.environ.get("VICHE_BOARD_TRAIL_INDEX", "") + "\n")
STUB

VICHE_TOWN_ROOT=$town
VICHE_STATE_ROOT=$scratch/state
export VICHE_TOWN_ROOT VICHE_STATE_ROOT

# 1. First run invokes the generator and writes a durable stamp.
/bin/sh "$town/government/board-trail-refresh.sh"
[ "$(wc -l < "$mark")" -eq 1 ]
[ -s "$scratch/state/board-trail/last-refresh" ]
# The canonical checkout is not a live workspace: the generated index goes to
# the state directory, never back into the town checkout.
[ "$(cat "$scratch/index-target")" = "$scratch/state/board-trail/index.json" ]

# 2. A second run inside the window is throttled (generator not invoked).
/bin/sh "$town/government/board-trail-refresh.sh"
[ "$(wc -l < "$mark")" -eq 1 ]

# 3. A zero interval forces regeneration.
VICHE_BOARD_TRAIL_REFRESH_SECONDS=0
export VICHE_BOARD_TRAIL_REFRESH_SECONDS
/bin/sh "$town/government/board-trail-refresh.sh"
[ "$(wc -l < "$mark")" -eq 2 ]
unset VICHE_BOARD_TRAIL_REFRESH_SECONDS

# 4. A generator failure is non-fatal and does not advance the stamp.
stamp_before=$(cat "$scratch/state/board-trail/last-refresh")
: > "$scratch/fail"
VICHE_BOARD_TRAIL_REFRESH_SECONDS=0
export VICHE_BOARD_TRAIL_REFRESH_SECONDS
/bin/sh "$town/government/board-trail-refresh.sh"
[ "$(wc -l < "$mark")" -eq 2 ] # no new run
[ "$(cat "$scratch/state/board-trail/last-refresh")" = "$stamp_before" ]
rm -f "$scratch/fail"

# 5. An explicit disable suppresses the board scan entirely.
VICHE_BOARD_TRAIL_REFRESH=0
export VICHE_BOARD_TRAIL_REFRESH
/bin/sh "$town/government/board-trail-refresh.sh"
[ "$(wc -l < "$mark")" -eq 2 ]

echo 'Act 18 board-trail refresh smoke passed'
    )
    ;;

  board-trail-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/bin" "$scratch/town/government" "$scratch/town/records/board-trail" "$scratch/state/oversight/random"
cp "$repo/government/board-trail-check.sh" "$scratch/town/government/board-trail-check.sh"
cp "$repo/government/judiciary-measurements.py" "$scratch/town/government/judiciary-measurements.py"
cat > "$scratch/town/records/board-trail/originating.tsv" <<'MAP'
# fixture mapping
100	law-a	1	1000	law
101	law-b	2	1000	law
102	law-c	3	1000	law
103	draft-d	-	0	draft
104	law-e	4	1000	law
105	law-f	5	1000	law
106	law-g	6	1000	law
MAP
cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
"board show")
    id=; prev=
    for a in "$@"; do [ "$prev" = "--id" ] && id=$a; prev=$a; done
    case "$id" in
    100) printf '%s\n' '{"messages":[{"author":"c","createdAt":"1970-01-01T00:10:00.000Z","body":"ballot yes"},{"author":"c","createdAt":"1970-01-01T00:20:00.000Z","body":"Stage marker: verification. verification:confirmed."}]}' ;;
    101) printf '%s\n' '{"messages":[{"author":"openclaw","createdAt":"1970-01-01T00:20:00.000Z","body":"[scheduler-turn] state: working"}]}' ;;
    102) printf '%s\n' '{"messages":[]}' ;;
    103) printf '%s\n' '{"messages":[{"author":"c1e00011","createdAt":"1970-01-01T00:20:00.000Z","body":"Stage marker: proposal."}]}' ;;
    104) printf '%s\n' '{"messages":[{"author":"agent","createdAt":"1970-01-01T00:20:00.000Z","body":"We must not claim verification:confirmed in this prose sentence."}]}' ;;
    105) printf '%s\n' '{"messages":[{"author":"agent","createdAt":"1970-01-01T00:20:00.000Z","body":"Stage marker: verification. We must not claim verification:confirmed in this prose sentence."}]}' ;;
    106) printf '%s\n' '{"messages":[{"author":"c","createdAt":"1970-01-01T00:20:00.000Z","body":"TERMINAL UPDATE — verification:confirmed (Act 18 §8 reconciliation). Stage marker: verification."}]}' ;;
    *) printf '%s\n' '{"messages":[]}' ;;
    esac ;;
*) echo "unexpected mock call: $*" >&2; exit 90 ;;
esac
MOCK
chmod +x "$scratch/bin/antonina"
PATH=$scratch/bin:$PATH
VICHE_TOWN_ROOT=$scratch/town
VICHE_STATE_ROOT=$scratch/state
VICHE_BRANCH_NOW=2000000000
export PATH VICHE_TOWN_ROOT VICHE_STATE_ROOT VICHE_BRANCH_NOW
sh "$scratch/town/government/board-trail-check.sh" > "$scratch/rows"
[ "$(wc -l < "$scratch/rows")" -eq 7 ]
jq -e 'select(.issue=="100") | .terminal==1 and .stage_markers=="verification" and .post_completion==1 and .chatter==0' "$scratch/rows" >/dev/null
jq -e 'select(.issue=="101") | .terminal==0 and .stage_markers=="" and .chatter==1' "$scratch/rows" >/dev/null
jq -e 'select(.issue=="102") | .post_completion==0 and .terminal==0' "$scratch/rows" >/dev/null
jq -e 'select(.issue=="103") | .stage_markers=="proposal" and .chatter==0' "$scratch/rows" >/dev/null
# Regression (Act 18 §3.3/§3.4): a terminal token in a prose/quoted mention must
# NOT count, even when a stage marker is present; only a DECLARED terminal state
# (declaration position) counts. 104 has no marker, 105 has a marker but prose.
jq -e 'select(.issue=="104") | .terminal==0 and .stage_markers=="" and .post_completion==1' "$scratch/rows" >/dev/null
jq -e 'select(.issue=="105") | .terminal==0 and .stage_markers=="verification" and .post_completion==1' "$scratch/rows" >/dev/null
jq -e 'select(.issue=="106") | .terminal==1 and .stage_markers=="verification" and .post_completion==1' "$scratch/rows" >/dev/null
python3 "$scratch/town/government/judiciary-measurements.py" >/dev/null
report=$scratch/state/branches/judiciary-measurements.json
jq -e '.board_trail.status=="measured"' "$report" >/dev/null
jq -e '.board_trail.completed_total==6 and .board_trail.terminal_reached==2 and .board_trail.fraction_terminal==0.3333' "$report" >/dev/null
jq -e '(.board_trail.git_only_gaps|length)==1 and .board_trail.git_only_gaps[0].issue=="102"' "$report" >/dev/null
jq -e '.board_trail.dangling_trails==4 and .board_trail.content_standard_failures==1' "$report" >/dev/null
jq -e '.no_proposals==true and .measurement_reliability=="not_established"' "$report" >/dev/null
# The measurement wrapper must keep timeout failures explicit, never measured.
# Use a short test-only budget so this remains a fast, hermetic regression.
cat > "$scratch/town/government/board-trail-check.sh" <<'SLOW'
#!/bin/sh
sleep 2
SLOW
VICHE_BOARD_TRAIL_TIMEOUT=1 python3 "$scratch/town/government/judiciary-measurements.py" >/dev/null
jq -e '.board_trail.status=="not_measured" and (.board_trail.reason|contains("timed out"))' "$report" >/dev/null
# Recurrence regression (2026-11-25): a genuinely slow but successful scan must
# be MEASURED under the default budget, not reported "not_measured" because a
# fixed 60 s cap expired first. A 2 s mock exercises the same path hermetically.
cat > "$scratch/town/government/board-trail-check.sh" <<'SLOWOK'
#!/bin/sh
sleep 2
printf '%s\n' '{"issue":"100","work":"law-a","act":"1","type":"law","enacted_epoch":1000,"comments_total":1,"post_completion":1,"terminal":1,"stage_markers":"verification","chatter":0,"latest_iso":"1970-01-01T00:20:00Z","board_readable":true}'
SLOWOK
chmod +x "$scratch/town/government/board-trail-check.sh"
python3 "$scratch/town/government/judiciary-measurements.py" >/dev/null
jq -e '.board_trail.status=="measured" and .board_trail.completed_total==1 and .board_trail.terminal_reached==1' "$report" >/dev/null
echo 'Board-trail completeness lens smoke passed'
    )
    ;;

  board-trail-terminal-agreement-smoke.sh)
    shift
    (
#!/bin/sh
# Act 18 §5/§7 — the §5 lens (government/board-trail-check.sh) and the §7
# generator (government/board-trail-index.py) MUST classify the same board the
# same way: an originating issue whose work is complete is terminal in BOTH iff
# it carries a DECLARED terminal update. This test pins the terminal rule,
# including the quoted-fixture false positive that made #312 terminal in §5 but
# non-terminal in §7.
#
# Hermetic: mock board, scratch town. Runs both instruments on the SAME board
# and asserts agreement plus per-fixture expectations.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
town=$scratch/town
mkdir -p "$town/government" "$town/records/board-trail" "$scratch/bin" "$scratch/state"
cp "$repo/government/board-trail-check.sh" "$town/government/"
cp "$repo/government/board-trail-index.py" "$town/government/"
cp "$repo/government/judiciary-measurements.py" "$town/government/"

# Fixture issues 200..211 (all enacted laws, epoch 1000) — one row per terminal
# class. Expected terminality is asserted below for BOTH instruments.
cat > "$town/records/board-trail/originating.tsv" <<'MAP'
# fixture mapping
200	genuine-bare	1	1000	law
201	genuine-terminal-prefix	2	1000	law
202	quoted-fixture-backtick	3	1000	law
203	quoted-fixture-doublequote	4	1000	law
204	scheduler-turn	5	1000	law
205	terminal-handoff	6	1000	law
206	progress-checkpoint	7	1000	law
207	mixed-case-tag	8	1000	law
208	prose-no-marker	9	1000	law
209	prose-with-marker	10	1000	law
210	deferred	11	1000	law
211	no-comments	12	1000	law
MAP

cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
"board show")
    id=; prev=
    for a in "$@"; do [ "$prev" = "--id" ] && id=$a; prev=$a; done
    case "$id" in
    200) printf '%s\n' '{"title":"t200","messages":[{"author":"c","createdAt":"1970-01-01T00:20:00.000Z","body":"Stage marker: verification. verification:confirmed."}]}' ;;
    201) printf '%s\n' '{"title":"t201","messages":[{"author":"c","createdAt":"1970-01-01T00:20:00.000Z","body":"TERMINAL UPDATE — verification:confirmed (Act 18). Stage marker: verification."}]}' ;;
    202) printf '%s\n' '{"title":"t202","messages":[{"author":"agent","createdAt":"1970-01-01T00:20:00.000Z","body":"The fixture `\"Stage marker: verification. verification:confirmed.\"` is quoted in prose here. Stage marker: verification."}]}' ;;
    203) printf '%s\n' '{"title":"t203","messages":[{"author":"agent","createdAt":"1970-01-01T00:20:00.000Z","body":"Quote: \"Stage marker: verification. verification:confirmed.\" end. Stage marker: verification."}]}' ;;
    204) printf '%s\n' '{"title":"t204","messages":[{"author":"openclaw","createdAt":"1970-01-01T00:20:00.000Z","body":"[scheduler-turn]\nStage marker: verification. verification:confirmed."}]}' ;;
    205) printf '%s\n' '{"title":"t205","messages":[{"author":"agent","createdAt":"1970-01-01T00:20:00.000Z","body":"[terminal-handoff]\nStage marker: verification. verification:confirmed."}]}' ;;
    206) printf '%s\n' '{"title":"t206","messages":[{"author":"agent","createdAt":"1970-01-01T00:20:00.000Z","body":"[progress-checkpoint]\nStage marker: verification. verification:confirmed."}]}' ;;
    207) printf '%s\n' '{"title":"t207","messages":[{"author":"openclaw","createdAt":"1970-01-01T00:20:00.000Z","body":"[Scheduler-Turn]\nStage marker: verification. verification:confirmed."}]}' ;;
    208) printf '%s\n' '{"title":"t208","messages":[{"author":"agent","createdAt":"1970-01-01T00:20:00.000Z","body":"We must not claim verification:confirmed in this prose sentence."}]}' ;;
    209) printf '%s\n' '{"title":"t209","messages":[{"author":"agent","createdAt":"1970-01-01T00:20:00.000Z","body":"Stage marker: verification. We must not claim verification:confirmed in this prose sentence."}]}' ;;
    210) printf '%s\n' '{"title":"t210","messages":[{"author":"c","createdAt":"1970-01-01T00:20:00.000Z","body":"Stage marker: verification. status: deferred"}]}' ;;
    211) printf '%s\n' '{"title":"t211","messages":[]}' ;;
    *) printf '%s\n' '{"title":"unknown","messages":[]}' ;;
    esac ;;
*) echo "unexpected mock call: $*" >&2; exit 90 ;;
esac
MOCK
chmod +x "$scratch/bin/antonina"
PATH="$scratch/bin:$PATH"
VICHE_TOWN_ROOT="$town"
VICHE_STATE_ROOT="$scratch/state"
VICHE_BOARD_TRAIL_NOW=2000000000
export PATH VICHE_TOWN_ROOT VICHE_STATE_ROOT VICHE_BOARD_TRAIL_NOW

sh "$town/government/board-trail-check.sh" > "$scratch/s5"
python3 "$town/government/board-trail-index.py" >/dev/null
idx="$town/records/board-trail/index.json"

# expect <issue> <1|0>: assert §5 terminal, §7 terminality, and agreement.
expect() {
    n=$1 want=$2
    got5=$(jq -r --arg n "$n" 'select(.issue==$n) | .terminal' "$scratch/s5")
    got7=$(jq -r --argjson n "$n" '.issues[] | select(.issue==$n) | (.terminal_status!=null)' "$idx")
    if [ "$want" = 1 ]; then w7=true; else w7=false; fi
    [ "$got5" = "$want" ] || { echo "FAIL #$n §5 terminal=$got5 want=$want" >&2; exit 1; }
    [ "$got7" = "$w7" ] || { echo "FAIL #$n §7 terminality=$got7 want=$w7" >&2; exit 1; }
}

# A genuine declaration is terminal in BOTH instruments.
expect 200 1
expect 201 1
# A QUOTED copy of the fixture (backtick+doublequote, or doublequote alone) is
# NOT a declaration: this is the false positive that hid #312's Git-only gap.
expect 202 0
expect 203 0
# Automated scheduler/agent status lines are not updates (Act 18 §3.3.4),
# case-insensitively (fixes the §5 case-sensitivity asymmetry).
expect 204 0
expect 205 0
expect 206 0
expect 207 0
# Bare prose mentions are not declarations.
expect 208 0
expect 209 0
# A declared deferred terminal is terminal in BOTH (agreement on §3.4(4)).
expect 210 1
# No comments: not terminal.
expect 211 0

# §7 reports the specific declared state.
jq -e '.issues[] | select(.issue==200) | .terminal_status=="verification:confirmed"' "$idx" >/dev/null
jq -e '.issues[] | select(.issue==210) | .terminal_status=="deferred"' "$idx" >/dev/null
# §5 and §7 agree issue-by-issue (belt and braces).
for n in 200 201 202 203 204 205 206 207 208 209 210 211; do
    t5=$(jq -r --arg n "$n" 'select(.issue==$n) | .terminal' "$scratch/s5")
    t7=$(jq -r --argjson n "$n" '.issues[] | select(.issue==$n) | if .terminal_status!=null then 1 else 0 end' "$idx")
    [ "$t5" = "$t7" ] || { echo "FAIL #$n §5=$t5 §7=$t7 disagree" >&2; exit 1; }
done

echo 'Act 18 §5/§7 terminal agreement smoke passed'
    )
    ;;

  founder-incidents-smoke.sh)
    shift
    (
#!/bin/sh
# Act 35 §7(4): the Founder-found incident ledger counts an incident once under
# its first durable record, keeps it until an independent disposition, and
# reports each open incident plus the trend. Reporting only, never a gate.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
export VICHE_STATE_ROOT="$d/state"
tool="$repo/government/founder-incidents.py"
now=$(date +%s)

python3 "$tool" report --json | python3 -c '
import json,sys
x=json.load(sys.stdin)
assert x["open"] == [], x
assert x["trend"]["opened"] == 0 and x["trend"]["closed"] == 0, x
'

# An incident is recorded once even if the same report is recorded again.
python3 "$tool" record --id found-1 --source 'board:302/comment/abc' \
  --summary 'knowledge offices stopped unnoticed' --owner executive \
  --found-at 2026-12-03T18:30:00Z
python3 "$tool" record --id found-1 --source 'board:302/comment/abc' \
  --summary 'duplicate report' --owner executive >/dev/null
test "$(grep -c '"id": "found-1"' "$d/state/liveness/founder-found-incidents.jsonl")" -eq 1

python3 "$tool" report --json | python3 -c '
import json,sys
x=json.load(sys.stdin)
assert x["open"] == ["found-1"], x
assert x["errors"] == [], x
'
python3 "$tool" report --digest | grep -Fq 'Founder-found: 1 open [found-1], 30d +1/-0'

# A disposition needs an independent record and does not erase the opening.
python3 "$tool" dispose --id found-1 --disposition confirmed \
  --evidence 'records/JUDICIARY-x.md' --by judiciary
python3 "$tool" report --json | python3 -c '
import json,sys
x=json.load(sys.stdin)
assert x["open"] == [], x
assert x["trend"]["opened"] == 1 and x["trend"]["closed"] == 1, x
'
# A second disposition for the same incident is refused.
if python3 "$tool" dispose --id found-1 --disposition withdrawn \
     --evidence other --by clerk 2>/dev/null; then
  echo 'a second disposition must be refused' >&2; exit 1
fi
# An unknown incident is refused, not invented.
if python3 "$tool" dispose --id nope --disposition withdrawn \
     --evidence other --by clerk 2>/dev/null; then
  echo 'an unknown incident must be refused' >&2; exit 1
fi

# A corrupt ledger row is an error, never silently dropped or shown as clean.
printf 'not json\n' >> "$d/state/liveness/founder-found-incidents.jsonl"
python3 "$tool" report --json | python3 -c '
import json,sys
x=json.load(sys.stdin)
assert x["errors"], x
'
python3 "$tool" report --digest | grep -Fq 'ledger unreadable'
echo 'founder-incidents smoke: ok'
    )
    ;;

  outcome-metrics-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
root=$(CDPATH= cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir -p "$tmp/state/branches" "$tmp/bin"
cat > "$tmp/bin/antonina" <<'EOF'
#!/bin/sh
case "$*" in
  "agent list --finished --page 1 --limit 500 --json")
    printf '%s\n' '{"agents":[{"title":"Viche: Clerk","state":"clearexit","finished_at":1792774800},{"title":"SoringP1 proof attempt","state":"failed","finished_at":1792774800}],"unreadable":[]}' ;;
  "board list --state open --page 1 --json")
    printf '%s\n' '[{"title":"Viche: unfinished mandate"},{"title":"SoringP1: theorem remains open"}]' ;;
  *) echo "unexpected test call: $*" >&2; exit 2 ;;
esac
EOF
chmod +x "$tmp/bin/antonina"
printf '%s\n' '{"branch":"legislature","readiness":"running","observed_at":1792774800}' > "$tmp/state/branches/legislature.json"
printf '%s\n' '{"branch":"executive","readiness":"ready","observed_at":1792774800}' > "$tmp/state/branches/executive.json"
printf '%s\n' '{"branch":"judiciary","readiness":"running","observed_at":1792774800}' > "$tmp/state/branches/judiciary.json"
VICHE_METRICS_NOW=1792774900 VICHE_TOWN_ROOT="$root" \
VICHE_STATE_ROOT="$tmp/state" VICHE_METRICS_ANTONINA="$tmp/bin/antonina" \
python3 "$root/government/outcome-metrics.py" > "$tmp/output"
python3 - "$tmp/state/institutional-outcomes/latest.json" <<'PY'
import json,sys
x=json.load(open(sys.argv[1]))
assert x['agents']['total']==2,x['agents']
assert x['agents']['by_process_outcome']=={'failed':1,'clearexit':1}
assert x['agents']['caveat'].find('NOT prove')>=0
assert x['board']['open_by_project']=={'Viche':1,'SoringP1':1}
assert x['branches']['legislature']['readiness']=='running'
assert x['delivery_verified_by_this_probe'] is False
assert x['no_prescriptive_quota'] is True
PY
# Unavailable agent inventory cannot silently become a green zero.
printf '#!/bin/sh\nexit 1\n' > "$tmp/bin/antonina"
VICHE_METRICS_NOW=1792774961 VICHE_TOWN_ROOT="$root" \
VICHE_STATE_ROOT="$tmp/state" VICHE_METRICS_ANTONINA="$tmp/bin/antonina" \
python3 "$root/government/outcome-metrics.py" > "$tmp/output"
python3 - "$tmp/state/institutional-outcomes/latest.json" <<'PY'
import json,sys
x=json.load(open(sys.argv[1]))
assert x['agents']['telemetry']=='unavailable',x['agents']
assert 'outcome_measurement_incomplete' in x['signals_for_inquiry_not_verdicts']
PY
echo 'Viche outcome feedback smoke passed'
    )
    ;;

  oversight-release-signal-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic test for the CA-M delivery-age signal (oversight incident 1792107382).
#
# The watchdog's delivery signal must reflect the NEWEST commit across
# origin/main AND every origin/release/* ref, not origin/main alone. This proves:
#   (A) a fresh commit on origin/release/* suppresses the false positive even
#       when origin/main is stale (the 1792107382 measurement artifact);
#   (B) a genuinely idle repo (main AND release both stale) still triggers;
#   (C) origin/main alone is still measured (stale main, no release refs -> signal;
#       fresh main, no release refs -> no signal).
#
# POSIX /bin/sh only; no bashisms. Uses the same mock-antonina pattern as
# tests/oversight-smoke.sh.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM

mkdir -p "$scratch/bin" "$scratch/town/records" "$scratch/state"

# --- mock antonina (board list + agent status) ---
cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
"board list") printf '%s\n' "$MOCK_BOARD" ;;
"agent status") printf '{"state":"running","last_activity_at":%s,"backend_error":{"classification":"none"}}\n' "$LAST" ;;
*) exit 90 ;;
esac
MOCK
chmod +x "$scratch/bin/antonina"

VICHE_OVERSIGHT_ISSUE_PATTERN=Kawun
MOCK_BOARD='[{"number":1,"title":"Kawun: delivery"}]'
LAST=2000000000
PATH=$scratch/bin:$PATH
export PATH MOCK_BOARD LAST

NOW=2000000000
VICHE_OVERSIGHT_NOW=$NOW
mkdir -p "$scratch/town/government"
cp "$repo/tests/appointment-id-stub.sh" "$scratch/town/government/appointments.sh"
VICHE_TOWN_ROOT=$scratch/town
VICHE_STATE_ROOT=$scratch/state
VICHE_OVERSIGHT_REPO=$scratch/kawun
VICHE_TOWNHALL_ID=302
VICHE_OVERSIGHT_FETCH=0
export VICHE_OVERSIGHT_NOW VICHE_TOWN_ROOT VICHE_STATE_ROOT VICHE_OVERSIGHT_REPO
export VICHE_TOWNHALL_ID VICHE_OVERSIGHT_FETCH

kawun=$scratch/kawun
incident=$scratch/state/oversight/incident.json

# build_case <main_epoch> <release_epoch|empty>
# Creates a Kawun-like repo. The release commit is a child of the main commit,
# mirroring the real repo where the release line is ahead of main.
build_case() {
    rm -rf "$kawun"
    git init -q "$kawun"
    GIT_AUTHOR_DATE="@$1 +0000" GIT_COMMITTER_DATE="@$1 +0000" \
        git -C "$kawun" -c user.email=t@t -c user.name=t commit -q --allow-empty -m m
    main_sha=$(git -C "$kawun" rev-parse HEAD)
    git -C "$kawun" update-ref refs/remotes/origin/main "$main_sha"
    if [ -n "${2:-}" ]; then
        GIT_AUTHOR_DATE="@$2 +0000" GIT_COMMITTER_DATE="@$2 +0000" \
            git -C "$kawun" -c user.email=t@t -c user.name=t commit -q --allow-empty -m r
        rel_sha=$(git -C "$kawun" rev-parse HEAD)
        git -C "$kawun" update-ref refs/remotes/origin/release/along-long-namespace "$rel_sha"
    fi
}

run_watch() {
    rm -rf "$scratch/state/oversight"
    /bin/sh "$repo/government/oversight-watch.sh" >/dev/null 2>&1
}

DAY=86400

# (A) fresh release line, stale main -> false positive SUPPRESSED.
#     main ~2.3 days old, release 60s old. delivery_age=60 (<DAY), main_age>DAY.
build_case $((NOW - 200000)) $((NOW - 60))
run_watch
if [ -e "$incident" ]; then
    echo "FAIL (A): fresh release line must suppress no_recent_main_commit" >&2
    exit 1
fi
echo "PASS (A): fresh origin/release/* commit suppresses the false positive"

# (B) genuinely idle: main AND release both stale -> still triggers.
#     main ~4.6 days, release ~2.3 days (newer than main, still >DAY).
build_case $((NOW - 400000)) $((NOW - 200000))
run_watch
jq -e --argjson now "$NOW" '.signals | index("no_recent_main_commit")' "$incident" >/dev/null
jq -e --argjson now "$NOW" '.local_delivery_commit_age_seconds >= 86400' "$incident" >/dev/null
echo "PASS (B): idle repo (main+release stale) still triggers; delivery_age>=86400"

# (C1) origin/main alone, stale, no release refs -> still triggers (no weakening).
build_case $((NOW - 400000)) ""
run_watch
jq -e '.signals | index("no_recent_main_commit")' "$incident" >/dev/null
jq -e '.local_main_commit_age_seconds >= 86400' "$incident" >/dev/null
echo "PASS (C1): stale origin/main with no release refs still triggers"

# (C2) origin/main alone, fresh, no release refs -> no signal.
build_case $((NOW - 60)) ""
run_watch
if [ -e "$incident" ]; then
    echo "FAIL (C2): fresh origin/main must not trigger" >&2
    exit 1
fi
echo "PASS (C2): fresh origin/main with no release refs does not trigger"

echo 'Oversight release-signal smoke checks passed'
    )
    ;;

  randomized-audit-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/bin" "$scratch/state/oversight" "$scratch/seats/branches/judiciary" "$scratch/town/records"
printf 'charter fixture\n' > "$scratch/charter"
printf 'observation\n' > "$scratch/state/oversight/observations.tsv"
: > "$scratch/town/records/SUMMONED.txt"
cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
"board list")
  case "$*" in
    *"--state closed"*) echo '[{"number":8,"title":"Claimed completed work"}]' ;;
    *"--page 1"*) echo '[{"number":301,"title":"SoringP1"},{"number":155,"title":"Kawun"},{"number":66,"title":"Other task"},{"number":302,"title":"Town Hall"}]' ;;
    *) echo '[]' ;;
  esac ;;
"board show")
  echo '{"body":"Execution host: billy-dev. Independent task.","messages":[{"author":"Vitalik","body":"Carry out assigned work."}]}' ;;
"agent list")
  echo '{"agents":[{"id":"c1e00008"}],"unreadable":0}' ;;
"agent status")
  echo '{"state":"idle","model":"test-provider/example","variant":"low"}' ;;
"agent new")
  printf "generated-audit-agent-1\n" ;;
"agent run")
  printf 'invoked\n' >> "$DISPATCHES" ;;
*) echo "unexpected mock call: $*" >&2; exit 90 ;;
esac
MOCK
chmod +x "$scratch/bin/antonina"
PATH=$scratch/bin:$PATH
VICHE_STATE_ROOT=$scratch/state
VICHE_TOWN_ROOT=$repo
VICHE_SEATS_ROOT=$scratch/seats
VICHE_CONSTITUTION=$scratch/charter
VICHE_OVERSIGHT_NOW=2000000000
VICHE_AUDIT_EVIDENCE_DEADLINE=7200
DISPATCHES=$scratch/dispatches
export PATH VICHE_STATE_ROOT VICHE_TOWN_ROOT VICHE_SEATS_ROOT VICHE_CONSTITUTION VICHE_OVERSIGHT_NOW VICHE_AUDIT_EVIDENCE_DEADLINE DISPATCHES
python3 "$repo/government/audit-selection.py" > "$scratch/sample"
jq -e '.universe.ignored_work==4 and .universe.claimed_delivery==1 and .universe.government_decision>0 and (.cases|length)==4 and ([.cases[].case_id]|unique|length)==4' "$scratch/sample" > /dev/null
jq -e '([.cases[].population]|sort)==["claimed_delivery","government_decision","ignored_work","ignored_work"]' "$scratch/sample" >/dev/null
# All selections happen from board, independent of executive supplied task claims.
[ "$(find "$scratch/state/oversight/random/cases" -type f | wc -l)" -eq 4 ]
/bin/sh "$repo/government/audit-cycle.sh"
[ "$(wc -l < "$DISPATCHES")" -eq 1 ]
# Both ordinary oversight and randomized findings are linked to evidence.
id=$(jq -r '.cases[0].case_id' "$scratch/sample")
python3 "$repo/government/audit-accountability.py" report --case "$id" --verdict finding --evidence "commit:abc" >/dev/null
python3 "$repo/government/audit-accountability.py" check > "$scratch/check"
jq -e '[.signals[].type]|index("unresolved_finding")' "$scratch/check" >/dev/null
python3 "$repo/government/audit-accountability.py" report --case "$id" --verdict verified_fixed --evidence "commit:def" >/dev/null
python3 "$repo/government/audit-accountability.py" check > "$scratch/check"
jq -e '(.signals|length==0)' "$scratch/check" >/dev/null
VICHE_OVERSIGHT_NOW=2000010000
export VICHE_OVERSIGHT_NOW
python3 "$repo/government/audit-accountability.py" check > "$scratch/check"
jq -e '[.signals[].type]|index("unreported_sample")' "$scratch/check" >/dev/null
[ -s "$scratch/state/oversight/random/incident.json" ]
echo 'Randomized audit selection and accountability smoke passed'
    )
    ;;
  *) echo "Usage: $0 --list | TEST-NAME" >&2; exit 2 ;;
esac
