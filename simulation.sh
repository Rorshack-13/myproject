#!/usr/bin/env bash
set -Eeuo pipefail

BASE_URL="http://127.0.0.1:8000"
ORIGIN="http://127.0.0.1:3000"

CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/myproject"
CREDENTIAL_FILE="$CONFIG_DIR/simulation-credential"

ACTION="${1:-}"

case "$ACTION" in
    on)     ENDPOINT="/simulation/enable";  METHOD="POST" ;;
    off)    ENDPOINT="/simulation/disable"; METHOD="POST" ;;
    status) ENDPOINT="/simulation/status";  METHOD="GET" ;;
    *)
        echo "Использование: bash simulation.sh [on|off|status]" >&2
        exit 1
        ;;
esac

for tool in curl python3; do
    command -v "$tool" >/dev/null || { echo "Требуется $tool" >&2; exit 1; }
done

mkdir -p "$CONFIG_DIR"
chmod 700 "$CONFIG_DIR"

if [[ -f "$CREDENTIAL_FILE" ]]; then
    mapfile -t CREDENTIALS < "$CREDENTIAL_FILE"
    if [[ ${#CREDENTIALS[@]} -lt 2 ]]; then
        echo "Файл $CREDENTIAL_FILE повреждён, удалите его" >&2
        exit 1
    fi
    EMAIL="${CREDENTIALS[0]}"
    PASSWORD="${CREDENTIALS[1]}"
else
    [[ -t 0 ]] || { echo "Нет сохранённых данных: запустите в терминале" >&2; exit 1; }
    read -r -p "Email: " EMAIL
    read -r -s -p "Password: " PASSWORD
    echo
    [[ -n "$EMAIL" && -n "$PASSWORD" ]] || { echo "Пустые данные" >&2; exit 1; }

    (
        umask 077
        printf '%s\n%s\n' "$EMAIL" "$PASSWORD" > "$CREDENTIAL_FILE"
    )
fi

COOKIE_JAR="$(mktemp)"
trap 'rm -f "$COOKIE_JAR"' EXIT

# Данные идут через переменные окружения и stdin, а не через argv
LOGIN_JSON="$(EMAIL="$EMAIL" PASSWORD="$PASSWORD" python3 -c \
    'import json, os; print(json.dumps({"email": os.environ["EMAIL"], "password": os.environ["PASSWORD"]}))')"
unset EMAIL PASSWORD CREDENTIALS

echo "Авторизация..."
if ! curl -fsS --max-time 10 \
    -c "$COOKIE_JAR" \
    -H "Origin: $ORIGIN" \
    -H "Content-Type: application/json" \
    --data-binary @- \
    "$BASE_URL/auth/login" <<<"$LOGIN_JSON" > /dev/null
then
    echo "Не удалось войти. Если пароль менялся, удалите $CREDENTIAL_FILE (лимит: 5 входов в минуту)" >&2
    exit 1
fi
unset LOGIN_JSON

echo "Выполняем команду..."
curl -fsS --max-time 10 \
    -b "$COOKIE_JAR" \
    -H "Origin: $ORIGIN" \
    -X "$METHOD" \
    "$BASE_URL$ENDPOINT"
echo