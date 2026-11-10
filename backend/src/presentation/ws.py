import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

from litestar.connection import WebSocket
from litestar.exceptions import WebSocketDisconnect


async def _wait_disconnect(socket: WebSocket[Any, Any, Any]) -> None:
    try:
        while True:
            _ = await socket.receive_data(mode="text")
    except WebSocketDisconnect:
        return


async def pump[T](
    socket: WebSocket[Any, Any, Any],
    queue: asyncio.Queue[T],
    send: Callable[[T], Awaitable[None]],
) -> None:
    """Отдаёт элементы очереди в send, пока клиент не отключился."""
    disconnected = asyncio.create_task(_wait_disconnect(socket))
    getter: asyncio.Task[T] | None = None

    try:
        while True:
            getter = asyncio.create_task(queue.get())
            done, _ = await asyncio.wait(
                {getter, disconnected},  # pyright: ignore[reportArgumentType]
                return_when=asyncio.FIRST_COMPLETED,
            )
            if disconnected in done:
                return
            await send(getter.result())
    except WebSocketDisconnect:
        pass
    finally:
        _ = disconnected.cancel()
        if getter is not None:
            _ = getter.cancel()