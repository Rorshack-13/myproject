import os
from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from uuid import uuid4

from litestar import Litestar, get, post
from litestar.config.cors import CORSConfig
from litestar.di import Provide
from litestar.exceptions import NotFoundException
from msgspec import Struct
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.login import LoginUseCase
from src.config import settings
from src.domain.users import User, UserRank, UserRole
from src.infrastructure.auth import Argon2Hasher
from src.infrastructure.db.engine import SessionFactory, engine
from src.infrastructure.db.users_repo import PostgresUserRepository
from src.presentation.auth_routes import login, logout, me
from src.presentation.security import jwt_auth, requires_role


class TaskIn(Struct):
    title: str


class Task(Struct):
    id: int
    title: str
    done: bool


tasks: list[Task] = [
    Task(id=1, title="Настроить backend", done=True),
    Task(id=2, title="Настроить frontend", done=False),
]
next_id = 3

hasher = Argon2Hasher()
only_commands = [requires_role(UserRole.COMMANDS)]


async def provide_session() -> AsyncGenerator[AsyncSession, None]:
    async with SessionFactory() as session:
        yield session


def provide_login_uc(session: AsyncSession) -> LoginUseCase:
    return LoginUseCase(
        users=PostgresUserRepository(session),
        hasher=hasher,
    )


async def seed_user() -> None:
    email = os.environ.get("SEED_EMAIL")
    password = os.environ.get("SEED_PASSWORD")

    if not email or not password:
        return

    email = email.strip().lower()

    async with SessionFactory() as session:
        repo = PostgresUserRepository(session)

        if await repo.get_by_email(email):
            return

        now = datetime.now(UTC)
        user = User(
            id=uuid4(),
            email=email,
            password_hash=hasher.hash(password),
            roles=[UserRole.COMMANDS],
            rank=UserRank.BASIC,
            created_at=now,
            updated_at=now,
        )
        await repo.add(user)


@get("/")
async def health() -> dict[str, str]:
    return {"status": "ok", "app": settings["app"]["name"]}


@get("/tasks", guards=only_commands)
async def list_tasks() -> list[Task]:
    return tasks


@post("/tasks", guards=only_commands)
async def create_task(data: TaskIn) -> Task:
    global next_id

    task = Task(id=next_id, title=data.title, done=False)
    tasks.append(task)
    next_id += 1
    return task


@get("/tasks/{task_id:int}", guards=only_commands)
async def get_task(task_id: int) -> Task:
    for task in tasks:
        if task.id == task_id:
            return task

    raise NotFoundException(detail=f"Задача с id={task_id} не найдена")


cors_config = CORSConfig(
    allow_origins=settings["cors"]["allowed_origins"],
    allow_credentials=True,
)

app = Litestar(
    route_handlers=[
        health,
        list_tasks,
        create_task,
        get_task,
        login,
        logout,
        me,
    ],
    dependencies={
        "session": Provide(provide_session),
        "login_uc": Provide(provide_login_uc, sync_to_thread=False),
    },
    on_app_init=[jwt_auth.on_app_init],
    on_startup=[seed_user],
    on_shutdown=[engine.dispose],
    cors_config=cors_config,
    debug=settings["app"]["debug"],
)