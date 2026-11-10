from collections.abc import Sequence

from src.application.commands import StepRunner
from src.application.simulation.manager import SimulationManager
from src.application.simulation.step_runner import SimulationStepRunner


class SwitchableRunner:
    def __init__(
        self,
        manager: SimulationManager,
        simulation_runner: SimulationStepRunner,
        shell_runner: StepRunner,
    ) -> None:
        self._manager = manager
        self._simulation_runner = simulation_runner
        self._shell_runner = shell_runner

    async def run(self, script: str, args: Sequence[str]) -> None:
        if self._manager.enabled and self._simulation_runner.supports(script):
            await self._simulation_runner.run(script, args)
        else:
            await self._shell_runner.run(script, args)