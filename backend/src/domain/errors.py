from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from enum import IntEnum


class ErrorLevel(IntEnum):
    ERR = 0    # меньшее число = серьёзнее
    WARN = 1
    INFO = 2


@dataclass(frozen=True)
class RobotError:
    robot_id: str
    code: str
    level: ErrorLevel
    message: str
    occurred_at: datetime
    system: str = ""


@dataclass
class ErrorGroup:
    code: str
    level: ErrorLevel
    count: int
    last_seen: datetime
    last_message: str
    system: str = ""


def group_errors(errors: Iterable[RobotError]) -> list[ErrorGroup]:
    groups: dict[str, ErrorGroup] = {}
    for e in errors:
        g = groups.get(e.code)
        if g is None:
            groups[e.code] = ErrorGroup(e.code, e.level, 1, e.occurred_at, e.message, e.system)
            continue
        g.count += 1
        g.level = min(g.level, e.level)
        if e.occurred_at > g.last_seen:
            g.last_seen = e.occurred_at
            g.last_message = e.message
            g.system = e.system
    return sorted(groups.values(), key=lambda g: (g.level, -g.last_seen.timestamp()))