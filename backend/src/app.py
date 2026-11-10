import asyncio
import logging
import os
import shutil
from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from alembic.config import Config
from litestar import Litestar, get
from litestar.config.cors import CORSConfig
from litestar.di import Provide
from sqlalchemy.ext.asyncio import AsyncSession

from alembic import command
from src.application.commands import CommandRegistry, RunCommandUseCase, RunHub
from src.application.create_refresh_session import CreateRefreshSessionUseCase
from src.application.errors import ErrorHub
from src.application.login import LoginUseCase
from src.application.refresh_session import RefreshSessionUseCase
from src.application.robot_service import RobotService
from src.application.simulation.fake_canary import FakeCanaryGateway
from src.application.simulation.manager import SimulationManager
from src.application.simulation.robot_simulation import RobotSimulation
from src.application.simulation.step_runner import SimulationStepRunner
from src.application.simulation.switchable_canary import SwitchableCanaryGateway
from src.application.simulation.switchable_runner import SwitchableRunner
from src.config import settings
from src.domain.users import User, UserRank, UserRole
from src.infrastructure.auth import Argon2Hasher
from src.infrastructure.commands_config import load_commands
from src.infrastructure.db.engine import SessionFactory, engine
from src.infrastructure.db.refresh_sessions_repo import SqlRefreshSessionRepository
from src.infrastructure.db.users_repo import SqlUserRepository
from src.infrastructure.shell_runner import ShellRunner
from src.presentation.auth_routes import login, logout, me, refresh
from src.presentation.commands_routes import commands_status, list_commands, run_command
from src.presentation.errors_routes import errors_stream, list_errors
from src.presentation.robot_routes import robot_state, robot_stream
from src.presentation.security import jwt_auth, requires_role
from src.presentation.simulation_routes import (
    disable_simulation,
    enable_simulation,
    simulation_status,
)

hasher = Argon2Hasher()
only_commands = [requires_role(UserRole.COMMANDS)]

logging.basicConfig(level=logging.INFO)

BASE_DIR = Path(__file__).resolve().parent.parent


def upgrade_database() -> None:
    alembic_cfg = Config(str(BASE_DIR / "alembic.ini"))
    alembic_cfg.set_main_option(
        "script_location",
        str(BASE_DIR / "alembic"),
    )
    command.upgrade(alembic_cfg, "head")


async def run_migrations() -> None:
    try:
        await asyncio.to_thread(upgrade_database)
    except Exception:
        logging.exception("MIGRATIONS: failed")
        raise


SCRIPTS_DIR = BASE_DIR / "scripts"

requested_bash = settings.bash_path or "bash"
bash_path = shutil.which(requested_bash)

if bash_path is None:
    raise RuntimeError(
        f"Bash не найден: {requested_bash!r}. "
        "Установите bash или задайте BASH_PATH в backend/.env"
    )


registry = CommandRegistry(
    load_commands(BASE_DIR / "config" / "commands", SCRIPTS_DIR)
)
run_hub = RunHub()

simulation_manager = SimulationManager(enabled=settings.simulation)
robot_simulation = RobotSimulation()
simulation_manager.add_listener(robot_simulation.publish)
robot_service = RobotService(robot_simulation, simulation_manager)

runner = SwitchableRunner(
    simulation_manager,
    SimulationStepRunner(robot_service),
    ShellRunner(SCRIPTS_DIR, settings.timeout_seconds, bash_path, settings.robot_url),
)

error_hub = ErrorHub(
    SwitchableCanaryGateway(
        simulation_manager,
        FakeCanaryGateway(),
    )
)

logging.info("Simulation mode: %s", simulation_manager.enabled)

run_uc = RunCommandUseCase(registry, runner, run_hub)


async def provide_session() -> AsyncGenerator[AsyncSession]:
    async with SessionFactory() as session:
        yield session


def provide_login_uc(session: AsyncSession) -> LoginUseCase:
    return LoginUseCase(
        users=SqlUserRepository(session),
        hasher=hasher,
    )


def provide_create_refresh_session_uc(
    session: AsyncSession,
) -> CreateRefreshSessionUseCase:
    return CreateRefreshSessionUseCase(
        sessions=SqlRefreshSessionRepository(session),
        refresh_ttl_days=settings.refresh_ttl_days,
    )

def provide_refresh_session_uc(
    session: AsyncSession,
) -> RefreshSessionUseCase:
    return RefreshSessionUseCase(
        sessions=SqlRefreshSessionRepository(session),
    )

async def seed_user() -> None:
    if not settings.debug:
        return

    email = os.environ.get("SEED_EMAIL")
    password = os.environ.get("SEED_PASSWORD")

    if not email or not password:
        return

    email = email.strip().lower()

    async with SessionFactory() as session:
        repo = SqlUserRepository(session)

        if await repo.get_by_email(email):
            return

        now = datetime.now(UTC)

        await repo.add(
            User(
                id=uuid4(),
                email=email,
                password_hash=hasher.hash(password),
                roles=[UserRole.COMMANDS],
                rank=UserRank.BASIC,
                created_at=now,
                updated_at=now,
            )
        )


@get("/")
async def health() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name}


cors_config = CORSConfig(
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
)


app = Litestar(
    route_handlers=[
        health,
        login,
        logout,
        me,
        refresh,
        list_commands,
        run_command,
        commands_status,
        robot_state,
        robot_stream,
        list_errors,
        errors_stream,
        simulation_status,
        enable_simulation,
        disable_simulation,
    ],
    dependencies={
        "session": Provide(provide_session),
        "login_uc": Provide(provide_login_uc, sync_to_thread=False),
        "registry": Provide(lambda: registry, sync_to_thread=False),
        "run_hub": Provide(lambda: run_hub, sync_to_thread=False),
        "run_uc": Provide(lambda: run_uc, sync_to_thread=False),
        "hub": Provide(lambda: error_hub, sync_to_thread=False),
        "create_refresh_session_uc": Provide(
            provide_create_refresh_session_uc,
            sync_to_thread=False,
        ),
        "refresh_session_uc": Provide(
            provide_refresh_session_uc,
            sync_to_thread=False,
        ),
        "robot_service": Provide(
            lambda: robot_service,
            sync_to_thread=False,
        ),
        "simulation_manager": Provide(
            lambda: simulation_manager,
            sync_to_thread=False,
        ),
    },
    on_app_init=[jwt_auth.on_app_init],
    on_startup=[run_migrations, seed_user, error_hub.start],
    on_shutdown=[engine.dispose, run_uc.shutdown, error_hub.stop],
    cors_config=cors_config,
    debug=settings.debug,
)