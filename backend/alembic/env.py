
from pathlib import Path

from sqlalchemy import engine_from_config, pool
from sqlalchemy.engine import URL, Connection

from alembic import context
from src.config import settings
from src.infrastructure.db.models import Base

config = context.config

BASE_DIR = Path(__file__).resolve().parents[1]
DATABASE_PATH = (BASE_DIR / settings.database_path).resolve()
DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

database_url = URL.create(
    drivername="sqlite",
    database=str(DATABASE_PATH),
)

config.set_main_option(
    "sqlalchemy.url",
    database_url.render_as_string(hide_password=False).replace("%", "%%"),
)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    try:
        with connectable.connect() as connection:
            do_run_migrations(connection)
    finally:
        connectable.dispose()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
    )

    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
