from datetime import datetime
from uuid import UUID

from sqlalchemy import ARRAY, Boolean, DateTime, String, JSON
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class UserRow(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))

    rank: Mapped[str] = mapped_column(
        String(20),
        default="basic",
    )

    roles: Mapped[list[str]] = mapped_column(
        ARRAY(String).with_variant(JSON(), "sqlite")
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
    )

    deactivation_after: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
    )