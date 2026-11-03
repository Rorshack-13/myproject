from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Protocol
from uuid import UUID


class UserRole(StrEnum):
    COMMANDS = "commands"  


class UserRank(StrEnum):
    BASIC = "basic"
    TRUSTED = "trusted"


@dataclass
class User:
    id: UUID
    email: str
    password_hash: str
    roles: list[UserRole]
    rank: UserRank  
    created_at: datetime
    updated_at: datetime
    is_active: bool = True
    deactivation_after: datetime | None = None

    def can_login(self, now: datetime) -> bool:
        if not self.is_active:
            return False
        return self.deactivation_after is None or now < self.deactivation_after


class UserRepository(Protocol):
    async def get_by_email(self, email: str) -> User | None: ...
    async def add(self, user: User) -> None: ...
    async def get_by_id(self, user_id: UUID) -> User | None: ...


class PasswordHasher(Protocol):
    def hash(self, raw: str) -> str: ...
    def verify(self, raw: str, hashed: str) -> bool: ...