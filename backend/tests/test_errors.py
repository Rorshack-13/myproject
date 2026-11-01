from datetime import UTC, datetime, timedelta

from src.domain.errors import ErrorLevel, RobotError, group_errors

T0 = datetime(2026, 1, 1, tzinfo=UTC)


def err(code: str, level: ErrorLevel, minutes: int = 0) -> RobotError:
    return RobotError("r1", code, level, f"msg {code}", T0 + timedelta(minutes=minutes))


def test_groups_by_code_and_counts():
    groups = group_errors(
    [
        err("A", ErrorLevel.ERR),
        err("A", ErrorLevel.ERR),
        err("B", ErrorLevel.ERR),
        ]
    )
    assert {g.code: g.count for g in groups} == {"A": 2, "B": 1}


def test_group_level_is_the_worst():
    groups = group_errors([err("A", ErrorLevel.INFO), err("A", ErrorLevel.ERR)])
    assert groups[0].level == ErrorLevel.ERR


def test_sorted_err_warn_info_then_newest_first():
    groups = group_errors([
        err("I", ErrorLevel.INFO, 5),
        err("W", ErrorLevel.WARN, 1),
        err("E-old", ErrorLevel.ERR, 1),
        err("E-new", ErrorLevel.ERR, 9),
    ])
    assert [g.code for g in groups] == ["E-new", "E-old", "W", "I"]