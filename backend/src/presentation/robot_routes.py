import httpx
from litestar import get
from litestar.exceptions import HTTPException

from src.config import settings
from src.domain.users import UserRole
from src.presentation.schemas import RobotStateOut
from src.presentation.security import requires_role

ROBOT_URL = settings.robot_url


@get("/robot/state", guards=[requires_role(UserRole.COMMANDS)])
async def robot_state() -> RobotStateOut:
    try:
        async with httpx.AsyncClient(timeout=2) as client:
            response = await client.get(f"{ROBOT_URL}/state")
            response.raise_for_status()
            return RobotStateOut(**response.json())
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Робот недоступен") from None