#!/usr/bin/env bash
# Run the backend test suite. Extra arguments go to pytest (e.g. -k r1_ -v).
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f samples/08_timelog_valid.csv ] || python3 samples/make_samples.py >/dev/null
cd backend
python3 -m pytest -W ignore::DeprecationWarning "$@"
