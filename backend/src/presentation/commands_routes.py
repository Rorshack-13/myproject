from datetime import datetime
from typing import Annotated, Any

import msgspec
from litestar import Request, get, post, websocket
from litestar.connection import ASGIConnection, WebSocket
from litestar.datastructures import State
from litestar.exceptions import (
    HTTPException,
    NotFoundException,
    PermissionDeniedException,
    ValidationException,
    WebSocketDisconnect,
)
from litestar.handlers.base import BaseRouteHandler
from litestar.security.jwt import Token
from msgspec import Meta, Struct

from src.application.commands import (
    CommandBusy,
    CommandNotFound,
    CommandRegistry,
    RunCommandUseCase,
    RunHub,
)
from src.config import settings
from src.domain.commands import CommandRun, InvalidParams
from src.domain.users import UserRole
from src.presentation.security import Principal, requires_role
from src.presentation.ws import pump

only_commands = [requires_role(UserRole.COMMANDS)]
ALLOWED_ORIGINS: frozenset[str] = frozenset(settings.allowed_origins)


def require_known_origin(
    connection: ASGIConnection[BaseRouteHandler, Principal, Token, State],
    _: BaseRouteHandler,
) -> None:
    if connection.headers.get("origin") not in ALLOWED_ORIGINS:
        raise PermissionDeniedException("Недопустимый источник запроса")


class ParamOut(Struct):
    name: str
    flag: str
    type: str
    required: bool


class CommandOut(Struct):
    name: str
    title: str
    steps: list[str]
    params: list[ParamOut]


class StepOut(Struct):
    name: str
    status: str


class RunOut(Struct):
    id: str
    command: str
    status: str
    steps: list[StepOut]
    created_at: datetime
    finished_at: datetime | None
    error: str | None


class RunIn(Struct):
    params: Annotated[dict[str, Any], Meta(max_length=20)] = msgspec.field(
        default_factory=dict
    )


def to_run_out(run: CommandRun) -> RunOut:
    return RunOut(
        id=str(run.id),
        command=run.command_name,
        status=run.status.value,
        steps=[StepOut(s.name, s.status.value) for s in run.steps],
        created_at=run.created_at,
        finished_at=run.finished_at,
        error=run.error,
    )


@get("/commands", guards=only_commands)
async def list_commands(registry: CommandRegistry) -> list[CommandOut]:
    return [
        CommandOut(
            name=c.name,
            title=c.title,
            steps=list(c.step_names),
            params=[
                ParamOut(p.name, p.flag, p.type.value, p.required)
                for p in c.params
            ],
        )
        for c in registry.active()
    ]


@post(
    "/commands/{name:str}/run",
    guards=[*only_commands, require_known_origin],  # pyright: ignore[reportArgumentType]
    status_code=202,
)
async def run_command(
    name: str,
    data: RunIn,
    request: Request[Principal, Token, Any],
    run_uc: RunCommandUseCase,
) -> RunOut:
    try:
        run = run_uc.start(name, data.params, request.user.id)
    except CommandNotFound:
        raise NotFoundException("Команда не найдена") from None
    except InvalidParams as e:
        raise ValidationException(str(e)) from None
    except CommandBusy:
        raise HTTPException(
            status_code=409,
            detail="Команда уже выполняется",
        ) from None

    return to_run_out(run)


@websocket("/commands/status", guards=only_commands)  # pyright: ignore[reportArgumentType]
async def commands_status(
    socket: WebSocket[Principal, Token, State],
    run_hub: RunHub,
    command: str | None = None,
) -> None:
    if socket.headers.get("origin") not in ALLOWED_ORIGINS:
        await socket.close(code=1008)
        return

    await socket.accept()
    queue = run_hub.subscribe()

    try:
        for item in run_hub.snapshot(command):
            await socket.send_json(to_run_out(item))

        async def send(run: CommandRun) -> None:
            if command is None or run.command_name == command:
                await socket.send_json(to_run_out(run))

        await pump(socket, queue, send)
    except WebSocketDisconnect:
        pass
    finally:
        run_hub.unsubscribe(queue)