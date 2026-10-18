import math
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID, uuid4

MAX_STRING = 200


class InvalidParams(Exception):
    pass


class ParamType(StrEnum):
    STRING = "string"
    NUMBER = "number"
    BOOLEAN = "boolean"


@dataclass(frozen=True)
class Param:
    name: str
    flag: str
    type: ParamType
    required: bool = False

    def to_args(self, value: object) -> list[str]:
        if self.type is ParamType.BOOLEAN:
            if not isinstance(value, bool):
                raise InvalidParams(f"Параметр {self.name}: нужно true или false")
            return [self.flag] if value else []

        if self.type is ParamType.NUMBER:
            if isinstance(value, bool) or not isinstance(value, int | float):
                raise InvalidParams(f"Параметр {self.name}: нужно число")
            if isinstance(value, float) and not math.isfinite(value):
                raise InvalidParams(f"Параметр {self.name}: нужно число")
            return [f"{self.flag}={value}"]

        if (
            not isinstance(value, str)
            or not value
            or len(value) > MAX_STRING
            or any(ord(ch) < 32 for ch in value)
        ):
            raise InvalidParams(f"Параметр {self.name}: нужна строка до {MAX_STRING} символов")
        return [f"{self.flag}={value}"]


@dataclass(frozen=True)
class Command:
    name: str
    title: str
    active: bool = True
    steps: tuple[str, ...] = ()
    params: tuple[Param, ...] = ()

    @property
    def scripts(self) -> tuple[str, ...]:
        # steps = [...] -> scripts/<name>/<step>, иначе одиночный scripts/<name>.sh
        if self.steps:
            return tuple(f"{self.name}/{s}" for s in self.steps)
        return (f"{self.name}.sh",)

    @property
    def step_names(self) -> tuple[str, ...]:
        return self.steps or (f"{self.name}.sh",)

    def build_args(self, values: dict[str, object]) -> list[str]:
        known = {p.name for p in self.params}
        if any(key not in known for key in values):
            raise InvalidParams("Неизвестный параметр")
        args: list[str] = []
        for p in self.params:
            value = values.get(p.name)
            if value is None:
                if p.required:
                    raise InvalidParams(f"Не указан параметр {p.name}")
                continue
            args += p.to_args(value)
        return args


class RunStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"


class StepStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class StepRun:
    name: str
    status: StepStatus = StepStatus.PENDING


@dataclass
class CommandRun:
    id: UUID
    command_name: str
    started_by: UUID
    steps: list[StepRun]
    created_at: datetime
    status: RunStatus = RunStatus.PENDING
    finished_at: datetime | None = None
    error: str | None = None

    @classmethod
    def create(cls, command: Command, started_by: UUID, now: datetime) -> "CommandRun":
        return cls(
            id=uuid4(),
            command_name=command.name,
            started_by=started_by,
            steps=[StepRun(n) for n in command.step_names],
            created_at=now,
        )

    @property
    def is_active(self) -> bool:
        return self.status in (RunStatus.PENDING, RunStatus.RUNNING)

    def start(self) -> None:
        self.status = RunStatus.RUNNING

    def step_started(self, index: int) -> None:
        self.steps[index].status = StepStatus.RUNNING

    def step_succeeded(self, index: int) -> None:
        self.steps[index].status = StepStatus.SUCCESS

    def fail(self, reason: str, now: datetime) -> None:
        for step in self.steps:
            if step.status is StepStatus.RUNNING:
                step.status = StepStatus.FAILED
            elif step.status is StepStatus.PENDING:
                step.status = StepStatus.SKIPPED
        self.status = RunStatus.FAILED
        self.error = reason
        self.finished_at = now

    def finish(self, now: datetime) -> None:
        if self.status is RunStatus.RUNNING:
            self.status = RunStatus.SUCCESS
        self.finished_at = now