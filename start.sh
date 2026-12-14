#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-8000}"

if [ ! -d ".venv" ]; then
  echo "[setup] Creating Python environment with uv..."
  uv sync
fi

if [ ! -f "frontend/dist/index.html" ]; then
  echo "[setup] Building frontend..."
  (cd frontend && npm install && npm run build)
fi

echo "[start] Launching Muse AI Video Studio at http://${HOST}:${PORT}"
exec uv run uvicorn backend.main:app --host "$HOST" --port "$PORT"
