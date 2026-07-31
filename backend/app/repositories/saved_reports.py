from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.saved_report import SavedReport
from app.schemas.domain import SavedReportCreate


class SavedReportRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, report_in: SavedReportCreate) -> SavedReport:
        report = SavedReport(**report_in.model_dump())
        self.session.add(report)
        self.session.flush()
        return report

    def list_for_user(self, user_id: uuid.UUID, *, limit: int = 100) -> list[SavedReport]:
        statement = (
            select(SavedReport)
            .where(SavedReport.created_by_user_id == user_id)
            .order_by(SavedReport.created_at.desc())
            .limit(limit)
        )
        return list(self.session.scalars(statement))
