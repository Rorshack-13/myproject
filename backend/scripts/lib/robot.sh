#!/usr/bin/env bash
ROBOT_URL="${ROBOT_URL:-http://127.0.0.1:9000}"

# robot_post /путь '{"json": 1}'
robot_post() {
  curl -fsS --max-time 60 -X POST "$ROBOT_URL$1" \
    -H 'Content-Type: application/json' -d "$2" > /dev/null
}

# get_arg --flag "$@"  -> значение из --flag=значение
get_arg() {
  local name="$1"; shift
  for a in "$@"; do
    case "$a" in "$name"=*) echo "${a#*=}"; return ;; esac
  done
}

is_number() { [[ "$1" =~ ^-?[0-9]+([.][0-9]+)?$ ]]; }