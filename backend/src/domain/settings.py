from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Settings:
    app_name: str
    debug: bool

    host: str
    port: int

    allowed_origins: list[str]

    cookie_secure: bool
    access_ttl_minutes: int
    refresh_ttl_days: int
    session_idle_minutes: int

    timeout_seconds: float
    robot_url: str
    database_path: str

    bash_path: str | None = None
    simulation: bool = False

    def __post_init__(self) -> None:
        if not self.app_name.strip():
            raise ValueError("App name cannot be empty")

        if not 1 <= self.port <= 65535:
            raise ValueError("Port must be between 1 and 65535")

        if self.access_ttl_minutes <= 0:
            raise ValueError("Access token TTL must be positive")

        if self.refresh_ttl_days <= 0:
            raise ValueError("Refresh token TTL must be positive")

        if self.session_idle_minutes <= 0:
            raise ValueError("Session idle timeout must be positive")

        if self.timeout_seconds <= 0:
            raise ValueError("Timeout must be positive")

        if not self.allowed_origins:
            raise ValueError("Allowed origins cannot be empty")

        if not self.robot_url.strip():
            raise ValueError("Robot URL cannot be empty")