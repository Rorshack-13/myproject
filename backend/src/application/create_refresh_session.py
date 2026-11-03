import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from src.domain.refresh_sessions import RefreshSession, RefreshSessionRepository


class CreateRefreshSessionUseCase:
    def __init__(
        self,
        sessions: RefreshSessionRepository,
        refresh_ttl_days: int,
    ) -> None:
        self._sessions = sessions
        self._refresh_ttl_days = refresh_ttl_days

    async def __call__(self, user_id: UUID) -> str:
        now = datetime.now(UTC)
        token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(token.encode()).hexdigest()

        session = RefreshSession(
            id=uuid4(),
            user_id=user_id,
            token_hash=token_hash,
            created_at=now,
            last_activity_at=now,
            absolute_expires_at=now + timedelta(days=self._refresh_ttl_days),
        )

        await self._sessions.add(session)
        return token