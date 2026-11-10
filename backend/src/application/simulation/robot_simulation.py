import asyncio
import math
from contextlib import suppress
from dataclasses import dataclass, replace

TURN_SPEED = 90.0
MOVE_SPEED = 1.0
TICK = 0.05


@dataclass
class RobotState:
    x: float = 0.0
    y: float = 0.0
    heading: float = 0.0
    busy: str | None = None


class RobotBusy(Exception):
    pass


class RobotSimulation:
    def __init__(self) -> None:
        self._state = RobotState()
        self._lock = asyncio.Lock()
        self._subscribers: set[asyncio.Queue[RobotState]] = set()

    def subscribe(self) -> asyncio.Queue[RobotState]:
        queue: asyncio.Queue[RobotState] = asyncio.Queue(maxsize=1)
        self._subscribers.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue[RobotState]) -> None:
        self._subscribers.discard(queue)

    def publish(self) -> None:
        snapshot = self.get_state()
        for queue in self._subscribers:
            if queue.full():
                with suppress(asyncio.QueueEmpty):
                    queue.get_nowait()
            with suppress(asyncio.QueueFull):
                queue.put_nowait(snapshot)

    def get_state(self) -> RobotState:
        return replace(self._state)

    def _ensure_free(self) -> None:
        if self._lock.locked():
            raise RobotBusy("Робот занят")

    async def turn(self, angle: float) -> RobotState:
        if not math.isfinite(angle) or not -360 <= angle <= 360:
            raise ValueError("Угол должен быть от -360 до 360")

        self._ensure_free()

        async with self._lock:
            self._state.busy = "turn"
            self.publish()
            try:
                remaining = angle

                while abs(remaining) > 1e-9:
                    delta = math.copysign(
                        min(TURN_SPEED * TICK, abs(remaining)),
                        remaining,
                    )
                    self._state.heading = (self._state.heading + delta) % 360
                    remaining -= delta
                    self.publish()
                    await asyncio.sleep(TICK)
            finally:
                self._state.busy = None
                self.publish()

        return self.get_state()

    async def move(self, distance: float) -> RobotState:
        if not math.isfinite(distance) or not -4 <= distance <= 4:
            raise ValueError("Расстояние должно быть от -4 до 4")

        self._ensure_free()

        async with self._lock:
            self._state.busy = "move"
            self.publish()
            try:
                remaining = distance

                while abs(remaining) > 1e-9:
                    delta = math.copysign(
                        min(MOVE_SPEED * TICK, abs(remaining)),
                        remaining,
                    )
                    rad = math.radians(self._state.heading)
                    self._state.x += delta * math.sin(rad)
                    self._state.y += delta * math.cos(rad)
                    remaining -= delta
                    self.publish()
                    await asyncio.sleep(TICK)
            finally:
                self._state.busy = None
                self.publish()

        return self.get_state()

    async def reset(self) -> RobotState:
        self._ensure_free()

        self._state.x = 0.0
        self._state.y = 0.0
        self._state.heading = 0.0
        self.publish()

        return self.get_state()