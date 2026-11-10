#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

if [[ "${1:-}" == "--simulation" ]]; then
    export SIMULATION=true
    shift
fi

command -v uv >/dev/null || { echo "uv не найден в PATH" >&2; exit 1; }

if [[ ! -f .env && -z "${JWT_SECRET:-}" ]]; then
    echo "Нет backend/.env (скопируйте .env.example и задайте JWT_SECRET)" >&2
    exit 1
fi

exec uv run uvicorn src.app:app "$@"