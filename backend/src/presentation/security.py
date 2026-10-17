import os
from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID

from litestar.connection import ASGIConnection
from litestar.exceptions import NotAuthorizedException, PermissionDeniedException
from litestar.handlers.base import BaseRouteHandler
from litestar.security.jwt import JWTCookieAuth, Token

from src.config import settings
from src.domain.users import UserRole


@dataclass(frozen=True)
class Principal:
    id: UUID
    roles: frozenset[UserRole]


async def retrieve_principal(token: Token, _: ASGIConnection) -> Principal | None:
    try:
        roles = frozenset(UserRole(r) for r in token.extras.get("roles", []))
        return Principal(id=UUID(token.sub), roles=roles)
    except (ValueError, TypeError):
        return None


jwt_auth = JWTCookieAuth[Principal](
    retrieve_user_handler=retrieve_principal,
    token_secret=os.environ["JWT_SECRET"],
    key="access_token",
    default_token_expiration=timedelta(minutes=settings["auth"]["access_ttl_minutes"]),
    exclude=[r"^/$", r"^/auth/login$", r"^/auth/logout$", r"^/schema"],
    samesite="lax",
    secure=settings["auth"]["cookie_secure"],
)


def requires_role(*allowed: UserRole):
    allowed_set = frozenset(allowed)

    def guard(connection: ASGIConnection, _: BaseRouteHandler) -> None:
        user = connection.scope.get("user")
        if user is None:
            raise NotAuthorizedException()
        if not user.roles & allowed_set:
            raise PermissionDeniedException("Недостаточно прав")

    return guard