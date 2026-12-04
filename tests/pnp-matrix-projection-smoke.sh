#!/bin/sh
set -eu
cd "$(CDPATH= cd "$(dirname "$0")/.." && pwd -P)"
PYTHONPATH="$PWD" python3 missions/pnp/lbcert/research/matrix_core_elimination/test_projection.py
