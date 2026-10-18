#!/usr/bin/env bash
set -euo pipefail
for arg in "$@"; do
  case "$arg" in
    --name=*) echo "Привет, ${arg#*=}" ;;
  esac
done
sleep 2