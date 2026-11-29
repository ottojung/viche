#!/bin/sh
# Hermetic wrapper: the Act 31 slot-accounting test uses only a temp git repo.
set -eu
here=$(CDPATH= cd "$(dirname "$0")" && pwd -P)
exec python3 "$here/integrator-slot-consumption.py"
