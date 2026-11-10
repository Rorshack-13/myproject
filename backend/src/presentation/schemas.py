
from datetime import datetime
from typing import Annotated
from uuid import UUID

from msgspec import Meta, Struct

from src.domain.users import User


class LoginIn(Struct):
    email: Annotated[str, Meta(max_length=254)]
    password: Annotated[str, Meta(min_length=1, max_length=1024)]


class UserOut(Struct):
    id: UUID
    email: str
    is_active: bool
    deactivation_after: datetime | None
    rank: str
    created_at: datetime
    updated_at: datetime
    roles: list[str]

    @classmethod
    def from_user(cls, u: User) -> UserOut:
        return cls(
            id=u.id,
            email=u.email,
            is_active=u.is_active,
            deactivation_after=u.deactivation_after,
            rank=u.rank.value,
            created_at=u.created_at,
            updated_at=u.updated_at,
            roles=[r.value for r in u.roles],
        )

class MeOut(Struct):
    id: str
    roles: list[str]

class RobotStateOut(Struct):
    x: float
    y: float
    heading: float
    busy: str | None


class RobotStreamOut(Struct):
    x: float
    y: float
    heading: float
    busy: str | None
    enabled: bool