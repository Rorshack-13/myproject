import asyncio
import math
from typing import Annotated

from litestar import Litestar, get, post
from litestar.exceptions import HTTPException
from msgspec import Meta, Struct

TURN_SPEED = 90.0   # градусов в секунду
MOVE_SPEED = 1.0    # метров в секунду
TICK = 0.05         # шаг симуляции, секунд


class RobotState(Struct):
    x: float = 0.0
    y: float = 0.0
    heading: float = 0.0      # 0 = вверх, по часовой стрелке
    busy: str | None = None


class TurnIn(Struct):
    angle: Annotated[float, Meta(ge=-360, le=360)]


class MoveIn(Struct):
    distance: Annotated[float, Meta(ge=-4, le=4)]


state = RobotState()
lock = asyncio.Lock()


def _ensure_free() -> None:
    if lock.locked():
        raise HTTPException(status_code=409, detail="Робот занят")


@get("/state")
async def get_state() -> RobotState:
    return state


@post("/turn", status_code=200)
async def turn(data: TurnIn) -> RobotState:
    _ensure_free()
    async with lock:
        state.busy = "turn"
        try:
            remaining = data.angle
            while abs(remaining) > 1e-9:
                delta = math.copysign(min(TURN_SPEED * TICK, abs(remaining)), remaining)
                state.heading = (state.heading + delta) % 360
                remaining -= delta
                await asyncio.sleep(TICK)
        finally:
            state.busy = None
    return state


@post("/move", status_code=200)
async def move(data: MoveIn) -> RobotState:
    _ensure_free()
    async with lock:
        state.busy = "move"
        try:
            remaining = data.distance
            while abs(remaining) > 1e-9:
                delta = math.copysign(min(MOVE_SPEED * TICK, abs(remaining)), remaining)
                rad = math.radians(state.heading)
                state.x += delta * math.sin(rad)
                state.y += delta * math.cos(rad)
                remaining -= delta
                await asyncio.sleep(TICK)
        finally:
            state.busy = None
    return state


@post("/reset", status_code=200)
async def reset() -> RobotState:
    _ensure_free()
    state.x = state.y = state.heading = 0.0
    return state


app = Litestar(route_handlers=[get_state, turn, move, reset])