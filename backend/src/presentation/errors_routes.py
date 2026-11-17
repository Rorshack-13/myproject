from datetime import datetime

from litestar import get, websocket
from litestar.connection import WebSocket
from litestar.datastructures import State
from litestar.exceptions import WebSocketDisconnect
from litestar.security.jwt import Token
from msgspec import Struct

from src.application.errors import ErrorHub
from src.application.simulation.manager import SimulationManager
from src.config import settings
from src.domain.errors import ErrorGroup
from src.domain.users import UserRole
from src.presentation.security import Principal, requires_role
from src.presentation.ws import pump

only_commands = [requires_role(UserRole.COMMANDS)]
ALLOWED_ORIGINS: set[str] = set(settings.allowed_origins)


class ErrorGroupOut(Struct):
    code: str
    level: str
    system: str
    count: int
    last_seen: datetime
    last_message: str

class ErrorsSnapshot(Struct):
    enabled: bool
    groups: list[ErrorGroupOut]

def to_out(groups: list[ErrorGroup]) -> list[ErrorGroupOut]:
    return [
        ErrorGroupOut(
            code=g.code,
            level=g.level.name.lower(),
            system=g.system,
            count=g.count,
            last_seen=g.last_seen,
            last_message=g.last_message,
        )
        for g in groups
    ]


@get("/errors", guards=only_commands)  # pyright: ignore[reportArgumentType]
async def list_errors(
    hub: ErrorHub,
    simulation_manager: SimulationManager,
) -> ErrorsSnapshot:
    return ErrorsSnapshot(
        enabled=simulation_manager.enabled,
        groups=to_out(hub.snapshot()),
    )


@websocket("/errors/stream", guards=only_commands)  # pyright: ignore[reportArgumentType]
async def errors_stream(
    socket: WebSocket[Principal, Token, State],
    hub: ErrorHub,
    simulation_manager: SimulationManager,
) -> None:
    if socket.headers.get("origin") not in ALLOWED_ORIGINS:
        await socket.close(code=1008)
        return

    await socket.accept()
    queue = hub.subscribe()

    try:
        await socket.send_json(
            ErrorsSnapshot(
                enabled=simulation_manager.enabled,
                groups=to_out(hub.snapshot()),
                )
        )

        async def send(_: None) -> None:
            await socket.send_json(
                ErrorsSnapshot(
                    enabled=simulation_manager.enabled,
                    groups=to_out(hub.snapshot()),
                    )
            )

        await pump(socket, queue, send)
    except WebSocketDisconnect:
        pass
    finally:
        hub.unsubscribe(queue)