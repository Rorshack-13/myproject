from collections.abc import Callable


class SimulationManager:
    def __init__(self, enabled: bool = False) -> None:
        self._enabled = enabled
        self._listeners: list[Callable[[], None]] = []

    @property
    def enabled(self) -> bool:
        return self._enabled

    def add_listener(self, listener: Callable[[], None]) -> None:
        self._listeners.append(listener)

    def enable(self) -> None:
        self._set(True)

    def disable(self) -> None:
        self._set(False)

    def _set(self, value: bool) -> None:
        if self._enabled == value:
            return
        self._enabled = value
        for listener in self._listeners:
            listener()