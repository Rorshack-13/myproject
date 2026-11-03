from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.users import User, UserRank, UserRole
from src.infrastructure.db.models import UserRow


class EmailAlreadyExists(Exception):
    """Пользователь с таким email уже существует."""


class SqlUserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_email(self, email: str) -> User | None:
        row = await self._session.scalar(
            select(UserRow).where(UserRow.email == email)
        )

        if row is None:
            return None

        return self._to_domain(row)

    async def add(self, user: User) -> None:
        row = UserRow(
            id=user.id,
            email=user.email,
            password_hash=user.password_hash,
            rank=user.rank.value,
            roles=[role.value for role in user.roles],
            is_active=user.is_active,
            deactivation_after=user.deactivation_after,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )

        self._session.add(row)

        try:
            await self._session.commit()
        except IntegrityError:
            await self._session.rollback()
            raise EmailAlreadyExists() from None

    @staticmethod
    def _to_domain(row: UserRow) -> User:
        return User(
            id=row.id,
            email=row.email,
            password_hash=row.password_hash,
            rank=UserRank(row.rank),
            roles=[UserRole(role) for role in row.roles],
            is_active=row.is_active,
            deactivation_after=row.deactivation_after,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    async def get_by_id(self, user_id: UUID) -> User | None:
        result = await self._session.execute(
            select(UserRow).where(UserRow.id == user_id)
        )
        row = result.scalar_one_or_none()

        return self._to_domain(row) if row is not None else None