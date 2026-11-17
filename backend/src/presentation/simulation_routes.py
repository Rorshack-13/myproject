from litestar import get, post

from src.application.errors import ErrorHub
from src.application.simulation.manager import SimulationManager
from src.domain.users import UserRole
from src.presentation.security import requires_role


@get("/simulation/status", guards=[requires_role(UserRole.COMMANDS)])
async def simulation_status(
    simulation_manager: SimulationManager,
) -> dict[str, bool]:
    return {"enabled": simulation_manager.enabled}


@post("/simulation/enable", guards=[requires_role(UserRole.COMMANDS)])
async def enable_simulation(
    simulation_manager: SimulationManager,
    hub: ErrorHub,
) -> dict[str, bool]:
    was_enabled = simulation_manager.enabled
    simulation_manager.enable()
    if not was_enabled:
        hub.clear()

    return {"enabled": True}


@post("/simulation/disable", guards=[requires_role(UserRole.COMMANDS)])
async def disable_simulation(
    simulation_manager: SimulationManager,
    hub: ErrorHub,
) -> dict[str, bool]:
    simulation_manager.disable()
    hub.clear()
    
    return {"enabled": False}