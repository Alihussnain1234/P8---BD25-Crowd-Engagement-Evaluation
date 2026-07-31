from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.security import hash_session_token, is_expired
from app.db.session import get_db
from app.models.auth_session import AuthSession
from app.models.enums import UserRole, UserStatus
from app.models.user import User
from app.repositories.auth_sessions import AuthSessionRepository

DbSession = Annotated[Session, Depends(get_db)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


@dataclass(frozen=True)
class AuthContext:
    user: User
    auth_session: AuthSession


def get_current_auth_context(
    request: Request,
    db: DbSession,
    settings: SettingsDep,
) -> AuthContext:
    token = request.cookies.get(settings.auth_session_cookie_name)
    if not token:
        raise AppError(
            code="AUTHENTICATION_REQUIRED",
            message="Authentication is required.",
            status_code=401,
        )

    token_hash = hash_session_token(token, settings.secret_key)
    auth_session = AuthSessionRepository(db).get_by_token_hash(token_hash)
    if (
        auth_session is None
        or auth_session.revoked_at is not None
        or is_expired(auth_session.expires_at)
        or auth_session.user.status != UserStatus.ACTIVE
    ):
        raise AppError(
            code="AUTHENTICATION_REQUIRED",
            message="Authentication is required.",
            status_code=401,
        )

    return AuthContext(user=auth_session.user, auth_session=auth_session)


CurrentAuth = Annotated[AuthContext, Depends(get_current_auth_context)]


def require_roles(*allowed_roles: UserRole) -> Callable[[CurrentAuth], AuthContext]:
    def dependency(context: CurrentAuth) -> AuthContext:
        if context.user.role not in allowed_roles:
            raise AppError(
                code="FORBIDDEN",
                message="You do not have permission to perform this action.",
                status_code=403,
            )
        return context

    return dependency


ViewerAuth = Annotated[
    AuthContext,
    Depends(require_roles(UserRole.VIEWER, UserRole.ANALYST, UserRole.ADMINISTRATOR)),
]
AnalystAuth = Annotated[
    AuthContext,
    Depends(require_roles(UserRole.ANALYST, UserRole.ADMINISTRATOR)),
]
AdministratorAuth = Annotated[
    AuthContext,
    Depends(require_roles(UserRole.ADMINISTRATOR)),
]
