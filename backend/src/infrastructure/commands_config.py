import re
import tomllib
from collections.abc import Mapping
from pathlib import Path
from typing import TypedDict, cast

from src.domain.commands import Command, Param, ParamType

NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
SCRIPT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*\.sh$")
FLAG_RE = re.compile(r"^--?[A-Za-z0-9][A-Za-z0-9-]*$")

class ParamConfig(TypedDict, total=False):
    flag: str
    type: str
    required: bool


class CommandConfig(TypedDict, total=False):
    title: str
    active: bool
    steps: list[str]
    params: dict[str, ParamConfig]

class ConfigError(Exception):
    pass


def _bool(raw: Mapping[str, object], key: str, where: str) -> bool:
    value = raw.get(key, False)
    if not isinstance(value, bool):
        raise ConfigError(f"{where}: {key} должен быть true или false")
    return value


def load_commands(config_dir: Path, scripts_dir: Path) -> dict[str, Command]:
    scripts_dir = scripts_dir.resolve()
    commands: dict[str, Command] = {}

    for file in sorted(config_dir.glob("*.toml")):
        with file.open("rb") as f:
            data = tomllib.load(f)

        command_configs = cast(
            dict[str, CommandConfig],
            data.get("commands", {}),
        )

        for name, raw in command_configs.items():
            if name in commands:
                raise ConfigError(f"{file.name}: команда {name} уже определена")

            commands[name] = _parse(name, raw, scripts_dir, file.name)

    return commands


def _parse(name: str, raw: CommandConfig, scripts_dir: Path, source: str) -> Command:
    where = f"{source}: команда {name}"
    if not NAME_RE.match(name):
        raise ConfigError(f"{where}: недопустимое имя")

    steps = raw.get("steps", [])
    if not all(SCRIPT_RE.fullmatch(s) for s in steps):
        raise ConfigError(f"{where}: steps должен быть списком имён вида step.sh")

    params: list[Param] = []
    for pname, praw in raw.get("params", {}).items():
        if not NAME_RE.match(pname):
            raise ConfigError(f"{where}: недопустимое имя параметра {pname}")
        flag = praw.get("flag", "")
        if not FLAG_RE.match(flag):
            raise ConfigError(f"{where}: параметр {pname}: недопустимый flag")
        try:
            ptype = ParamType(praw.get("type", ""))
        except ValueError:
            raise ConfigError(
                f"{where}: параметр {pname}: type должен быть string, number или boolean"
            ) from None
        params.append(
            Param(
                pname,
                flag,
                ptype,
                _bool(praw, "required", f"{where}: параметр {pname}"),
            )
        )

    command = Command(
        name=name,
        title=str(raw.get("title", name)),
        active=_bool(raw, "active", where),
        steps=tuple(steps),
        params=tuple(params),
    )

    if command.active:
        for script in command.scripts:
            path = (scripts_dir / script).resolve()
            if not path.is_relative_to(scripts_dir) or not path.is_file():
                raise ConfigError(f"{where}: скрипт {script} не найден в {scripts_dir}")
    return command