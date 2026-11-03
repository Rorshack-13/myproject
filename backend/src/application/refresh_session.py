import hashlib
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4

from src.domain.refresh_sessions import RefreshSession, RefreshSessionRepository


class InvalidRefreshToken(Exception):
    pass


@dataclass(frozen=True)
class RefreshResult:
    user_id: UUID
    refresh_token: str


class RefreshSessionUseCase:
    def __init__(self, sessions: RefreshSessionRepository) -> None:
        self._sessions = sessions

    async def __call__(self, token: str) -> RefreshResult:
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        session = await self._sessions.get_by_token_hash(token_hash)

        if session is None or session.revoked_at is not None:
            raise InvalidRefreshToken()

        now = datetime.now(UTC)
        expires_at = session.absolute_expires_at

        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)

        if expires_at <= now:
            raise InvalidRefreshToken()

        new_token = secrets.token_urlsafe(32)

        new_session = RefreshSession(
            id=uuid4(),
            user_id=session.user_id,
            token_hash=hashlib.sha256(new_token.encode()).hexdigest(),
            created_at=now,
            last_activity_at=now,
            absolute_expires_at=session.absolute_expires_at,
        )

        rotated = await self._sessions.rotate(
            session.id,
            new_session,
            now,
        )

        if not rotated:
            raise InvalidRefreshToken()

        return RefreshResult(
            user_id=session.user_id,
            refresh_token=new_token,
        )