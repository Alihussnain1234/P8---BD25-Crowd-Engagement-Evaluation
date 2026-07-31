from __future__ import annotations

from fastapi import APIRouter

from app.api.dependencies import AdministratorAuth, DbSession, ViewerAuth
from app.repositories.audit_logs import AuditLogRepository
from app.repositories.users import UserRepository
from app.schemas.domain import AuditLogRead, UserRead

router = APIRouter(tags=["access-controlled"])


@router.get("/dashboard", response_model=dict[str, str])
def dashboard(_context: ViewerAuth) -> dict[str, str]:
    return {"status": "authorised"}


@router.get("/users", response_model=list[UserRead])
def list_users(_context: AdministratorAuth, db: DbSession) -> list[UserRead]:
    return [UserRead.model_validate(user) for user in UserRepository(db).list()]


@router.get("/audit-logs", response_model=list[AuditLogRead])
def list_audit_logs(_context: AdministratorAuth, db: DbSession) -> list[AuditLogRead]:
    return [AuditLogRead.model_validate(log) for log in AuditLogRepository(db).list()]
