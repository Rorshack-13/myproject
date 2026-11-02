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

    raw["database_url"] = os.environ["DATABASE_URL"]

    return msgspec.convert(raw, type=Settings)