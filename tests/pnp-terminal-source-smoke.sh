#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
PYTHONPATH=$PWD python3 tests/pnp-terminal-source.py
