import os
from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID

from litestar.connection import ASGIConnection
from litestar.datastructures import State
from litestar.exceptions import PermissionDeniedException
from litestar.handlers.base import BaseRouteHandler
from litestar.security.jwt import JWTCookieAuth, Token

from src.config import settings
from src.domain.users import UserRole


@dataclass(frozen=True)
class Principal:
    id: UUID
    roles: frozenset[UserRole]


async def retrieve_principal(
    token: Token,
    _: ASGIConnection[BaseRouteHandler, Principal, Token, State],
) -> Principal | None:
    try:
        roles = frozenset(UserRole(r) for r in token.extras.get("roles", []))
        return Principal(id=UUID(token.sub), roles=roles)
    except (ValueError, TypeError):
        return None


def require_known_origin(
    connection: ASGIConnection[BaseRouteHandler, Principal, Token, State],
    _: BaseRouteHandler,
) -> None:
    origin = connection.headers.get("origin")

    if origin not in settings.allowed_origins:
        raise PermissionDeniedException("Недопустимый источник запроса")


jwt_auth = JWTCookieAuth[Principal](
    retrieve_user_handler=retrieve_principal,
    token_secret=os.environ["JWT_SECRET"],
    key="access_token",
    default_token_expiration=timedelta(minutes=settings.access_ttl_minutes),
    exclude=[
        r"^/$",
        r"^/auth/login$",
        r"^/auth/logout$",
        r"^/auth/refresh$",
        r"^/schema",
    ],
    samesite="lax",
    secure=settings.cookie_secure,
)


def requires_role(*allowed: UserRole):
    allowed_set = frozenset(allowed)

    def guard(
        connection: ASGIConnection[BaseRouteHandler, Principal, Token, State],
        _: BaseRouteHandler,
    ) -> None:
        if not connection.user.roles & allowed_set:
            raise PermissionDeniedException("Недостаточно прав")

    return guard