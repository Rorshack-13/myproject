#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

cleanup() {
    echo "Останавливаем backend и frontend..."
    kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
    wait "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
}

(
    cd "$ROOT_DIR/backend"
    uv run bash run.sh
) &
BACKEND_PID=$!

(
    cd "$ROOT_DIR/frontend"
    npm run dev
) &
FRONTEND_PID=$!

trap cleanup EXIT INT TERM

wait -n "$BACKEND_PID" "$FRONTEND_PID"