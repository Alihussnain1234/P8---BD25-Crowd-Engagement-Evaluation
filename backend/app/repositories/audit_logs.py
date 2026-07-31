from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.schemas.domain import AuditLogCreate


class AuditLogRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, audit_in: AuditLogCreate) -> AuditLog:
        audit_log = AuditLog(**audit_in.model_dump())
        self.session.add(audit_log)
        self.session.flush()
        return audit_log

    def list(self, *, limit: int = 100) -> list[AuditLog]:
        statement = select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)
        return list(self.session.scalars(statement))
