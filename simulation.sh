
#!/usr/bin/env bash
set -Eeuo pipefail

BASE_URL="http://127.0.0.1:8000"
ORIGIN="http://127.0.0.1:3000"

CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/myproject"
CREDENTIAL_FILE="$CONFIG_DIR/simulation-credential"

ACTION="${1:-}"

case "$ACTION" in
    on)     ENDPOINT="/simulation/enable"; METHOD="POST" ;;
    off)    ENDPOINT="/simulation/disable"; METHOD="POST" ;;
    status) ENDPOINT="/simulation/status"; METHOD="GET" ;;
    *)
        echo "Использование: bash simulation.sh [on|off|status]"
        exit 1
        ;;
esac

# Создаём папку для учётных данных
mkdir -p "$CONFIG_DIR"
chmod 700 "$CONFIG_DIR"

# Получаем или запрашиваем учётные данные
if [[ -f "$CREDENTIAL_FILE" ]]; then
    mapfile -t CREDENTIALS < "$CREDENTIAL_FILE"
    EMAIL="${CREDENTIALS[0]}"
    PASSWORD="${CREDENTIALS[1]}"
else
    read -r -p "Email: " EMAIL
    read -r -s -p "Password: " PASSWORD
    echo

    (
        umask 077
        printf '%s\n%s\n' "$EMAIL" "$PASSWORD" > "$CREDENTIAL_FILE"
    )
fi

# Временный файл для cookie
COOKIE_JAR=$(mktemp)
trap 'rm -f "$COOKIE_JAR"; unset PASSWORD' EXIT

LOGIN_JSON=$(python3 -c \
    'import json,sys; print(json.dumps({"email":sys.argv[1],"password":sys.argv[2]}))' \
    "$EMAIL" "$PASSWORD")

unset EMAIL

echo "Авторизация..."

curl -fsS \
    -c "$COOKIE_JAR" \
    -H "Origin: $ORIGIN" \
    -H "Content-Type: application/json" \
    -d "$LOGIN_JSON" \
    "$BASE_URL/auth/login" > /dev/null

unset LOGIN_JSON PASSWORD

echo "Выполняем команду..."

curl -fsS \
    -b "$COOKIE_JAR" \
    -H "Origin: $ORIGIN" \
    -X "$METHOD" \
    "$BASE_URL$ENDPOINT"

echo
