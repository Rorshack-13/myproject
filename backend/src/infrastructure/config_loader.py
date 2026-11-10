import os
import tomllib
from pathlib import Path

import msgspec
from dotenv import load_dotenv

from src.domain.settings import Settings

BASE_DIR = Path(__file__).parent.parent.parent
CONFIG_PATH = BASE_DIR / "config.toml"
ENV_PATH = BASE_DIR / ".env"


def load_config() -> Settings:
    load_dotenv(ENV_PATH)

    with CONFIG_PATH.open("rb") as file:
        raw = tomllib.load(file)

    simulation = os.getenv("SIMULATION")

    if simulation is not None:
        value = simulation.lower()

        if value not in ("true", "false"):
            raise ValueError("SIMULATION должен быть true или false")

        raw["simulation"] = value == "true"

    bash_path = os.getenv("BASH_PATH")
    if bash_path:
        raw["bash_path"] = bash_path

    return msgspec.convert(raw, type=Settings)