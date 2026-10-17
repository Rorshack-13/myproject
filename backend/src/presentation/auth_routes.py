
from typing import Any

from litestar import Request, Response, get, post
from litestar.exceptions import NotAuthorizedException
from litestar.security.jwt import Token

from src.application.login import (
    InvalidCredentials,
    LoginCommand,
    LoginUseCase,
)
from src.presentation.schemas import LoginIn, UserOut
from src.presentation.security import Principal, jwt_auth


@post("/auth/login", status_code=200)
async def login(
    data: LoginIn,
    login_uc: LoginUseCase,
) -> Response[UserOut]:
    try:
        user = await login_uc(LoginCommand(data.email, data.password))
    except InvalidCredentials:
        raise NotAuthorizedException("Неверный email или пароль") from None

    return jwt_auth.login(
        identifier=str(user.id),
        token_extras={"roles": [role.value for role in user.roles]},
        response_body=UserOut.from_user(user),
        response_status_code=200,
    )

@get("/auth/me")
async def me(request: Request[Principal, Token, Any]) -> dict:
    return {
        "id": str(request.user.id),
        "roles": [role.value for role in request.user.roles],
    }


@post("/auth/logout", status_code=204)
async def logout() -> Response[None]:
    response = Response(content=None, status_code=204)
    response.delete_cookie(key="access_token", path="/")
    return response
