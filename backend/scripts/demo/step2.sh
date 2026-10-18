#!/usr/bin/env bash
set -euo pipefail
DELAY=2
FAIL=false
for arg in "$@"; do
  case "$arg" in
    --delay=*) DELAY="${arg#*=}" ;;
    --fail) FAIL=true ;;
  esac
done
sleep "$DELAY"
if [ "$FAIL" = true ]; then
  echo "искусственная ошибка" >&2
  exit 3
fi