#!/bin/sh
# Hermetic PROTOTYPE of the single shared hold reader proposed for Act 35 §6(4).
# Not production code, not wired into any enforcing program. Research input only.
#
# Registry shape (Option B from the 2026-12-07 note):
#   $HOLD_ROOT/<office>/<hold-id>.hold   one file per hold, TSV key<TAB>value lines
# Required keys: owner, reason, start, expiry (epoch seconds), enforcement
# Optional keys: status (active|cleared|expired|renewed|replaced, default active),
#                protected (0|1, default 0), protected_by (office name)
#
# hold_is_active OFFICE [ROOT]
#   exit 0  blocked: at least one active, valid, unexpired hold
#   exit 1  not blocked: no hold, or only void/expired/inactive holds
#   exit 2  blocked fail-safe: registry unreadable or a record is malformed
# Reports a one-line reason on stdout for every non-trivial decision.
# No deletion, no writes. POSIX sh + awk only.

hold_is_active() {
  _h_office=$1
  _h_root=${2:-${HOLD_ROOT:-/var/lib/lubko/wd/viche-state/liveness/holds}}
  _h_now=$(date +%s)
  _h_dir=$_h_root/$_h_office

  # No directory at all is a genuine "no hold", not an unreadable registry.
  [ -e "$_h_dir" ] || return 1
  # A registry that exists but cannot be listed is a defect: never dispatch through it.
  if [ ! -d "$_h_dir" ] || [ ! -r "$_h_dir" ] || [ ! -x "$_h_dir" ]; then
    echo "HOLD-FAIL-SAFE office=$_h_office registry-unreadable"
    return 2
  fi

  _h_block=0
  _h_corrupt=0
  _h_seen=0
  for _h_f in "$_h_dir"/*; do
    # A directory with no entries: the literal glob is returned.
    [ -e "$_h_f" ] || continue
    _h_seen=1
    if [ -d "$_h_f" ]; then
      # Option B is flat. A nested directory means the registry was written by
      # something the reader does not understand: fail safe, never dispatch.
      _h_corrupt=1; echo "HOLD-CORRUPT office=$_h_office file=$(basename "$_h_f") unexpected-directory"; continue
    fi
    case $_h_f in
      *.hold) ;;
      *)
        # Legacy hold (office<TAB>id<TAB>invocation, no metadata) dropped into
        # the registry without conversion. Act 35 §6(3): void as a hold and must
        # not stop work, but it must be LOUD, not silently ignored by a *.hold glob.
        echo "HOLD-VOID-LEGACY office=$_h_office file=$(basename "$_h_f") unowned-legacy-format"
        continue ;;
    esac
    [ -r "$_h_f" ] || { _h_corrupt=1; echo "HOLD-CORRUPT office=$_h_office file=$(basename "$_h_f") unreadable"; continue; }

    # awk emits: STATUS<TAB>owner<TAB>expiry<TAB>protected<TAB>protected_by<TAB>enforcement
    # STATUS is one of: active, inactive, void, expired, malformed
    _h_line=$(awk -v now="$_h_now" -v office="$_h_office" '
      { i=index($0,"="); if (i==0) next; k=substr($0,1,i-1); v=substr($0,i+1); gsub(/\r$/,"",v)
        if (k=="owner") o=v
        else if (k=="reason") r=v
        else if (k=="start") s=v
        else if (k=="expiry") e=v
        else if (k=="enforcement") en=v
        else if (k=="status") st=v
        else if (k=="protected") p=v
        else if (k=="protected_by") pb=v }
      END {
        if (st=="" || st=="active") {
          if (o=="" || r=="" || s=="" || e=="" || en=="") { print "void\t" o "\t" e "\t" p "\t" pb "\t" en; exit }
          if (e !~ /^[0-9]+$/) { print "malformed\t" o "\t" e "\t" p "\t" pb "\t" en; exit }
          # Act 35 §2(5): a protected control is not subject to this Act expiry.
          # Protection counts only when a competent office other than the enforcer recorded it.
          if (e <= now && !(p==1 && pb!="" && pb!=office)) { print "expired\t" o "\t" e "\t" p "\t" pb "\t" en; exit }
          print "active\t" o "\t" e "\t" p "\t" pb "\t" en; exit
        }
        if (st=="cleared" || st=="expired" || st=="renewed" || st=="replaced") { print "inactive\t" o "\t" e "\t" p "\t" pb "\t" en; exit }
        print "malformed\t" o "\t" e "\t" p "\t" pb "\t" en
      }' "$_h_f")

    _h_status=$(printf '%s\n' "$_h_line" | cut -f1)
    _h_owner=$(printf '%s\n' "$_h_line" | cut -f2)
    _h_expiry=$(printf '%s\n' "$_h_line" | cut -f3)
    _h_prot=$(printf '%s\n' "$_h_line" | cut -f4)
    _h_pby=$(printf '%s\n' "$_h_line" | cut -f5)
    _h_name=$(basename "$_h_f")

    case $_h_status in
      active)
        # A hold may not finally certify itself as protected. If the only
        # claimant is the enforcing office, it stays an administrative hold.
        if [ "$_h_prot" = 1 ] && [ -n "$_h_pby" ] && [ "$_h_pby" != "$_h_office" ]; then
          _h_block=1; echo "HOLD-BLOCK office=$_h_office file=$_h_name protected-by=$_h_pby expiry=$_h_expiry"
        else
          _h_block=1; echo "HOLD-BLOCK office=$_h_office file=$_h_name owner=$_h_owner expiry=$_h_expiry"
        fi
        ;;
      void)
        # Act 35 §6(3): void as a hold, referred and reported, but must not stop work.
        echo "HOLD-VOID office=$_h_office file=$_h_name missing-required-field"
        ;;
      expired)
        echo "HOLD-EXPIRED office=$_h_office file=$_h_name expiry=$_h_expiry"
        ;;
      inactive)
        ;;
      *)
        _h_corrupt=1; echo "HOLD-CORRUPT office=$_h_office file=$_h_name unparseable"
        ;;
    esac
  done

  [ "$_h_seen" = 1 ] || return 1
  [ "$_h_corrupt" = 1 ] && return 2
  [ "$_h_block" = 1 ] && return 0
  return 1
}
