from enum import Enum
from typing import Callable

import jwt
from fastapi import Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from common.errors import AppError
from common.settings import CommonSettings

bearer_scheme = HTTPBearer(auto_error=False)
_common_settings = CommonSettings()


class Role(str, Enum):
    STUDENT = "student"
    LIBRARIAN = "librarian"
    ADMIN = "admin"


class TokenUser(BaseModel):
    user_id: str
    email: str
    role: Role
    token_type: str = "access"


def _decode_access_token(token: str, settings: CommonSettings) -> TokenUser:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.ExpiredSignatureError as exc:
        raise AppError(
            code="TOKEN_EXPIRED",
            message="Access token has expired. Use your refresh token to obtain a new one.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise AppError(
            code="INVALID_TOKEN",
            message="Invalid authentication token.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        ) from exc

    token_type = payload.get("type")
    if token_type != "access":
        raise AppError(
            code="WRONG_TOKEN_TYPE",
            message="An access token is required for this endpoint.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    sub = payload.get("sub")
    email = payload.get("email", "")
    role_raw = payload.get("role")
    if not sub or not role_raw:
        raise AppError(
            code="INVALID_TOKEN_CLAIMS",
            message="Authentication token is missing required claims.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    try:
        role = Role(role_raw)
    except ValueError as exc:
        raise AppError(
            code="INVALID_ROLE",
            message="Token contains an unrecognized role.",
            status_code=status.HTTP_403_FORBIDDEN,
        ) from exc

    return TokenUser(user_id=str(sub), email=str(email), role=role, token_type=token_type)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> TokenUser:
    """Validate Bearer JWT access token (shared across Modules 1-4)."""
    if not _common_settings.auth_enabled:
        return TokenUser(
            user_id="dev-local-user",
            email="dev@smartlibrary.local",
            role=Role.ADMIN,
            token_type="access",
        )

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppError(
            code="MISSING_TOKEN",
            message="Authorization header with Bearer access token is required.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    return _decode_access_token(credentials.credentials, _common_settings)


def require_roles(*allowed_roles: Role) -> Callable[..., TokenUser]:
    """Single shared FastAPI dependency enforcing both JWT validity and role access."""
    allowed = set(allowed_roles)

    def _dependency(user: TokenUser = Depends(get_current_user)) -> TokenUser:
        if _common_settings.auth_enabled and allowed and user.role not in allowed:
            raise AppError(
                code="INSUFFICIENT_ROLE",
                message=f"Role '{user.role.value}' is not authorized for this endpoint.",
                status_code=status.HTTP_403_FORBIDDEN,
                details={"allowed_roles": sorted(r.value for r in allowed)},
            )
        return user

    return _dependency
