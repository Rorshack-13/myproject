import asyncio
from collections.abc import AsyncIterator

from src.application.simulation.fake_canary import FakeCanaryGateway
from src.application.simulation.manager import SimulationManager
from src.domain.errors import RobotError


class SwitchableCanaryGateway:
    def __init__(
        self,
        manager: SimulationManager,
        fake_gateway: FakeCanaryGateway,
    ) -> None:
        self._manager = manager
        self._fake_gateway = fake_gateway

    async def send(self, error: RobotError) -> None:
        if self._manager.enabled:
            await self._fake_gateway.send(error)

    async def listen(self) -> AsyncIterator[RobotError]:
        while True:
            if not self._manager.enabled:
                await asyncio.sleep(0.5)
                continue

            async for error in self._fake_gateway.listen():
                if not self._manager.enabled:
                    break
                yield error