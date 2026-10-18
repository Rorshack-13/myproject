import httpx
from litestar import get
from litestar.exceptions import HTTPException

from src.config import settings
from src.domain.users import UserRole
from src.presentation.security import requires_role

ROBOT_URL = settings["robot"]["url"]


@get("/robot/state", guards=[requires_role(UserRole.COMMANDS)])
async def robot_state() -> dict:
    try:
        async with httpx.AsyncClient(timeout=2) as client:
            response = await client.get(f"{ROBOT_URL}/state")
            response.raise_for_status()
            return response.json()
    except httpx.HTTPError:
        raise HTTPException(status_code=503, detail="Робот недоступен") from None