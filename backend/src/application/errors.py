import asyncio
import logging
from collections import deque
from collections.abc import AsyncIterator
from contextlib import suppress
from typing import Protocol

from src.domain.errors import ErrorGroup, RobotError, group_errors

logger = logging.getLogger(__name__)


class ErrorGateway(Protocol):
    async def send(self, error: RobotError) -> None: ...
    def listen(self) -> AsyncIterator[RobotError]: ...


class ErrorHub:
    def __init__(self, gateway: ErrorGateway, buffer_size: int = 1000) -> None:
        self._gateway: ErrorGateway = gateway
        self._buffer: deque[RobotError] = deque(maxlen=buffer_size)
        self._subscribers: set[asyncio.Queue[None]] = set()
        self._task: asyncio.Task[None] | None = None

    async def start(self) -> None:
        self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        if self._task is not None:
            _ = self._task.cancel()
            with suppress(asyncio.CancelledError):
                await self._task

    async def _run(self) -> None:
        delay = 1
        while True:
            try:
                async for error in self._gateway.listen():
                    delay = 1
                    self._publish(error)
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("Источник ошибок отвалился")
            await asyncio.sleep(delay)
            delay = min(delay * 2, 30)

    def _publish(self, error: RobotError) -> None:
        self._buffer.append(error)
        for queue in self._subscribers:
            with suppress(asyncio.QueueFull):
                queue.put_nowait(None)

    def subscribe(self) -> asyncio.Queue[None]:
        queue: asyncio.Queue[None] = asyncio.Queue(maxsize=1)
        self._subscribers.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue[None]) -> None:
        self._subscribers.discard(queue)

    def snapshot(self) -> list[ErrorGroup]:
        return group_errors(self._buffer)
    
    def clear(self) -> None:
        self._buffer.clear()

        for queue in self._subscribers:
            with suppress(asyncio.QueueFull):
                queue.put_nowait(None)