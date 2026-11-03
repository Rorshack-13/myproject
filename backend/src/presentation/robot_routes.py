
from litestar import get

from src.application.robot_service import RobotService
from src.domain.users import UserRole
from src.presentation.schemas import RobotStateOut
from src.presentation.security import requires_role


@get("/robot/state", guards=[requires_role(UserRole.COMMANDS)])
async def robot_state(robot_service: RobotService) -> RobotStateOut:
    state = robot_service.get_state()

    return RobotStateOut(
        x=state.x,
        y=state.y,
        heading=state.heading,
        busy=state.busy,
    )
