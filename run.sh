#!/usr/bin/env bash
set -Eeuo pipefail
set -m  # у каждого фонового задания своя группа процессов, PID == PGID

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

BACKEND_ARGS=()
if [[ "${1:-}" == "--simulation" ]]; then
    BACKEND_ARGS+=(--simulation)
fi

BACKEND_PID=""
FRONTEND_PID=""

stop_group() {
    [[ -n "$1" ]] && kill -TERM -- "-$1" 2>/dev/null || true
}

cleanup() {
    trap - EXIT INT TERM
    echo "Останавливаем backend и frontend..."
    stop_group "$BACKEND_PID"
    stop_group "$FRONTEND_PID"
    wait 2>/dev/null || true
}

trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# stdin закрываем: фоновая группа, читающая из терминала, получила бы SIGTTIN
(
    cd "$ROOT_DIR/backend"
    exec bash run.sh ${BACKEND_ARGS[@]+"${BACKEND_ARGS[@]}"}
) </dev/null &
BACKEND_PID=$!

(
    cd "$ROOT_DIR/frontend"
    exec npm run dev
) </dev/null &
FRONTEND_PID=$!

status=0
wait -n || status=$?
exit "$status"