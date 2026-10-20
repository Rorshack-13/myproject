import logging
from pathlib import Path

from src.application.commands import CommandRegistry, RunCommandUseCase, RunHub
from src.infrastructure.commands_config import load_commands
from src.infrastructure.shell_runner import ShellRunner
from src.presentation.commands_routes import commands_status, list_commands, run_command

from collections.abc import AsyncGenerator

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

from src.presentation.robot_routes import robot_state

from src.application.errors import ErrorHub
from src.infrastructure.fake_canary import FakeCanaryGateway
from src.presentation.errors_routes import errors_stream, list_errors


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

logging.basicConfig(level=logging.INFO)

BASE_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = BASE_DIR / "scripts"

registry = CommandRegistry(load_commands(BASE_DIR / "config" / "commands", SCRIPTS_DIR))
run_hub = RunHub()
error_hub = ErrorHub(FakeCanaryGateway())
run_uc = RunCommandUseCase(
    registry,
    ShellRunner(
        SCRIPTS_DIR,
        settings["commands"]["timeout_seconds"],
        settings["commands"].get("bash_path", "bash"),
    ),
    run_hub,
)


async def provide_session() -> AsyncGenerator[AsyncSession, None]:
    async with SessionFactory() as session:
        yield session


def provide_login_uc(session: AsyncSession) -> LoginUseCase:
    return LoginUseCase(
        users=PostgresUserRepository(session),
        hasher=hasher,
    )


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
        list_commands, 
        run_command,
        commands_status,
        robot_state,
        list_errors,
        errors_stream,
    ],
    dependencies={
        "session": Provide(provide_session),
        "login_uc": Provide(provide_login_uc, sync_to_thread=False),
        "registry": Provide(lambda: registry, sync_to_thread=False),
        "run_hub": Provide(lambda: run_hub, sync_to_thread=False),
        "run_uc": Provide(lambda: run_uc, sync_to_thread=False),
        "hub": Provide(lambda: error_hub, sync_to_thread=False),
    },
    on_app_init=[jwt_auth.on_app_init],
    on_startup=[error_hub.start],
    on_shutdown=[engine.dispose, run_uc.shutdown, error_hub.stop],
    cors_config=cors_config,
    debug=settings["app"]["debug"],
)