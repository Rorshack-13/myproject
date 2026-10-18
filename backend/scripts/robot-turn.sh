#!/usr/bin/env bash
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib/robot.sh"

ANGLE="$(get_arg --angle "$@")"
is_number "$ANGLE" || { echo "angle должен быть числом" >&2; exit 2; }
robot_post /turn "{\"angle\": $ANGLE}"