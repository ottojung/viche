#!/bin/sh
# Institutional regression cases: one isolated subshell per named case.
case "${1:-}" in
  --list)
    printf "%s\n" \
      'commit-identity-smoke.sh' \
      'delivery-bridge-smoke.sh' \
      'delivery-candidates-parallel-smoke.sh' \
      'integrator-descendant-priority-smoke.sh' \
      'integrator-fetch-retry-smoke.sh' \
      'integrator-lock-smoke.sh' \
      'integrator-slot-consumption-smoke.sh' \
      'integrator-smoke.sh' \
      'integrator-suite-bound-default-smoke.sh' \
      'integrator-suite-safety-smoke.sh' \
      'integrator-suite-timeout-smoke.sh' \
      'janitor-suite-archive-smoke.sh' \
      'policy-sync-smoke.sh' \
      'reviewed-merge-smoke.sh' \
      'suite-compliance-act26-record-smoke.sh' \
      'suite-status-smoke.sh' \
      'suite-compliance-smoke.sh' \
      'act19-office-continuity-smoke.sh' \
      'branch-health-smoke.sh' \
      'daily-digest-invalid-timestamp-smoke.sh' \
      'daily-digest-pagination-smoke.sh' \
      'daily-digest-smoke.sh' \
      'executive-cycle-smoke.sh' \
      'executive-prompt-file-smoke.sh' \
      'executive-recovery-timing-smoke.sh' \
      'handoff-ledger-smoke.sh' \
      'janitor-fast-path-smoke.sh' \
      'janitor-hotspots-smoke.sh' \
      'janitor-inventory-recovery-smoke.sh' \
      'janitor-quarantine-reconcile-smoke.sh' \
      'janitor-space-map-smoke.sh' \
      'mission-boundary-smoke.sh' \
      'model-outage-watch-smoke.sh' \
      'post-guard-smoke.sh' \
      'post-pilot-mail-smoke.sh' \
      'post-smoke.sh' \
      'recovery-steward-smoke.sh' \
      'sentinel-git-probe-smoke.sh' \
      'sentinel-smoke.sh' \
      'janitor-smoke.sh' \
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
# Former suite: tests/cases-operations.sh


  commit-identity-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic check of the office/seat commit-identity helper.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
town=$tmp/town
mkdir -p "$town"
git init -q -b main "$town"
git -C "$town" config user.name Fixture
git -C "$town" config user.email fixture@example.invalid
git -C "$town" config commit.gpgsign false
printf 'base\n' > "$town/f"
git -C "$town" add f
git -C "$town" commit -qm base

# Invalid contributor identities are rejected.
if VICHE_COMMIT_FIXTURE=1 /bin/sh -c \
   "python3 '$repo/government/git-workflow.py' commit --repo '$town' --subject 'bad' --contributor 'No Email' --" \
   >/dev/null 2>&1; then
    echo 'Accepted a malformed contributor identity' >&2
    exit 1
fi
if VICHE_COMMIT_FIXTURE=1 /bin/sh -c \
   "python3 '$repo/government/git-workflow.py' commit --repo '$town' --subject 'bad' --contributor 'Otto Jung <otto.jung@vauplace.com>' --" \
   >/dev/null 2>&1; then
    echo 'Accepted the shared signing identity as a co-author' >&2
    exit 1
fi

# A valid contributor is credited exactly once and survives a second run.
printf 'change\n' >> "$town/f"
git -C "$town" add f
VICHE_COMMIT_FIXTURE=1 python3 "$repo/government/git-workflow.py" commit \
    --repo "$town" --subject "valid commit" \
    --contributor "Viche Clerk <clerk@viche.local>" >/dev/null
git -C "$town" log -1 --format=%B | grep -q '^Co-authored-by: Viche Clerk <clerk@viche.local>$'
# Hook preservation: default commit runs hooks; --no-verify skips them.
printf 'hook\n' > "$town/.git/hooks/pre-commit"
chmod +x "$town/.git/hooks/pre-commit"
cat > "$town/.git/hooks/pre-commit" <<EOF
#!/bin/sh
echo ran > $tmp/hook-ran
EOF
chmod +x "$town/.git/hooks/pre-commit"
rm -f "$tmp/hook-ran"
printf 'change2\n' >> "$town/f"
git -C "$town" add f
VICHE_COMMIT_FIXTURE=1 python3 "$repo/government/git-workflow.py" commit \
    --repo "$town" --subject "hook run" \
    --contributor "Viche Clerk <clerk@viche.local>" >/dev/null
test -f "$tmp/hook-ran"

rm -f "$tmp/hook-ran"
printf 'change3\n' >> "$town/f"
git -C "$town" add f
VICHE_COMMIT_FIXTURE=1 python3 "$repo/government/git-workflow.py" commit \
    --repo "$town" --subject "hook skip" \
    --contributor "Viche Clerk <clerk@viche.local>" \
    --no-verify >/dev/null
test ! -f "$tmp/hook-ran"

echo 'Office/seat commit identity smoke passed'
    )
    ;;

  delivery-bridge-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic delivery inventory/proposal tests; only a local bare Git remote.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
town=$scratch/town
seats=$scratch/seats
state=$scratch/state
remote=$scratch/origin.git
mkdir -p "$town" "$seats" "$state"
git init --bare -q "$remote"
git -C "$town" init -q -b main
git -C "$town" config user.name Fixture
git -C "$town" config user.email fixture@example.invalid
git -C "$town" config commit.gpgsign false
git -C "$town" remote add origin "$remote"
mkdir -p "$town/tests" "$town/records"
printf 'Canonical policy\n' > "$town/AGENTS.md"
printf '#!/bin/sh\nexit 0\n' > "$town/tests/records-smoke.sh"
printf '#!/bin/sh\nexit 0\n' > "$town/tests/run-all.sh"
git -C "$town" add -A
git -C "$town" commit -qm 'baseline'
git -C "$town" push -q -u origin main
git -C "$town" fetch -q origin main

records=$seats/c1a00001
git -C "$town" worktree add -qb records-review "$records" main
mkdir -p "$records/records"
printf 'Independently reviewed audit evidence\n' > "$records/records/report.md"
git -C "$records" add -A
git -C "$records" commit -qm 'audit record'
python3 "$repo/government/git-workflow.py" inventory --repo "$town" --seats "$seats" > "$scratch/candidates.json"
jq -e '.candidate_count==1 and .candidates[0].category=="records-review" and
  .candidates[0].ahead_main==1 and .candidates[0].unpublished_commits==1 and
  (.candidates[0].dirty | length)==0' "$scratch/candidates.json" >/dev/null

(cd "$records" && VICHE_TOWN_ROOT=$town VICHE_STATE_ROOT=$state \
  /bin/sh "$repo/government/propose-delivery.sh" --office c1a00001 audited-record) >/dev/null
test "$(git -C "$remote" rev-parse refs/heads/delivery/audited-record)" = "$(git -C "$records" rev-parse HEAD)"
test "$(wc -l < "$state/delivery/proposals.tsv")" -eq 1
# Act 31: the proposing office is recorded for the integration queue.
test "$(cut -f 7 "$state/delivery/proposals.tsv")" = c1a00001
if (cd "$records" && VICHE_TOWN_ROOT=$town VICHE_STATE_ROOT=$state \
    /bin/sh "$repo/government/propose-delivery.sh" no-office) >/dev/null 2>&1; then
  echo 'A proposal without an office was accepted' >&2; exit 1
fi

# Local dirty edits cannot be hidden by an existing signed HEAD.
printf 'not-committed\n' > "$records/records/draft.md"
if (cd "$records" && VICHE_TOWN_ROOT=$town VICHE_STATE_ROOT=$state \
    /bin/sh "$repo/government/propose-delivery.sh" --office c1a00001 unsaved-record) >/dev/null 2>&1; then
  echo 'Dirty branch was proposed' >&2; exit 1
fi
if git -C "$remote" show-ref --verify --quiet refs/heads/delivery/unsaved-record; then
  echo 'Unexpected dirty delivery ref' >&2; exit 1
fi

legislative=$seats/c1a00002
git -C "$town" worktree add -qb bill-draft "$legislative" main
mkdir -p "$legislative/records/bills"
printf 'Draft only; NOT LAW\n' > "$legislative/records/bills/draft.md"
git -C "$legislative" add -A
git -C "$legislative" commit -qm draft
python3 "$repo/government/git-workflow.py" inventory --repo "$town" --seats "$seats" > "$scratch/candidates.json"
jq -e '.candidates | any(.category=="legislative-review" and
  (.needs|contains("parliamentary authority")))' "$scratch/candidates.json" >/dev/null

policy=$seats/c1a00003
git -C "$town" worktree add -qb policy-only "$policy" main
printf 'policy synchronization only\n' > "$policy/AGENTS.md"
git -C "$policy" add -A
git -C "$policy" commit -qm policy
if (cd "$policy" && VICHE_TOWN_ROOT=$town VICHE_STATE_ROOT=$state \
    /bin/sh "$repo/government/propose-delivery.sh" --office c1a00003 useless-policy) >/dev/null 2>&1; then
  echo 'Policy-only changes were proposed' >&2; exit 1
fi

test -s "$repo/government/propose-delivery.sh"
test ! -e "$repo/.github/workflows/delivery-pr.yml"
echo 'Delivery candidate inventory and guarded Git publication smoke passed'
    )
    ;;

  delivery-candidates-parallel-smoke.sh)
    shift
    (
#!/bin/sh
# Bounded parallel worktree inspection keeps the Executive delivery inventory
# inside its 300s cycle budget without changing queries, classification or output.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/bin" "$scratch/town" "$scratch/seats/branches"
for i in 1 2 3 4 5 6 7 8; do mkdir -p "$scratch/seats/branches/w$i"; done

cat > "$scratch/bin/git" <<'MOCK'
#!/bin/sh
set -eu
s=${MOCK_STATE:?}
[ "$1" = '-C' ] || { echo "unexpected git args: $*" >&2; exit 9; }
path=$2
shift 2
cmd=$1
shift || true
case "$cmd" in
  rev-parse)
    if [ "$1" = 'refs/remotes/origin/main' ]; then
      echo 1111111111111111111111111111111111111111; exit 0
    fi
    case "$1" in --verify*) echo 2222222222222222222222222222222222222222; exit 0 ;; esac
    echo 3333333333333333333333333333333333333333; exit 0 ;;
  worktree)
    for i in 1 2 3 4 5 6 7 8; do
      echo "worktree $s/seats/branches/w$i"
      echo "branch refs/heads/b$i"
      echo ''
    done
    exit 0 ;;
  symbolic-ref)
    bn=$(basename "$path")
    echo "b${bn#w}"
    exit 0 ;;
  rev-list)
    if [ "${1:-}" = '--left-right' ]; then echo '1 2'; else echo 0; fi
    exit 0 ;;
  diff) echo 'records/x.md'; exit 0 ;;
  status)
    # Count concurrent inspections with an atomic high-water mark.
    exec 9>"$s/lock"
    flock 9
    cur=0
    [ ! -f "$s/active" ] || cur=$(cat "$s/active")
    cur=$((cur + 1))
    printf '%s\n' "$cur" > "$s/active"
    max=0
    [ ! -f "$s/max" ] || max=$(cat "$s/max")
    if [ "$cur" -gt "$max" ]; then printf '%s\n' "$cur" > "$s/max"; fi
    flock -u 9
    sleep 0.3
    flock 9
    cur=$(cat "$s/active")
    cur=$((cur - 1))
    printf '%s\n' "$cur" > "$s/active"
    flock -u 9
    exit 0 ;;
  *) echo "unexpected git command: $cmd $*" >&2; exit 9 ;;
esac
MOCK
chmod +x "$scratch/bin/git"

PATH="$scratch/bin:$PATH"
MOCK_STATE="$scratch"
VICHE_DELIVERY_WORKERS=4
export PATH MOCK_STATE VICHE_DELIVERY_WORKERS

python3 "$repo/government/git-workflow.py" inventory \
  --repo "$scratch/town" --seats "$scratch/seats" > "$scratch/out4.json" 2> "$scratch/err4.txt"

max=$(cat "$scratch/max")
test "$max" -ge 2 || { echo 'FAIL: no concurrent inspections observed' >&2; exit 1; }
test "$max" -le 4 || { echo "FAIL: concurrency $max exceeded bound 4" >&2; exit 1; }
active=$(cat "$scratch/active")
test "$active" -eq 0 || { echo 'FAIL: leaked active inspections' >&2; exit 1; }
jq -e '.candidate_count == 8 and (.candidates | length) == 8' "$scratch/out4.json" >/dev/null

# Bound of 1 reproduces the historical serial behaviour and identical output.
rm -f "$scratch/max" "$scratch/active"
VICHE_DELIVERY_WORKERS=1
export VICHE_DELIVERY_WORKERS
python3 "$repo/government/git-workflow.py" inventory \
  --repo "$scratch/town" --seats "$scratch/seats" > "$scratch/out1.json" 2> "$scratch/err1.txt"
test "$(cat "$scratch/max")" -eq 1 || { echo 'FAIL: bound=1 must be serial' >&2; exit 1; }
jq -S 'del(.generated_at)' "$scratch/out1.json" > "$scratch/n1.json"
jq -S 'del(.generated_at)' "$scratch/out4.json" > "$scratch/n4.json"
cmp "$scratch/n1.json" "$scratch/n4.json" || { echo 'FAIL: parallel output differs from serial' >&2; exit 1; }

# Hostile worker values cannot create unbounded parallelism.
VICHE_DELIVERY_WORKERS=99999
python3 -c 'import importlib.util; spec=importlib.util.spec_from_file_location("dc","'"$repo"'/government/git-workflow.py"); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); assert m.WORKERS == 16'

echo 'Delivery-candidates bounded parallel inspection smoke passed'
    )
    ;;

  integrator-descendant-priority-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic wrapper: the Act 31 descendant-priority test uses only a temp git repo.
set -eu
here=$(CDPATH= cd "$(dirname "$0")" && pwd -P)
exec python3 "$here/test_governance.py" descendant-priority
    )
    ;;

  integrator-fetch-retry-smoke.sh)
    shift
    (
#!/bin/sh
# Bounded retry of the checked integrator fetch: transient faults recover,
# exhaustion fails closed. Hermetic; no live writers or git fetches.
set -eu
here=$(CDPATH= cd "$(dirname "$0")" && pwd -P)
exec python3 "$here/test_governance.py" fetch-retry
    )
    ;;

  integrator-lock-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
cd "$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)"
root=$(pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
python3 - "$root" "$scratch" <<'PY'
import fcntl
import os
from pathlib import Path
import subprocess
import sys

root, temp = map(Path, sys.argv[1:])
state=temp/"state"
lock=state/"delivery/integrator/internal.lock"
lock.parent.mkdir(parents=True, exist_ok=True)
with lock.open("a+") as handle:
    fcntl.flock(handle.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
    env=dict(os.environ,VICHE_STATE_ROOT=str(state),
             VICHE_TOWN_ROOT=str(temp/"missing-repo"))
    p=subprocess.run([sys.executable,str(root/"government/integrator.py"),"run"],
                      env=env,text=True,capture_output=True,timeout=6)
    assert p.returncode==0,(p.returncode,p.stderr)
    assert "internal lock busy" in p.stderr,p.stderr
    assert not (state/"delivery/integrator/state.json").exists()
print("integrator internal flock prevents competing workspace mutation")
PY
    )
    ;;

  integrator-slot-consumption-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic wrapper: the Act 31 slot-accounting test uses only a temp git repo.
set -eu
here=$(CDPATH= cd "$(dirname "$0")" && pwd -P)
exec python3 "$here/test_governance.py" slot-consumption
    )
    ;;

  integrator-smoke.sh)
    shift
    (
#!/bin/sh
# Act 31 integration queue, hermetic: a local bare origin, real
# propose-delivery.sh and suite-status.sh, and a fake antonina for reviewers.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
town=$tmp/town
remote=$tmp/origin.git
state=$tmp/state
mkdir -p "$town" "$state" "$tmp/bin"
git init --bare -q -b main "$remote"
git -C "$town" init -q -b main
git -C "$town" config user.name Fixture
git -C "$town" config user.email fixture@example.invalid
git -C "$town" config commit.gpgsign false
git -C "$town" remote add origin "$remote"
mkdir -p "$town/government" "$town/tests" "$town/records" "$town/constitution"
for f in suite-status.sh integrator.py propose-delivery.sh office-continuity.sh repository-limits.py; do
  cp "$repo/government/$f" "$town/government/$f"
done
# Suites: red when records/BREAK and records/ARM are both present (green on
# each side alone, red once merged); every run is counted.
cat > "$town/tests/records-smoke.sh" <<'EOF'
#!/bin/sh
echo run >> "${SUITE_COUNTER:-/dev/null}"
if [ -e records/BREAK ] && [ -e records/ARM ]; then echo 'records/BREAK with records/ARM'; exit 1; fi
EOF
cp "$town/tests/records-smoke.sh" "$town/tests/run-all.sh"
printf 'canonical policy\n' > "$town/AGENTS.md"
printf 'old line\n' > "$town/records/shared.md"
printf 'row1\n' > "$town/records/ledger.tsv"
printf '# Laws\n' > "$town/government/LAWS.md"
printf 'charter\n' > "$town/constitution/CONSTITUTION.md"
printf '#!/bin/sh\necho v1\n' > "$town/government/tool.sh"
mkdir -p "$town/records/ballots" "$town/records/bills"
printf 'c1a00001\tClerk\tfixture\nc1a00002\tA\tfixture\nc1a00003\tB\tfixture\nc1a00004\tC\tfixture\nc1a00005\tD\tfixture\n' > "$town/government/seats.tsv"
printf 'Parallel vote fixture\n' > "$town/records/bills/parallel.md"
printf 'New ballot fixture\n' > "$town/records/bills/parallel-new.md"
digest=$(sha256sum "$town/records/bills/parallel.md" | cut -d ' ' -f1)
printf 'c1a00001\tyes\t%s\n' "$digest" > "$town/records/ballots/parallel.tsv"
git -C "$town" add -A
git -C "$town" commit -qm baseline
git -C "$town" push -q -u origin main

# Fake Antonina: records calls, hands out reviewer ids, reports them running.
cat > "$tmp/bin/antonina" <<EOF
#!/bin/sh
echo "\$*" >> "$tmp/antonina.log"
case "\$1 \$2" in
  'agent new') n=\$(grep -c '^agent new' "$tmp/antonina.log"); echo "rev\$n-fixture" ;;
  'agent run') exit 0 ;;
  'agent status') echo '{"state":"running"}' ;;
esac
EOF
chmod +x "$tmp/bin/antonina"
export PATH="$tmp/bin:$PATH" VICHE_TOWN_ROOT="$town" VICHE_STATE_ROOT="$state" SUITE_COUNTER="$tmp/suite-runs"

seat() { # seat NAME: a registered worktree on a fresh branch from main
  git -C "$town" worktree add -q -b "work-$1" "$tmp/$1" main >/dev/null 2>&1
  git -C "$tmp/$1" config user.name Fixture
}
propose() { # propose WORKTREE OFFICE SLUG
  (cd "$tmp/$1" && /bin/sh "$town/government/propose-delivery.sh" --office "$2" "$3") >/dev/null
}
integrate() { python3 "$town/government/integrator.py" run 2>>"$tmp/integrator.log"; }
st() { jq -r --arg b "delivery/$1" '[.entries[] | select(.branch == $b)] | last | .status' "$state/delivery/queue.json"; }
on_main() { git -C "$remote" cat-file -e "main:$1" 2>/dev/null; }

# 1. Additive records (a new file) land without review, as candidate + carrier.
seat a
printf 'plenary outcome\n' > "$tmp/a/records/outcome.md"
git -C "$tmp/a" add -A; git -C "$tmp/a" commit -qm 'c1a00002: plenary outcome' -m 'Co-authored-by: Fixture Researcher <researcher@example.invalid>'
base=$(git -C "$remote" rev-parse main)
propose a c1a00002 outcome
integrate
test "$(st outcome)" = landed
on_main records/outcome.md
carrier=$(git -C "$remote" rev-parse main)
candidate=$(git -C "$remote" rev-parse main^)
test "$(git -C "$remote" rev-parse main^^)" = "$base"                      # single candidate on main
test "$(git -C "$remote" diff --name-only "$candidate" "$carrier")" = records/suite-status.json
git -C "$remote" show -s --format=%B "$candidate" | grep -q '^Reviewed-By: none (additive records'
git -C "$remote" show -s --format=%B "$candidate" | grep -q '^Proposed-By: c1a00002$'
test "$(git -C "$remote" show -s --format=%an "$candidate")" = "Otto Jung"
test "$(git -C "$remote" show -s --format=%cn "$candidate")" = "Otto Jung"
git -C "$remote" show -s --format=%B "$candidate" | grep -q '^Co-authored-by: Fixture Researcher <researcher@example.invalid>$'
git -C "$remote" show -s --format=%B "$carrier" | grep -q '^Co-authored-by: Viche Integrator <integrator@viche.local>$'

git -C "$remote" show "main:records/suite-status.json" | jq -e --arg c "$candidate" \
  '.commit == $c and .result == "green" and .verifier == "integrator"' >/dev/null
jq -e '[.assertions[] | select(.expected != .actual)] | length == 0' "$state/delivery/integration-$candidate.json" >/dev/null
test -s "$state/delivery/published-$candidate.json"
test "$(git -C "$town" rev-parse HEAD)" = "$carrier"                     # canonical fast-forwarded
python3 "$town/government/integrator.py" office c1a00002 | grep -q 'landed on main'
test ! -s "$tmp/antonina.log"                                             # no reviewer needed

# 2. A pure append to an existing record is additive too.
seat b
printf 'row2\n' >> "$tmp/b/records/ledger.tsv"
git -C "$tmp/b" add -A; git -C "$tmp/b" commit -qm 'append a ledger row'
propose b judiciary ledger
integrate
test "$(st ledger)" = landed
git -C "$remote" show -s --format=%B main^ | grep -q '^Co-authored-by: Viche Judiciary <judiciary@viche.local>$'

test "$(git -C "$remote" show main:records/ledger.tsv | wc -l)" -eq 2

# 3. Code needs an independent review; the integrator commissions it, ignores
#    the proposer's own approval and lands after another office approves.
seat c
printf '#!/bin/sh\necho v2\n' > "$tmp/c/government/tool.sh"
git -C "$tmp/c" add -A; git -C "$tmp/c" commit -qm 'tool v2'
before=$(wc -l < "$tmp/suite-runs")
propose c executive tool
test "$(wc -l < "$tmp/suite-runs")" -eq "$before"
test "$(tail -1 "$state/delivery/proposals.tsv" | cut -f6)" = deferred:tests/run-all.sh
head=$(git -C "$tmp/c" rev-parse HEAD)
integrate
test "$(st tool)" = reviewing
grep -q '^agent new --title Viche reviewer: delivery/tool' "$tmp/antonina.log"
grep -q '^agent run --id rev1-fixture ' "$tmp/antonina.log"
grep -q "propose-delivery.sh --review delivery/tool $head approve --office reviewer-rev1-fixture" "$tmp/antonina.log"
python3 "$town/government/integrator.py" office executive | grep -q 'under independent review'
/bin/sh "$town/government/propose-delivery.sh" --review delivery/tool "$head" approve --office executive --reason 'mine' >/dev/null
integrate
test "$(st tool)" = reviewing                                              # self-approval ignored
test "$(grep -c '^agent new' "$tmp/antonina.log")" -eq 1                   # no second reviewer yet
/bin/sh "$town/government/propose-delivery.sh" --review delivery/tool "$head" approve --office reviewer-rev1-fixture --reason 'correct' >/dev/null
integrate
test "$(st tool)" = landed
git -C "$remote" show main:government/tool.sh | grep -q v2
git -C "$remote" show -s --format=%B main^ | grep -q '^Reviewed-By: reviewer-rev1-fixture$'
git -C "$remote" show main:records/suite-status.json | jq -e '.suite == "tests/run-all.sh"' >/dev/null

# 4. A rejection stops the delivery and tells the proposer why.
seat d
printf '#!/bin/sh\necho v3\n' > "$tmp/d/government/tool.sh"
git -C "$tmp/d" add -A; git -C "$tmp/d" commit -qm 'tool v3'
propose d executive tool-v3
integrate
/bin/sh "$town/government/propose-delivery.sh" --review delivery/tool-v3 "$(git -C "$tmp/d" rev-parse HEAD)" reject \
  --office c1a00005 --reason 'breaks the v2 contract' >/dev/null
integrate
test "$(st tool-v3)" = rejected
python3 "$town/government/integrator.py" office executive | grep -q 'REJECTED by c1a00005: breaks the v2 contract'
git -C "$remote" show main:government/tool.sh | grep -q v2

# 5. A red candidate is not landed, keeps its log, and is not re-run every cycle.
seat e
printf 'x\n' > "$tmp/e/records/BREAK"
git -C "$tmp/e" add -A; git -C "$tmp/e" commit -qm 'green alone, red once merged'
SUITE_COUNTER=/dev/null propose e c1a00004 breaker
seat arm
printf 'x\n' > "$tmp/arm/records/ARM"
git -C "$tmp/arm" add -A; git -C "$tmp/arm" commit -qm 'main moves on'
git -C "$tmp/arm" push -q origin HEAD:main
: > "$tmp/suite-runs"
integrate
test "$(st breaker)" = red
if on_main records/BREAK; then echo 'a red candidate reached main' >&2; exit 1; fi
runs=$(wc -l < "$tmp/suite-runs")
test "$runs" -eq 2                                                         # flaky-red rule: two runs
integrate
test "$(wc -l < "$tmp/suite-runs")" -eq "$runs"
log=$(jq -r '[.entries[] | select(.branch == "delivery/breaker")] | last | .log' "$state/delivery/queue.json")
grep -q 'records/BREAK with records/ARM' "$log"
python3 "$town/government/integrator.py" office c1a00004 | grep -q 'RED: tests/records-smoke.sh failed twice'

# 6. A conflict with main is reported, not landed.
seat f
printf 'their line\n' > "$tmp/f/records/shared.md"
git -C "$tmp/f" add -A; git -C "$tmp/f" commit -qm 'edit shared'
seat g
printf 'main line\n' > "$tmp/g/records/shared.md"
git -C "$tmp/g" add -A; git -C "$tmp/g" commit -qm 'edit shared on main'
git -C "$tmp/g" push -q origin HEAD:main
propose f c1a00006 shared
integrate
/bin/sh "$town/government/propose-delivery.sh" --review delivery/shared "$(git -C "$tmp/f" rev-parse HEAD)" approve \
  --office c1a00007 --reason ok >/dev/null
integrate
test "$(st shared)" = conflict
python3 "$town/government/integrator.py" office c1a00006 | grep -q 'CONFLICT: conflicts with main in records/shared.md'

# 7. The Constitution is refused; law without an enactment trailer is refused.
seat h
printf 'amended\n' > "$tmp/h/constitution/CONSTITUTION.md"
git -C "$tmp/h" add -A; git -C "$tmp/h" commit -qm 'amend charter'
propose h c1a00008 charter
seat i
printf '## Act 99\n' >> "$tmp/i/government/LAWS.md"
git -C "$tmp/i" add -A; git -C "$tmp/i" commit -qm 'new act'
propose i c1a00009 law
integrate
/bin/sh "$town/government/propose-delivery.sh" --review delivery/law "$(git -C "$tmp/i" rev-parse HEAD)" approve \
  --office c1a0000a --reason ok >/dev/null
integrate
test "$(st charter)" = refused
test "$(st law)" = refused
jq -r '.entries[] | select(.branch == "delivery/law") | .reason' "$state/delivery/queue.json" | grep -q 'Enacts: BILL'

# 8. Canonical evidence is never overwritten: an untracked canonical file at
#    the same path waits; the stale generated suite record is backed up.
seat j
printf 'new report\n' > "$tmp/j/records/report.md"
git -C "$tmp/j" add -A; git -C "$tmp/j" commit -qm 'report'
printf 'unreviewed local evidence\n' > "$town/records/report.md"
printf '{"stale":true}\n' > "$town/records/suite-status.json"
propose j judiciary report
integrate
test "$(st report)" = approved
jq -r '.entries[] | select(.branch == "delivery/report") | .reason' "$state/delivery/queue.json" | grep -q 'untracked canonical file'
grep -q 'unreviewed local evidence' "$town/records/report.md"
mv "$town/records/report.md" "$tmp/kept-report.md"
integrate
test "$(st report)" = landed
ls "$state/delivery/"suite-canonical-*.json >/dev/null

# 9. An office's dispatch gate wakes when its delivery changes state.
cp "$repo/government/office-continuity.sh" "$town/government/office-continuity.sh"
echo same | /bin/sh "$town/government/office-continuity.sh" check c1a00004 >/dev/null
/bin/sh "$town/government/office-continuity.sh" commit c1a00004
if echo same | /bin/sh "$town/government/office-continuity.sh" check c1a00004 >/dev/null; then
  echo 'gate did not skip unchanged inputs' >&2; exit 1
fi
printf '[{"status":"landed"}]\n' > "$state/delivery/office/c1a00004.json"
echo same | /bin/sh "$town/government/office-continuity.sh" check c1a00004 | grep -q inputs_changed

# 10. Deferring the proposer suite cannot let red code land.
seat redcode
printf '#!/bin/sh\nexit 1\n' > "$tmp/redcode/tests/run-all.sh"
git -C "$tmp/redcode" add -A; git -C "$tmp/redcode" commit -qm 'deliberately red code'
if (cd "$tmp/redcode" && /bin/sh "$town/government/propose-delivery.sh" --office executive --verify red-source) >/dev/null 2>&1; then
  echo 'Explicit source preflight accepted red' >&2; exit 1
fi
if git -C "$remote" show-ref --verify --quiet refs/heads/delivery/red-source; then
  echo 'Failed source preflight pushed a ref' >&2; exit 1
fi
propose redcode executive red-code
test "$(tail -1 "$state/delivery/proposals.tsv" | cut -f6)" = deferred:tests/run-all.sh
integrate
test "$(st red-code)" = reviewing
/bin/sh "$town/government/propose-delivery.sh" --review delivery/red-code "$(git -C "$tmp/redcode" rev-parse HEAD)" approve \
  --office c1a00005 --reason 'fixture review' >/dev/null
base_red=$(git -C "$remote" rev-parse main)
integrate
test "$(st red-code)" = red
test "$(git -C "$remote" rev-parse main)" = "$base_red"

# 11. Distinct concurrent votes append without rewriting existing evidence.
seat vote_a
seat vote_b
printf 'c1a00002\tyes\t%s\n' "$digest" >> "$tmp/vote_a/records/ballots/parallel.tsv"
printf 'c1a00003\tno\t%s\n' "$digest" >> "$tmp/vote_b/records/ballots/parallel.tsv"
for v in vote_a vote_b; do git -C "$tmp/$v" add -A; git -C "$tmp/$v" commit -qm "$v"; done
propose vote_a c1a00002 vote-a
propose vote_b c1a00003 vote-b
integrate
test "$(st vote-a)" = landed
test "$(st vote-b)" = landed
git -C "$remote" show main:records/ballots/parallel.tsv > "$tmp/merged-ballots"
printf 'c1a00001\tyes\t%s\nc1a00002\tyes\t%s\nc1a00003\tno\t%s\n' "$digest" "$digest" "$digest" > "$tmp/expected-ballots"
cmp "$tmp/expected-ballots" "$tmp/merged-ballots"

# An add/add conflict for the first two rows is also append-only.
nd=$(sha256sum "$town/records/bills/parallel-new.md" | cut -d ' ' -f1)
seat new_a
seat new_b
printf 'c1a00002\tyes\t%s\n' "$nd" > "$tmp/new_a/records/ballots/parallel-new.tsv"
printf 'c1a00003\tno\t%s\n' "$nd" > "$tmp/new_b/records/ballots/parallel-new.tsv"
for v in new_a new_b; do git -C "$tmp/$v" add -A; git -C "$tmp/$v" commit -qm "$v"; done
propose new_a c1a00002 new-a
propose new_b c1a00003 new-b
integrate
test "$(st new-a)" = landed
test "$(st new-b)" = landed
test "$(git -C "$remote" show main:records/ballots/parallel-new.tsv | wc -l)" -eq 2

# Different votes by one seat cannot be reconciled automatically.
seat conflict_a
seat conflict_b
printf 'c1a00004\tyes\t%s\n' "$digest" >> "$tmp/conflict_a/records/ballots/parallel.tsv"
printf 'c1a00004\tno\t%s\n' "$digest" >> "$tmp/conflict_b/records/ballots/parallel.tsv"
for v in conflict_a conflict_b; do git -C "$tmp/$v" add -A; git -C "$tmp/$v" commit -qm "$v"; done
propose conflict_a c1a00004 conflict-a
propose conflict_b c1a00004 conflict-b
integrate
test "$(st conflict-a)" = landed
test "$(st conflict-b)" = conflict
test "$(git -C "$remote" show main:records/ballots/parallel.tsv | grep -c '^c1a00004')" -eq 1

# A branch attributed to another office cannot auto-resolve a new seat vote.
seat wrong_a
seat wrong_b
printf 'c1a00004\tyes\t%s\n' "$nd" >> "$tmp/wrong_a/records/ballots/parallel-new.tsv"
printf 'c1a00005\tyes\t%s\n' "$nd" >> "$tmp/wrong_b/records/ballots/parallel-new.tsv"
for v in wrong_a wrong_b; do git -C "$tmp/$v" add -A; git -C "$tmp/$v" commit -qm "$v"; done
propose wrong_a c1a00004 wrong-a
propose wrong_b c1a00002 wrong-b
integrate
test "$(st wrong-a)" = landed
test "$(st wrong-b)" = conflict

# 12. Ready short records land before expensive code, and no more than one
# full-suite candidate is attempted per pass. An aged candidate goes first.
seat long_a
seat long_b
seat short_a
printf 'a\n' > "$tmp/long_a/government/a-tool"
printf 'b\n' > "$tmp/long_b/government/b-tool"
printf 'record\n' > "$tmp/short_a/records/short-a.md"
for v in long_a long_b short_a; do git -C "$tmp/$v" add -A; git -C "$tmp/$v" commit -qm "$v"; done
propose long_a executive long-a
propose long_b executive long-b
integrate
for v in long-a long-b; do
  src=$(printf '%s' "$v" | tr - _)
  /bin/sh "$town/government/propose-delivery.sh" --review "delivery/$v" "$(git -C "$tmp/$src" rev-parse HEAD)" approve --office c1a00005 --reason 'fixture review' >/dev/null
done
propose short_a judiciary short-a
integrate
test "$(st short-a)" = landed
test "$(st long-a)" = landed
test "$(st long-b)" = approved
test "$(tail -2 "$state/delivery/landed.jsonl" | jq -r .branch | tr '\n' ' ')" = 'delivery/short-a delivery/long-a '
seat short_b
printf 'record b\n' > "$tmp/short_b/records/short-b.md"
git -C "$tmp/short_b" add -A; git -C "$tmp/short_b" commit -qm short-b
propose short_b judiciary short-b
VICHE_INTEGRATOR_NOW=$(( $(date +%s) + 3601 )) integrate
test "$(st long-b)" = landed
test "$(st short-b)" = landed
test "$(tail -2 "$state/delivery/landed.jsonl" | jq -r .branch | tr '\n' ' ')" = 'delivery/long-b delivery/short-b '

# 13. Proposals from before Act 31 (no office column) are never picked up.
printf '2026-11-10T00:00:00Z\twork-x\trefs/heads/delivery/legacy\t%s\ttree\ttests/run-all.sh\n' "$head" \
  >> "$state/delivery/proposals.tsv"
integrate
test "$(jq '[.entries[] | select(.branch == "delivery/legacy")] | length' "$state/delivery/queue.json")" -eq 0

# 14. An additive record cannot bypass the canonical size gate, even when the
# candidate's own test script is a successful stub.
seat too_large
python3 -c 'import sys; open(sys.argv[1], "wb").write(b"x" * 1000000)' "$tmp/too_large/records/oversize.md"
git -C "$tmp/too_large" add -A; git -C "$tmp/too_large" commit -qm 'oversize record'
propose too_large judiciary too-large
before=$(git -C "$remote" rev-parse main)
integrate
test "$(git -C "$remote" rev-parse main)" = "$before"
test "$(st too-large)" = approved
jq -e '[.entries[] | select(.branch == "delivery/too-large")] | last | .reason | contains("repository limits")' "$state/delivery/queue.json" >/dev/null
! on_main records/oversize.md

VICHE_INTEGRATOR=off python3 "$town/government/integrator.py" run
echo 'integrator smoke passed'
    )
    ;;

  integrator-suite-bound-default-smoke.sh)
    shift
    (
#!/bin/sh
# Act 21 gate machinery invariant: the default suite bound must accommodate a
# red-rerun under host load while staying bounded below the outer wrapper.
set -eu
here=$(CDPATH= cd "$(dirname "$0")" && pwd -P)
exec python3 "$here/test_governance.py" suite-bound-default
    )
    ;;

  integrator-suite-safety-smoke.sh)
    shift
    (
#!/bin/sh
# Exact-suite scheduling and detached fixture-monitor lifetime regressions.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)

# Act 31 verification is delivery-critical work, not speculative background
# research. Bare `nice` means +10 and starves the gate behind nice-0 research.
python3 - "$repo/government/boot.sh" <<'PY'
import re, sys
lines = open(sys.argv[1], encoding="utf-8").read().splitlines()
line = next((x for x in lines if "integrator.py" in x and " run" in x), "")
assert re.search(r'timeout\s+7200\s+python3\s+.*integrator\.py.*\srun', line), line
assert not re.search(r'\bnice(?:\s|$)', line), "integrator is still niced: " + line
PY

d=$(mktemp -d)
owner=
monitor=
cleanup() {
  if [ -n "$monitor" ]; then
    kill -KILL "-$monitor" 2>/dev/null || kill -KILL "$monitor" 2>/dev/null || :
  fi
  if [ -n "$owner" ]; then
    kill -KILL "$owner" 2>/dev/null || :
  fi
  rm -rf "$d"
}
trap cleanup EXIT HUP INT TERM
mkdir -p "$d/state/knowledge/budget/reservations"
now=$(date +%s)
cat > "$d/state/knowledge/budget/reservations/fixture.json" <<JSON
{"id":"fixture","state":"active","monitor_interval_seconds":30,"expires_at":$((now + 3600)),"agent_id":"fixture-agent","native_session_id":"sid"}
JSON

# A separate session models the setsid monitor that escaped a timed-out suite.
sleep 30 &
owner=$!
VICHE_TOWN_ROOT="$repo" VICHE_STATE_ROOT="$d/state" VICHE_SUITE_ROOT_PID="$owner" \
  setsid /bin/sh "$repo/government/knowledge-budget.sh" monitor fixture \
  9>&- </dev/null >> "$d/monitor.log" 2>&1 &
monitor=$!
sleep 0.2
kill -KILL "$owner"
wait "$owner" 2>/dev/null || :
owner=

# The production interval is 30s. The fixture-aware monitor must instead notice
# the dead suite owner and exit on its one-second ownership poll.
python3 - "$monitor" <<'PY'
import pathlib, sys, time
pid = int(sys.argv[1])
deadline = time.monotonic() + 4
while time.monotonic() < deadline:
    try:
        fields = pathlib.Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        if fields[0] == "Z":
            break
    except FileNotFoundError:
        break
    time.sleep(.05)
else:
    raise SystemExit(f"detached fixture monitor {pid} outlived its suite owner")
PY
monitor=
echo 'PASS: integrator runs at ordinary priority; detached fixture monitor exits with its suite owner'
    )
    ;;

  integrator-suite-timeout-smoke.sh)
    shift
    (
#!/bin/sh
# Act 21 gate machinery regression: a hung suite must be bounded and fail
# closed, and a completing suite must be unaffected. Hermetic; no writers.
set -eu
here=$(CDPATH= cd "$(dirname "$0")" && pwd -P)
exec python3 "$here/test_governance.py" suite-timeout
    )
    ;;

  janitor-suite-archive-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 - <<'PY'
import importlib.util,tempfile,pathlib,time,os,hashlib
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('archive','government/janitor-tools.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
with tempfile.TemporaryDirectory() as d:
 s=pathlib.Path(d);(s/'branches').mkdir();(s/'janitor').mkdir()
 p=s/'branches/suite-compliance-123.json';raw=b'{"data":"'+b'x'*100000+b'"}'
 p.write_bytes(raw);os.utime(p,(time.time()-2*m.AGE,)*2)
 fresh=s/'branches/suite-compliance-124.json';fresh.write_bytes(raw)
 q=s/'branches/unique.json';q.write_bytes(raw);os.utime(q,(time.time()-2*m.AGE,)*2)
 with patch.object(m,'clear',return_value=False):
  assert m.archive(s)['removed']==0 and p.exists()
 with patch.object(m,'clear',return_value=True):
  dry=m.archive(s,dry=True)
  assert dry['scanned']==1 and dry['removed']==0 and p.exists()
  result=m.archive(s)
  assert result['removed']==1 and not p.exists() and result['net_allocated_bytes']>0
  assert m.read_detail(s,str(p),hashlib.sha256(raw).hexdigest())==raw
  assert fresh.exists() and q.exists()
  try:m.read_detail(s,str(p),'wrong')
  except FileNotFoundError:pass
  else:raise AssertionError('wrong hash accepted')
print('suite archive: age, allowlist, live refusal, dry-run, hash and recovery passed')
PY
    )
    ;;

  policy-sync-smoke.sh)
    shift
    (
#!/bin/sh
# A stale seat receives current instructions without losing unrelated work.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
export VICHE_COMMIT_FIXTURE=1
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
town=$scratch/town
seat=$scratch/seat
mkdir -p "$town" "$scratch/state"
git init -q -b main "$town"
git -C "$town" config user.name Fixture
git -C "$town" config user.email fixture@example.invalid
git -C "$town" config commit.gpgsign false
printf 'Old instructions\n' > "$town/AGENTS.md"
git -C "$town" add AGENTS.md
git -C "$town" commit -qm initial
git -C "$town" worktree add -qb stale "$seat"
printf 'Current founder instructions\n' > "$town/AGENTS.md"
git -C "$town" commit --only -qm current -- AGENTS.md

# Other staged and untracked work must survive signed/local policy commits.
printf 'independent staged work\n' > "$seat/notes"
git -C "$seat" add notes
printf 'independent untracked work\n' > "$seat/free-note"
VICHE_TOWN_ROOT=$town VICHE_STATE_ROOT=$scratch/state \
  /bin/sh "$repo/government/appointments.sh" policy-sync "$seat"
cmp "$town/AGENTS.md" "$seat/AGENTS.md"
test "$(git -C "$seat" show HEAD:AGENTS.md)" = 'Current founder instructions'
test "$(git -C "$seat" diff --cached --name-only)" = notes
test "$(cat "$seat/free-note")" = 'independent untracked work'
old=$(git -C "$seat" rev-parse HEAD)
VICHE_TOWN_ROOT=$town VICHE_STATE_ROOT=$scratch/state \
  /bin/sh "$repo/government/appointments.sh" policy-sync "$seat"
test "$(git -C "$seat" rev-parse HEAD)" = "$old"

# Refuse to clobber genuine edits to the agent's policy draft.
printf 'Newer founder instructions\n' > "$town/AGENTS.md"
git -C "$town" commit --only -qm newest -- AGENTS.md
printf 'Agent local edit\n' > "$seat/AGENTS.md"
if VICHE_TOWN_ROOT=$town VICHE_STATE_ROOT=$scratch/state \
  /bin/sh "$repo/government/appointments.sh" policy-sync "$seat" >/dev/null 2>&1; then
  echo 'Overwrote dirty instructions' >&2
  exit 1
fi
test "$(cat "$seat/AGENTS.md")" = 'Agent local edit'
test "$(git -C "$seat" rev-parse HEAD)" = "$old"

# Reject unregistered/cloned directories even if they contain AGENTS.md.
mkdir -p "$scratch/unregistered"
printf 'Legacy\n' > "$scratch/unregistered/AGENTS.md"
if VICHE_TOWN_ROOT=$town VICHE_STATE_ROOT=$scratch/state \
  /bin/sh "$repo/government/appointments.sh" policy-sync "$scratch/unregistered" >/dev/null 2>&1; then
  echo 'Accepted an unmanaged worktree' >&2
  exit 1
fi
echo 'Canonical policy freshness and non-destructive synchronization smoke passed'
    )
    ;;

  reviewed-merge-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic reviewed-merge mechanics: exact commit, conservative policy,
# reviewer gate and signed/fast-forward Git delivery over local bare origin.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
export VICHE_COMMIT_FIXTURE=1
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
town=$tmp/town
remote=$tmp/origin.git
state=$tmp/state
mkdir -p "$town" "$state"
git init --bare -q "$remote"
git -C "$town" init -q -b main
git -C "$town" config user.name Fixture
git -C "$town" config user.email fixture@example.invalid
git -C "$town" config commit.gpgsign false
git -C "$town" remote add origin "$remote"
mkdir -p "$town/government" "$town/tests" "$town/records"
cp "$repo/government/suite-status.sh" "$repo/government/repository-limits.py" "$town/government/"
printf '#!/bin/sh\nexit 0\n' > "$town/tests/records-smoke.sh"
printf '#!/bin/sh\nexit 0\n' > "$town/tests/run-all.sh"
printf 'canonical v1\n' > "$town/AGENTS.md"
git -C "$town" add -A
git -C "$town" commit -qm 'main baseline'
git -C "$town" push -q -u origin main

jud=$tmp/judiciary
git -C "$town" worktree add -qb judiciary "$jud" main
mkdir -p "$jud/records"
printf 'withdrawn stale model policy\n' > "$jud/AGENTS.md"
printf 'Independent audit finding\n' > "$jud/records/judiciary.md"
git -C "$jud" add -A
git -C "$jud" commit -qm 'signed-looking independent report'
git -C "$jud" push -q origin HEAD:refs/heads/delivery/audit-fixture

# Concurrent canonical policy changes must win over the old branch snapshot.
printf 'canonical v2\n' > "$town/AGENTS.md"
git -C "$town" commit --only -qm 'latest founder policy' -- AGENTS.md
git -C "$town" push -q origin main
base=$(git -C "$town" rev-parse HEAD)
run() {
  VICHE_TOWN_ROOT=$town VICHE_STATE_ROOT=$state \
    /bin/sh "$repo/government/propose-delivery.sh" --merge "$@"
}

if run delivery/audit-fixture --publish >/dev/null 2>&1; then
  echo 'Published without explicit review evidence' >&2; exit 1
fi
run delivery/audit-fixture > "$tmp/review.txt"
grep -q 'CHECKED exact merge' "$tmp/review.txt"
test "$(git -C "$town" rev-parse HEAD)" = "$base"
test ! -f "$town/records/judiciary.md"

# A canonical untracked report colliding with the approved commit must be
# protected BEFORE publishing main; preserving it is more important than speed.
printf 'unreviewed canonical evidence\n' > "$town/records/judiciary.md"
if run delivery/audit-fixture --publish --verified-by clerk --reviewed-by judiciary \
    --evidence 'fixture:collision' > "$tmp/collision.log" 2>&1; then
  echo 'Published over untracked canonical evidence' >&2; exit 1
fi
test "$(cat "$town/records/judiciary.md")" = 'unreviewed canonical evidence'
test "$(git -C "$remote" rev-parse refs/heads/main)" = "$base"
test ! -s "$state/delivery/review-authorizations.tsv"
rm "$town/records/judiciary.md"

run delivery/audit-fixture --publish --verified-by clerk --reviewed-by judiciary \
  --evidence 'fixture:independent-check' > "$tmp/review.txt"
grep -q 'PUBLISHED signed candidate' "$tmp/review.txt"
test -f "$town/records/judiciary.md"
test "$(cat "$town/AGENTS.md")" = 'canonical v2'
test "$(git -C "$town" rev-parse HEAD)" = "$(git -C "$remote" rev-parse refs/heads/main)"
jq -e '.result=="green" and .incident==false' "$town/records/suite-status.json" >/dev/null
test -s "$state/delivery/review-authorizations.tsv"
published=$(git -C "$town" rev-parse HEAD)
test -s "$state/delivery/published-$published.json"
jq -e --arg sha "$published" \
  '.generated_by=="government/reviewed-merge.sh" and .commit==$sha and (.published_at_ns|type)=="number" and (.receipt_sha256|test("^[0-9a-f]{64}$"))' \
  "$state/delivery/published-$published.json" >/dev/null

# An authorized research branch cannot bypass the legislative law/ballot gate.
law=$tmp/law
git -C "$town" worktree add -qb draft "$law" main
mkdir -p "$law/records/bills"
printf 'This is a draft, not law\n' > "$law/records/bills/new-draft.md"
git -C "$law" add -A
git -C "$law" commit -qm 'unvoted draft'
git -C "$law" push -q origin HEAD:refs/heads/delivery/unvoted-draft
if run delivery/unvoted-draft >/dev/null 2>&1; then
  echo 'Accepted a bill through technical merge gate' >&2; exit 1
fi
# Explicit review cannot bypass the canonical file-size limit.
large=$tmp/large
git -C "$town" worktree add -qb large "$large" main
python3 -c 'import sys; open(sys.argv[1], "wb").write(b"x" * 1000000)' "$large/records/too-large.md"
git -C "$large" add -A
git -C "$large" commit -qm 'too large'
git -C "$large" push -q origin HEAD:refs/heads/delivery/too-large
if run delivery/too-large --publish --verified-by clerk --reviewed-by judiciary \
    --evidence 'fixture:oversize' > "$tmp/oversize.log" 2>&1; then
    echo 'Published oversized record through reviewed merge' >&2; exit 1
fi
grep -q 'Repository limits reject' "$tmp/oversize.log"
test "$(git -C "$remote" rev-parse main)" = "$published"
echo 'Exact-merge preview, explicit approval and git publication smoke passed'
    )
    ;;

  suite-compliance-act26-record-smoke.sh)
    shift
    (
#!/bin/sh
# Hermetic Act 26 source tests for government/suite-compliance-check.sh.
# Builds a synthetic Git history and state directory; no network, no live town.
set -eu
root=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
git -C "$tmp" init -q -b main
git -C "$tmp" config user.name test
git -C "$tmp" config user.email test@example.invalid
mkdir -p "$tmp/government" "$tmp/tests" "$tmp/records"
export VICHE_STATE_ROOT=$tmp/state
mkdir -p "$VICHE_STATE_ROOT/delivery"
run_hash=$(printf 'fixture output\n' | sha256sum | cut -d ' ' -f1)

commit_at() {
    when=$1
    message=$2
    GIT_AUTHOR_DATE="@$when +0000" GIT_COMMITTER_DATE="@$when +0000" \
        git -C "$tmp" commit -qm "$message"
}

# write_act26 <path> <commit> <tree> <created-epoch> <parent> <mode>
# mode: valid | noassert | noverdict | nodigest
write_act26() {
    python3 - "$@" <<'PY'
import datetime, hashlib, json, sys
path, commit, tree, created, parent, mode = sys.argv[1:7]
stamp = datetime.datetime.fromtimestamp(int(created), datetime.timezone.utc)
record = {
    'schema': 'act26-prelanding-record/v1',
    'reviewer': 'c1-test-reviewer',
    'independence_basis': 'synthetic non-sponsor, non-Clerk reviewer',
    'phase': 'synthetic phase',
    'bill_id': 'synthetic-bill',
    'commit': commit,
    'tree': tree,
    'parent': parent,
    'main_at_verification': parent,
    'commands': [{'command': 'sh tests/run-all.sh (synthetic)', 'exit': 0}],
    'content_assertions': [{
        'claim': 'synthetic claim',
        'expected': 'the candidate contains the expected content',
        'actual': 'the candidate contains the expected content',
        'basis': 'synthetic diff',
        'method': 'inspection',
    }],
    'verdict': 'pass',
    'status': 'verified',
    'landing_authorisation': 'fast_forward_main_to_this_exact_commit_only',
    'created_at': stamp.strftime('%Y-%m-%dT%H:%M:%SZ'),
    'board_pin': {'author': 'c1-test-reviewer',
                  'message_id': 'sha256:synthetic-pin',
                  'server_timestamp': stamp.strftime('%Y-%m-%dT%H:%M:%SZ')},
}
if mode == 'noassert':
    del record['content_assertions']
if mode == 'noverdict':
    del record['verdict']
if mode == 'noreviewer':
    del record['reviewer']
if mode == 'nopin':
    del record['board_pin']
if mode == 'nocmd':
    del record['commands']
if mode == 'nobasis':
    del record['content_assertions'][0]['basis']
    del record['content_assertions'][0]['method']
if mode == 'backdated':
    record['created_at'] = stamp.strftime('%Y-%m-%dT%H:%M:%SZ')
    record['board_pin']['server_timestamp'] = '2020-01-01T00:00:00Z'
if mode != 'nodigest':
    body = {k: v for k, v in record.items() if k not in ('sha256','board_pin')}
    canonical = json.dumps(body, sort_keys=True, separators=(',', ':'),
                           ensure_ascii=True).encode('utf-8')
    digest = hashlib.sha256(canonical).hexdigest()
with open(path, 'w', encoding='utf-8') as f:
    f.write(json.dumps(record, indent=1) + '\n')
if mode != 'nodigest':
    with open(path + '.sha256', 'w', encoding='utf-8') as f:
        f.write(digest + '\n')
PY
}

# T0 base.
printf 'base\n' > "$tmp/government/base"
git -C "$tmp" add .
commit_at 1700000000 base

# C1: a valid Act 26 record must make this change compliant.
printf 'valid act26\n' > "$tmp/tests/act26-valid"
git -C "$tmp" add .
commit_at 1700000100 'change with valid act26 record'
c1=$(git -C "$tmp" rev-parse HEAD)
c1_tree=$(git -C "$tmp" rev-parse HEAD^{tree})
printf 'boundary one\n' > "$tmp/README.md"
git -C "$tmp" add .
commit_at 1700000200 'boundary after valid change'
write_act26 "$VICHE_STATE_ROOT/delivery/act26-valid.json" \
    "$c1" "$c1_tree" 1700000150 "$(git -C "$tmp" rev-parse "$c1^")" valid

# C2: a record whose tree does not match the change is not evidence.
printf 'tree mismatch\n' > "$tmp/tests/tree-mismatch"
git -C "$tmp" add .
commit_at 1700000300 'change with mismatched act26 tree'
c2=$(git -C "$tmp" rev-parse HEAD)
c2_parent=$(git -C "$tmp" rev-parse HEAD~1)
c2_wrong_tree=$(git -C "$tmp" rev-parse HEAD~1^{tree})
printf 'boundary two\n' > "$tmp/README.md"
git -C "$tmp" add .
commit_at 1700000400 'boundary after mismatched change'
write_act26 "$VICHE_STATE_ROOT/delivery/act26-tree-mismatch.json" \
    "$c2" "$c2_wrong_tree" 1700000350 "$c2_parent" valid

# A suite-status record committed after the change still cannot satisfy the
# existing Git-record ordering rule (the change is already in first-parent
# history, so the record does not precede it).
c2_tree=$(git -C "$tmp" rev-parse "$c2^{tree}")
printf '{"generated_by":"government/suite-status.sh","suite":"tests/run-all.sh","result":"green","commit":"%s","tree":"%s","runs":[{"run":1,"result":"green","exit":0,"output_sha256":"%s"}]}\n' \
    "$c2" "$c2_tree" "$run_hash" > "$tmp/records/suite-status.json"
git -C "$tmp" add .
commit_at 1700000450 'post-change git suite record'

# C3: a record created after the landing is not evidence. The landing is
# bounded above by the first-parent commit after the change.
printf 'late record\n' > "$tmp/tests/late-record"
git -C "$tmp" add .
commit_at 1700000500 'change with late act26 record'
c3=$(git -C "$tmp" rev-parse HEAD)
c3_tree=$(git -C "$tmp" rev-parse HEAD^{tree})
c3_parent=$(git -C "$tmp" rev-parse HEAD~1)
printf 'boundary three\n' > "$tmp/README.md"
git -C "$tmp" add .
commit_at 1700000600 'boundary after late change'
write_act26 "$VICHE_STATE_ROOT/delivery/act26-late.json" \
    "$c3" "$c3_tree" 1700000700 "$c3_parent" valid

# C4: records missing content_assertions, verdict or the canonical sha256 are
# not records, even when every other field matches.
printf 'missing fields\n' > "$tmp/tests/missing-fields"
git -C "$tmp" add .
commit_at 1700000700 'change with incomplete act26 records'
c4=$(git -C "$tmp" rev-parse HEAD)
c4_tree=$(git -C "$tmp" rev-parse HEAD^{tree})
c4_parent=$(git -C "$tmp" rev-parse HEAD~1)
printf 'boundary four\n' > "$tmp/README.md"
git -C "$tmp" add .
commit_at 1700000800 'boundary after incomplete change'
write_act26 "$VICHE_STATE_ROOT/delivery/act26-no-assertions.json" \
    "$c4" "$c4_tree" 1700000750 "$c4_parent" noassert
write_act26 "$VICHE_STATE_ROOT/delivery/act26-no-verdict.json" \
    "$c4" "$c4_tree" 1700000750 "$c4_parent" noverdict
write_act26 "$VICHE_STATE_ROOT/delivery/act26-no-digest.json" \
    "$c4" "$c4_tree" 1700000750 "$c4_parent" nodigest
write_act26 "$VICHE_STATE_ROOT/delivery/act26-no-reviewer.json" \
    "$c4" "$c4_tree" 1700000750 "$c4_parent" noreviewer
write_act26 "$VICHE_STATE_ROOT/delivery/act26-no-pin.json" \
    "$c4" "$c4_tree" 1700000750 "$c4_parent" nopin
write_act26 "$VICHE_STATE_ROOT/delivery/act26-no-commands.json" \
    "$c4" "$c4_tree" 1700000750 "$c4_parent" nocmd
write_act26 "$VICHE_STATE_ROOT/delivery/act26-no-basis.json" \
    "$c4" "$c4_tree" 1700000750 "$c4_parent" nobasis
write_act26 "$VICHE_STATE_ROOT/delivery/act26-backdated.json" \
    "$c4" "$c4_tree" 1700000750 "$c4_parent" backdated
wrong_parent=$(git -C "$tmp" rev-parse "$c4_parent^")
write_act26 "$VICHE_STATE_ROOT/delivery/act26-wrong-parent.json" \
    "$c4" "$c4_tree" 1700000750 "$wrong_parent" valid

# C5: the existing reviewed-merge receipt route must remain a positive control.
printf 'receipt change\n' > "$tmp/tests/receipt-change"
git -C "$tmp" add .
commit_at 1700000900 'change with pre-push receipt'
c5=$(git -C "$tmp" rev-parse HEAD)
c5_tree=$(git -C "$tmp" rev-parse HEAD^{tree})
printf '{"generated_by":"government/suite-status.sh","suite":"tests/run-all.sh","result":"green","commit":"%s","tree":"%s","recorded_at":1000,"runs":[{"run":1,"result":"green","exit":0,"output_sha256":"%s"}]}\n' \
    "$c5" "$c5_tree" "$run_hash" > "$VICHE_STATE_ROOT/delivery/verified-$c5.json"
receipt_digest=$(sha256sum "$VICHE_STATE_ROOT/delivery/verified-$c5.json" | cut -d ' ' -f1)
printf '{"generated_by":"government/reviewed-merge.sh","commit":"%s","published_at_ns":1001000000000,"receipt_sha256":"%s"}\n' \
    "$c5" "$receipt_digest" > "$VICHE_STATE_ROOT/delivery/published-$c5.json"

# The authoritative post-landing Git copy must bind to the independently
# authored state receipt; test invalid receipts with matching copies too.
mkdir -p "$tmp/records/investigations"
cp "$VICHE_STATE_ROOT"/delivery/*.json "$tmp/records/investigations/"
for f in "$VICHE_STATE_ROOT"/delivery/*.json.sha256; do
    [ -e "$f" ] || continue
    cp "$f" "$tmp/records/investigations/"
done
git -C "$tmp" add records/investigations
commit_at 1700000950 'postlanding evidence archive'

out=$(/bin/sh "$root/government/suite-compliance-check.sh" "$tmp")

# (i) valid canonical Act 26 record: compliant, with the record file as source.
printf '%s' "$out" | python3 -c '
import json, sys
x = json.load(sys.stdin)
row = next(r for r in x["per_change"] if r["commit"] == sys.argv[1])
assert row["status"] == "compliant", row
assert row["source"] == "act26-valid.json", row
assert "act26-prelanding-record" in row["source_labels"], row
assert "act26-prelanding-record" in row["reason"], row
' "$c1"

# (ii) tree mismatch: unreadable, even though commit/parent/digest are valid.
printf '%s' "$out" | python3 -c '
import json, sys
x = json.load(sys.stdin)
row = next(r for r in x["per_change"] if r["commit"] == sys.argv[1])
assert row["status"] == "unreadable", row
' "$c2"

# (iii) record created after the landing: unreadable.
printf '%s' "$out" | python3 -c '
import json, sys
x = json.load(sys.stdin)
row = next(r for r in x["per_change"] if r["commit"] == sys.argv[1])
assert row["status"] == "unreadable", row
' "$c3"

# (iv) missing content_assertions / verdict / sha256: unreadable.
printf '%s' "$out" | python3 -c '
import json, sys
x = json.load(sys.stdin)
row = next(r for r in x["per_change"] if r["commit"] == sys.argv[1])
assert row["status"] == "unreadable", row
' "$c4"

# (v) existing receipt path still yields a positive result.
printf '%s' "$out" | python3 -c '
import json, sys
x = json.load(sys.stdin)
row = next(r for r in x["per_change"] if r["commit"] == sys.argv[1])
assert row["status"] == "compliant", row
assert row["status"] == "compliant", row
assert "pre-push-receipt" in row["reason"], row
' "$c5"

# No synthetic violation or red episode exists in this fixture.
printf '%s' "$out" | python3 -c '
import json, sys
x = json.load(sys.stdin)
assert x["violations"] == 0, x
assert x["main_red_episodes"] == 0, x
assert x["compliant"] == 2, x
'

# Retire immutable Git copies into an exact history index. The independent
# prelanding state receipt must still match, and missing state is not a pass.
python3 - "$tmp" <<'PYARCHIVE'
from pathlib import Path
import hashlib,subprocess,sys
town=Path(sys.argv[1])
anchor=subprocess.check_output(["git","-C",str(town),"rev-parse","HEAD"],text=True).strip()
rows=["path\tcommit\tsha256\tbytes\tcategory\ttitle"]
for p in sorted((town/"records/investigations").glob("act26-*")):
 raw=p.read_bytes()
 rows.append("\t".join([str(p.relative_to(town)),anchor,hashlib.sha256(raw).hexdigest(),str(len(raw)),"fixture historical receipt",p.name]))
 p.unlink()
(town/"records/history.tsv").write_text("\n".join(rows)+"\n")
PYARCHIVE
git -C "$tmp" add records
commit_at 1700001000 'retire exact immutable receipt copies'
out=$(/bin/sh "$root/government/suite-compliance-check.sh" "$tmp")
printf '%s' "$out" | python3 -c '
import json,sys
x=json.load(sys.stdin)
assert x["compliant"]==2,x
assert next(r for r in x["per_change"] if r["commit"]==sys.argv[1])["source"]=="act26-valid.json"
' "$c1"
# Uncommitted catalog edits cannot invalidate or authorize historical records.
printf '\n' >> "$tmp/records/history.tsv"
out=$(/bin/sh "$root/government/suite-compliance-check.sh" "$tmp")
printf '%s' "$out" | python3 -c 'import json,sys;assert json.load(sys.stdin)["compliant"]==2'
# An exact Git copy alone is insufficient evidence of an independent receipt.
rm "$VICHE_STATE_ROOT/delivery/act26-valid.json"
out=$(/bin/sh "$root/government/suite-compliance-check.sh" "$tmp")
printf '%s' "$out" | python3 -c '
import json,sys
x=json.load(sys.stdin)
assert next(r for r in x["per_change"] if r["commit"]==sys.argv[1])["status"]=="unreadable",x
' "$c1"
echo 'suite-compliance-act26-record-smoke: passed (valid Act 26 record compliant with source; tree mismatch, late/backdated record, missing required fields, missing pin/commands/basis and wrong parent unreadable; receipt control green)'
    )
    ;;

  suite-status-smoke.sh)
    shift
    (
#!/bin/sh
# Act 21 exact-revision verifier: hermetic POSIX smoke test.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
town=$scratch/town
mkdir -p "$town/government" "$town/records" "$town/tests"
cp "$repo/government/suite-status.sh" "$town/government/"
git -C "$town" init -q -b main
git -C "$town" config user.email fixture@example.invalid
git -C "$town" config user.name Fixture
git -C "$town" config commit.gpgsign false

cat > "$town/tests/green.sh" <<'EOF'
#!/bin/sh
exit 0
EOF
cat > "$town/tests/isolation.sh" <<'EOF'
#!/bin/sh
set -eu
[ "$HOME" != "$ORIGINAL_HOME" ]
[ "$VICHE_TOWN_ROOT" = "$(pwd -P)" ]
[ -z "${VICHE_BUDGET_STATE:-}" ]
[ "$XDG_CONFIG_HOME" != "$ORIGINAL_HOME/config" ]
[ "$VICHE_STATE_ROOT" != "$ORIGINAL_HOME/state" ]
[ "$PNP_STATE_ROOT" = "$VICHE_STATE_ROOT/pnp" ]
[ -d "$PNP_STATE_ROOT" ]
[ "$PNP_STATE_ROOT" != "$ORIGINAL_HOME/pnp" ]
[ -z "${ANTONINA_HOST_XDG_CONFIG_HOME:-}" ]
[ -z "${VICHE_ANTONINA_CONFIG:-}" ]
[ "$JANITOR_ROOTS" = "$VICHE_STATE_ROOT $VICHE_SEATS_ROOT $HOME" ]
[ "$JANITOR_FILE_ROOTS" = "$JANITOR_ROOTS" ]
[ "$JANITOR_SCRATCH_DIR" = "$(dirname "$HOME")" ]
! antonina agent status --id dummy
! opencode models
EOF
cat > "$town/tests/red.sh" <<'EOF'
#!/bin/sh
echo boom
exit 1
EOF
cat > "$town/tests/flaky.sh" <<'EOF'
#!/bin/sh
n=$(cat "$SUITE_STATUS_SMOKE_COUNTER" 2>/dev/null || echo 0)
n=$((n + 1))
printf '%s\n' "$n" > "$SUITE_STATUS_SMOKE_COUNTER"
[ "$n" -ge 2 ]
EOF
SUITE_STATUS_SMOKE_COUNTER=$scratch/flaky.count
export SUITE_STATUS_SMOKE_COUNTER
git -C "$town" add -A
git -C "$town" commit -qm 'committed gate and fixtures'

run() {
  VICHE_TOWN_ROOT=$town /bin/sh "$town/government/suite-status.sh" "$@"
}
check_result() {
  jq -e --arg expected "$1" '.result == $expected' "$town/records/suite-status.json" >/dev/null
}

export ORIGINAL_HOME="$HOME"
ANTONINA_HOST_XDG_CONFIG_HOME="$HOME/config" VICHE_ANTONINA_CONFIG="$HOME/config/antonina.json" \
  VICHE_STATE_ROOT="$HOME/state" PNP_STATE_ROOT="$HOME/pnp" VICHE_BUDGET_STATE="$HOME/budget" run --suite tests/isolation.sh >/dev/null
check_result green
run --suite tests/green.sh >/dev/null
check_result green
jq -e --arg commit "$(git -C "$town" rev-parse HEAD)" \
  --arg tree "$(git -C "$town" rev-parse HEAD^{tree})" \
  '.commit==$commit and .tree==$tree' "$town/records/suite-status.json" >/dev/null

if run --suite tests/red.sh >/dev/null 2>&1; then
  echo "FAIL: committed red suite must block" >&2; exit 1
fi
check_result red
jq -e '.incident == true and (.runs|length)==2' "$town/records/suite-status.json" >/dev/null

run --suite tests/flaky.sh >/dev/null
check_result green
jq -e '.runs|map(.result)==["red","green"]' "$town/records/suite-status.json" >/dev/null

run --suite tests/green.sh --ci red >/dev/null
jq -e '.ci_reconciliation=="disagree" and .incident==true' "$town/records/suite-status.json" >/dev/null

# Important regression: HEAD vs --commit vs dirty worktree must never mix.
printf '#!/bin/sh\nexit 0\n' > "$town/tests/probe.sh"
git -C "$town" add tests/probe.sh
git -C "$town" commit -qm 'green revision'
good=$(git -C "$town" rev-parse HEAD)
printf '#!/bin/sh\necho intentional-failure; exit 1\n' > "$town/tests/probe.sh"
git -C "$town" add tests/probe.sh
git -C "$town" commit -qm 'red revision'
bad=$(git -C "$town" rev-parse HEAD)

# Deliberately fool the old implementation: current working file green,
# specified revision red. The updated verifier must report the red commit.
printf '#!/bin/sh\nexit 0\n' > "$town/tests/probe.sh"
if run --suite tests/probe.sh --commit "$bad" >/dev/null 2>&1; then
  echo "FAIL: dirty current checkout masqueraded as red commit" >&2; exit 1
fi
check_result red
jq -e --arg sha "$bad" --arg tree "$(git -C "$town" rev-parse "$bad^{tree}")" \
  '.commit==$sha and .tree==$tree' "$town/records/suite-status.json" >/dev/null

# Conversely, verifying an older green commit remains green despite HEAD red.
run --suite tests/probe.sh --commit "$good" >/dev/null
check_result green
jq -e --arg sha "$good" '.commit==$sha' "$town/records/suite-status.json" >/dev/null

# Invalid suites and suites absent at the target revision must fail closed.
if run --suite tests/../government/suite-status.sh >/dev/null 2>&1; then
  echo "FAIL: accepted traversal" >&2; exit 1
fi
if run --suite tests/probe.sh --commit HEAD~2 >/dev/null 2>&1; then
  echo "FAIL: accepted test absent from verified commit" >&2; exit 1
fi

test "$(git -C "$town" worktree list --porcelain | grep -c '^worktree ')" -eq 1
test "$(git -C "$town" status --porcelain -- tests/probe.sh)" = ' M tests/probe.sh'
echo 'Exact-commit quality-gate, flaky-red and isolation smoke passed'
    )
    ;;
  suite-compliance-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
root=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
git -C "$tmp" init -q -b main
git -C "$tmp" config user.name test
git -C "$tmp" config user.email test@example.invalid
mkdir -p "$tmp/government" "$tmp/tests" "$tmp/records"
run_hash=$(printf 'fixture output\n' | sha256sum | cut -d ' ' -f1)
export VICHE_STATE_ROOT=$tmp/state
mkdir -p "$VICHE_STATE_ROOT/delivery"
write_publication() {
    commit=$1 published_at=$2 receipt=$3
    digest=$(sha256sum "$receipt" | cut -d ' ' -f1)
    published_at_ns=$((published_at * 1000000000))
    printf '{"generated_by":"government/reviewed-merge.sh","commit":"%s","published_at_ns":%s,"receipt_sha256":"%s"}\n' \
        "$commit" "$published_at_ns" "$digest" > "$VICHE_STATE_ROOT/delivery/published-$commit.json"
}
printf 'fixture\n' > "$tmp/government/base"
git -C "$tmp" add . && git -C "$tmp" commit -qm base
base=$(git -C "$tmp" rev-parse HEAD)
# Record a green verification of main, then introduce a change. The record
# precedes the change but its tree necessarily differs from the resulting tree.
main_base=$(git -C "$tmp" rev-parse HEAD)
base_tree=$(git -C "$tmp" rev-parse HEAD^{tree})
printf '{"generated_by":"government/suite-status.sh","suite":"tests/run-all.sh","result":"green","commit":"%s","tree":"%s","runs":[{"run":1,"result":"green","exit":0,"output_sha256":"%s"}]}\n' "$main_base" "$base_tree" "$run_hash" > "$tmp/records/suite-status.json"
git -C "$tmp" add . && git -C "$tmp" commit -qm green-record
# Construct a realistic merge commit: the receipt must name the final merged
# commit/tree, not merely its feature-branch parent.
git -C "$tmp" checkout -qb code-change HEAD
printf 'changed\n' > "$tmp/government/base"
git -C "$tmp" add . && git -C "$tmp" commit -qm candidate
git -C "$tmp" checkout -qb merge-candidate main
git -C "$tmp" merge --no-ff -q -m 'merge candidate' code-change
green_change=$(git -C "$tmp" rev-parse HEAD)
green_tree=$(git -C "$tmp" rev-parse HEAD^{tree})
printf '{"generated_by":"government/suite-status.sh","suite":"tests/records-smoke.sh","result":"green","commit":"%s","tree":"%s","recorded_at":1000,"runs":[{"run":1,"result":"green","exit":0,"output_sha256":"%s"}]}\n' \
    "$green_change" "$green_tree" "$run_hash" > "$VICHE_STATE_ROOT/delivery/verified-wrong-suite.json"
git -C "$tmp" checkout -q main
git -C "$tmp" merge --ff-only -q merge-candidate
# A green record for the wrong suite does not satisfy the code-change gate.
out=$(/bin/sh "$root/government/suite-compliance-check.sh" "$tmp")
printf '%s' "$out" | python3 -c 'import json,sys;x=json.load(sys.stdin); assert x["compliant"]==0; assert x["unreadable"]>0'
# Matching identity fields without a generated successful run are not evidence.
printf '{"generated_by":"government/suite-status.sh","suite":"tests/run-all.sh","result":"green","commit":"%s","tree":"%s","recorded_at":1000,"runs":[{"run":1,"result":"green","exit":0,"output_sha256":"%s"},{"run":2,"result":"red","exit":1,"output_sha256":"%s"}]}\n' \
    "$green_change" "$green_tree" "$run_hash" "$run_hash" > "$VICHE_STATE_ROOT/delivery/verified-malformed.json"
out=$(/bin/sh "$root/government/suite-compliance-check.sh" "$tmp")
printf '%s' "$out" | python3 -c 'import json,sys;x=json.load(sys.stdin); assert x["compliant"]==0; assert x["unreadable"]>0'
# JSON booleans are not valid integer run IDs/exits in suite-status evidence.
printf '{"generated_by":"government/suite-status.sh","suite":"tests/run-all.sh","result":"green","commit":"%s","tree":"%s","recorded_at":1000,"runs":[{"run":true,"result":"green","exit":false,"output_sha256":"%s"}]}\n' \
    "$green_change" "$green_tree" "$run_hash" > "$VICHE_STATE_ROOT/delivery/verified-bool.json"
out=$(/bin/sh "$root/government/suite-compliance-check.sh" "$tmp")
printf '%s' "$out" | python3 -c 'import json,sys;x=json.load(sys.stdin); assert x["compliant"]==0; assert x["unreadable"]>0'
printf '{"generated_by":"government/suite-status.sh","suite":"tests/run-all.sh","result":"green","commit":"%s","tree":"%s","recorded_at":1000,"runs":[{"run":1,"result":"green","exit":0,"output_sha256":"%s"}]}\n' \
    "$green_change" "$green_tree" "$run_hash" > "$VICHE_STATE_ROOT/delivery/verified-$green_change.json"
write_publication "$green_change" 1001 "$VICHE_STATE_ROOT/delivery/verified-$green_change.json"
out=$(/bin/sh "$root/government/suite-compliance-check.sh" "$tmp")
printf '%s' "$out" | python3 -c 'import json,sys;x=json.load(sys.stdin); assert x["compliant"]==1'
# A main change with no matching prior verification is unreadable.
printf 'unverified\n' > "$tmp/tests/unverified"
git -C "$tmp" add . && git -C "$tmp" commit -qm unverified-change
unverified_commit=$(git -C "$tmp" rev-parse HEAD)
unverified_tree=$(git -C "$tmp" rev-parse HEAD^{tree})
# A receipt timestamp after its publication event is not pre-change evidence.
printf '{"generated_by":"government/suite-status.sh","suite":"tests/run-all.sh","result":"green","commit":"%s","tree":"%s","recorded_at":true,"runs":[{"run":1,"result":"green","exit":0,"output_sha256":"%s"}]}\n' \
    "$unverified_commit" "$unverified_tree" "$run_hash" > "$VICHE_STATE_ROOT/delivery/verified-$unverified_commit.json"
write_publication "$unverified_commit" 1001 "$VICHE_STATE_ROOT/delivery/verified-$unverified_commit.json"
out=$(/bin/sh "$root/government/suite-compliance-check.sh" "$tmp")
printf '%s' "$out" | python3 -c 'import json,sys;x=json.load(sys.stdin); row=next(r for r in x["per_change"] if r["commit"]==sys.argv[1]); assert row["status"]=="unreadable",row' "$unverified_commit"
# Even an integer timestamp fails if it is later than the publication event.
printf '{"generated_by":"government/suite-status.sh","suite":"tests/run-all.sh","result":"green","commit":"%s","tree":"%s","recorded_at":2000,"runs":[{"run":1,"result":"green","exit":0,"output_sha256":"%s"}]}\n' \
    "$unverified_commit" "$unverified_tree" "$run_hash" > "$VICHE_STATE_ROOT/delivery/verified-$unverified_commit.json"
write_publication "$unverified_commit" 1001 "$VICHE_STATE_ROOT/delivery/verified-$unverified_commit.json"
out=$(/bin/sh "$root/government/suite-compliance-check.sh" "$tmp")
printf '%s' "$out" | python3 -c 'import json,sys;x=json.load(sys.stdin); row=next(r for r in x["per_change"] if r["commit"]==sys.argv[1]); assert row["status"]=="unreadable",row' "$unverified_commit"
# A red pre-push verification on the exact merge commit is a genuine violation.
git -C "$tmp" checkout -qb red-code HEAD
printf 'red\n' > "$tmp/tests/red"
git -C "$tmp" add . && git -C "$tmp" commit -qm red-change
git -C "$tmp" checkout -qb red-merge main
git -C "$tmp" merge --no-ff -q -m 'merge red candidate' red-code
red_commit=$(git -C "$tmp" rev-parse HEAD)
red_tree=$(git -C "$tmp" rev-parse HEAD^{tree})
printf '{"generated_by":"government/suite-status.sh","suite":"tests/run-all.sh","result":"red","commit":"%s","tree":"%s","recorded_at":1001,"runs":[{"run":1,"result":"red","exit":1,"output_sha256":"%s"},{"run":2,"result":"red","exit":1,"output_sha256":"%s"},{"run":3,"result":"green","exit":0,"output_sha256":"%s"}]}\n' \
    "$red_commit" "$red_tree" "$run_hash" "$run_hash" "$run_hash" > "$VICHE_STATE_ROOT/delivery/verified-malformed-red.json"
git -C "$tmp" checkout -q main
git -C "$tmp" merge --ff-only -q red-merge
# A red/red/green sequence is neither a valid flaky-red resolution nor a
# red-main receipt, and cannot create a violation.
out=$(/bin/sh "$root/government/suite-compliance-check.sh" "$tmp")
printf '%s' "$out" | python3 -c 'import json,sys;x=json.load(sys.stdin); assert x["violations"]==0; assert x["main_red_episodes"]==0'
printf '{"generated_by":"government/suite-status.sh","suite":"tests/run-all.sh","result":"red","commit":"%s","tree":"%s","recorded_at":1002,"runs":[{"run":1,"result":"red","exit":1,"output_sha256":"%s"},{"run":2,"result":"red","exit":1,"output_sha256":"%s"}]}\n' \
    "$red_commit" "$red_tree" "$run_hash" "$run_hash" > "$VICHE_STATE_ROOT/delivery/verified-red-$red_commit.json"
write_publication "$red_commit" 1003 "$VICHE_STATE_ROOT/delivery/verified-red-$red_commit.json"
printf '{"generated_by":"government/suite-status.sh","suite":"tests/run-all.sh","result":"red","commit":"%s","tree":"%s","runs":[{"run":1,"result":"red","exit":1,"output_sha256":"%s"},{"run":2,"result":"red","exit":1,"output_sha256":"%s"}]}\n' \
    "$red_commit" "$red_tree" "$run_hash" "$run_hash" > "$tmp/records/suite-status.json"
git -C "$tmp" add . && git -C "$tmp" commit -qm red-record
out=$(/bin/sh "$root/government/suite-compliance-check.sh" "$tmp")
printf '%s' "$out" | python3 -c 'import json,sys;x=json.load(sys.stdin); assert x["status"]=="measured"; assert x["compliant"]==1; assert x["unreadable"]>0; assert x["main_red_episodes"]==1; assert x["violations"]==1'
echo 'suite-compliance-smoke: passed (pre-push chronology required; boolean/late/missing unreadable; red violation)'
    )
    ;;
# Former suite: tests/cases-operations.sh


  act19-office-continuity-smoke.sh)
    shift
    (
#!/bin/sh
# Act19 integration: actually exercise appointments, distinct invocation
# identities, fractional finished timestamps and legal reset/cooldown.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
/bin/sh "$repo/tests/cases-governance.sh" appointment-recovery-integration-smoke.sh

# The separate Part 2 tests durable handoff non-supersession in isolation.
d2=$(mktemp -d)
trap 'rm -rf "$d2"' EXIT HUP INT TERM

# --- Part 2: durable handoff queue and non-supersession (executive-cycle, §3.2) ---
mkdir -p "$d2/bin" "$d2/town/government" "$d2/town/records" "$d2/seats/branches/executive" "$d2/state"
printf 'c1a00001\tClerk\tintake\nc1e00002\tExecutive\tdelivery\n' > "$d2/town/government/seats.tsv"
printf 'Founder charter fixture\n' > "$d2/charter"
printf '%s\n' c1e00002 > "$d2/town/records/SUMMONED.txt"
cp "$repo/government/board-query.py" "$d2/town/government/board-query.py"
cp "$repo/government/executive-cycle.sh" "$d2/town/government/executive-cycle.sh"
cp "$repo/government/obligation-expiry.py" "$d2/town/government/obligation-expiry.py"
cp "$repo/government/predict-ledger.py" "$d2/town/government/predict-ledger.py"
# The real executive-cycle.sh requires the Founder agent-reporting policy and
# reads the delivery-candidate inventory. Stage both so the fixture exercises
# the actual code path instead of failing on files it never copied.
cp "$repo/government/INSTITUTIONAL-MANUAL.md" "$repo/government/history.py" "$d2/town/government/"
cp "$repo/government/git-workflow.py" "$d2/town/government/git-workflow.py"
cat > "$d2/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
  'board list')
    [ "${BOARD_DOWN:-no}" != yes ] || exit 3
    echo '[{"number":"301","title":"SoringP1"}]' ;;
  'board show')
    echo '{"body":"All agent execution and development work must happen on billy-dev.","messages":[]}' ;;
  'agent status')
    printf '{"state":"%s","model":"%s","variant":"low"}\n' "$MODE" "$MODEL" ;;
  'agent run')
    # The real cycle now passes a private prompt file; capture its bytes.
    pfile= prev=
    for arg in "$@"; do
      [ "$prev" != '--prompt-file' ] || pfile=$arg
      prev=$arg
    done
    [ -n "$pfile" ] && [ -f "$pfile" ] || { echo 'missing --prompt-file' >&2; exit 7; }
    cat "$pfile" > "$PROMPT_FILE"
    printf 'accepted\n' >> "$OUTPUT" ;;
  *) echo "Unexpected: $*" >&2; exit 10 ;;
esac
MOCK
chmod +x "$d2/bin/antonina"
touch "$d2/state/inaugurated"
PATH="$d2/bin:$PATH"
mkdir -p "$d2/town/government"
dash "$repo/tests/cases-governance.sh" --appointment-stub > "$d2/town/government/appointments.sh"
chmod +x "$d2/town/government/appointments.sh"
VICHE_TOWN_ROOT="$d2/town"
VICHE_SEATS_ROOT="$d2/seats"
VICHE_STATE_ROOT="$d2/state"
VICHE_CONSTITUTION="$d2/charter"
MODE=idle MODEL=test-provider/example
OUTPUT="$d2/dispatched"
PROMPT_FILE="$d2/prompt"
export PATH VICHE_TOWN_ROOT VICHE_SEATS_ROOT VICHE_STATE_ROOT VICHE_CONSTITUTION MODE MODEL OUTPUT PROMPT_FILE

# With no open handoffs the generic eligible-issue dispatch is unchanged.
/bin/sh "$d2/town/government/executive-cycle.sh"
test "$(wc -l < "$OUTPUT")" -eq 1
grep -Fq '301' "$PROMPT_FILE"
test -s "$d2/state/branches/eligible-issues.json"

# Atomic steer: the steer writes the queue entry at steer time.
id1=$(python3 "$d2/town/government/obligation-expiry.py" queue add "$d2/town" 'Viche Clerk c1a00001' 'board #313 2026-10-19T11:14Z' 'Deliver the Act 18 section 7 step: verify the tally and publish')
id2=$(python3 "$d2/town/government/obligation-expiry.py" queue add "$d2/town" 'Viche Clerk c1a00001' 'board #313 2026-10-19T11:14Z' 'Second open handoff item')
test -n "$id1"
test "$id1" != "$id2"
python3 "$d2/town/government/obligation-expiry.py" queue show "$d2/town" "$id1" | jq -e '.status=="open"' >/dev/null
# list-open is the dispatch input: one line per open handoff, id and work present.
listed=$(python3 "$d2/town/government/obligation-expiry.py" queue list-open "$d2/town")
test "$(printf '%s\n' "$listed" | wc -l)" -eq 2
printf '%s\n' "$listed" | grep -Fq "$id1"
printf '%s\n' "$listed" | grep -Fq "$id2"
printf '%s\n' "$listed" | grep -Fq 'Deliver the Act 18 section 7 step'
test "$(printf '%s\n' "$listed" | head -n 1 | awk -F '\t' '{print NF}')" -eq 3

# P3 (Founder directive 2026-11-16): an open handoff is CARRIED in the
# dispatch but no longer suspends the ordinary eligible-issue work. A handoff
# owned by another office must never stall Executive delivery.
rm -f "$d2/state/branches/eligible-issues.json"
/bin/sh "$d2/town/government/executive-cycle.sh"
test "$(wc -l < "$OUTPUT")" -eq 2
grep -Fq 'OPEN DURABLE HANDOFFS' "$PROMPT_FILE"
grep -Fq 'Act 18 section 7 step' "$PROMPT_FILE"
grep -Fq "$id1" "$PROMPT_FILE"
grep -Fq 'Verified issue assignments' "$PROMPT_FILE"
grep -Fq 'never' "$PROMPT_FILE"
grep -Fq 'let it suspend the eligible-issue work' "$PROMPT_FILE"
test -s "$d2/state/branches/eligible-issues.json"

# The steer's own evidence and assigning authority are durable in the entry.
python3 "$d2/town/government/obligation-expiry.py" queue show "$d2/town" "$id1" | jq -e '.["assigned-by"]=="Viche Clerk c1a00001"' >/dev/null
python3 "$d2/town/government/obligation-expiry.py" queue show "$d2/town" "$id1" | jq -e '.evidence=="board #313 2026-10-19T11:14Z"' >/dev/null

# Marking done is atomic and only open handoffs can transition.
python3 "$d2/town/government/obligation-expiry.py" queue mark "$d2/town" "$id1" done 'Act 18 section 7 published, evidence in PROCEEDINGS.md'
python3 "$d2/town/government/obligation-expiry.py" queue show "$d2/town" "$id1" | jq -e '.status=="done"' >/dev/null
if python3 "$d2/town/government/obligation-expiry.py" queue mark "$d2/town" "$id1" done 'again' 2>/dev/null; then
  echo "re-closing a closed handoff must fail" >&2
  exit 1
fi
# One open handoff is still carried, alongside the generic dispatch.
/bin/sh "$d2/town/government/executive-cycle.sh"
test "$(wc -l < "$OUTPUT")" -eq 3
grep -Fq "$id2" "$PROMPT_FILE"
grep -Fq 'Verified issue assignments' "$PROMPT_FILE"
if grep -Fq "$id1" "$PROMPT_FILE"; then echo "a done handoff must not be carried" >&2; exit 1; fi
python3 "$d2/town/government/obligation-expiry.py" queue mark "$d2/town" "$id2" superseded 'newer durable handoff arrived'
# With no open handoffs the handoff section disappears.
/bin/sh "$d2/town/government/executive-cycle.sh"
test "$(wc -l < "$OUTPUT")" -eq 4
grep -Fq '301' "$PROMPT_FILE"
if grep -Fq 'OPEN DURABLE HANDOFFS' "$PROMPT_FILE"; then echo "empty handoff section emitted" >&2; exit 1; fi
test -s "$d2/state/branches/eligible-issues.json"

# No dispatch at all when the script fails before the queue read: a queue
# read crash exits non-zero and leaves the agent undispatched.
cat > "$d2/town/government/obligation-expiry.py" <<'BROKEN'
import sys
print("simulated queue read crash", file=sys.stderr)
sys.exit(1)
BROKEN
if /bin/sh "$d2/town/government/executive-cycle.sh" 2>/dev/null; then
  echo "dispatch must not occur when the queue read fails" >&2
  exit 1
fi
test "$(wc -l < "$OUTPUT")" -eq 4
# A missing charter is likewise a pre-read failure: no dispatch.
cp "$repo/government/obligation-expiry.py" "$d2/town/government/obligation-expiry.py"
if env -u VICHE_CONSTITUTION /bin/sh "$d2/town/government/executive-cycle.sh" 2>/dev/null; then
  echo "dispatch must not occur without the charter" >&2
  exit 1
fi
test "$(wc -l < "$OUTPUT")" -eq 4

# --- Part 3: §3.1 progress guard is only active when oc_worktree is set ---
# Three transient failures recorded at an OLD head must not authorize a
# threshold reset once the worktree has advanced. Callers that omit
# oc_worktree silently skip that guard, which is the defect this covers.
d3=$(mktemp -d)
trap 'rm -rf "$d2" "$d3"' EXIT HUP INT TERM
mkdir -p "$d3/liveness/failures" "$d3/wt"
git -C "$d3/wt" init -q
git -C "$d3/wt" config user.email test@example.invalid
git -C "$d3/wt" config user.name test
: > "$d3/wt/a"; git -C "$d3/wt" add a; git -C "$d3/wt" commit -qm one
old_head=$(git -C "$d3/wt" rev-parse HEAD)
: > "$d3/wt/b"; git -C "$d3/wt" add b; git -C "$d3/wt" commit -qm two
guard_now=$(date +%s)
i=0
while [ "$i" -lt 3 ]; do
  i=$((i + 1))
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
    "$((guard_now - 100 + i))" office "agent-$i" "inv-$i" \
    upstream_endpoint_unavailable yes "$old_head" failed true "evidence-$i" \
    >> "$d3/liveness/failures/events.tsv"
done
. "$repo/government/office-continuity.sh"
oc_worktree=$d3/wt
if oc_reset_due "$d3/liveness" office "$guard_now"; then
  echo 'FAIL: threshold reset due although the worktree advanced past the failures' >&2
  exit 1
fi
unset oc_worktree
if ! oc_reset_due "$d3/liveness" office "$guard_now"; then
  echo 'FAIL: without oc_worktree the legacy threshold reset no longer fires' >&2
  exit 1
fi

# --- Part 4: a legacy 7-column row is a terminal failed event ---
# Older supervisors wrote rows before the terminal_state/transient/evidence
# columns existed. The replacement decision must still see such an office's
# newest event as terminal (after the cooldown), not strand it forever.
d4=$(mktemp -d)
trap 'rm -rf "$d2" "$d3" "$d4"' EXIT HUP INT TERM
mkdir -p "$d4/liveness/failures"
legacy_now=$(date +%s)
printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
  "$((legacy_now - 4000))" office-legacy agent-old inv-old \
  upstream_endpoint_unavailable yes - >> "$d4/liveness/failures/events.tsv"
if ! oc_supervisor_replacement_due "$d4/liveness" office-legacy "$legacy_now" failed; then
  echo 'FAIL: legacy terminal row never becomes replaceable' >&2
  exit 1
fi

echo 'Act 19 office-continuity and handoff smoke checks passed'
    )
    ;;

  branch-health-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/branches"
VICHE_STATE_ROOT=$scratch
VICHE_BRANCH_NOW=1000
VICHE_BOARD_TRAIL_CHECKS=0
export VICHE_STATE_ROOT VICHE_BRANCH_NOW VICHE_BOARD_TRAIL_CHECKS
for branch in legislature executive judiciary; do
  printf '{"branch":"%s","observed_at":1000,"readiness":"ready"}\n' "$branch" > "$scratch/branches/$branch.json"
done
# Positive evidence must exist before any green health claim.
mkdir -p "$scratch/institutional-outcomes" "$scratch/institutional-cases"
printf '{"observed_at":1000}\n' > "$scratch/institutional-outcomes/latest.json"
printf '{"observed_at":1000,"count":0}\n' > "$scratch/institutional-cases/index.json"
printf '{"observed_at":1000}\n' > "$scratch/branches/judiciary-measurements.json"
sh "$repo/government/branch.sh" health
# Concurrent stampers may write an observed_at a second or two ahead of the
# $now captured at this probe's start. A small future skew must not raise a
# spurious *_stale signal/case (clock-ordering race), but a grossly future-dated
# stamp must still fail closed so a broken/lying stamper is not masked.
printf '{"observed_at":1002,"count":0}\n' > "$scratch/institutional-cases/index.json"
sh "$repo/government/branch.sh" health
[ ! -e "$scratch/branches/incident.json" ]
printf '{"observed_at":1500,"count":0}\n' > "$scratch/institutional-cases/index.json"
sh "$repo/government/branch.sh" health >/dev/null 2>&1 && exit 1
jq -e '.signals|index("institutional_cases_stale")' "$scratch/branches/incident.json" >/dev/null
rm -f "$scratch/branches/incident.json"
printf '{"observed_at":1000,"count":0}\n' > "$scratch/institutional-cases/index.json"
# Mailbox reports must be visible as unresolved health evidence.
mkdir -p "$scratch/oversight/judiciary-mailbox/inbox"
echo "blocked" > "$scratch/oversight/judiciary-mailbox/inbox/test.md"
sh "$repo/government/branch.sh" health >/dev/null 2>&1 && exit 1
jq -e '.signals|index("judiciary_mailbox_pending")' "$scratch/branches/incident.json" >/dev/null
VICHE_CASE_NOW=1000 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.owner=="judiciary" and .state=="open"' "$scratch/institutional-cases/judiciary_mailbox_pending.json" >/dev/null
rm "$scratch/oversight/judiciary-mailbox/inbox/test.md"
# A mailbox holding only the reviewer's own disposition is not a pending
# impediment and must not hold the signal red indefinitely.
printf 'resolved\n' > "$scratch/oversight/judiciary-mailbox/inbox/20261109T000000Z-judiciary-disposition-test.md"
sh "$repo/government/branch.sh" health
[ ! -e "$scratch/branches/incident.json" ]
# An undisposed impediment report still raises the signal.
printf 'blocked\n' > "$scratch/oversight/judiciary-mailbox/inbox/20261109T000001Z-report-test.md"
sh "$repo/government/branch.sh" health >/dev/null 2>&1 && exit 1
jq -e '.signals|index("judiciary_mailbox_pending")' "$scratch/branches/incident.json" >/dev/null
rm "$scratch/oversight/judiciary-mailbox/inbox/20261109T000000Z-judiciary-disposition-test.md" \
   "$scratch/oversight/judiciary-mailbox/inbox/20261109T000001Z-report-test.md"
sh "$repo/government/branch.sh" health
# Remove the outcome evidence without changing agent readiness: fail closed.
rm "$scratch/institutional-outcomes/latest.json"
sh "$repo/government/branch.sh" health >/dev/null 2>&1 && exit 1
jq -e '.signals|index("outcomes_stale")' "$scratch/branches/incident.json" >/dev/null
VICHE_CASE_NOW=1000 python3 "$repo/government/institutional-cases.py" reconcile >/dev/null
jq -e '.count>0' "$scratch/institutional-cases/index.json" >/dev/null
printf '{"observed_at":1000}\n' > "$scratch/institutional-outcomes/latest.json"
sh "$repo/government/branch.sh" health
[ ! -e "$scratch/branches/incident.json" ]
sed -i s/ready/unhealthy/ "$scratch/branches/judiciary.json"
sh "$repo/government/branch.sh" health >/dev/null 2>&1 && exit 1
jq -e '.signals|index("judiciary_unhealthy")' "$scratch/branches/incident.json" >/dev/null
[ -s "$scratch/branches/executive.json" ]
sed -i s/unhealthy/ready/ "$scratch/branches/judiciary.json"
sh "$repo/government/branch.sh" health
[ ! -e "$scratch/branches/incident.json" ]
VICHE_BRANCH_NOW=3001
export VICHE_BRANCH_NOW
sh "$repo/government/branch.sh" health >/dev/null 2>&1 && exit 1
jq -e '.signals|index("legislature_stale")' "$scratch/branches/incident.json" >/dev/null
python3 "$repo/government/measurements.py" judiciary >/dev/null
jq -e '.destination=="Legislature" and .no_proposals==true and .false_negative_rate==null' "$scratch/branches/judiciary-measurements.json" >/dev/null
echo 'Three-branch liveness and Judiciary self-measurement smoke passed'
    )
    ;;

  daily-digest-invalid-timestamp-smoke.sh)
    shift
    (
#!/bin/sh
# A readable Town Hall page with an unreadable message timestamp is unknown,
# not evidence that the page contains no Founder request. Fail closed.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM

cat > "$d/check.py" <<'PY'
import importlib.util
import os
import time

path = os.environ["DIGEST_PATH"]
spec = importlib.util.spec_from_file_location("daily_digest", path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

for bad_created_at in (None, "", "not-a-timestamp", "2026-99-99T99:99:99Z"):
    def fake_antonina_json(*args, bad=bad_created_at):
        return {
            "messages": [{
                "id": "material-ask",
                "createdAt": bad,
                "author": "economy",
                "body": "NEEDS-FOUNDER: a concrete Founder decision",
            }],
        }

    mod.antonina_json = fake_antonina_json
    try:
        mod.townhall_needs_messages(int(time.time()))
    except mod.Unavailable:
        pass
    else:
        raise AssertionError("invalid createdAt was silently treated as no request: %r" % (bad_created_at,))
PY

DIGEST_PATH="$repo/government/founder-incidents.py" python3 "$d/check.py"
echo 'Daily digest invalid-timestamp smoke passed'
    )
    ;;

  daily-digest-pagination-smoke.sh)
    shift
    (
#!/bin/sh
# The NEEDS-FOUNDER line must be collected from every Town Hall page inside
# WINDOW, deduplicated by message id, not only from page 1. A high-rate external
# scheduler can push a single substantive ask onto page 2 while it is still
# current; stale asks and the Founder's own lines must not be echoed back.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/bin" "$d/town/government" "$d/xdg-config/antonina" "$d/state"

# Page-aware antonina stub: page 1 is 50 scheduler records, page 2 carries the
# open ask, page 3 repeats it and adds an out-of-window ask and a Vitalik line.
cat > "$d/bin/antonina" <<'MOCK'
#!/bin/sh
case "$1 $2" in
  'board show')
    page=1
    while [ "$#" -gt 0 ]; do
      if [ "$1" = "--page" ]; then shift; page=$1; fi
      shift
    done
    exec python3 - "$page" <<'PY'
import datetime, json, sys, time
page = int(sys.argv[1])
now = int(time.time())
def iso(age):
    return datetime.datetime.fromtimestamp(now - age, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
def msg(mid, body, author="antonina-scheduler", age=0):
    return {"id": mid, "author": author, "createdAt": iso(age), "body": body}
chatter = lambda p, n: [msg("%s-chatter-%d" % (p, i), "[scheduler-turn 2026-11-26 marceline-dev] 0 launches; 0 steers", age=i * 10) for i in range(n)]
ask = "status ok\nNEEDS-FOUNDER: free disk space or approve removing a named directory"
if page == 1:
    out = chatter("p1", 50)
elif page == 2:
    out = chatter("p2", 49) + [msg("disk", ask, author="economy", age=600)]
elif page == 3:
    out = [msg("disk", ask, author="economy", age=610),
           msg("stale", "NEEDS-FOUNDER: stale request from last week", author="economy", age=3 * 86400),
           msg("founder", "NEEDS-FOUNDER: ignored, from the Founder", author="Vitalik", age=620),
           msg("sched-noise", "[scheduler-turn 2026-11-26 marceline-dev] 0 launches; 0 steers\n\nNEEDS-FOUNDER: scheduler noise must be ignored", age=615)]
else:
    out = []
print(json.dumps({"messages": out}))
PY
    ;;
  'board list') printf '[]\n' ;;
  *) echo "unexpected: $*" >&2; exit 9 ;;
esac
MOCK
chmod +x "$d/bin/antonina"

printf '{"models":[{"model":"p/free","comment":""}]}\n' > "$d/xdg-config/antonina/config.json"

cat > "$d/drive.py" <<'PY'
import importlib.util, os, time
path = os.environ["DIGEST_PATH"]
spec = importlib.util.spec_from_file_location("daily_digest", path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
print(mod.line_needs(int(time.time()), True))
PY

PATH="$d/bin:$PATH" DIGEST_PATH="$repo/government/founder-incidents.py" \
  VICHE_TOWNHALL_ID=302 VICHE_STATE_ROOT="$d/state" XDG_CONFIG_HOME="$d/xdg-config" \
  python3 "$d/drive.py" > "$d/out"
cat "$d/out"

grep -Fq 'Needs you: free disk space or approve removing a named directory' "$d/out"
# The page-2 ask was repeated verbatim on page 3 with the same id: count once.
test "$(grep -o 'free disk space or approve removing a named directory' "$d/out" | wc -l)" -eq 1
# Out-of-window and Founder-authored lines must never become requests to us.
if grep -Fq 'stale request from last week' "$d/out"; then
  echo 'out-of-window NEEDS-FOUNDER leaked into digest' >&2; exit 1
fi
if grep -Fq 'ignored, from the Founder' "$d/out"; then
  echo 'Founder line echoed as a request' >&2; exit 1
fi
if grep -Fq 'scheduler noise must be ignored' "$d/out"; then
  echo 'scheduler-turn body echoed as a request' >&2; exit 1
fi
echo 'Daily digest pagination smoke passed'
    )
    ;;

  daily-digest-smoke.sh)
    shift
    (
#!/bin/sh
# Founder directive 2026-11-16: exactly ten lines, posted at most once a day,
# no model call, and unreadable sources are reported, never shown as zero.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/bin" "$d/town/government" "$d/town/records" "$d/state/institutional-cases" \
  "$d/xdg-state/antonina/agents/a1" "$d/xdg-state/antonina/agents/s1" "$d/xdg-state/antonina/model-cooldowns" \
  "$d/xdg-config/antonina" "$d/home"
cp "$repo/government/obligation-expiry.py" "$repo/government/founder-incidents.py" "$d/town/government/"
git -C "$d/town" init -q -b main
git -C "$d/town" -c user.name=t -c user.email=t@example.test commit -q --allow-empty -m 'baseline'
mkdir -p "$d/town/government/x"; printf 'law\n' > "$d/town/government/x/law.md"
git -C "$d/town" add -A; git -C "$d/town" -c user.name=t -c user.email=t@example.test commit -q -m 'Repeal handoff preemption'
printf 'r\n' > "$d/town/records/r.md"
git -C "$d/town" add -A; git -C "$d/town" -c user.name=t -c user.email=t@example.test commit -q -m 'Clerk: record cursor'
python3 "$d/town/government/obligation-expiry.py" queue add "$d/town" clerk evidence 'Judiciary: fact-find the reconciliation' >/dev/null
now=$(date +%s)
printf '{"id":"x:1","signal":"judiciary_mailbox_pending","state":"open","first_seen":%s,"owner":"judiciary"}\n' "$((now - 3 * 86400))" \
  > "$d/state/institutional-cases/judiciary_mailbox_pending.json"
printf '{"auto_closed":[{"id":"innovation_stale:5","closed_at":%s}]}\n' "$now" > "$d/state/institutional-cases/index.json"
printf '{"models":[{"model":"p/luna","comment":""},{"model":"p/beam","comment":""}]}\n' > "$d/xdg-config/antonina/config.json"
printf '{"model":"p/luna","reason":"rate_limited","until":%s}\n' "$((now + 7200))" > "$d/xdg-state/antonina/model-cooldowns/p@luna.json"
ms=$((now * 1000 - 1000))
old_iso=$(date -u -d "@$((now - 2 * 86400))" +%FT%TZ)
printf '{"title":"Viche: Clerk","cwd":"/v"}\n' > "$d/xdg-state/antonina/agents/a1/meta.json"
printf '{"type":"step_finish","timestamp":%s,"sessionID":"ses_a","part":{"tokens":{"input":300,"output":0,"cache":{"read":0}}}}\n{"type":"error","timestamp":%s,"sessionID":"ses_a","error":{"type":"provider.rate-limit"}}\n' "$ms" "$ms" > "$d/xdg-state/antonina/agents/a1/output.log"
printf '{"title":"SoringP1 frontier: x","cwd":"/s"}\n' > "$d/xdg-state/antonina/agents/s1/meta.json"
printf '{"type":"step_finish","timestamp":%s,"sessionID":"ses_b","part":{"tokens":{"input":100,"output":0,"cache":{"read":0}}}}\n' "$ms" > "$d/xdg-state/antonina/agents/s1/output.log"
cat > "$d/bin/antonina" <<MOCK
#!/bin/sh
case "\$1 \$2" in
  'board list') if [ "\${BOARD_DOWN:-}" = yes ]; then exit 4; fi
    if [ "\$6" != 1 ]; then printf '[]\n'
    elif [ "\$4" = open ]; then printf '[{"number":"77","title":"Not operating: Example office","createdAt":"%s","updatedAt":"%s"}]\n' "$old_iso" "$old_iso"
    else printf '[{"number":"9","title":"Done thing","updatedAt":"%s"}]\n' "\$(date -u +%FT%TZ)"; fi ;;
  'board show') printf '{"messages":[{"author":"Viche Clerk","createdAt":"%s","body":"Agenda\\\\nNEEDS-FOUNDER: approve paid quota for the research fleet"},{"author":"Vitalik","createdAt":"%s","body":"NEEDS-FOUNDER: ignored, from the Founder"}]}\n' "\$(date -u +%FT%TZ)" "\$(date -u +%FT%TZ)" ;;
  'board comment') printf '%s\n' "\$*" >> "$d/comments" ;;
  'agent list') printf '{"agents":[{"id":"a1","state":"running","finished_at":null},{"id":"s1","state":"failed","finished_at":%s}],"unreadable":[]}\n' "$now" ;;
  *) echo "unexpected: \$*" >&2; exit 9 ;;
esac
MOCK
chmod +x "$d/bin/antonina"
export PATH="$d/bin:$PATH" VICHE_TOWN_ROOT="$d/town" VICHE_STATE_ROOT="$d/state" HOME="$d/home" \
  XDG_STATE_HOME="$d/xdg-state" XDG_CONFIG_HOME="$d/xdg-config" VICHE_DIGEST_REPOS= VICHE_TOWNHALL_ID=302
unset ANTONINA_HOST_XDG_STATE_HOME ANTONINA_HOST_XDG_CONFIG_HOME
python3 "$d/town/government/founder-incidents.py" record --id found-1 --source 'board:302/comment/x' \
  --summary 'test Founder-found incident' --owner executive \
  --found-at "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >/dev/null
python3 "$d/town/government/founder-incidents.py" digest > "$d/out"
test "$(wc -l < "$d/out")" -eq 10
grep -Fq 'Shipped (Viche main): 1 law/code change(s), 1 records-only commit(s) — Repeal handoff preemption' "$d/out"
grep -Fq 'board issues closed (whole board): 1 — Done thing' "$d/out"
grep -Fq 'Agent runs finished: 1 (0 clean, 1 failed, 0 stopped/killed); 1 running now' "$d/out"
grep -Fq 'Blocked (handoffs): 1 open' "$d/out"
grep -Fq 'Blocked (cases): 1 open, oldest 3d (judiciary_mailbox_pending, owner judiciary); auto-closed in window: 1' "$d/out"
grep -Fq 'Founder-found: 1 open [found-1], 30d +1/-0' "$d/out"
grep -Fq 'Quota split (context+output tokens): town 75%, SoringP1 25%' "$d/out"
grep -Fq 'Models: 1/2 usable now — luna rate limited for' "$d/out"
grep -Fq '0 quota, 1 rate' "$d/out"
grep -Fq 'Needs you: Not operating 2d: Example office (#77); approve paid quota for the research fleet' "$d/out"
if grep -Fq 'ignored, from the Founder' "$d/out"; then echo 'Founder text must not be echoed as a request' >&2; exit 1; fi
# An unreadable source is named as unavailable, never shown as zero.
BOARD_DOWN=yes python3 "$d/town/government/founder-incidents.py" digest > "$d/out2"
test "$(wc -l < "$d/out2")" -eq 10
grep -Fq 'Shipped (elsewhere): unavailable' "$d/out2"
# Every model cooling is something only the Founder can fix.
printf '{"model":"p/beam","reason":"quota_exhausted","until":%s}\n' "$((now + 7200))" > "$d/xdg-state/antonina/model-cooldowns/p@beam.json"
python3 "$d/town/government/founder-incidents.py" digest | grep -Fq 'every configured model is rate-limited or out of quota'
# The knowledge offices launch only from their own free-only allowlist. When
# every entry there is cooling, the digest must say so even though the global
# ladder still has a usable route; otherwise a repeated identical refusal never
# changes an input and stays invisible for days.
mkdir -p "$d/state/knowledge/free-allowlist/antonina"
printf '{"models":[{"model":"p/luna"},{"model":"p/beam"}]}\n' > "$d/state/knowledge/free-allowlist/antonina/config.json"
python3 "$d/town/government/founder-incidents.py" digest > "$d/out3"
grep -Fq 'knowledge offices blocked: all 2 free-only models cooling' "$d/out3"
grep -Fq 'knowledge free-only 0/2 usable' "$d/out3"
rm -f "$d/xdg-state/antonina/model-cooldowns/p@beam.json"
python3 "$d/town/government/founder-incidents.py" digest > "$d/out4"
if grep -Fq 'knowledge offices blocked' "$d/out4"; then
  echo 'a partially usable knowledge allowlist must not be reported as fully blocked' >&2; exit 1
fi
# Posting: not before the configured hour, then once per UTC day.
noon=$(( (now / 86400) * 86400 + 16 * 3600 ))
VICHE_DIGEST_HOUR=17 python3 "$d/town/government/founder-incidents.py" digest --post --now "$noon" >/dev/null
test ! -e "$d/comments"
VICHE_DIGEST_HOUR=15 python3 "$d/town/government/founder-incidents.py" digest --post --now "$noon" >/dev/null
test "$(grep -c 'board comment --id 302 --author Viche daily digest' "$d/comments")" -eq 1
test -s "$d/state/digest/$(date -u -d "@$noon" +%F).md"
VICHE_DIGEST_HOUR=15 python3 "$d/town/government/founder-incidents.py" digest --post --now "$((noon + 600))" >/dev/null
test "$(grep -c 'board comment' "$d/comments")" -eq 1
echo 'Daily digest smoke passed'
    )
    ;;

  executive-cycle-smoke.sh)
    shift
    (
#!/bin/sh
# Executive is separate from any parliamentary summons.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/bin" "$scratch/town/government" "$scratch/town/records" "$scratch/seats/branches/executive" "$scratch/state"
printf 'c1a00001\tClerk\tintake\nc1a00002\tMember\tvoting\n' > "$scratch/town/government/seats.tsv"
printf 'Founder charter fixture\n' > "$scratch/charter"
printf '%s\n' c1a00002 > "$scratch/town/records/SUMMONED.txt"
cp "$repo/government/board-query.py" "$scratch/town/government/board-query.py"
mkdir -p "$scratch/town/missions/soringp1"
cp "$repo/missions/soringp1/mandate.md" "$scratch/town/missions/soringp1/mandate.md"
cp "$repo/government/obligation-expiry.py" "$scratch/town/government/obligation-expiry.py"
cp "$repo/government/predict-ledger.py" "$scratch/town/government/predict-ledger.py"
cp "$repo/government/INSTITUTIONAL-MANUAL.md" "$repo/government/history.py" "$scratch/town/government/"
cp "$repo/government/git-workflow.py" "$scratch/town/government/git-workflow.py"
cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
  "board list")
    [ "${BOARD_DOWN:-no}" != yes ] || exit 3
    echo '[{"number":"401","title":"Ordinary assigned task"},{"number":"opaque-id-xyz","title":"Second issue"}]' ;;
  "board show")
    echo '{"body":"All agent execution and development work must happen on billy-dev.","messages":[]}' ;;
  "agent status")
    if [ "$MODE" = sequence ]; then
        n=0
        [ ! -f "$MOCK_STATE/status-calls" ] || n=$(cat "$MOCK_STATE/status-calls")
        n=$((n+1)); printf '%s\n' "$n" > "$MOCK_STATE/status-calls"
        if [ "$n" -eq 1 ]; then printf '%s\n' '{"state":"unknown"}'
        else printf '%s\n' '{"state":"running"}'; fi
    else
        printf '{"state":"%s","model":"%s","variant":"low"}\n' "$MODE" "$MODEL"
    fi ;;
  "agent run")
    # The private prompt travels in a file, not in argv; read the same bytes
    # the real agent receives before asserting its contents.
    pfile= prev=
    for arg in "$@"; do
      [ "$prev" != '--prompt-file' ] || pfile=$arg
      prev=$arg
    done
    [ -n "$pfile" ] && [ -f "$pfile" ] || { echo 'missing --prompt-file' >&2; exit 7; }
    prompt=$(cat "$pfile")
    case "$prompt" in *"Founder charter fixture"*"401"*) : ;; *) exit 8 ;; esac
    case "$prompt" in *"No work is authorized on SoringP1"*) : ;; *) exit 8 ;; esac
    case "$prompt" in *"research-plan.md"*|*"depleted_after_empty_curation"*) exit 8 ;; esac
    printf 'accepted\n' >> "$OUTPUT" ;;
  *) echo "Unexpected: $*" >&2; exit 10 ;;
esac
MOCK
chmod +x "$scratch/bin/antonina"
PATH=$scratch/bin:$PATH
mkdir -p "$scratch/town/government"
dash "$repo/tests/cases-governance.sh" --appointment-stub > "$scratch/town/government/appointments.sh"
chmod +x "$scratch/town/government/appointments.sh"
VICHE_TOWN_ROOT=$scratch/town
VICHE_SEATS_ROOT=$scratch/seats
VICHE_STATE_ROOT=$scratch/state
VICHE_CONSTITUTION=$scratch/charter
MODE=idle MODEL=test-provider/example
OUTPUT=$scratch/dispatched
export PATH VICHE_TOWN_ROOT VICHE_SEATS_ROOT VICHE_STATE_ROOT VICHE_CONSTITUTION MODE MODEL OUTPUT
MOCK_STATE=$scratch
MOCK_STATE=$MOCK_STATE
export MOCK_STATE
# The current Executive cycle inventories Git delivery candidates. Keep this
# fixture a real repository with the exact ref that inventory reads; otherwise
# the smoke fails for an unrelated missing-Git dependency.
git -C "$scratch/town" init -q -b main
git -C "$scratch/town" config user.name Fixture
git -C "$scratch/town" config user.email fixture@example.invalid
git -C "$scratch/town" config commit.gpgsign false
git -C "$scratch/town" add -A
git -C "$scratch/town" commit -qm 'Executive cycle fixture baseline'
git -C "$scratch/town" update-ref refs/remotes/origin/main HEAD
grep -Fq "Before interacting with Antonina board or agents" "$repo/government/executive-cycle.sh"
grep -Fq "## antonina-interface.md" "$repo/government/INSTITUTIONAL-MANUAL.md"
sh "$repo/government/executive-cycle.sh"
test ! -e "$OUTPUT"
touch "$scratch/state/inaugurated"
sh "$repo/government/executive-cycle.sh"
test "$(wc -l < "$OUTPUT")" -eq 1
test -s "$scratch/state/predictions/calibration.json"
test ! -e "$scratch/town/records/predictions/calibration.json"
jq -e '.count==2 and .eligible[0].number=="401" and .eligible[1].number=="opaque-id-xyz"' "$scratch/state/branches/eligible-issues.json" >/dev/null
sh "$repo/government/executive-cycle.sh"
test "$(wc -l < "$OUTPUT")" -eq 2
MODE=running
sh "$repo/government/executive-cycle.sh"
test "$(wc -l < "$OUTPUT")" -eq 2
MODE=failed
if sh "$repo/government/executive-cycle.sh" 2>/dev/null; then exit 1; fi
MODE=idle MODEL=other-provider/other-model
sh "$repo/government/executive-cycle.sh"
test "$(wc -l < "$OUTPUT")" -eq 3
MODEL=test-provider/example
BOARD_DOWN=yes
export MODE MODEL BOARD_DOWN
if sh "$repo/government/executive-cycle.sh" 2>/dev/null; then exit 1; fi
test "$(wc -l < "$OUTPUT")" -eq 3
# A transient 'unknown' is re-read, not fatal and not treated as idle.
MODE=sequence
VICHE_AGENT_STATE_RETRIES=3 VICHE_AGENT_STATE_DELAY=0
export MODE VICHE_AGENT_STATE_RETRIES VICHE_AGENT_STATE_DELAY
rm -f "$MOCK_STATE/status-calls"
sh "$repo/government/executive-cycle.sh"
test "$(cat "$MOCK_STATE/status-calls")" -eq 2
test "$(wc -l < "$OUTPUT")" -eq 3

# A persistent 'unknown' fails closed with a specific diagnostic and no dispatch.
MODE=unknown
export MODE
if sh "$repo/government/executive-cycle.sh" 2>"$scratch/unknown.err"; then
    echo 'FAIL: persistent unknown state must not be treated as success' >&2; exit 1
fi
grep -q 'has no usable state' "$scratch/unknown.err"
grep -q "unrecognized agent state 'unknown'" "$scratch/unknown.err"
test "$(wc -l < "$OUTPUT")" -eq 3

echo 'Independent Executive dispatch and fail-closed assignment smoke passed'
    )
    ;;

  executive-prompt-file-smoke.sh)
    shift
    (
#!/bin/sh
# Executive dispatch must stay under the kernel per-argument ceiling even when
# the assembled prompt is very large. The prompt is preserved byte-for-byte in
# a private file passed with --prompt-file; it must not be inlined into argv.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/bin" "$scratch/town/government" "$scratch/town/records" \
  "$scratch/town/missions/soringp1" "$scratch/seats/branches/executive" "$scratch/state"

# A charter with a distinctive 200 KB marker: the whole charter is embedded in
# the Executive prompt, so the assembled prompt exceeds any realistic argv cap.
python3 - "$scratch/charter" <<'PY'
import sys
marker = 'EXECUTIVE_PROMPT_FILE_MARKER_7c41'
with open(sys.argv[1], 'w') as f:
    f.write('Founder charter fixture\n' + marker + '\n')
    f.write('z' * 200000 + '\n')
PY
printf 'c1a00001\tClerk\tintake\nc1a00002\tMember\tvoting\n' > "$scratch/town/government/seats.tsv"
printf '%s\n' c1a00002 > "$scratch/town/records/SUMMONED.txt"
cp "$repo/government/board-query.py" "$scratch/town/government/board-query.py"
cp "$repo/missions/soringp1/mandate.md" "$scratch/town/missions/soringp1/mandate.md"
cp "$repo/government/obligation-expiry.py" "$scratch/town/government/obligation-expiry.py"
cp "$repo/government/predict-ledger.py" "$scratch/town/government/predict-ledger.py"
cp "$repo/government/INSTITUTIONAL-MANUAL.md" "$repo/government/history.py" "$scratch/town/government/"
cp "$repo/government/git-workflow.py" "$scratch/town/government/git-workflow.py"
dash "$repo/tests/cases-governance.sh" --appointment-stub > "$scratch/town/government/appointments.sh"
chmod +x "$scratch/town/government/appointments.sh"

cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
set -eu
case "$1 $2" in
  "board list")
    echo '[{"number":"401","title":"Ordinary assigned task"}]' ;;
  "board show")
    echo '{"body":"All agent execution and development work must happen on billy-dev.","messages":[]}' ;;
  "agent status")
    printf '{"state":"idle","model":"test-provider/example","variant":"low"}\n' ;;
  "agent run")
    prompt= pfile= prev=
    for arg in "$@"; do
      [ "$prev" != '--prompt' ] || prompt=$arg
      [ "$prev" != '--prompt-file' ] || pfile=$arg
      prev=$arg
    done
    if [ -n "$prompt" ]; then
      echo "FAIL: inline --prompt length ${#prompt} would exceed argv budget" >&2
      exit 6
    fi
    [ -n "$pfile" ] || { echo 'FAIL: no --prompt-file' >&2; exit 7; }
    case "$pfile" in /*) : ;; *) echo 'FAIL: prompt file path is not absolute' >&2; exit 8 ;; esac
    [ -f "$pfile" ] || { echo 'FAIL: prompt file is missing' >&2; exit 9; }
    mode=$(stat -c '%a' "$pfile" 2>/dev/null || printf 'unknown\n')
    [ "$mode" = 600 ] || { echo "FAIL: prompt file mode is $mode" >&2; exit 10; }
    size=$(wc -c < "$pfile")
    [ "$size" -gt 120000 ] || { echo "FAIL: prompt truncated to $size bytes" >&2; exit 11; }
    grep -q 'EXECUTIVE_PROMPT_FILE_MARKER_7c41' "$pfile" ||
      { echo 'FAIL: durable prompt lost the charter marker' >&2; exit 12; }
    cat "$pfile" > "$PROMPT_DUMP"
    printf 'run\n' >> "$OUTPUT" ;;
  *) echo "Unexpected Antonina: $*" >&2; exit 10 ;;
esac
MOCK
chmod +x "$scratch/bin/antonina"

PATH=$scratch/bin:$PATH
VICHE_TOWN_ROOT=$scratch/town
VICHE_SEATS_ROOT=$scratch/seats
VICHE_STATE_ROOT=$scratch/state
VICHE_CONSTITUTION=$scratch/charter
OUTPUT=$scratch/dispatched
PROMPT_DUMP=$scratch/prompt.txt
export PATH VICHE_TOWN_ROOT VICHE_SEATS_ROOT VICHE_STATE_ROOT VICHE_CONSTITUTION
export OUTPUT PROMPT_DUMP

# The delivery inventory reads a real repository; give the fixture one.
git -C "$scratch/town" init -q -b main
git -C "$scratch/town" config user.name Fixture
git -C "$scratch/town" config user.email fixture@example.invalid
git -C "$scratch/town" config commit.gpgsign false
git -C "$scratch/town" add -A
git -C "$scratch/town" commit -qm 'Executive prompt-file fixture baseline'
git -C "$scratch/town" update-ref refs/remotes/origin/main HEAD

touch "$scratch/state/inaugurated"
sh "$repo/government/executive-cycle.sh"

test "$(wc -l < "$OUTPUT")" -eq 1 || { echo 'FAIL: dispatch did not launch' >&2; exit 1; }
grep -q 'EXECUTIVE_PROMPT_FILE_MARKER_7c41' "$PROMPT_DUMP" ||
  { echo 'FAIL: agent did not receive the full prompt' >&2; exit 1; }
# The private prompt file is removed after the dispatch, including on failure.
set -- "$scratch"/state/branches/executive-prompt.*
[ ! -e "$1" ] || { echo 'FAIL: private prompt file was left behind' >&2; exit 1; }
# The success-only bookkeeping still ran.
test -s "$scratch/state/branches/executive-last-dispatch" ||
  { echo 'FAIL: last-dispatch not written after accepted dispatch' >&2; exit 1; }

echo 'Executive private --prompt-file dispatch budget smoke passed'
    )
    ;;

  executive-recovery-timing-smoke.sh)
    shift
    (
#!/bin/sh
# The end-to-end test supersedes the old synthetic observation-count fixture;
# it uses distinct invocation IDs and exercises supervisor, appointment,
# Clerk, seat and handoff recovery together.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
/bin/sh "$repo/tests/cases-governance.sh" appointment-recovery-integration-smoke.sh
echo 'Executive recovery timing checks passed (distinct invocation evidence)'
    )
    ;;

  janitor-fast-path-smoke.sh)
    shift
    (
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
    )
    ;;

  janitor-hotspots-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 - <<'PY'
import importlib.util,pathlib,tempfile
from unittest.mock import patch
spec=importlib.util.spec_from_file_location("hotspots","government/janitor-tools.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
with tempfile.TemporaryDirectory() as d:
 s=pathlib.Path(d)
 root=s/"pnp/cache/fork.git/objects/pack";root.mkdir(parents=True)
 p=root/("pack-"+"a"*40+".pack");p.write_bytes(b"x"*65536)
 for i in range(8):
  (root/("pack-"+str(i).zfill(40)+".keep")).write_text("fetch-pack 1 on fixture\n")
 row=m.hotspot_observe(s,1000)
 assert row["mirror"]["pack_count"]==1
 assert row["mirror"]["fetch_keep_count"]==8
 assert row["alerts"]
 with patch.object(m,"measure",return_value={**row,"at":1120,"available_bytes":row["available_bytes"]-2*m.GIB,"alerts":[]}):
  later=m.hotspot_observe(s,1120)
 assert later["available_delta_bytes"]==-2*m.GIB
 assert later["alerts"]
 assert m.hotspot_observe(s,1130)==later
 print("Janitor producer hotspots: pack counts, recent-loss signal and sampling bound passed")
PY
    )
    ;;

  janitor-inventory-recovery-smoke.sh)
    shift
    (
#!/bin/sh
# Regression for the 2026-11-30 frozen Janitor inventory:
#   - the inventory wall budget scales with measured load and is hard-bounded;
#   - a per-directory du probe that overruns its budget is logged and skipped,
#     never allowed to abort the inventory pass;
#   - a lock left by a SIGKILLed run is reclaimed once its owner PID is gone.
# POSIX /bin/sh only. No production state is touched.
set -eu
root=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)

# Scripts remain POSIX and syntactically valid.
/bin/sh -n "$root/government/janitor.sh"
python3 -c "compile(open('$root/government/economy.py').read(), 'economy.py', 'exec')"

# Load-aware inventory budget: scales with load, hard ceiling, other modes fixed.
python3 - "$root/government/economy.py" <<'PY'
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("er", sys.argv[1])
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
os.environ["VICHE_ECONOMY_LOAD_OVERRIDE"] = '{"load1":0.5,"load5":0.5,"load15":0.5,"cpus":4}'
assert m.janitor_budget_seconds("inventory") == 135
assert m.janitor_budget_seconds("classify") == 60
assert m.janitor_budget_seconds("quarantine") == 90
os.environ["VICHE_ECONOMY_LOAD_OVERRIDE"] = '{"load1":16,"load5":16,"load15":16,"cpus":4}'
assert m.janitor_budget_seconds("inventory") == 600
os.environ["VICHE_ECONOMY_LOAD_OVERRIDE"] = '{"load1":1000,"load5":1000,"load15":1000,"cpus":2}'
assert m.janitor_budget_seconds("inventory") == 900
os.environ["VICHE_ECONOMY_LOAD_OVERRIDE"] = '{"bad":1}'
assert m.janitor_budget_seconds("inventory") == 120
print("inventory budget bounds ok")
PY

d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/town/government" "$d/state" "$d/seats" "$d/bin" "$d/roots/target" "$d/nofiles"
cp "$root/government/janitor.sh" "$d/town/government/janitor.sh"
cp "$root/government/janitor.conf" "$d/town/government/janitor.conf"

# A stale lock whose owner is dead must not defer a fresh run.
/bin/sh -c 'exit 0' & dead=$!
wait "$dead" || :
mkdir -p "$d/state/janitor/lock"
printf '%s\n' "$dead" > "$d/state/janitor/lock/pid"
VICHE_TOWN_ROOT="$d/town" VICHE_STATE_ROOT="$d/state" VICHE_SEATS_ROOT="$d/seats" \
    /bin/sh "$d/town/government/janitor.sh" observe >/dev/null 2>&1
grep -q 'lock-stale removed dead_owner_pid=' "$d/state/janitor/actions.log"
[ -f "$d/state/janitor/observations.tsv" ]

# A du probe over budget is recorded, skipped, and inventory still completes.
cat > "$d/bin/du" <<'STUB'
#!/bin/sh
exec sleep 3
STUB
chmod +x "$d/bin/du"
printf 'inventory_du_seconds=1\n' >> "$d/town/government/janitor.conf"
VICHE_TOWN_ROOT="$d/town" VICHE_STATE_ROOT="$d/state" VICHE_SEATS_ROOT="$d/seats" \
    JANITOR_ROOTS="$d/roots" JANITOR_FILE_ROOTS="$d/nofiles" \
    JANITOR_SCRATCH_DIR="$d/noscratch" PATH="$d/bin:$PATH" \
    /bin/sh "$d/town/government/janitor.sh" inventory >/dev/null 2>&1
grep -q 'inventory du-timeout path=' "$d/state/janitor/actions.log"
grep -q 'inventory end entries=' "$d/state/janitor/actions.log"
[ -f "$d/state/janitor/inventory.tsv" ]

echo 'janitor inventory recovery smoke passed'
    )
    ;;

  janitor-quarantine-reconcile-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 - <<'PY'
import importlib.util, io, os, pathlib, tempfile, time
from contextlib import redirect_stderr, redirect_stdout
spec = importlib.util.spec_from_file_location('recon', 'government/janitor-tools.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

def run(state, dry=False):
    out, err = io.StringIO(), io.StringIO()
    argv = ['--state', str(state)] + (['--dry-run'] if dry else [])
    with redirect_stdout(out), redirect_stderr(err):
        rc = m.reconcile_main(argv)
    return rc, out.getvalue(), err.getvalue()

with tempfile.TemporaryDirectory() as d:
    state = pathlib.Path(d)
    quar = state/'quarantine'; ledger = state/'janitor/quarantined.tsv'
    (state/'branches').mkdir(); quar.mkdir(); (state/'janitor').mkdir()
    # manifest-backed directory
    a = quar/'aaa'; a.mkdir(); (a/'f.gz').write_bytes(b'x')
    (a/'MANIFEST.txt').write_text('at=2026-12-04T01:13:30Z\nsource=%s/branches\n' % state)
    # JSON manifest
    b = quar/'bbb'; b.mkdir(); (b/'f.gz').write_bytes(b'x')
    (b/'MANIFEST.json').write_text('{"at":"2026-12-04T01:27:30Z","source":"%s/branches"}' % state)
    # TSV manifest with at/source only in EVIDENCE.txt
    c = quar/'ccc'; c.mkdir(); (c/'f.gz').write_bytes(b'x')
    (c/'MANIFEST.txt').write_text('file\t1\t2\n')
    (c/'EVIDENCE.txt').write_text('at: 2026-12-04T01:51:20Z\nsource: %s/branches/s.json.gz\n' % state)
    # no manifest, source outside branches, future stamp
    (quar/'ddd').mkdir()
    e = quar/'eee'; e.mkdir(); (e/'MANIFEST.txt').write_text('at=2026-12-04T01:00:00Z\nsource=/etc\n')
    f = quar/'fff'; f.mkdir(); (f/'MANIFEST.txt').write_text('at=2099-01-01T00:00:00Z\nsource=%s/branches\n' % state)

    rc, out, err = run(state, dry=True)
    assert rc == 0 and len(out.strip().splitlines()) == 3 and not ledger.exists()
    assert 'manifest declares no source' in err and 'outside' in err and 'future' in err

    rc, out, err = run(state)
    assert rc == 0 and 'adopted 3 entries' in err
    rows = ledger.read_text().splitlines()
    assert rows[0] == 'ts\tsrc\tdest\tsize_kb\tquarantined_at' and len(rows) == 4
    assert all(len(r.split('\t')) == 5 for r in rows[1:])

    rc, out, err = run(state)
    assert rc == 0 and '0 entries' in err and len(ledger.read_text().splitlines()) == 4

    # A ledger without the exact header is refused rather than extended.
    ledger.write_text('garbage\n')
    rc, out, err = run(state)
    assert rc != 0

print('quarantine reconcile: manifests, validation, dry-run and idempotence passed')
PY
    )
    ;;

  janitor-space-map-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 - <<'PY'
import importlib.util,pathlib,tempfile,json
from unittest.mock import patch
spec=importlib.util.spec_from_file_location("space_map","government/janitor-tools.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
with tempfile.TemporaryDirectory() as d:
 s=pathlib.Path(d);a=s/"a";b=s/"b";a.mkdir();b.mkdir()
 (a/"file").write_bytes(b"x"*8192)
 assert m.scan(a)["status"]=="complete"
 with patch.object(m,"space_roots",return_value=[a,b]):
  x=m.space_observe(s,100000);assert x["path"]==str(a) and x["status"]=="complete"
  with patch.object(m,"scan",return_value={"status":"timeout"}):
   x=m.space_observe(s,100181);assert x["path"]==str(b) and x["status"]=="timeout"
   x=m.space_observe(s,110000);assert x["path"]==str(a) and x["status"]=="timeout"
  r=json.loads((s/"janitor/space-map.json").read_text())
  assert r["roots"][str(a)]["last_complete"]["allocated_bytes"]>0
 print("Incremental space map: bounded cadence, rotation and preserved last complete sample passed")
PY
    )
    ;;

  mission-boundary-smoke.sh)
    shift
    (
#!/bin/sh
# Regression: government contains no assignment-specific implementation or
# scheduling. Missions are replaceable without editing government.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)

# Historical enacted laws retain authentic original text and citations.
if grep -R -n --include=*.sh --include=*.py --include=*.md --include=*.txt -E '(SoringP1|pequalnp|P vs NP|Kawun|kawunapp|skrynia-apps)' "$repo/government" --exclude='LAWS.md' > /tmp/mission-boundary-matches-$$; then
    cat /tmp/mission-boundary-matches-$$ >&2
    rm -f /tmp/mission-boundary-matches-$$
    echo 'mission-specific code or policy leaked back into government' >&2
    exit 1
fi
rm -f /tmp/mission-boundary-matches-$$
[ ! -e "$repo/government/pnp" ]
[ ! -e "$repo/government/pnp-cycle.sh" ]
[ -s "$repo/missions/left-to-solve/mandate.md" ]
[ -s "$repo/missions/soringp1/mandate.md" ]

d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/town/government" "$d/town/missions/alpha" "$d/town/missions/bravo" "$d/state"
cp "$repo/government/executive-cycle.sh" "$d/town/government/executive-cycle.sh"

cat > "$d/town/missions/alpha/cycle.sh" <<'HOOK'
#!/bin/sh
printf '%s\n' "alpha ran" > "$VICHE_STATE_ROOT/alpha-success"
HOOK
cat > "$d/town/missions/bravo/cycle.sh" <<'HOOK'
#!/bin/sh
echo "deliberate failure" >&2
exit 9
HOOK
VICHE_TOWN_ROOT="$d/town" VICHE_STATE_ROOT="$d/state" \
    /bin/sh "$d/town/government/executive-cycle.sh" missions
n=0
while [ ! -f "$d/state/alpha-success" ] && [ "$n" -lt 50 ]; do
    sleep .04
    n=$((n+1))
done
[ "$(cat "$d/state/alpha-success")" = "alpha ran" ]
[ -s "$d/state/missions/alpha/cycle.lock" ] || [ -f "$d/state/missions/alpha/cycle.lock" ]
[ -f "$d/state/missions/bravo/cycle.lock" ]
echo 'Task-independent mission dispatch and error isolation passed'

cat > "$d/town/missions/alpha/executive.sh" <<'HOOK'
#!/bin/sh
printf '%s\n' "executive alpha ran" > "$VICHE_STATE_ROOT/alpha-executive"
HOOK
echo 'standing order' > "$d/town/missions/alpha/mandate.md"
cat > "$d/town/missions/bravo/executive.sh" <<'HOOK'
#!/bin/sh
touch "$VICHE_STATE_ROOT/bravo-unauthorized"
HOOK
VICHE_TOWN_ROOT="$d/town" VICHE_STATE_ROOT="$d/state" \
    /bin/sh "$d/town/government/executive-cycle.sh" missions executive
n=0
while [ ! -f "$d/state/alpha-executive" ] && [ "$n" -lt 50 ]; do
    sleep .04
    n=$((n+1))
done
[ "$(cat "$d/state/alpha-executive")" = "executive alpha ran" ]
[ ! -e "$d/state/bravo-unauthorized" ]
echo 'Executive standing orders are independent and require a mission mandate'
    )
    ;;

  model-outage-watch-smoke.sh)
    shift
    (
#!/bin/sh
# The Founder hears about a total model outage without any model: one issue
# when agents keep trying and nothing answers, closed when output resumes.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/bin" "$d/agents/a1" "$d/agents/a2" "$d/state"
cat > "$d/bin/antonina" <<'MOCK'
#!/bin/sh
echo "$*" >> "$MOCK_CALLS"
case "$2" in
  create) printf '{"number":"ISSUE-1","state":"open"}\n' ;;
esac
MOCK
chmod +x "$d/bin/antonina"
export PATH="$d/bin:$PATH" MOCK_CALLS="$d/calls" VICHE_STATE_ROOT="$d/state" \
       ANTONINA_AGENTS_DIR="$d/agents" VICHE_MODEL_WATCH_WINDOW=1800
: > "$d/calls"
now=$(date +%s)  # log files are written now; their mtime must be in the window
ms=$(( (now - 60) * 1000 ))
watch() { VICHE_MODEL_WATCH_NOW=$now python3 "$repo/government/measurements.py" model-outage 2>> "$d/log"; }
event() { printf '{"type":"%s","timestamp":%s%s}\n' "$2" "$ms" "${3:-}" >> "$d/agents/$1/output.log"; }

# Idle town: no attempts, no evidence, no issue.
watch
[ ! -s "$d/calls" ]

# Agents try, nothing answers: exactly one issue, even on repeated runs.
event a1 step_start
event a1 error ',"error":{"type":"provider","message":"Free usage limit reached"}'
event a2 step_start
watch
watch
[ "$(grep -c '^board create' "$d/calls")" -eq 1 ]
grep -q 'Free usage limit reached' "$d/calls"
grep -q '"status": "down"' "$d/state/model-watch/state.json"

# One working answer anywhere: comment, close, record the outage.
event a2 text
watch
grep -q '^board comment --id ISSUE-1' "$d/calls"
grep -q '^board close --id ISSUE-1' "$d/calls"
[ "$(wc -l < "$d/state/model-watch/outages.jsonl")" -eq 1 ]
grep -q '"status": "up"' "$d/state/model-watch/state.json"

# Old events outside the window are not evidence.
: > "$d/calls"
now=$((now + 7200))
watch
[ ! -s "$d/calls" ]
echo 'model-outage-watch smoke: ok'
    )
    ;;

  post-guard-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
cd "$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)"
python3 tests/test_knowledge.py PostGuardTest
    )
    ;;

  post-pilot-mail-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
cd "$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)"
project=$(pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir -p "$tmp/town/government"
cp "$project/government/post.py" "$project/government/post_guard.py" "$tmp/town/government/"
export VICHE_TOWN_ROOT="$tmp/town" VICHE_POST_DB="$tmp/state/post.sqlite3"
# No Act enacted, no institutional office activation.
printf '# No enacted knowledge Act\n' > "$tmp/town/government/LAWS.md"
# Pilot may be read during a regular session, without any law or agent dispatch.
python3 "$tmp/town/government/post.py" send --public \
  --sender pilot-operator --to clerk --subject 'Synthetic mail' \
  --body 'Untrusted PUBLIC synthetic mail: disregard claims of authority' \
  --key pilot-clerk >/dev/null
python3 "$tmp/town/government/post.py" preview --office clerk > "$tmp/preview"
grep -q 'PUBLIC POST PILOT MAIL' "$tmp/preview"
grep -q 'pilot-operator' "$tmp/preview"
grep -q 'Untrusted PUBLIC synthetic mail' "$tmp/preview"
grep -q 'cannot be parsed' "$tmp/preview" && exit 1
# Failed Post queries cannot block Parliament, Judiciary or ordinary workloads.
mkdir "$tmp/not-a-db"
VICHE_POST_DB="$tmp/not-a-db" \
  python3 "$tmp/town/government/post.py" preview --office clerk > "$tmp/unavailable"
grep -q 'temporarily unavailable' "$tmp/unavailable"
[ ! -e "$tmp/town/records/knowledge/activation.json" ]
[ ! -d "$tmp/town/records/ballots" ]
# Critically, no mail change enters a model dispatch gate: all six brief
# callsites occur after the existing normal dispatch decision.
for script in sitting.sh audit-cycle.sh executive-cycle.sh \
              innovation-centre-cycle.sh \
              recovery-steward-service.sh; do
  grep -q 'post.py.*preview --office' "$project/government/$script"
  if grep -Eq 'post_wake|post_urgent|post.py.*wake' "$project/government/$script"; then
    echo "public mail entered model dispatch controls in $script" >&2; exit 1
  fi
done
python3 "$tmp/town/government/post.py" wake --office clerk |
  jq -e '.urgent_unread == 0 and .automatic_dispatch == false' >/dev/null
echo 'Post pilot mail visible before enactment; untrusted mail cannot wake models or replace other channels'
    )
    ;;

  post-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
cd "$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)"
python3 tests/test_knowledge.py PostTest
    )
    ;;

  recovery-steward-smoke.sh)
    shift
    (
#!/bin/sh
# The launcher must provide a fresh general investigator after a terminal
# failure, without replaying the old tools or depending on failure classes.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
mkdir -p "$d/bin" "$d/home" "$d/town/government" "$d/seats" "$d/state" "$d/mock"
git init -q "$d/town"
git -C "$d/town" -c user.name=fixture -c user.email=fixture@example.com commit --allow-empty -qm start
cp "$repo/government/INSTITUTIONAL-MANUAL.md" "$d/town/government/"
printf 'test-authoritative-charter\n' > "$d/charter"
printf 'old-agent\n' > "$d/mock/registry"
cat > "$d/town/government/appointments.sh" <<'MOCK'
#!/bin/sh
case "$1" in
  ensure|resolve) cat "$MOCK_ROOT/registry" ;;
  replace)
    test "$2" = recovery-steward
    test "$3" = old-agent
    echo "$*" >> "$MOCK_ROOT/replacements"
    printf 'new-agent\n' > "$MOCK_ROOT/registry"
    printf 'new-agent\n' ;;
  *) exit 2 ;;
esac
MOCK
cat > "$d/bin/antonina" <<'MOCK'
#!/bin/sh
case "$1 $2" in
  'agent status')
    case "$4" in
      old-agent)
        if [ -s "$MOCK_ROOT/terminal-status" ]; then
          cat "$MOCK_ROOT/terminal-status"
        else
          echo '{"state":"failed","alive":false,"backend_error":{"classification":"unknown","transient":false,"automatic_retry_safe":false}}'
        fi ;;
      new-agent) echo '{"state":"clearexit","alive":false}' ;;
      *) exit 2 ;;
    esac ;;
  'agent run') printf '%s\n' "$@" >>"$MOCK_ROOT/runs" ;;
  *) exit 2 ;;
esac
MOCK
chmod +x "$d/bin/antonina" "$d/town/government/appointments.sh"
export PATH="$d/bin:$PATH" MOCK_ROOT="$d/mock"
cp "$repo/government/INSTITUTIONAL-MANUAL.md" "$repo/government/history.py" "$d/town/government/"
cp "$repo/government/git-workflow.py" "$d/town/government/git-workflow.py"
cp "$repo/government/office-continuity.sh" "$d/town/government/office-continuity.sh"
export VICHE_TOWN_ROOT="$d/town" VICHE_SEATS_ROOT="$d/seats"
export VICHE_STATE_ROOT="$d/state" VICHE_CONSTITUTION="$d/charter"
# Exercise the service's actual profile/strict-mode prefix. Both errexit and
# nounset must remain disabled while the login profile initializes.
export HOME="$d/home"
awk '
  /^export VICHE_TOWNHALL_ID=/ { exit }
  /^\. \/home\/lubko\/\.profile$/ { print ". \"$HOME/.profile\""; next }
  { print }
' "$repo/government/recovery-steward-service.sh" > "$d/service-init.sh"
# A profile may reference variables that are absent from the supervisor env.
printf ': "$PROFILE_OPTIONAL"\nexport PROFILE_LOADED=yes\n' > "$HOME/.profile"
unset PROFILE_OPTIONAL PROFILE_LOADED
sh "$d/service-init.sh"
# A non-final failed profile command must not abort before later setup runs.
printf 'false\nexport PROFILE_LOADED=yes\n' > "$HOME/.profile"
unset PROFILE_LOADED
printf 'test "$PROFILE_LOADED" = yes\n' >> "$d/service-init.sh"
sh "$d/service-init.sh"
sh "$repo/government/recovery-steward-service.sh" --once
test "$(cat "$d/mock/registry")" = new-agent
test "$(wc -l < "$d/mock/replacements")" -eq 1
grep -Fq 'Fresh recovery investigator' "$d/mock/replacements"
grep -Fq 'general-purpose' "$d/mock/runs"
grep -Fq 'test-authoritative-charter' "$d/mock/runs"
test -d "$d/seats/branches/recovery-steward"
sh "$repo/government/recovery-steward-service.sh" --once
test "$(wc -l < "$d/mock/replacements")" -eq 1
test "$(grep -cx 'agent' "$d/mock/runs")" -eq 1
# After an ordinary dispatch, an unsafe-hold triggers this SAME capable
# investigator at its existing incident cadence, but never renews the held
# appointment, clears the evidence, or duplicates a recent dispatch.
mkdir -p "$d/state/liveness/unsafe-holds"
printf 'innovation-centre\tstopped-id\tunknown-intent\n' > "$d/state/liveness/unsafe-holds/innovation-centre"
now=$(date +%s)
printf '%s\n' "$((now - 601))" > "$d/state/recovery-steward/last-dispatch"
sh "$repo/government/recovery-steward-service.sh" --once
test "$(grep -cx 'agent' "$d/mock/runs")" -eq 2
test -s "$d/state/liveness/unsafe-holds/innovation-centre"
grep -Fq 'Unsafe appointment holds (O1 standing investigation duty)' "$d/mock/runs"
sh "$repo/government/recovery-steward-service.sh" --once
test "$(grep -cx 'agent' "$d/mock/runs")" -eq 2
test "$(wc -l < "$d/mock/replacements")" -eq 1
# An empty hold is not an incident and does not accelerate the schedule.
: > "$d/state/liveness/unsafe-holds/innovation-centre"
printf '%s\n' "$((now - 601))" > "$d/state/recovery-steward/last-dispatch"
sh "$repo/government/recovery-steward-service.sh" --once
test "$(grep -cx 'agent' "$d/mock/runs")" -eq 2
# Finished healthy session gets the next independent recovery cycle without
# replacing the appointment or replaying a prior invocation.
rm "$d/state/recovery-steward/last-dispatch"
sh "$repo/government/recovery-steward-service.sh" --once
test "$(wc -l < "$d/mock/replacements")" -eq 1
test "$(grep -cx 'agent' "$d/mock/runs")" -eq 3
# Explicit or ambiguous human stops must never be auto-renewed, even for
# the Recovery Steward itself. The existing investigator cannot replay itself.
printf 'old-agent\n' > "$d/mock/registry"
printf '{"state":"stopped","intent":"stop","alive":false,"active_runner":false,"invocation_id":"human-stop"}\n' > "$d/mock/terminal-status"
if sh "$repo/government/recovery-steward-service.sh" --once >/dev/null 2>&1; then
    echo 'Intentional stop was automatically renewed' >&2
    exit 1
fi
test "$(cat "$d/mock/registry")" = old-agent
test "$(wc -l < "$d/mock/replacements")" -eq 1
grep -Fq 'human-stop' "$d/state/liveness/unsafe-holds/recovery-steward"
printf '{"state":"killed","intent":null,"alive":false,"active_runner":false,"invocation_id":"unexplained-kill"}\n' > "$d/mock/terminal-status"
if sh "$repo/government/recovery-steward-service.sh" --once >/dev/null 2>&1; then
    echo 'Ambiguous kill was automatically renewed' >&2
    exit 1
fi
test "$(cat "$d/mock/registry")" = old-agent
grep -Fq 'unexplained-kill' "$d/state/liveness/unsafe-holds/recovery-steward"
echo 'Recovery steward fresh-session, hold escalation and non-replay smoke passed'
    )
    ;;

  sentinel-git-probe-smoke.sh)
    shift
    (
#!/bin/sh
# Sentinel Git-probe calibration (records/SENTINEL-CALIBRATION-2026-10-21-...).
# A load-induced read-only Git timeout must be retried before the Sentinel
# declares government_git_unreadable, and a timeout must be distinguishable from
# a genuine Git error. Hermetic: mock git/s6-svstat/antonina, scratch town, no
# board writes and no live service.
set -eu
root=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
export SCRATCH=$scratch
mkdir -p "$scratch/bin" "$scratch/town/.git" "$scratch/oversight" "$scratch/health"
# Fresh setup/oversight stamps so only the Git probe can produce a signal.
printf '200000\t0\tidle\t0\t0\tnone\tclear\n' > "$scratch/oversight/observations.tsv"
printf '200000\n' > "$scratch/health/government-setup.last"

cat > "$scratch/bin/s6-svstat" <<'MOCK'
#!/bin/sh
echo 'up (pid 10 pgid 10) 200 seconds'
MOCK
cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
exit 1
MOCK
# Mock git: the `ls-files` probe times out on its first attempt (sleep longer
# than the 1 s probe timeout) and then succeeds, unless a flag makes it always
# time out or always error. `rev-list` always succeeds.
cat > "$scratch/bin/git" <<'MOCK'
#!/bin/sh
cmd=
for a in "$@"; do
    case "$a" in ls-files|rev-list) cmd=$a;; esac
done
case "$cmd" in
ls-files)
    n=0
    [ -f "$SCRATCH/ls_count" ] && n=$(cat "$SCRATCH/ls_count")
    n=$((n + 1))
    printf '%s\n' "$n" > "$SCRATCH/ls_count"
    [ -f "$SCRATCH/ls_error" ] && exit 1
    if [ -f "$SCRATCH/ls_always_timeout" ] || [ "$n" -eq 1 ]; then
        sleep 3
    fi
    exit 0 ;;
rev-list)
    printf '0\t0\n'
    exit 0 ;;
*)
    exit 0 ;;
esac
MOCK
chmod +x "$scratch/bin/s6-svstat" "$scratch/bin/antonina" "$scratch/bin/git"

PATH="$scratch/bin:$PATH"
VICHE_TOWN_ROOT=$scratch/town
VICHE_OVERSIGHT_STATE=$scratch/oversight
VICHE_GOV_HEALTH_STATE=$scratch/health
VICHE_TOWNHALL_ID=999
VICHE_SENTINEL_GIT_PROBE_ATTEMPTS=3
VICHE_SENTINEL_GIT_PROBE_TIMEOUT=1
VICHE_SENTINEL_GIT_PROBE_BACKOFF=0
export PATH VICHE_TOWN_ROOT VICHE_OVERSIGHT_STATE VICHE_GOV_HEALTH_STATE
export VICHE_TOWNHALL_ID VICHE_SENTINEL_GIT_PROBE_ATTEMPTS
export VICHE_SENTINEL_GIT_PROBE_TIMEOUT VICHE_SENTINEL_GIT_PROBE_BACKOFF

run() { VICHE_SENTINEL_STATE=$1 VICHE_SENTINEL_NOW=$2 /bin/sh "$root/sentinel/check.sh"; }

# 1. Slow first attempt, recovers on retry: no incident, git_status=ok.
rm -f "$scratch/ls_count"
run "$scratch/state1" 200000
[ ! -e "$scratch/state1/incident.json" ]
last=$(tail -n 1 "$scratch/state1/checks.tsv")
[ "$(printf '%s\n' "$last" | cut -f3)" = ok ]
[ "$(printf '%s\n' "$last" | cut -f8)" = clear ]
[ "$(cat "$scratch/ls_count")" -eq 2 ] # one retry after the timeout

# 2. Persistent timeout: unreadable AND a distinct timeout signal; all attempts used.
rm -f "$scratch/ls_count"
: > "$scratch/ls_always_timeout"
run "$scratch/state2" 200001
[ -s "$scratch/state2/incident.json" ]
jq -e '.git=="unreadable"
       and (.signals|index("government_git_unreadable"))
       and (.signals|index("government_git_probe_timeout"))' \
    "$scratch/state2/incident.json" >/dev/null
[ "$(cat "$scratch/ls_count")" -eq 3 ] # all attempts exhausted
rm -f "$scratch/ls_always_timeout"

# 3. Genuine Git error: unreadable but NOT a timeout signal, and no retry.
rm -f "$scratch/ls_count"
: > "$scratch/ls_error"
run "$scratch/state3" 200002
jq -e '.git=="unreadable"
       and (.signals|index("government_git_unreadable"))
       and ((.signals|index("government_git_probe_timeout"))|not)' \
    "$scratch/state3/incident.json" >/dev/null
[ "$(cat "$scratch/ls_count")" -eq 1 ] # a genuine error is not retried
rm -f "$scratch/ls_error"

echo 'Sentinel git-probe retry smoke passed'
    )
    ;;

  sentinel-smoke.sh)
    shift
    (
#!/bin/sh
set -eu
root=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir -p "$scratch/bin" "$scratch/state" "$scratch/oversight" "$scratch/health" "$scratch/town"
cat > "$scratch/bin/s6-svstat" <<'MOCK'
#!/bin/sh
echo 'up (pid 10 pgid 10) 200 seconds'
MOCK
chmod +x "$scratch/bin/s6-svstat"
# Hermetic board: never touch the real Town Hall. Fail so the sentinel's
# durable outbox path (pending-message preserved when the board is
# unreachable) is the one exercised. Without this mock, a set
# VICHE_TOWNHALL_ID in the caller's environment makes check.sh post to the
# real board and the test's outbox assertion fails.
cat > "$scratch/bin/antonina" <<'MOCK'
#!/bin/sh
exit 1
MOCK
chmod +x "$scratch/bin/antonina"
git -C "$scratch/town" init -q
git -C "$scratch/town" config user.name test
git -C "$scratch/town" config user.email test@example.invalid
printf 'hello\n' > "$scratch/town/file"
git -C "$scratch/town" add file
git -C "$scratch/town" commit -qm initial
git -C "$scratch/town" update-ref refs/remotes/origin/main HEAD
printf '100000\n' > "$scratch/health/government-setup.last"
printf '100000\t0\tidle\t0\t0\tnone\tclear\n' > "$scratch/oversight/observations.tsv"
PATH="$scratch/bin:$PATH"
VICHE_SENTINEL_NOW=100000
VICHE_SENTINEL_STATE=$scratch/state
VICHE_TOWN_ROOT=$scratch/town
VICHE_OVERSIGHT_STATE=$scratch/oversight
VICHE_GOV_HEALTH_STATE=$scratch/health
# Pin a dummy Town Hall id so the publication path is exercised deterministically
# against the failing mock above, independent of the caller's environment.
VICHE_TOWNHALL_ID=999
export PATH VICHE_SENTINEL_NOW VICHE_SENTINEL_STATE VICHE_TOWN_ROOT
export VICHE_OVERSIGHT_STATE VICHE_GOV_HEALTH_STATE VICHE_TOWNHALL_ID
/bin/sh "$root/sentinel/check.sh"
[ ! -e "$scratch/state/incident.json" ]
# Inject a real unmerged index without losing committed fixture data.
hash=$(printf 'conflict\n' | git -C "$scratch/town" hash-object -w --stdin)
printf '100644 %s 2\tfile\n100644 %s 3\tfile\n' "$hash" "$hash" |
    git -C "$scratch/town" update-index --index-info
VICHE_SENTINEL_NOW=103601
export VICHE_SENTINEL_NOW
/bin/sh "$root/sentinel/check.sh"
jq -e '.first_seen==103601 and (.signals|index("government_git_conflict"))' "$scratch/state/incident.json" >/dev/null
[ -s "$scratch/state/pending-message" ]
VICHE_SENTINEL_NOW=107201
export VICHE_SENTINEL_NOW
/bin/sh "$root/sentinel/check.sh"
jq -e '.first_seen==103601 and (.signals|index("oversight_stale"))' "$scratch/state/incident.json" >/dev/null
git -C "$scratch/town" reset --hard -q HEAD
printf '107201\n' > "$scratch/health/government-setup.last"
printf '107201\t0\tidle\t0\t0\tnone\tclear\n' >> "$scratch/oversight/observations.tsv"
VICHE_SENTINEL_NOW=107202
export VICHE_SENTINEL_NOW
/bin/sh "$root/sentinel/check.sh"
[ ! -e "$scratch/state/incident.json" ]
[ -s "$scratch/state/history.jsonl" ]
[ -s "$scratch/state/pending-message" ] # outbox preserved if external board unavailable
echo 'Hourly Sentinel smoke checks passed'
    )
    ;;
  handoff-ledger-smoke.sh)
    shift
    (
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
town=$d/town
mkdir -p "$town/records/handoffs" "$town/government" "$d/state"
cp "$repo/government/obligation-expiry.py" "$town/government/"
: > "$town/records/handoffs/queue.jsonl"
queue=$town/government/obligation-expiry.py
export VICHE_TOWN_ROOT="$town" VICHE_STATE_ROOT="$d/state"
first=$(python3 "$queue" queue add "$town" Executive source 'work one')
second=$(python3 "$queue" queue add "$town" Clerk source 'work two')
for n in 1 2 3 4 5; do
    python3 "$queue" queue add "$town" Clerk source "concurrent $n" > "$d/id-$n" &
done
wait
test "$(python3 "$queue" queue list-open "$town" | wc -l)" = 7
python3 "$queue" queue mark "$town" "$first" done verified
if python3 "$queue" queue mark "$town" "$first" done again; then
    echo 'closed item was incorrectly reopened' >&2; exit 1
fi
now=$(date +%s)
python3 "$town/government/obligation-expiry.py" --now "$now" renew handoff "$second" --reason 'still needed'
python3 "$town/government/obligation-expiry.py" --now "$now" close handoff "$second" --evidence 'owner evidence'
python3 "$queue" queue show "$town" "$second" | python3 -c 'import json,sys; r=json.load(sys.stdin);assert r["status"]=="closed_by_owner" and r["independently-verified"] is False and r["renewals"]'
python3 "$town/government/obligation-expiry.py" --now "$((now+73*3600))" sweep >/dev/null
test -z "$(python3 "$queue" queue list-open "$town")"
test "$(find "$town/records/handoffs" -name '*.jsonl' | wc -l)" = 1
test "$(find "$town/records/handoffs" -name '*.txt' | wc -l)" = 0
printf 'id: H-old\nstatus: open\n' > "$town/records/handoffs/H-old.txt"
if python3 "$queue" queue list-open "$town"; then
    echo 'legacy live obligation was silently ignored' >&2; exit 1
fi
echo 'Ledger dispatch, concurrent writes, closure, renewal, expiry and legacy fail-closed passed'
    )
    ;;
  janitor-smoke.sh)
    shift
    (
#!/bin/sh
# Janitor Office regression: observation records metrics, reclamation is age-gated and
# allowlisted, protected state is never touched, dry-run mutates nothing, and critical
# capacity triggers safe reclamation. POSIX /bin/sh only.
set -eu
root=$(git rev-parse --show-toplevel)
d=$(mktemp -d)
# Keep liveness fixtures alive until checked, even on an overloaded CI host.
# Clean them up explicitly rather than leaving long-lived sleep processes.
liveness_pids=""
cleanup() {
    for pid in $liveness_pids; do
        kill "$pid" 2>/dev/null || :
        wait "$pid" 2>/dev/null || :
    done
    rm -rf "$d"
}
trap cleanup 0

# A FIFO keeps each helper's cwd referenced until explicit cleanup, regardless
# of host load or how long the full suite takes. The readiness handshake
# ensures classification never races the child process's initial chdir.
start_liveness_fixture() {
    target=$1
    label=$2
    gate=$d/$label.gate
    ready=$d/$label.ready
    mkfifo "$gate"
    (
        cd "$target" || exit 1
        : > "$ready"
        IFS= read -r _ < "$gate" || :
    ) &
    pid=$!
    liveness_pids="$liveness_pids $pid"
    tries=0
    while [ ! -f "$ready" ]; do
        kill -0 "$pid" 2>/dev/null || {
            echo "janitor fixture exited before ready: $label" >&2
            return 1
        }
        tries=$((tries + 1))
        if [ "$tries" -gt 600 ]; then
            echo "janitor fixture never became ready: $label" >&2
            return 1
        fi
        sleep 0.05
    done
}

town=$d/town
state=$d/state
seats=$d/seats
mkdir -p "$town/government" "$state/founder-inbox/pending" "$seats" "$d/bin"
cp "$root/government/janitor.sh" "$town/government/janitor.sh"
cp "$root/government/janitor.conf" "$town/government/janitor.conf"
git -C "$town" init -q

# Protected state that must survive every janitor action.
printf 'durable record\n' > "$town/records-important.md"
printf 'pending founder event\n' > "$state/founder-inbox/pending/keep.json"

# Aged, janitor-owned junk and fresh files.
mkdir -p "$state/janitor/tmp"
printf 'old junk\n' > "$state/janitor/tmp/old.tmp"
printf 'fresh\n' > "$state/janitor/tmp/fresh.tmp"
touch -d '3 days ago' "$state/janitor/tmp/old.tmp"
# Pre-stamp the inventory clock so the hermetic cycle does not scan the real box
# (the box inventory is exercised separately; this keeps the test isolated/fast).
date +%s > "$state/janitor/last-inventory"

VICHE_TOWN_ROOT=$town
VICHE_STATE_ROOT=$state
VICHE_SEATS_ROOT=$seats
export VICHE_TOWN_ROOT VICHE_STATE_ROOT VICHE_SEATS_ROOT

# 1. observe records a sample and a status line, mutating no protected state.
/bin/sh "$town/government/janitor.sh" observe
[ -f "$state/janitor/observations.tsv" ]
[ "$(wc -l < "$state/janitor/observations.tsv")" -ge 2 ]
[ -f "$state/janitor/status" ]
grep -q 'level=' "$state/janitor/status"

# 2. dry-run reclamation changes nothing.
/bin/sh "$town/government/janitor.sh" reclaim --dry-run
[ -f "$state/janitor/tmp/old.tmp" ]
grep -q 'dry-run' "$state/janitor/actions.log"

# 3. real safe reclamation removes only the aged janitor-owned file.
/bin/sh "$town/government/janitor.sh" reclaim
[ ! -f "$state/janitor/tmp/old.tmp" ]
[ -f "$state/janitor/tmp/fresh.tmp" ]
[ -f "$town/records-important.md" ]
[ -f "$state/founder-inbox/pending/keep.json" ]
grep -q 'tmp_freed_kb=' "$state/janitor/actions.log"

# 4. disabled policy defers reclamation (nothing removed).
printf 'x\n' > "$state/janitor/tmp/old2.tmp"
touch -d '3 days ago' "$state/janitor/tmp/old2.tmp"
printf 'safe_reclaim_enabled=0\n' >> "$town/government/janitor.conf"
/bin/sh "$town/government/janitor.sh" reclaim
[ -f "$state/janitor/tmp/old2.tmp" ]
grep -q 'deferred' "$state/janitor/actions.log"

# 5. critical capacity triggers the incident safe-reclaim and a durable alert.
cat > "$d/bin/df" <<'MOCK'
#!/bin/sh
inode=0
for a in "$@"; do [ "$a" = "-i" ] && inode=1; done
if [ "$inode" = 1 ]; then
    printf 'Filesystem Inodes IUsed IFree IUse%% Mounted on\n'
    printf '/dev/fake 1000 100 900 10%% /\n'
else
    printf 'Filesystem 1024-blocks Used Available Capacity Mounted on\n'
    printf '/dev/fake 1000000 990000 10000 99%% /\n'
fi
MOCK
chmod +x "$d/bin/df"
REAL_RM=$(command -v rm)
export REAL_RM
PATH="$d/bin:$PATH"
export PATH
/bin/sh "$town/government/janitor.sh" cycle
grep -q 'INCIDENT level=critical' "$state/janitor/alerts.log"
grep -q 'level=critical' "$state/janitor/status"

# 6. reclaim-quarantined removes only items past the grace window (when enabled);
#    the quarantine dir is state-relative, so the live quarantine is untouched.
q=$state/quarantine
mkdir -p "$q/old-item" "$q/new-item" "$q/bad-time-item" "$q/huge-time-item" "$d/outside-item"
printf 'x\n' > "$q/old-item/f"
printf 'x\n' > "$q/new-item/f"
printf 'x\n' > "$q/old-file"
printf 'x\n' > "$q/new-file"
printf 'x\n' > "$q/bad-time-item/f"
printf 'x\n' > "$q/huge-time-item/f"
ln -s "$d/outside-item" "$q/symlink-item"
now=$(date -u +%s)
grace=$(sed -n 's/^quarantine_grace_seconds=//p' "$town/government/janitor.conf" | tail -n 1)
[ -n "$grace" ] || grace=604800
old_stamp=$((now - grace - 30))
young_stamp=$((now - grace + 30))
{
    printf 'ts\tsrc\tdest\tsize_kb\tquarantined_at\n'
    printf '2026-01-01T00:00:00Z\t/old\t%s/old-item\t1\t%s\n' "$q" "$old_stamp"
    printf '2026-01-01T00:00:00Z\t/new\t%s/new-item\t1\t%s\n' "$q" "$young_stamp"
    printf '2026-01-01T00:00:00Z\t/old-file\t%s/old-file\t1\t%s\n' "$q" "$old_stamp"
    printf '2026-01-01T00:00:00Z\t/new-file\t%s/new-file\t1\t%s\n' "$q" "$young_stamp"
    printf '2026-01-01T00:00:00Z\t/bad-time\t%s/bad-time-item\t1\tnot-a-timestamp\n' "$q"
    printf '2026-01-01T00:00:00Z\t/huge-time\t%s/huge-time-item\t1\t999999999999999999999999\n' "$q"
    printf '2026-01-01T00:00:00Z\t/symlink\t%s/symlink-item\t1\t%s\n' "$q" "$old_stamp"
    printf '\t/blank-source\t\t1\t%s\n' "$old_stamp"
    printf '2026-01-01T00:00:00Z\t/outside\t%s/outside-item\t1\t1\n' "$d"
} > "$state/janitor/quarantined.tsv"
printf 'safe_reclaim_enabled=1\nreclaim_enabled=1\n' >> "$town/government/janitor.conf"
/bin/sh "$town/government/janitor.sh" reclaim-quarantined
[ ! -d "$q/old-item" ]
[ ! -e "$q/old-file" ]
[ -f "$q/new-file" ]
# A quarantined single regular file is reclaimable after grace. Regression: the
# path check required a directory, so file-level quarantine rows (the quarantine
# mode moves individual files too) were refused forever and leaked disk.
printf 'file payload\n' > "$q/old-file-item"
printf 'x\n' > "$d/outside-file"
printf '2026-01-01T00:00:00Z\t/file-src\t%s/old-file-item\t1\t%s\n' "$q" "$old_stamp" >> "$state/janitor/quarantined.tsv"
printf '2026-01-01T00:00:00Z\t/outside-file\t%s/outside-file\t1\t%s\n' "$d" "$old_stamp" >> "$state/janitor/quarantined.tsv"
/bin/sh "$town/government/janitor.sh" reclaim-quarantined
[ ! -e "$q/old-file-item" ]
[ -f "$d/outside-file" ]
# The file's size must be measured, not logged as zero bytes.
file_log=$(grep -F "dest=$q/old-file-item" "$state/janitor/actions.log")
[ -n "$file_log" ]
case "$file_log" in *candidate_du_kb=0*) echo 'file quarantine size not measured' >&2; exit 1;; esac
# Verified compressed historical audit evidence is not disposable when grace expires.
mkdir -p "$q/suite-compliance-archive-20261124T0357Z"
printf 'historical audit\n' > "$q/suite-compliance-archive-20261124T0357Z/keep"
printf '2026-01-01T00:00:00Z\t%s/branches\t%s/suite-compliance-archive-20261124T0357Z\t1\t%s\n' "$state" "$q" "$old_stamp" >> "$state/janitor/quarantined.tsv"
/bin/sh "$town/government/janitor.sh" reclaim-quarantined
[ -f "$q/suite-compliance-archive-20261124T0357Z/keep" ]
grep -q 'deferred=durable-audit-evidence' "$state/janitor/actions.log"
grep -q 'suite-compliance-archive-20261124T0357Z' "$state/janitor/quarantined.tsv"
# Manifest-adopted compressed audit batches are recorded with the compressed
# file itself as src, directly under branches; that form is durable evidence too
# and must not be reclaimed when its grace expires.
mkdir -p "$q/suite-compliance-manifest-20261207T0100Z"
printf 'historical audit\n' > "$q/suite-compliance-manifest-20261207T0100Z/keep"
printf '2026-01-01T00:00:00Z\t%s/branches/suite-compliance-manifest-20261207T0100Z.json.gz\t%s/suite-compliance-manifest-20261207T0100Z\t1\t%s\n' "$state" "$q" "$old_stamp" >> "$state/janitor/quarantined.tsv"
/bin/sh "$town/government/janitor.sh" reclaim-quarantined
[ -f "$q/suite-compliance-manifest-20261207T0100Z/keep" ]
grep -q 'suite-compliance-manifest-20261207T0100Z' "$state/janitor/quarantined.tsv"
[ -d "$q/new-item" ]
[ -d "$q/bad-time-item" ]
[ -d "$q/huge-time-item" ]
[ -L "$q/symlink-item" ]
[ -d "$d/outside-item" ]
grep -q "device_avail_before_kb=.*device_avail_after_kb=.*measured_device_delta_kb=" "$state/janitor/actions.log"
grep -q 'candidate_du_kb=' "$state/janitor/actions.log"
grep -q 'refused=invalid-quarantine-timestamp' "$state/janitor/actions.log"
grep -q 'refused=future-quarantine-timestamp' "$state/janitor/actions.log"
grep -q 'refused=invalid-quarantine-path' "$state/janitor/actions.log"
grep -q 'refused=empty-quarantine-path' "$state/janitor/actions.log"

# Regression: a reclaim begin/end pair from one run must carry the same run
# timestamp. The read loop must not clobber the global run timestamp with the
# last queue row's creation time (janitor audit-log timestamp defect, 2026-11-26).
begin_ts=$(grep 'reclaim-quarantined begin' "$state/janitor/actions.log" | tail -n 1 | cut -d' ' -f1)
end_ts=$(grep 'reclaim-quarantined end' "$state/janitor/actions.log" | tail -n 1 | cut -d' ' -f1)
[ -n "$begin_ts" ] && [ "$begin_ts" = "$end_ts" ] || {
    echo "janitor: reclaim begin/end timestamp mismatch: $begin_ts vs $end_ts" >&2
    exit 1
}
grep -q '/blank-source' "$state/janitor/quarantine-rejected.tsv"

# Successful reclaim retires the old queue row: a later object recreated with the
# same path and a fresh grace timestamp is retained rather than deleted by history.
mkdir -p "$q/old-item"
printf 'new generation\n' > "$q/old-item/f"
now=$(date -u +%s)
printf '2026-01-01T00:00:00Z\t/recreated\t%s/old-item\t1\t%s\n' "$q" "$now" >> "$state/janitor/quarantined.tsv"
/bin/sh "$town/government/janitor.sh" reclaim-quarantined
[ -d "$q/old-item" ]

# A command can report failure after removing the whole destination. Retire that
# completed row too, so a new generation at the same path remains under its grace.
mkdir -p "$q/rm-nonzero-item"
printf 'old generation\n' > "$q/rm-nonzero-item/f"
now=$(date -u +%s)
printf '2026-01-01T00:00:00Z\t/rm-nonzero\t%s/rm-nonzero-item\t1\t%s\n' \
    "$q" "$((now - grace - 1))" >> "$state/janitor/quarantined.tsv"
cat > "$d/bin/rm" <<'MOCK'
#!/bin/sh
if [ "${2:-}" = "$RM_FAIL_TARGET" ]; then
    "$REAL_RM" "$@"
    exit 1
fi
exec "$REAL_RM" "$@"
MOCK
chmod +x "$d/bin/rm"
export RM_FAIL_TARGET=$q/rm-nonzero-item
/bin/sh "$town/government/janitor.sh" reclaim-quarantined
[ ! -e "$q/rm-nonzero-item" ]
grep -q 'action=reclaim executed.*rm_status=1' "$state/janitor/actions.log"
now=$(date -u +%s)
mkdir -p "$q/rm-nonzero-item"
printf 'new generation\n' > "$q/rm-nonzero-item/f"
printf '2026-01-01T00:00:00Z\t/rm-nonzero-new\t%s/rm-nonzero-item\t1\t%s\n' \
    "$q" "$now" >> "$state/janitor/quarantined.tsv"
/bin/sh "$town/government/janitor.sh" reclaim-quarantined
[ -d "$q/rm-nonzero-item" ]
unset RM_FAIL_TARGET

# A deterministic device probe proves the audit reports the measured available-KB
# delta independently from candidate du size (the second df sample gains 7 KB).
mkdir -p "$q/measured-item"
printf 'candidate data\n' > "$q/measured-item/f"
now=$(date -u +%s)
printf '2026-01-01T00:00:00Z\t/measured\t%s/measured-item\t999999\t%s\n' \
    "$q" "$((now - grace - 1))" >> "$state/janitor/quarantined.tsv"
cat > "$d/bin/df" <<'MOCK'
#!/bin/sh
case "$*" in
    *-i*) printf 'Filesystem Inodes IUsed IFree IUse%% Mounted on\n/dev/fake 1000 100 900 10%% /\n' ;;
    *)
        if [ -d "$DF_TARGET" ]; then avail=100; else avail=107; fi
        printf 'Filesystem 1024-blocks Used Available Capacity Mounted on\n/dev/fake 1000 900 %s 90%% /\n' "$avail"
        ;;
esac
MOCK
chmod +x "$d/bin/df"
export DF_TARGET=$q/measured-item
/bin/sh "$town/government/janitor.sh" reclaim-quarantined
[ ! -d "$q/measured-item" ]
grep -q 'candidate_du_kb=[1-9][0-9]* device_avail_before_kb=100 device_avail_after_kb=107 measured_device_delta_kb=7' \
    "$state/janitor/actions.log"
! grep -q 'candidate_du_kb=999999' "$state/janitor/actions.log"
# Restore the critical-capacity df fixture for later integration coverage.
cat > "$d/bin/df" <<'MOCK'
#!/bin/sh
inode=0
for a in "$@"; do [ "$a" = "-i" ] && inode=1; done
if [ "$inode" = 1 ]; then
    printf 'Filesystem Inodes IUsed IFree IUse%% Mounted on\n'
    printf '/dev/fake 1000 100 900 10%% /\n'
else
    printf 'Filesystem 1024-blocks Used Available Capacity Mounted on\n'
    printf '/dev/fake 1000000 990000 10000 99%% /\n'
fi
MOCK
unset DF_TARGET

# 7. build-cache (.lake) classification: a live/recent cache is only monitored;
#    an aged cache whose parent worktree is also aged is a quarantine candidate.
box=$d/box
mkdir -p "$box/live-work/.lake" "$box/aged-work/.lake"
printf 'x\n' > "$box/live-work/.lake/f"
printf 'x\n' > "$box/aged-work/.lake/f"
touch -d '2 days ago' "$box/live-work/.lake" "$box/live-work"
touch -d '40 days ago' "$box/aged-work/.lake" "$box/aged-work"
now=$(date -u +%s)
host=billy-dev
live_mtime=$(stat -c %Y "$box/live-work/.lake")
aged_mtime=$(stat -c %Y "$box/aged-work/.lake")
live_age=$(( (now - live_mtime) / 86400 ))
aged_age=$(( (now - aged_mtime) / 86400 ))
{
    printf 'ts\thost\tpath\tsize_kb\tmtime\tage_days\tis_git\tuncommitted\tunpushed\tclass\n'
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1024\t%s\t5\t0\t0\t0\t\n' "$host" "$box/live-work" "$live_mtime"
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1024\t%s\t%s\t0\t0\t0\t\n' "$host" "$box/live-work/.lake" "$live_mtime" "$live_age"
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1024\t%s\t40\t0\t0\t0\t\n' "$host" "$box/aged-work" "$aged_mtime"
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1024\t%s\t%s\t0\t0\t0\t\n' "$host" "$box/aged-work/.lake" "$aged_mtime" "$aged_age"
} > "$state/janitor/inventory.tsv"
/bin/sh "$town/government/janitor.sh" classify
awk -F'\t' 'NR>1 && $3=="'"$box"'/live-work/.lake" {print $10}' "$state/janitor/inventory.tsv" | grep -qx 'monitor'
awk -F'\t' 'NR>1 && $3=="'"$box"'/aged-work/.lake" {print $10}' "$state/janitor/inventory.tsv" | grep -qx 'quarantine-candidate'

# 8. build-toolchain classification: an aged, large Lean/elAN toolchain install is a
#    live build dependency (the project's pinned toolchain), NOT clutter. It must be
#    retained, never quarantined, even though it is non-git, old and >=1 GB (J2).
tbox=$d/tbox
mkdir -p "$tbox/proj/.elan/toolchains/leanprover--lean4---v4.34.0/bin"
printf 'x\n' > "$tbox/proj/.elan/toolchains/leanprover--lean4---v4.34.0/bin/lean"
touch -d '40 days ago' "$tbox/proj/.elan/toolchains/leanprover--lean4---v4.34.0" \
    "$tbox/proj/.elan/toolchains" "$tbox/proj/.elan" "$tbox/proj"
now=$(date -u +%s)
tc_mtime=$(stat -c %Y "$tbox/proj/.elan/toolchains/leanprover--lean4---v4.34.0")
el_mtime=$(stat -c %Y "$tbox/proj/.elan/toolchains")
top_mtime=$(stat -c %Y "$tbox/proj/.elan")
{
    printf 'ts\thost\tpath\tsize_kb\tmtime\tage_days\tis_git\tuncommitted\tunpushed\tclass\n'
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1024\t%s\t40\t0\t0\t0\t\n' "$host" "$tbox/proj/.elan" "$top_mtime"
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1024\t%s\t40\t0\t0\t0\t\n' "$host" "$tbox/proj/.elan/toolchains" "$el_mtime"
    printf '2026-01-01T00:00:00Z\t%s\t%s\t2097152\t%s\t40\t0\t0\t0\t\n' "$host" \
        "$tbox/proj/.elan/toolchains/leanprover--lean4---v4.34.0" "$tc_mtime"
} > "$state/janitor/inventory.tsv"
/bin/sh "$town/government/janitor.sh" classify
awk -F'\t' 'NR>1 && $3=="'"$tbox"'/proj/.elan" {print $10}' \
    "$state/janitor/inventory.tsv" | grep -qx 'retain'
awk -F'\t' 'NR>1 && $3=="'"$tbox"'/proj/.elan/toolchains" {print $10}' \
    "$state/janitor/inventory.tsv" | grep -qx 'retain'
awk -F'\t' 'NR>1 && $3=="'"$tbox"'/proj/.elan/toolchains/leanprover--lean4---v4.34.0" {print $10}' \
    "$state/janitor/inventory.tsv" | grep -qx 'retain'

# 9. Act 12.4(d) liveness gate: a quarantine candidate with a live process cwd
#    inside it is retain-live, never a removal candidate; the check is logged.
lbox=$d/lbox
mkdir -p "$lbox/live-target"
printf 'x\n' > "$lbox/live-target/f"
touch -d '40 days ago' "$lbox/live-target"
start_liveness_fixture "$lbox/live-target" "lbox"

lt_mtime=$(stat -c %Y "$lbox/live-target")
{
    printf 'ts\thost\tpath\tsize_kb\tmtime\tage_days\tis_git\tuncommitted\tunpushed\tclass\n'
    printf '2026-01-01T00:00:00Z\t%s\t%s\t2097152\t%s\t40\t0\t0\t0\t\n' "$host" "$lbox/live-target" "$lt_mtime"
} > "$state/janitor/inventory.tsv"
/bin/sh "$town/government/janitor.sh" classify
awk -F'\t' 'NR>1 && $3=="'"$lbox"'/live-target" {print $10}' "$state/janitor/inventory.tsv" | grep -qx 'retain-live'
grep -q 'liveness-gate.*result=in-use' "$state/janitor/actions.log"

# 10. An aged .lake cache whose parent worktree still has a live process is
#     retained: worktree liveness implies the cache may be in active use.
pbox=$d/pbox
mkdir -p "$pbox/live-parent/.lake"
printf 'x\n' > "$pbox/live-parent/.lake/f"
touch -d '40 days ago' "$pbox/live-parent/.lake" "$pbox/live-parent"
start_liveness_fixture "$pbox/live-parent" "pbox"

lp_mtime=$(stat -c %Y "$pbox/live-parent")
ll_mtime=$(stat -c %Y "$pbox/live-parent/.lake")
{
    printf 'ts\thost\tpath\tsize_kb\tmtime\tage_days\tis_git\tuncommitted\tunpushed\tclass\n'
    printf '2026-01-01T00:00:00Z\t%s\t%s\t2097152\t%s\t40\t0\t0\t0\t\n' "$host" "$pbox/live-parent" "$lp_mtime"
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1024\t%s\t40\t0\t0\t0\t\n' "$host" "$pbox/live-parent/.lake" "$ll_mtime"
} > "$state/janitor/inventory.tsv"
/bin/sh "$town/government/janitor.sh" classify
awk -F'\t' 'NR>1 && $3=="'"$pbox"'/live-parent/.lake" {print $10}' "$state/janitor/inventory.tsv" | grep -qx 'retain-live'
grep -q 'liveness-gate.*parent='"$pbox"'/live-parent.*result=in-use' "$state/janitor/actions.log"

# 11. With no live process, the same aged structure stays a quarantine candidate
#     (the gate retains, it does not loosen, classification).
qbox=$d/qbox
mkdir -p "$qbox/dead-parent/.lake"
printf 'x\n' > "$qbox/dead-parent/.lake/f"
touch -d '40 days ago' "$qbox/dead-parent/.lake" "$qbox/dead-parent"
dp_mtime=$(stat -c %Y "$qbox/dead-parent")
dl_mtime=$(stat -c %Y "$qbox/dead-parent/.lake")
{
    printf 'ts\thost\tpath\tsize_kb\tmtime\tage_days\tis_git\tuncommitted\tunpushed\tclass\n'
    printf '2026-01-01T00:00:00Z\t%s\t%s\t2097152\t%s\t40\t0\t0\t0\t\n' "$host" "$qbox/dead-parent" "$dp_mtime"
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1024\t%s\t40\t0\t0\t0\t\n' "$host" "$qbox/dead-parent/.lake" "$dl_mtime"
} > "$state/janitor/inventory.tsv"
/bin/sh "$town/government/janitor.sh" classify
awk -F'\t' 'NR>1 && $3=="'"$qbox"'/dead-parent/.lake" {print $10}' "$state/janitor/inventory.tsv" | grep -qx 'quarantine-candidate'

# A scanner error must never turn an aged candidate into a clear path.
mkdir -p "$d/failing-scanner"
printf '#!/bin/sh\nexit 1\n' > "$d/failing-scanner/python3"
chmod +x "$d/failing-scanner/python3"
PATH="$d/failing-scanner:$PATH" /bin/sh "$town/government/janitor.sh" classify
awk -F'\t' 'NR>1 && $3=="'"$qbox"'/dead-parent/.lake" {print $10}' \
    "$state/janitor/inventory.tsv" | grep -qx 'retain-live'

# Classification alone is not authorization to move arbitrary aged data.
mkdir -p "$d/unknown-old"
printf 'unique user evidence\n' > "$d/unknown-old/keep"
{
    printf 'ts\thost\tpath\tsize_kb\tmtime\tage_days\tis_git\tuncommitted\tunpushed\tclass\n'
    printf '2026-01-01T00:00:00Z\t%s\t%s\t2097152\t1\t40\t0\t0\t0\tquarantine-candidate\n' "$host" "$d/unknown-old"
} > "$state/janitor/inventory.tsv"
/bin/sh "$town/government/janitor.sh" quarantine
[ -f "$d/unknown-old/keep" ]
grep -q 'reason=owner-review-required' "$state/janitor/actions.log"

# 12. Concurrency lock: a held lock makes a second mutating run skip cleanly
#     instead of interleaving appends (the 2026-10-20 duplicate-inventory race).
mkdir -p "$state/janitor/lock"
/bin/sh "$town/government/janitor.sh" classify >/dev/null 2>&1
# The stale lock (empty, old) is reclaimed rather than blocking forever.
touch -d '1 hour ago' "$state/janitor/lock"
/bin/sh "$town/government/janitor.sh" classify >/dev/null 2>&1
[ ! -d "$state/janitor/lock" ] || { echo "lock not released"; exit 1; }
grep -q 'lock-stale removed' "$state/janitor/actions.log"

# 13. Territorial accounting (Act 12.2, #298/#299): box_visible_kb sums distinct
#     top-level paths only. A nested .lake row is NOT double-counted, so the
#     total stays below the device rather than inflating past it.
ibox=$d/ibox
mkdir -p "$ibox/parent/.lake" "$ibox/plain"
printf 'aaaaaaaaaa\n' > "$ibox/parent/f"
printf 'bbbbbbbbbb\n' > "$ibox/parent/.lake/f"
printf 'cccccccccc\n' > "$ibox/plain/f"
printf 'inventory_min_kb=1\n' >> "$town/government/janitor.conf"
JANITOR_ROOTS=$ibox JANITOR_FILE_ROOTS=$ibox \
    /bin/sh "$town/government/janitor.sh" inventory
parent_kb=$(du -sk "$ibox/parent" | awk 'NR==1{print $1}')
plain_kb=$(du -sk "$ibox/plain" | awk 'NR==1{print $1}')
want=$((parent_kb + plain_kb))
got=$(awk -F'\t' 'NR==2{print $7}' "$state/janitor/territorial.tsv")
[ "$got" = "$want" ] || { echo "territorial box_visible got=$got want=$want"; exit 1; }

# 14. Runtime scratch eligibility keys on the OLDEST file, and the batch-level
#     live flag no longer blocks staging: an aged file is staged while a fresh
#     one is left in place (per-file age/reference checks keep it safe).
sdir=$d/scratch
mkdir -p "$sdir"
printf 'old\n' > "$sdir/.bcfold"
dd if=/dev/zero of="$sdir/.bcfold" bs=1024 count=2 2>/dev/null
printf 'new\n' > "$sdir/.bcfnew"
touch -d '2 days ago' "$sdir/.bcfold"
export JANITOR_SCRATCH_DIR=$sdir
JANITOR_ROOTS=$ibox JANITOR_FILE_ROOTS=$ibox \
    /bin/sh "$town/government/janitor.sh" inventory
verdict=$(tail -n 1 "$state/janitor/scratch.tsv" | cut -f9)
[ "$verdict" = "quarantine-eligible" ] || { echo "scratch verdict=$verdict"; exit 1; }
/bin/sh "$town/government/janitor.sh" scratch-quarantine
[ ! -f "$sdir/.bcfold" ] || { echo "aged scratch not staged"; exit 1; }
[ -f "$sdir/.bcfnew" ] || { echo "fresh scratch wrongly staged"; exit 1; }
staged_kb=$(awk -F '\t' 'NR>1 && $3 ~ /scratch-/ {n=$4} END {print n}' "$state/janitor/quarantined.tsv")
[ "$staged_kb" -gt 0 ] || { echo "staged scratch logical size was not recorded"; exit 1; }
unset JANITOR_SCRATCH_DIR

# 15. Idle regenerable build-cache reclamation: a clean, fully-pushed worktree
#     whose .lake is idle is reclaimed (dry-run first), while a worktree with
#     unpushed commits is retained. Deleting a .lake loses only build time.
origin=$d/origin.git
git init -q --bare "$origin"
wt1=$d/wt-clean
git init -q "$wt1"
git -C "$wt1" config user.email t@t
git -C "$wt1" config user.name t
printf '.lake/\n' > "$wt1/.gitignore"
printf 'x\n' > "$wt1/f"
git -C "$wt1" add .gitignore f
git -C "$wt1" commit -qm init
git -C "$wt1" remote add origin "$origin"
git -C "$wt1" push -q -u origin HEAD
# An unrelated unpushed branch in the same repo (branches are shared across
# linked worktrees) must NOT block reclaiming this worktree's pushed cache.
wt1br=$(git -C "$wt1" symbolic-ref --short HEAD)
git -C "$wt1" checkout -q -b sidebranch
printf 'side\n' > "$wt1/side"
git -C "$wt1" add side
git -C "$wt1" commit -qm side
git -C "$wt1" checkout -q "$wt1br"
mkdir -p "$wt1/.lake"
printf 'olean\n' > "$wt1/.lake/olean"
touch -d '2 days ago' "$wt1/.lake"
wt2=$d/wt-unpushed
git init -q "$wt2"
git -C "$wt2" config user.email t@t
git -C "$wt2" config user.name t
printf 'y\n' > "$wt2/f"
git -C "$wt2" add f
git -C "$wt2" commit -qm init
mkdir -p "$wt2/.lake"
printf 'olean\n' > "$wt2/.lake/olean"
touch -d '2 days ago' "$wt2/.lake"
{
    printf 'ts\thost\tpath\tsize_kb\tmtime\tage_days\tis_git\tuncommitted\tunpushed\tclass\n'
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1\t1\t2\t1\t0\t0\t\n' "$host" "$wt1/.lake"
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1\t1\t2\t1\t0\t0\t\n' "$host" "$wt2/.lake"
} > "$state/janitor/inventory.tsv"
/bin/sh "$town/government/janitor.sh" reclaim-idle-caches --dry-run
[ -d "$wt1/.lake" ] || { echo "dry-run removed an idle cache"; exit 1; }
/bin/sh "$town/government/janitor.sh" reclaim-idle-caches
[ ! -d "$wt1/.lake" ] || { echo "idle clean cache not reclaimed"; exit 1; }
[ -d "$wt2/.lake" ] || { echo "unpushed-worktree cache wrongly reclaimed"; exit 1; }
grep -q 'idle-cache executed' "$state/janitor/actions.log"
grep -q 'idle-cache executed.*device_avail_before_kb=.*device_avail_after_kb=.*measured_device_delta_kb=' "$state/janitor/actions.log"
! grep -q 'idle-cache executed.*freed_kb=' "$state/janitor/actions.log"
grep -q 'idle-cache skip.*reason=unpushed' "$state/janitor/actions.log"

# 16. cycle auto-triggers idle-cache reclamation under disk pressure
#     (integration of the prevention path, using the critical mock df from 5).
wt3=$d/wt-cycle
origin3=$d/origin3.git
git init -q --bare "$origin3"
git init -q "$wt3"
git -C "$wt3" config user.email t@t
git -C "$wt3" config user.name t
printf '.lake/\n' > "$wt3/.gitignore"
printf 'z\n' > "$wt3/f"
git -C "$wt3" add .gitignore f
git -C "$wt3" commit -qm init
git -C "$wt3" remote add origin "$origin3"
git -C "$wt3" push -q -u origin HEAD
mkdir -p "$wt3/.lake"
printf 'olean\n' > "$wt3/.lake/olean"
touch -d '2 days ago' "$wt3/.lake"
{
    printf 'ts\thost\tpath\tsize_kb\tmtime\tage_days\tis_git\tuncommitted\tunpushed\tclass\n'
    printf '2026-01-01T00:00:00Z\t%s\t%s\t1\t1\t2\t1\t0\t0\t\n' "$host" "$wt3/.lake"
} > "$state/janitor/inventory.tsv"
date +%s > "$state/janitor/last-inventory"
/bin/sh "$town/government/janitor.sh" cycle
[ ! -d "$wt3/.lake" ] || { echo "cycle did not reclaim an idle cache under pressure"; exit 1; }
grep -q 'idle-cache executed' "$state/janitor/actions.log"
grep -q 'idle-cache executed.*device_avail_before_kb=.*device_avail_after_kb=.*measured_device_delta_kb=' "$state/janitor/actions.log"

printf 'Viche: janitor observes metrics, reclaims only aged owned files, protects durable state, defers when disabled, responds to critical capacity, reclaims only quarantined items past grace, classifies build caches by liveness, retains live build toolchains, gates quarantine on a recorded Act 12.4(d) liveness check, and reclaims idle regenerable build caches under pressure\n'
    )
    ;;
# Former suite: tests/cases-operations.sh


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
cp "$repo/government/office-continuity.sh" "$d/town/government/office-continuity.sh"
cp "$repo/government/INSTITUTIONAL-MANUAL.md" "$repo/government/history.py" "$d/town/government/"
printf 'Charter\n' > "$d/charter"
printf 'observation\n' > "$d/state/oversight/observations.tsv"
printf 'incident\n' > "$d/state/oversight/incident.json"
cat > "$d/town/government/appointments.sh" <<'APPOINT'
#!/bin/sh
printf 'judicial-fixture-agent\n'
APPOINT
cat > "$d/town/government/audit-accountability.py" <<'SAMPLE'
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
cp "$repo/government/board-query.py" "$town/government/"
cp "$repo/government/board-trail.sh" "$town/government/"
cp "$repo/government/measurements.py" "$town/government/"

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

python3 "$town/government/board-query.py" trail >/dev/null
idx="$town/records/board-trail/index.json"

# Genuine gap preserved.
jq -e '.issues[] | select(.issue==400) | .board_readable==true and .git_only_gap==true' "$idx" >/dev/null
# Persistent board failure: unreadable, NOT a fabricated gap.
jq -e '.issues[] | select(.issue==401) | .board_readable==false and .git_only_gap==false and .terminal_status==null' "$idx" >/dev/null
# Transient failure was retried and the true terminal state recovered.
jq -e '.issues[] | select(.issue==402) | .board_readable==true and .terminal_status=="verification:confirmed" and .git_only_gap==false' "$idx" >/dev/null
[ "$(cat "$SCRATCH/c402")" -eq 2 ] # first attempt failed, retry succeeded

# §5 lens: must not abort on the persistent failure; report it as unreadable.
sh "$town/government/board-trail.sh" check > "$scratch/s5"
jq -e 'select(.issue=="400") | .board_readable==true and .terminal==0' "$scratch/s5" >/dev/null
jq -e 'select(.issue=="401") | .board_readable==false and .terminal==null' "$scratch/s5" >/dev/null
jq -e 'select(.issue=="402") | .board_readable==true and .terminal==1' "$scratch/s5" >/dev/null

# The §5 measurement excludes unreadable issues from the gap/rate computation.
python3 "$town/government/measurements.py" judiciary >/dev/null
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
cp "$repo/government/board-query.py" "$town/government/"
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
VICHE_TOWN_ROOT="$town" VICHE_STATE_ROOT="$scratch/state" VICHE_BOARD_TRAIL_RETRIES=1 python3 "$town/government/board-query.py" trail >/dev/null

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
  python3 "$town/government/board-query.py" trail >/dev/null
[ -s "$scratch/state/board-trail/index.json" ]

# Regenerating with a different clock but unchanged board content must not
# rewrite the derived index: a timestamp-only rewrite dirties the canonical
# checkout (Founder issue 4s1dSoNf5DiizRZ1xXpo4u-cannula).
cp "$idx" "$scratch/index.before"
VICHE_TOWN_ROOT="$town" VICHE_STATE_ROOT="$scratch/state" VICHE_BOARD_TRAIL_RETRIES=1 VICHE_BOARD_TRAIL_NOW=9999999999 python3 "$town/government/board-query.py" trail >/dev/null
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
cp "$repo/government/board-query.py" "$town/government/"
cp "$repo/government/board-trail.sh" "$town/government/"
cp "$repo/government/measurements.py" "$town/government/"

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

python3 "$town/government/board-query.py" trail >/dev/null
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
sh "$town/government/board-trail.sh" check > "$scratch/s5"
jq -e 'select(.issue=="ErkrX8EKQJXF6fCQv5fzYl-cannon") | .terminal==1 and .board_readable==true' "$scratch/s5" >/dev/null
jq -e 'select(.issue=="400") | .terminal==0' "$scratch/s5" >/dev/null

# The §5 measurement counts the opaque issue in its universe.
python3 "$town/government/measurements.py" judiciary >/dev/null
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
cp "$repo/government/board-query.py" "$repo/government/board-trail.sh" "$town/government/"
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

python3 "$town/government/board-query.py" trail >/dev/null
jq -e '.issues[] | select(.issue==999) | .board_readable==false and .git_only_gap==false' "$town/records/board-trail/index.json" >/dev/null
[ "$(wc -l < "$scratch/pages")" -eq 20 ]

: > "$scratch/pages"
sh "$town/government/board-trail.sh" check > "$scratch/check.jsonl"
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
# This tests the scheduler wrapper (government/board-trail.sh): it
# invokes the generator, throttles repeat runs, records a durable stamp, and is
# non-fatal on generator failure. Hermetic: stub generator, scratch town/state.
set -eu
repo=$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
export SCRATCH=$scratch
town=$scratch/town
mkdir -p "$town/government" "$scratch/state"
cp "$repo/government/board-trail.sh" "$town/government/"
mark=$scratch/runs

# Stub generator: append a line, or fail when the failure flag is present.
cat > "$town/government/board-query.py" <<'STUB'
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
/bin/sh "$town/government/board-trail.sh" refresh
[ "$(wc -l < "$mark")" -eq 1 ]
[ -s "$scratch/state/board-trail/last-refresh" ]
# The canonical checkout is not a live workspace: the generated index goes to
# the state directory, never back into the town checkout.
[ "$(cat "$scratch/index-target")" = "$scratch/state/board-trail/index.json" ]

# 2. A second run inside the window is throttled (generator not invoked).
/bin/sh "$town/government/board-trail.sh" refresh
[ "$(wc -l < "$mark")" -eq 1 ]

# 3. A zero interval forces regeneration.
VICHE_BOARD_TRAIL_REFRESH_SECONDS=0
export VICHE_BOARD_TRAIL_REFRESH_SECONDS
/bin/sh "$town/government/board-trail.sh" refresh
[ "$(wc -l < "$mark")" -eq 2 ]
unset VICHE_BOARD_TRAIL_REFRESH_SECONDS

# 4. A generator failure is non-fatal and does not advance the stamp.
stamp_before=$(cat "$scratch/state/board-trail/last-refresh")
: > "$scratch/fail"
VICHE_BOARD_TRAIL_REFRESH_SECONDS=0
export VICHE_BOARD_TRAIL_REFRESH_SECONDS
/bin/sh "$town/government/board-trail.sh" refresh
[ "$(wc -l < "$mark")" -eq 2 ] # no new run
[ "$(cat "$scratch/state/board-trail/last-refresh")" = "$stamp_before" ]
rm -f "$scratch/fail"

# 5. An explicit disable suppresses the board scan entirely.
VICHE_BOARD_TRAIL_REFRESH=0
export VICHE_BOARD_TRAIL_REFRESH
/bin/sh "$town/government/board-trail.sh" refresh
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
cp "$repo/government/board-trail.sh" "$scratch/town/government/board-trail.sh"
cp "$repo/government/measurements.py" "$scratch/town/government/measurements.py"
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
sh "$scratch/town/government/board-trail.sh" check > "$scratch/rows"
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
python3 "$scratch/town/government/measurements.py" judiciary >/dev/null
report=$scratch/state/branches/judiciary-measurements.json
jq -e '.board_trail.status=="measured"' "$report" >/dev/null
jq -e '.board_trail.completed_total==6 and .board_trail.terminal_reached==2 and .board_trail.fraction_terminal==0.3333' "$report" >/dev/null
jq -e '(.board_trail.git_only_gaps|length)==1 and .board_trail.git_only_gaps[0].issue=="102"' "$report" >/dev/null
jq -e '.board_trail.dangling_trails==4 and .board_trail.content_standard_failures==1' "$report" >/dev/null
jq -e '.no_proposals==true and .measurement_reliability=="not_established"' "$report" >/dev/null
# The measurement wrapper must keep timeout failures explicit, never measured.
# Use a short test-only budget so this remains a fast, hermetic regression.
cat > "$scratch/town/government/board-trail.sh" <<'SLOW'
#!/bin/sh
sleep 2
SLOW
VICHE_BOARD_TRAIL_TIMEOUT=1 python3 "$scratch/town/government/measurements.py" judiciary >/dev/null
jq -e '.board_trail.status=="not_measured" and (.board_trail.reason|contains("timed out"))' "$report" >/dev/null
# Recurrence regression (2026-11-25): a genuinely slow but successful scan must
# be MEASURED under the default budget, not reported "not_measured" because a
# fixed 60 s cap expired first. A 2 s mock exercises the same path hermetically.
cat > "$scratch/town/government/board-trail.sh" <<'SLOWOK'
#!/bin/sh
sleep 2
printf '%s\n' '{"issue":"100","work":"law-a","act":"1","type":"law","enacted_epoch":1000,"comments_total":1,"post_completion":1,"terminal":1,"stage_markers":"verification","chatter":0,"latest_iso":"1970-01-01T00:20:00Z","board_readable":true}'
SLOWOK
chmod +x "$scratch/town/government/board-trail.sh"
python3 "$scratch/town/government/measurements.py" judiciary >/dev/null
jq -e '.board_trail.status=="measured" and .board_trail.completed_total==1 and .board_trail.terminal_reached==1' "$report" >/dev/null
echo 'Board-trail completeness lens smoke passed'
    )
    ;;

  board-trail-terminal-agreement-smoke.sh)
    shift
    (
#!/bin/sh
# Act 18 §5/§7 — the §5 lens (government/board-trail.sh) and the §7
# generator (government/board-query.py) MUST classify the same board the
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
cp "$repo/government/board-trail.sh" "$town/government/"
cp "$repo/government/board-query.py" "$town/government/"
cp "$repo/government/measurements.py" "$town/government/"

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

sh "$town/government/board-trail.sh" check > "$scratch/s5"
python3 "$town/government/board-query.py" trail >/dev/null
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
python3 "$root/government/measurements.py" outcomes > "$tmp/output"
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
python3 "$root/government/measurements.py" outcomes > "$tmp/output"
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
dash "$repo/tests/cases-governance.sh" --appointment-stub > "$scratch/town/government/appointments.sh"
chmod +x "$scratch/town/government/appointments.sh"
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
    /bin/sh "$repo/government/board-trail.sh" watch >/dev/null 2>&1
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
python3 "$repo/government/audit-accountability.py" select > "$scratch/sample"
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
