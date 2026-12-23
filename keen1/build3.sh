#!/bin/sh
# Build KEEN1.ATR, KEEN1.CAR and KEEN1.BIN into build3/ (see tools/build.py).
# Usage: sh build3.sh <Keen 1 v1.31 folder or zip> [--test]
cd "$(dirname "$0")" && exec python3 tools/build.py "$@"
