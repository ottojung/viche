#!/bin/sh
set -eu
cd "$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)"
python3 tests/pnp-batch-readiness.py

python3 tests/pnp-lease-clock.py
