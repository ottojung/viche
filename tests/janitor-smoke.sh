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
