from collections.abc import Sequence

from src.application.commands import StepFailed
from src.application.simulation.manager import SimulationManager
from src.application.simulation.step_runner import SimulationStepRunner


class SwitchableRunner:
    def __init__(
        self,
        manager: SimulationManager,
        simulation_runner: SimulationStepRunner,
    ) -> None:
        self._manager = manager
        self._simulation_runner = simulation_runner

    async def run(self, script: str, args: Sequence[str]) -> None:
        if not self._manager.enabled:
            raise StepFailed("Симуляция отключена")

        await self._simulation_runner.run(script, args)