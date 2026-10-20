# Myproject

Backend на Litestar + frontend на Nuxt.

## Запуск проекта

### Backend

cd backend
uv run --env-file .env uvicorn src.app:app

sim:
uv run uvicorn sim.robot_sim:app --host 127.0.0.1 --port 9000

Backend: http://127.0.0.1:8000

### Frontend

Во втором терминале:


cd frontend
npm run dev

Frontend: http://127.0.0.1:3000

> `.venv` вручную активировать не нужно — `uv run` использует виртуальное окружение проекта.

## Первый запуск

### Backend

```powershell
cd backend
uv sync
```

Создать `backend/.env`:

```env
JWT_SECRET=ваш_секрет
```

### Frontend

```powershell
cd frontend
npm install
```

## Git

Из корня проекта:

```powershell
git status
git add .
git commit -m "Описание изменений"
git push
```

Получить изменения:

```powershell
git pull
```

## Полезные команды

Проверить `.env`:

```powershell
git check-ignore -v backend/.env
```

Остановить сервер:

```text
Ctrl + C
```

## Документация

Техническое задание и архитектура проекта:

```text
docs/TZ.md
```

## Важно

Не коммитить и не отправлять:

* `.env`
* `.venv/`
* `__pycache__/`
* секреты, пароли и токены

linux

sudo apt update
sudo apt install -y git curl nodejs npm
curl -LsSf https://astral.sh/uv/install.sh | sh
