#!/bin/sh
# Bounded, evidence-preserving rotation of a mission cycle log.
#
# government/mission-cycle.sh appends an entire boot hook's stdout/stderr to
# <state>/missions/<name>/cycle.log. A frequently dispatched mission grows that
# file without bound (the PnP log reached ~116 MiB / 7M lines). This helper
# renames an oversized log into an immutable timestamped segment and compresses
# closed segments, so the live log stays bounded while every byte is preserved.
#
# Rotation is a rename, never a copy+truncate: the invoking hook already holds
# the log open for append, and renaming leaves that descriptor on the same
# inode, so the current run's remaining output is kept in the segment. The next
# hook run opens a fresh log. Only closed segments are gzipped; the segment
# created by the current run is left alone until a later run.
#
# Usage:
#   rotate-log.sh LOG [MAX_BYTES]   rotate LOG when it exceeds MAX_BYTES
#   rotate-log.sh --selftest        hermetic assertions in a temp directory
# Default MAX_BYTES is 67108864 (64 MiB).
set -eu

fail() { printf 'rotate-log selftest: FAIL: %s\n' "$1" >&2; exit 1; }

rotate() {
    log=$1
    max=$2
    [ -f "$log" ] || return 0
    size=$(wc -c < "$log" 2>/dev/null | tr -d '[:space:]')
    [ -n "$size" ] || size=0
    live=
    if [ "$size" -gt "$max" ]; then
        stamp=$(date -u +%Y%m%dT%H%M%SZ)
        seg=$log.$stamp.$$
        n=0
        while [ -e "$seg" ] || [ -e "$seg.gz" ]; do
            n=$((n + 1))
            seg=$log.$stamp.$$.$n
        done
        mv "$log" "$seg"
        live=$seg
    fi
    command -v gzip >/dev/null 2>&1 || return 0
    for old in "$log".*; do
        [ -f "$old" ] || continue
        case "$old" in *.gz) continue ;; esac
        [ -n "$live" ] && [ "$old" = "$live" ] && continue
        gzip -q "$old" 2>/dev/null || :
    done
    return 0
}

selftest() {
    tmp=$(mktemp -d) || exit 1
    log=$tmp/cycle.log

    # A small log is untouched: no segment, no compression.
    printf 'small\n' > "$log"
    rotate "$log" 4096 || fail 'rotate returned failure on a small log'
    [ -f "$log" ] || fail 'small log disappeared'
    [ "$(wc -c < "$log" | tr -d '[:space:]')" -eq 6 ] || fail 'small log was modified'
    count=$(find "$tmp" -type f ! -name cycle.log -print | wc -l | tr -d '[:space:]')
    [ "$count" -eq 0 ] || fail 'small log produced a segment'

    # An oversized log rotates to a new immutable segment, left uncompressed
    # because this run may still be appending to it.
    awk 'BEGIN { for (i = 0; i < 5000; i++) print "line of cycle output" }' > "$log"
    bytes=$(wc -c < "$log" | tr -d '[:space:]')
    rotate "$log" 1024 || fail 'rotate returned failure on an oversized log'
    [ ! -e "$log" ] || fail 'oversized log was not moved aside'
    newest=$(find "$tmp" -type f -name 'cycle.log.*' ! -name '*.gz' -print | sort | tail -n 1)
    [ -n "$newest" ] || fail 'no uncompressed segment created'
    [ "$(wc -c < "$newest" | tr -d '[:space:]')" -eq "$bytes" ] || fail 'rotated segment lost bytes'

    # The next run, with a fresh small log, compresses the closed segment
    # losslessly and leaves the new log in place.
    printf 'next\n' > "$log"
    rotate "$log" 4096 || fail 'rotate returned failure on the next run'
    [ -f "$log" ] || fail 'fresh log was removed'
    [ -f "$newest.gz" ] || fail 'closed segment was not compressed'
    [ "$(gzip -cd "$newest.gz" | wc -c | tr -d '[:space:]')" -eq "$bytes" ] || fail 'compressed segment lost bytes'

    # Repeated oversize rotations keep distinct segments (collision-safe) and
    # never delete a preserved segment.
    awk 'BEGIN { for (i = 0; i < 3000; i++) print "second oversized run" }' > "$log"
    rotate "$log" 1024 || fail 'second rotation failed'
    awk 'BEGIN { for (i = 0; i < 3000; i++) print "third oversized run" }' > "$log"
    rotate "$log" 1024 || fail 'third rotation failed'
    plain=$(find "$tmp" -type f -name 'cycle.log.*' ! -name '*.gz' -print | wc -l | tr -d '[:space:]')
    [ "$plain" -eq 1 ] || fail "expected exactly one live segment, got $plain"
    total=$(find "$tmp" -type f -name 'cycle.log.*' -print | wc -l | tr -d '[:space:]')
    [ "$total" -eq 3 ] || fail "expected three preserved segments, got $total"

    # A descriptor held open by the calling hook survives the rename: the
    # current run keeps appending to the same inode (the segment), while a
    # later fresh log is a different file.
    d2=$tmp/fdcase
    mkdir "$d2"
    log2=$d2/cycle.log
    awk 'BEGIN { for (i = 0; i < 3000; i++) print "held open line" }' > "$log2"
    exec 3>>"$log2"
    rotate "$log2" 1024 || fail 'fd-case rotation failed'
    printf 'appended after rotation\n' >&3
    exec 3>&-
    seg2=$(find "$d2" -type f -name 'cycle.log.*' ! -name '*.gz' -print)
    [ -n "$seg2" ] || fail 'fd case produced no segment'
    tail -n 1 "$seg2" | grep -q 'appended after rotation' ||
        fail 'open descriptor lost its writes after rename'
    printf 'fresh run\n' > "$log2"
    [ "$(cat "$log2")" = 'fresh run' ] || fail 'fresh log is not independent'

    rm -rf "$tmp"
    printf 'rotate-log selftest: ok\n'
}

case ${1:-} in
    --selftest) selftest ;;
    '') echo 'usage: rotate-log.sh LOG [MAX_BYTES] | --selftest' >&2; exit 2 ;;
    *) rotate "$1" "${2:-67108864}" ;;
esac
