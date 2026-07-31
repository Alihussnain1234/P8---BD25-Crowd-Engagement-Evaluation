from __future__ import annotations

from fastapi import APIRouter, Request, Response

from app.api.dependencies import CurrentAuth, DbSession, SettingsDep
from app.schemas.auth import (
    ChangePasswordRequest,
    CurrentUserResponse,
    LoginRequest,
    LoginResponse,
    MessageResponse,
    auth_user_from_domain,
)
from app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["authentication"])


def client_ip(request: Request) -> str | None:
    return request.client.host if request.client is not None else None


@router.post("/login", response_model=LoginResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: DbSession,
    settings: SettingsDep,
) -> LoginResponse:
    result = AuthService(db, settings).login(
        email=payload.email,
        password=payload.password,
        ip_address=client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    max_age = settings.auth_session_minutes * 60
    response.set_cookie(
        key=settings.auth_session_cookie_name,
        value=result.session_token,
        max_age=max_age,
        expires=max_age,
        httponly=True,
        secure=settings.auth_cookie_secure,
        samesite="lax",
        path="/",
    )
    return LoginResponse(
        user=auth_user_from_domain(result.user),
        expires_at=result.auth_session.expires_at,
    )


@router.post("/logout", response_model=MessageResponse)
def logout(
    response: Response,
    context: CurrentAuth,
    db: DbSession,
    settings: SettingsDep,
) -> MessageResponse:
    AuthService(db, settings).logout(context.auth_session, context.user)
    response.delete_cookie(
        key=settings.auth_session_cookie_name,
        path="/",
        secure=settings.auth_cookie_secure,
        httponly=True,
        samesite="lax",
    )
    return MessageResponse(message="Logged out.")


@router.get("/me", response_model=CurrentUserResponse)
def current_user(context: CurrentAuth) -> CurrentUserResponse:
    return CurrentUserResponse(user=auth_user_from_domain(context.user))


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    payload: ChangePasswordRequest,
    context: CurrentAuth,
    db: DbSession,
    settings: SettingsDep,
) -> MessageResponse:
    AuthService(db, settings).change_password(
        user=context.user,
        auth_session=context.auth_session,
        current_password=payload.current_password,
        new_password=payload.new_password,
    )
    return MessageResponse(message="Password changed.")
