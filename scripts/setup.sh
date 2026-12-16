#!/usr/bin/env bash
# Install backend and frontend dependencies and build the sample files. Safe to run again.
set -euo pipefail
cd "$(dirname "$0")/.."
echo "==> Python packages"
python3 -m pip install --quiet --upgrade pip
python3 -m pip install --quiet -r backend/requirements.txt
echo "==> Node packages"
npm --prefix frontend install --no-audit --no-fund --silent
echo "==> Sample upload files (samples/)"
python3 samples/make_samples.py
echo "Setup done. Start the app with: bash scripts/start-dev.sh"
