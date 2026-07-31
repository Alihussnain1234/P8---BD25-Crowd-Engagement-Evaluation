from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.models.enums import UserRole
from app.schemas.domain import UserRead


class LoginRequest(BaseModel):
    email: str = Field(min_length=1, max_length=320)
    password: str = Field(min_length=1, max_length=256)

    @field_validator("email")
    @classmethod
    def normalise_email(cls, value: str) -> str:
        return value.strip().lower()


class AuthUser(UserRead):
    permissions: list[str]


class LoginResponse(BaseModel):
    user: AuthUser
    expires_at: datetime


class CurrentUserResponse(BaseModel):
    user: AuthUser


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=12, max_length=256)


class MessageResponse(BaseModel):
    message: str


ROLE_PERMISSIONS: dict[UserRole, list[str]] = {
    UserRole.VIEWER: ["dashboard:view", "reports:view", "exports:csv"],
    UserRole.ANALYST: [
        "dashboard:view",
        "reports:view",
        "exports:csv",
        "datasets:validate",
        "datasets:import",
        "reports:generate",
    ],
    UserRole.ADMINISTRATOR: [
        "dashboard:view",
        "reports:view",
        "exports:csv",
        "datasets:validate",
        "datasets:import",
        "reports:generate",
        "users:manage",
        "audit_logs:view",
    ],
}


def auth_user_from_domain(user) -> AuthUser:
    return AuthUser(
        **UserRead.model_validate(user).model_dump(),
        permissions=ROLE_PERMISSIONS[user.role],
    )
