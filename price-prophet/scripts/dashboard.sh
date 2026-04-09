#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

echo "Starting Price Prophet Dashboard..."

if command -v uv &>/dev/null; then
  uv sync --extra dashboard --quiet
  PY="uv run python"
else
  pip3 install -e ".[dashboard]" --quiet
  PY="python3"
fi
[ ! -d dashboard/frontend/node_modules ] && (cd dashboard/frontend && npm install --silent)

$PY dashboard/backend/server.py &
API_PID=$!
(cd dashboard/frontend && npm run dev) &
FRONT_PID=$!

echo ""
echo "  Dashboard: http://localhost:3001"
echo "  API:       http://localhost:8585"
echo "  Press Ctrl+C to stop"

trap "kill $API_PID $FRONT_PID 2>/dev/null; exit 0" INT TERM
wait
