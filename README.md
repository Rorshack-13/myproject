# Myproject

Backend на Litestar + frontend на Nuxt.

## Установка на Linux (Debian)

### 1. Установить необходимые инструменты

```bash
sudo apt update
sudo apt install -y git curl nodejs npm
```

Установить `uv`:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Перезапустить терминал или обновить PATH:

```bash
source "$HOME/.local/bin/env"
```

Проверить установку:

```bash
git --version
node --version
npm --version
uv --version
```

### 2. Получить проект

Клонировать оба репозитория в одну папку `myproject`:

```bash
mkdir myproject
cd myproject

git clone <URL_BACKEND_REPOSITORY> backend
git clone <URL_FRONTEND_REPOSITORY> frontend
```

### 3. Настроить Backend

```bash
cd backend
uv sync
```

Создать файл `.env`:

```env
JWT_SECRET=ваш_секрет
```

Запуск backend выполняется из корня проекта:

```bash
cd ..
bash run.sh
```
uv run litestar --app src.app:app run


### 4. Настроить Frontend

В отдельном терминале:

```bash
cd myproject/frontend
npm install
```

Frontend: http://127.0.0.1:3000

Backend: http://127.0.0.1:8000

## Управление симуляцией

Сервер должен быть запущен.

Из корня проекта:

```bash
bash simulation.sh status
bash simulation.sh on
bash simulation.sh off
```

Симуляцию можно включать и выключать без перезапуска backend.

## Обновление проекта

Выполнять отдельно в каждом репозитории:

```bash
cd backend
git pull

cd ../frontend
git pull
```

## Проверка Backend

```bash
cd backend
uv run ruff check .
uv run basedpyright
```

## Остановка проекта

В терминале, где запущен `run.sh`:

```text
Ctrl + C
```

## Важно

Не коммитить и не отправлять:

- `.env`
- `.venv/`
- `__pycache__/`
- секреты, пароли и токены

Техническое задание и архитектура проекта: `docs/TZ.md`.