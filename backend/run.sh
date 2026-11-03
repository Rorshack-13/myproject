#!/usr/bin/env bash
set -euo pipefail

if [[ "${1:-}" == "--simulation" ]]; then
    export SIMULATION=true
    shift
fi

exec uv run uvicorn src.app:app "$@"