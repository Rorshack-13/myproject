import asyncio

from src.application.simulation.manager import SimulationManager
from src.application.simulation.robot_simulation import RobotSimulation, RobotState


class SimulationDisabled(Exception):
    pass


class RobotService:
    def __init__(self, simulation: RobotSimulation, manager: SimulationManager) -> None:
        self._simulation = simulation
        self._manager = manager

    @property
    def enabled(self) -> bool:
        return self._manager.enabled

    # Без проверки enabled: поток сам сообщает клиенту, включена ли симуляция
    def current_state(self) -> RobotState:
        return self._simulation.get_state()

    def subscribe(self) -> asyncio.Queue[RobotState]:
        return self._simulation.subscribe()

    def unsubscribe(self, queue: asyncio.Queue[RobotState]) -> None:
        self._simulation.unsubscribe(queue)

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
            raise SimulationDisabled("Симуляция отключена")