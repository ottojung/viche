#!/bin/sh
# Version-controlled, independently installed S6 entrypoints.
service_template() {
  case "${1:-}" in
viche) cat <<'SERVICE_TEMPLATE'
#!/bin/sh
# The S6 supervisor has a minimal PATH. Initialize Guix and user tools.
. /home/lubko/.profile
# Founder-directed throughput: frequently retry useful offices and sittings.
# The old host configuration waited 3600 seconds between cycles.
export VICHE_SITTING_INTERVAL_SECONDS=${VICHE_SITTING_INTERVAL_SECONDS:-180}
# S6 invokes the founder-controlled bootstrap directly.
export VICHE_TOWN_ROOT=/var/lib/lubko/wd/viche
export VICHE_SEATS_ROOT=/var/lib/lubko/wd/viche-seats
export VICHE_STATE_ROOT=/var/lib/lubko/wd/viche-state
# Town Hall ID is configured in the host's persistent service definition.
: "${VICHE_TOWNHALL_ID:?Set Town Hall issue number in S6 environment}"
exec /bin/sh /var/lib/lubko/from-host/viche-constitution/boot.sh
SERVICE_TEMPLATE
    ;;
viche-intake) cat <<'SERVICE_TEMPLATE'
#!/bin/sh
# Separate S6 service, not another parliament seat.
. /home/lubko/.profile
export VICHE_TOWN_ROOT=/var/lib/lubko/wd/viche
export VICHE_SEATS_ROOT=/var/lib/lubko/wd/viche-seats
export VICHE_STATE_ROOT=/var/lib/lubko/wd/viche-state
: "${VICHE_TOWNHALL_ID:?Set Town Hall issue in S6 environment}"
exec /bin/sh /var/lib/lubko/wd/viche/government/intake-watch.sh
SERVICE_TEMPLATE
    ;;
viche-recovery) cat <<'SERVICE_TEMPLATE'
#!/bin/sh
# Durable S6 service for independent general-purpose recovery agent.
# Only scheduling/availability live here: all repair decisions are AI work.
exec /bin/sh /var/lib/lubko/wd/viche/government/recovery-steward-service.sh
SERVICE_TEMPLATE
    ;;
viche-sentinel) cat <<'SERVICE_TEMPLATE'
#!/bin/sh
# S6 service entrypoint, independently versioned from the live government checkout.
. /home/lubko/.profile
export VICHE_SENTINEL_STATE=/var/lib/lubko/wd/viche-sentinel-state
: "${VICHE_TOWNHALL_ID:?Host must configure Viche Town Hall}"
exec /bin/sh /var/lib/lubko/wd/viche-sentinel/current/loop.sh
SERVICE_TEMPLATE
    ;;
  *) echo 'unknown Viche service' >&2; return 2;;
  esac
}
if [ "${1:-}" = --template ]; then
  shift
  [ "$#" -eq 1 ] || exit 2
  service_template "$1"
  exit $?
fi
set -eu
repo=${1:?Provide clean release checkout}
: "${VICHE_TOWNHALL_ID:?Host Town Hall ID required}"
[ -z "$(git -C "$repo" status --porcelain)" ] || exit 1
sha=$(git -C "$repo" rev-parse HEAD)
root=${VICHE_SENTINEL_ROOT:-/var/lib/lubko/wd/viche-sentinel}
services=${VICHE_SENTINEL_SERVICES:-/etc/services.d}
mkdir -p "$root/releases/$sha" "$services/viche-sentinel"
for file in check.sh loop.sh; do
  install -m 0555 "$repo/sentinel/$file" "$root/releases/$sha/$file"
  cmp "$repo/sentinel/$file" "$root/releases/$sha/$file"
done
if [ -L "$root/current" ]; then
  ln -s "$(readlink "$root/current")" "$root/previous.$sha"
fi
ln -s "releases/$sha" "$root/next.$$"
mv -Tf "$root/next.$$" "$root/current"
{ printf '#!/bin/sh\nexport VICHE_TOWNHALL_ID=%s\n' "$VICHE_TOWNHALL_ID"; service_template viche-sentinel | sed '1d'; } > "$services/viche-sentinel/run.next"
chmod 0755 "$services/viche-sentinel/run.next"
mv -f "$services/viche-sentinel/run.next" "$services/viche-sentinel/run"
printf 'Installed Sentinel %s\n' "$sha"
