
from pathlib import Path

from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from src.config import settings

BASE_DIR = Path(__file__).resolve().parents[3]
DATABASE_PATH = (BASE_DIR / settings.database_path).resolve()
DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

DATABASE_URL = URL.create(
    drivername="sqlite+aiosqlite",
    database=str(DATABASE_PATH),
)

engine = create_async_engine(
    DATABASE_URL,
    pool_pre_ping=True,
)

SessionFactory = async_sessionmaker(
    engine,
    expire_on_commit=False,
)
