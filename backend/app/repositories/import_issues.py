from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import ValidationSeverity
from app.models.import_issue import ImportIssue
from app.schemas.domain import ImportIssueCreate


class ImportIssueRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, issue_in: ImportIssueCreate) -> ImportIssue:
        issue = ImportIssue(**issue_in.model_dump())
        self.session.add(issue)
        self.session.flush()
        return issue

    def list_for_dataset(
        self,
        dataset_id: uuid.UUID,
        *,
        severity: ValidationSeverity | None = None,
    ) -> list[ImportIssue]:
        statement = select(ImportIssue).where(ImportIssue.dataset_id == dataset_id)
        if severity is not None:
            statement = statement.where(ImportIssue.severity == severity)
        statement = statement.order_by(ImportIssue.source_row_number, ImportIssue.rule_id)
        return list(self.session.scalars(statement))
