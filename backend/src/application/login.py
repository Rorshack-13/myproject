import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime

from src.domain.users import PasswordHasher, User, UserRepository


class InvalidCredentials(Exception):
    pass


@dataclass(frozen=True)
class LoginCommand:
    email: str
    password: str


class LoginUseCase:
    def __init__(self, users: UserRepository, hasher: PasswordHasher) -> None:
        self._users = users
        self._hasher = hasher

    async def __call__(self, cmd: LoginCommand) -> User:
        user = await self._users.get_by_email(cmd.email.strip().lower())
        if user is None:
            raise InvalidCredentials()
        ok = await asyncio.to_thread(self._hasher.verify, cmd.password, user.password_hash)
        if not ok or not user.can_login(datetime.now(UTC)):
            raise InvalidCredentials()
        return user