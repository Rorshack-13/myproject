import argparse
import asyncio
import getpass
from datetime import UTC, datetime
from uuid import uuid4

from src.domain.users import User, UserRank, UserRole
from src.infrastructure.auth import Argon2Hasher
from src.infrastructure.db.engine import SessionFactory, engine
from src.infrastructure.db.users_repo import EmailAlreadyExists, SqlUserRepository


class CreateUserArgs(argparse.Namespace):
    def __init__(self) -> None:
        self.email: str
        self.role: str
        self.rank: str


async def main(email: str, role: UserRole, rank: UserRank) -> None:
    email = email.strip().lower()

    password = getpass.getpass("Пароль: ")
    if password != getpass.getpass("Повторите пароль: "):
        raise SystemExit("Пароли не совпадают")
    if not 12 <= len(password) <= 128:
        raise SystemExit("Пароль должен быть от 12 до 128 символов")

    now = datetime.now(UTC)
    user = User(
        id=uuid4(),
        email=email,
        password_hash=Argon2Hasher().hash(password),
        roles=[role],
        rank=rank,
        created_at=now,
        updated_at=now,
    )

    try:
        async with SessionFactory() as session:
            await SqlUserRepository(session).add(user)
    except EmailAlreadyExists:
        raise SystemExit("Такой email уже существует") from None
    finally:
        await engine.dispose()

    print(f"Создан пользователь {email} с ролью {role.value}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("email")
    parser.add_argument(
        "--role",
        default=UserRole.COMMANDS.value,
        choices=[r.value for r in UserRole],
    )
    parser.add_argument(
        "--rank",
        default=UserRank.BASIC.value,
        choices=[r.value for r in UserRank],
    )

    args = parser.parse_args(namespace=CreateUserArgs())

    asyncio.run(
        main(
            args.email,
            UserRole(args.role),
            UserRank(args.rank),
        )
    )