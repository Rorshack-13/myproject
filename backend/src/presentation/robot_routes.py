from litestar import get, websocket
from litestar.connection import WebSocket
from litestar.datastructures import State
from litestar.exceptions import ServiceUnavailableException, WebSocketDisconnect
from litestar.security.jwt import Token

from src.application.robot_service import RobotService, SimulationDisabled
from src.application.simulation.robot_simulation import RobotState
from src.config import settings
from src.domain.users import UserRole
from src.presentation.schemas import RobotStateOut, RobotStreamOut
from src.presentation.security import Principal, requires_role
from src.presentation.ws import pump

ALLOWED_ORIGINS: frozenset[str] = frozenset(settings.allowed_origins)


@get("/robot/state", guards=[requires_role(UserRole.COMMANDS)])
async def robot_state(robot_service: RobotService) -> RobotStateOut:
    try:
        state = robot_service.get_state()
    except SimulationDisabled as e:
        raise ServiceUnavailableException(str(e)) from None

    return RobotStateOut(x=state.x, y=state.y, heading=state.heading, busy=state.busy)


def _out(state: RobotState, enabled: bool) -> RobotStreamOut:
    return RobotStreamOut(
        x=state.x,
        y=state.y,
        heading=state.heading,
        busy=state.busy,
        enabled=enabled,
    )


@websocket("/robot/stream", guards=[requires_role(UserRole.COMMANDS)])  # pyright: ignore[reportArgumentType]
async def robot_stream(
    socket: WebSocket[Principal, Token, State],
    robot_service: RobotService,
) -> None:
    if socket.headers.get("origin") not in ALLOWED_ORIGINS:
        await socket.close(code=1008)
        return

    await socket.accept()
    queue = robot_service.subscribe()

    try:
        await socket.send_json(_out(robot_service.current_state(), robot_service.enabled))

        async def send(state: RobotState) -> None:
            await socket.send_json(_out(state, robot_service.enabled))

        await pump(socket, queue, send)
    except WebSocketDisconnect:
        pass
    finally:
        robot_service.unsubscribe(queue)