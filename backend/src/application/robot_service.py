from src.application.simulation.manager import SimulationManager
from src.application.simulation.robot_simulation import RobotSimulation, RobotState
from litestar.exceptions import ServiceUnavailableException


class RobotService:
    def __init__(
        self,
        simulation: RobotSimulation,
        manager: SimulationManager,
    ) -> None:
        self._simulation = simulation
        self._manager = manager

    def get_state(self) -> RobotState:
        self._ensure_enabled()
        return self._simulation.get_state()

    async def move(self, distance: float) -> RobotState:
        self._ensure_enabled()
        return await self._simulation.move(distance)

    async def turn(self, angle: float) -> RobotState:
        self._ensure_enabled()
        return await self._simulation.turn(angle)

    async def reset(self) -> RobotState:
        self._ensure_enabled()
        return await self._simulation.reset()

    def _ensure_enabled(self) -> None:
        if not self._manager.enabled:
            raise ServiceUnavailableException("Симуляция отключена")