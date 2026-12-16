#!/usr/bin/env bash
# Wipe the database and reload the invented demo data.
set -euo pipefail
cd "$(dirname "$0")/../backend"
python3 -m app.reset_demo
