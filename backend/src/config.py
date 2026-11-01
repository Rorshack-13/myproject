import tomllib
from pathlib import Path

import msgspec

CONFIG_PATH = Path(__file__).parent.parent / "config.toml"


class Settings(msgspec.Struct, frozen=True):
    app_name: str
    debug: bool

    host: str
    port: int

    allowed_origins: list[str]

    cookie_secure: bool
    access_ttl_minutes: int

    timeout_seconds: float
    robot_url: str

    bash_path: str | None = None

def load_config() -> Settings:
    with CONFIG_PATH.open("rb") as f:
        raw = tomllib.load(f)

    return msgspec.convert(raw, type=Settings)


settings = load_config()