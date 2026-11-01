from datetime import UTC, datetime
from uuid import uuid4

import pytest

from src.domain.commands import (
    Command,
    CommandRun,
    InvalidParams,
    Param,
    ParamType,
    RunStatus,
    StepStatus,
)

CMD = Command(
    name="deploy",
    title="Деплой",
    steps=("a.sh", "b.sh", "c.sh"),
    params=(
        Param("app_dir", "--app-dir", ParamType.STRING, True),
        Param("n", "--n", ParamType.NUMBER),
        Param("v", "--v", ParamType.BOOLEAN),
    ),
)


def test_build_args():
    assert CMD.build_args({"app_dir": "bush", "n": 3, "v": True}) == [
        "--app-dir=bush", "--n=3", "--v",
    ]


def test_false_boolean_is_omitted():
    assert CMD.build_args({"app_dir": "x", "v": False}) == ["--app-dir=x"]


@pytest.mark.parametrize("values", [
    {},
    {"app_dir": "x", "evil": 1},
    {"app_dir": "x", "n": "3"},
    {"app_dir": "x", "n": True},
    {"app_dir": "x", "v": "yes"},
    {"app_dir": "a\nb"},
])
def test_invalid_params(values: dict[str, object]) -> None:
    with pytest.raises(InvalidParams):
        _ = CMD.build_args(values)


def test_failure_skips_remaining_steps():
    now = datetime.now(UTC)
    run = CommandRun.create(CMD, uuid4(), now)
    run.start()
    run.step_started(0)
    run.step_succeeded(0)
    run.step_started(1)
    run.fail("x", now)
    assert [s.status for s in run.steps] == [
        StepStatus.SUCCESS, StepStatus.FAILED, StepStatus.SKIPPED,
    ]
    assert run.status is RunStatus.FAILED