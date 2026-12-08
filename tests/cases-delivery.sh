#!/bin/sh
# Coherent delivery test cases. Each case runs in an isolated subshell.
# Run one by name, or --list for the canonical runner. No unpacking.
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
      'suite-status-smoke.sh'
    printf '%s\n' 'suite-compliance-smoke.sh'
    ;;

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

test -s "$repo/government/reviewed-merge.sh"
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
exec python3 "$here/integrator-regressions.py" descendant-priority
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
exec python3 "$here/integrator-regressions.py" fetch-retry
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
exec python3 "$here/integrator-regressions.py" slot-consumption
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
for f in suite-env.sh suite-status.sh integrator.py propose-delivery.sh review-delivery.sh dispatch-gate.sh repository-limits.py; do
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
grep -q "review-delivery.sh delivery/tool $head approve --office reviewer-rev1-fixture" "$tmp/antonina.log"
python3 "$town/government/integrator.py" office executive | grep -q 'under independent review'
/bin/sh "$town/government/review-delivery.sh" delivery/tool "$head" approve --office executive --reason 'mine' >/dev/null
integrate
test "$(st tool)" = reviewing                                              # self-approval ignored
test "$(grep -c '^agent new' "$tmp/antonina.log")" -eq 1                   # no second reviewer yet
/bin/sh "$town/government/review-delivery.sh" delivery/tool "$head" approve --office reviewer-rev1-fixture --reason 'correct' >/dev/null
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
/bin/sh "$town/government/review-delivery.sh" delivery/tool-v3 "$(git -C "$tmp/d" rev-parse HEAD)" reject \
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
/bin/sh "$town/government/review-delivery.sh" delivery/shared "$(git -C "$tmp/f" rev-parse HEAD)" approve \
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
/bin/sh "$town/government/review-delivery.sh" delivery/law "$(git -C "$tmp/i" rev-parse HEAD)" approve \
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
cp "$repo/government/dispatch-gate.sh" "$town/government/dispatch-gate.sh"
echo same | /bin/sh "$town/government/dispatch-gate.sh" check c1a00004 >/dev/null
/bin/sh "$town/government/dispatch-gate.sh" commit c1a00004
if echo same | /bin/sh "$town/government/dispatch-gate.sh" check c1a00004 >/dev/null; then
  echo 'gate did not skip unchanged inputs' >&2; exit 1
fi
printf '[{"status":"landed"}]\n' > "$state/delivery/office/c1a00004.json"
echo same | /bin/sh "$town/government/dispatch-gate.sh" check c1a00004 | grep -q inputs_changed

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
/bin/sh "$town/government/review-delivery.sh" delivery/red-code "$(git -C "$tmp/redcode" rev-parse HEAD)" approve \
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
  /bin/sh "$town/government/review-delivery.sh" "delivery/$v" "$(git -C "$tmp/$src" rev-parse HEAD)" approve --office c1a00005 --reason 'fixture review' >/dev/null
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
exec python3 "$here/integrator-regressions.py" suite-bound-default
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
exec python3 "$here/integrator-regressions.py" suite-timeout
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
  /bin/sh "$repo/government/policy-sync.sh" "$seat"
cmp "$town/AGENTS.md" "$seat/AGENTS.md"
test "$(git -C "$seat" show HEAD:AGENTS.md)" = 'Current founder instructions'
test "$(git -C "$seat" diff --cached --name-only)" = notes
test "$(cat "$seat/free-note")" = 'independent untracked work'
old=$(git -C "$seat" rev-parse HEAD)
VICHE_TOWN_ROOT=$town VICHE_STATE_ROOT=$scratch/state \
  /bin/sh "$repo/government/policy-sync.sh" "$seat"
test "$(git -C "$seat" rev-parse HEAD)" = "$old"

# Refuse to clobber genuine edits to the agent's policy draft.
printf 'Newer founder instructions\n' > "$town/AGENTS.md"
git -C "$town" commit --only -qm newest -- AGENTS.md
printf 'Agent local edit\n' > "$seat/AGENTS.md"
if VICHE_TOWN_ROOT=$town VICHE_STATE_ROOT=$scratch/state \
  /bin/sh "$repo/government/policy-sync.sh" "$seat" >/dev/null 2>&1; then
  echo 'Overwrote dirty instructions' >&2
  exit 1
fi
test "$(cat "$seat/AGENTS.md")" = 'Agent local edit'
test "$(git -C "$seat" rev-parse HEAD)" = "$old"

# Reject unregistered/cloned directories even if they contain AGENTS.md.
mkdir -p "$scratch/unregistered"
printf 'Legacy\n' > "$scratch/unregistered/AGENTS.md"
if VICHE_TOWN_ROOT=$town VICHE_STATE_ROOT=$scratch/state \
  /bin/sh "$repo/government/policy-sync.sh" "$scratch/unregistered" >/dev/null 2>&1; then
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
cp "$repo/government/suite-status.sh" "$repo/government/suite-env.sh" "$repo/government/repository-limits.py" "$town/government/"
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
    /bin/sh "$repo/government/reviewed-merge.sh" "$@"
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
cp "$repo/government/suite-status.sh" "$repo/government/suite-env.sh" "$town/government/"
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
  *) echo "Usage: $0 --list | TEST-NAME" >&2; exit 2 ;;
esac
