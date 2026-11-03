from datetime import datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.refresh_sessions import RefreshSession
from src.infrastructure.db.models import RefreshSessionRow


class SqlRefreshSessionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    @staticmethod
    def _to_row(session: RefreshSession) -> RefreshSessionRow:
        return RefreshSessionRow(
            id=session.id,
            user_id=session.user_id,
            token_hash=session.token_hash,
            created_at=session.created_at,
            last_activity_at=session.last_activity_at,
            absolute_expires_at=session.absolute_expires_at,
            revoked_at=session.revoked_at,
        )

    async def add(self, session: RefreshSession) -> None:
        self._session.add(self._to_row(session))
        await self._session.commit()

    async def get_by_token_hash(
        self,
        token_hash: str,
    ) -> RefreshSession | None:
        row = await self._session.scalar(
            select(RefreshSessionRow).where(
                RefreshSessionRow.token_hash == token_hash
            )
        )

        if row is None:
            return None

        return RefreshSession(
            id=row.id,
            user_id=row.user_id,
            token_hash=row.token_hash,
            created_at=row.created_at,
            last_activity_at=row.last_activity_at,
            absolute_expires_at=row.absolute_expires_at,
            revoked_at=row.revoked_at,
        )

    async def rotate(
        self,
        session_id: UUID,
        new_session: RefreshSession,
        now: datetime,
    ) -> bool:
        try:
            result = await self._session.execute(
                update(RefreshSessionRow)
                .where(
                    RefreshSessionRow.id == session_id,
                    RefreshSessionRow.revoked_at.is_(None),
                )
                .values(revoked_at=now)
                .returning(RefreshSessionRow.id)
            )

            if result.scalar_one_or_none() is None:
                await self._session.rollback()
                return False

            self._session.add(self._to_row(new_session))
            await self._session.commit()

            return True

        except Exception:
            await self._session.rollback()
            raise