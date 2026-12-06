#!/bin/sh
# Independent persistent controller, not an Executive model turn.
set -eu
. "$(dirname "$0")/runtime.sh"
export PATH=/home/lubko/.local/bin:/home/lubko/.elan/bin:/var/guix/profiles/per-user/user1/guix-profile/bin:/run/current-system/profile/bin:$PATH
export PNP_STAFFING_DAEMON=1
cd "$town"
dir="$PNP_STATE_ROOT/staffing"
mkdir -p "$dir"
exec 9>"$dir/loop.lock"
if [ "${1:-}" = supervised ]; then
    flock 9
else
    flock -n 9 || exit 0
fi
while [ -f missions/pnp/staffing/controller.py ]; do
    # Re-read code and policy on each pass. No long-running Python process
    # pins an old implementation after a canonical deployment.
    timeout -k 5 180 python3 -m missions.pnp.staffing.controller tick >/dev/null || :
    # No staffing tick owns staff.lock at this boundary. Offer a bounded
    # maintenance turn before the next tick, without ending existing agents.
    # The independent cycle uses this same retention lock.
    now=$(date -u +%s)
    last=$(cat "$dir/last-retention-turn" 2>/dev/null || printf 0)
    case "$last" in ''|*[!0-9]*) last=0;; esac
    if [ "$((now - last))" -ge 120 ]; then
        mkdir -p "$PNP_STATE_ROOT/cache"
        if flock -n "$PNP_STATE_ROOT/cache/retention.lock" \
            timeout -k 3 45 python3 -m missions.pnp.retention --pressure-turn \
            >"$PNP_STATE_ROOT/cache/pressure-retention.log" 2>&1; then
            printf '%s\n' "$now" >"$dir/last-retention-turn"
        fi
        # Orphaned terminal worktrees cannot be compacted by git (their admin
        # directory is gone), so only exact-content reclamation can reclaim
        # them. It pins every file under a durable ref before removal and is
        # bounded and lock-respecting like the pressure turn. This boundary is
        # the one place the staffing controller does not hold the launch lock.
        flock -n "$PNP_STATE_ROOT/cache/retention.lock" \
            timeout -k 3 30 python3 -m missions.pnp.retention --reclaim-orphans \
                --limit 20 --seconds 20 \
            >"$PNP_STATE_ROOT/cache/orphan-retention.log" 2>&1 || :
    fi
    # Keep the log bounded via journaling in SQLite, not per-tick append.
    interval=$(python3 -c 'from missions.pnp.staffing.policy import load; print(load()["interval"])' 2>/dev/null) || interval=5
    if [ "${1:-}" != supervised ] && [ -d /run/service/viche-pnp-staffing ]; then
        exit 0
    fi
    sleep "$interval"
done
