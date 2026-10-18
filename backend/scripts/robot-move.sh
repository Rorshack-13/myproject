#!/usr/bin/env bash
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib/robot.sh"

DISTANCE="$(get_arg --distance "$@")"
is_number "$DISTANCE" || { echo "distance должен быть числом" >&2; exit 2; }
robot_post /move "{\"distance\": $DISTANCE}"