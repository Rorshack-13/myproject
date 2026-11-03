
from datetime import UTC, datetime
from typing import Any

from litestar import Request, Response, get, post
from litestar.exceptions import NotAuthorizedException
from litestar.middleware.rate_limit import RateLimitConfig
from litestar.security.jwt import Token
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.create_refresh_session import CreateRefreshSessionUseCase
from src.application.login import (
    InvalidCredentials,
    LoginCommand,
    LoginUseCase,
)
from src.application.refresh_session import (
    InvalidRefreshToken,
    RefreshSessionUseCase,
)
from src.config import settings
from src.infrastructure.db.users_repo import SqlUserRepository
from src.presentation.schemas import LoginIn, MeOut, UserOut
from src.presentation.security import Principal, jwt_auth, require_known_origin

login_limit = RateLimitConfig(rate_limit=("minute", 5))


@post(
    "/auth/login",
    status_code=200,
    middleware=[login_limit.middleware],
    guards=[require_known_origin],
)
async def login(
    data: LoginIn,
    login_uc: LoginUseCase,
    create_refresh_session_uc: CreateRefreshSessionUseCase,
) -> Response[UserOut]:
    try:
        user = await login_uc(LoginCommand(data.email, data.password))
    except InvalidCredentials:
        raise NotAuthorizedException("Неверный email или пароль") from None

    refresh_token = await create_refresh_session_uc(user.id)

    response = jwt_auth.login(
        identifier=str(user.id),
        token_extras={"roles": [role.value for role in user.roles]},
        response_body=UserOut.from_user(user),
        response_status_code=200,
    )

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/auth",
        max_age=settings.refresh_ttl_days * 24 * 60 * 60,
    )

    return response


@post(
    "/auth/refresh",
    status_code=200,
    guards=[require_known_origin],
)
async def refresh(
    request: Request[Any, Any, Any],
    session: AsyncSession,
    refresh_session_uc: RefreshSessionUseCase,
) -> Response[UserOut]:
    token = request.cookies.get("refresh_token")

    if not token:
        raise NotAuthorizedException("Refresh-токен отсутствует")

    try:
        result = await refresh_session_uc(token)
    except InvalidRefreshToken:
        raise NotAuthorizedException("Refresh-токен недействителен") from None

    user = await SqlUserRepository(session).get_by_id(result.user_id)

    if user is None or not user.can_login(datetime.now(UTC)):
        raise NotAuthorizedException("Пользователь недоступен")

    response = jwt_auth.login(
        identifier=str(user.id),
        token_extras={"roles": [role.value for role in user.roles]},
        response_body=UserOut.from_user(user),
        response_status_code=200,
    )

    response.set_cookie(
        key="refresh_token",
        value=result.refresh_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/auth",
        max_age=settings.refresh_ttl_days * 24 * 60 * 60,
    )

    return response


@get("/auth/me")
async def me(request: Request[Principal, Token, Any]) -> MeOut:
    return MeOut(
        id=str(request.user.id),
        roles=[role.value for role in request.user.roles],
    )


@post(
    "/auth/logout",
    status_code=204,
    guards=[require_known_origin],
)
async def logout() -> Response[None]:
    response = Response(content=None, status_code=204)
    response.delete_cookie(key="access_token", path="/")
    response.delete_cookie(key="refresh_token", path="/auth")
    return response
