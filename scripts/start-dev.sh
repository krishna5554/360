#!/usr/bin/env bash
# Start Project 360 for development:
#   API (FastAPI + uvicorn) on http://localhost:8000
#   UI  (React + Vite)      on http://localhost:5173  <- open this one
# Options:
#   --reset   reload fresh demo data before starting
set -euo pipefail
cd "$(dirname "$0")/.."

if ! python3 -c "import fastapi, uvicorn, sqlalchemy, openpyxl" 2>/dev/null || [ ! -d frontend/node_modules ]; then
  echo "==> First run: installing dependencies"
  bash scripts/setup.sh
fi

if [ "${1:-}" = "--reset" ]; then
  echo "==> Resetting demo data"
  bash scripts/reset-demo.sh
fi

cleanup() { kill 0 2>/dev/null || true; }
trap cleanup EXIT INT TERM

echo "==> Starting API on port 8000"
(cd backend && python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload) &

echo "==> Starting UI on port 5173"
npm --prefix frontend run dev -- --host 0.0.0.0 &

sleep 3
if [ -n "${CODESPACE_NAME:-}" ]; then
  URL="https://${CODESPACE_NAME}-5173.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-app.github.dev}"
else
  URL="http://localhost:5173"
fi
cat <<MSG

  Project 360 is starting.
  Open: $URL
  Sign in with any demo user, password Project360!  (e.g. admin@sandhata.com)
  Press Ctrl+C to stop.

MSG
wait
