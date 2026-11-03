from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID


@dataclass
class RefreshSession:
    id: UUID
    user_id: UUID
    token_hash: str
    created_at: datetime
    last_activity_at: datetime
    absolute_expires_at: datetime
    revoked_at: datetime | None = None


class RefreshSessionRepository(Protocol):
    async def add(self, session: RefreshSession) -> None: ...

    async def get_by_token_hash(
        self,
        token_hash: str,
    ) -> RefreshSession | None: ...

    async def rotate(
        self,
        session_id: UUID,
        new_session: RefreshSession,
        now: datetime,
    ) -> bool: ...