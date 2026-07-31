from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.dataset import Dataset
from app.models.enums import (
    AggregationInterval,
    AuditOutcome,
    DateValueType,
    RowValidationStatus,
    UserRole,
    UserStatus,
    ValidationSeverity,
)
from app.repositories.audit_logs import AuditLogRepository
from app.repositories.datasets import DatasetRepository
from app.repositories.footfall_records import FootfallRecordRepository
from app.repositories.import_issues import ImportIssueRepository
from app.repositories.saved_reports import SavedReportRepository
from app.repositories.users import UserRepository
from app.schemas.domain import (
    AuditLogCreate,
    DatasetCreate,
    FootfallRecordCreate,
    ImportIssueCreate,
    SavedReportCreate,
    UserCreate,
)


def test_user_repository_creates_and_deactivates_user(db_session: Session) -> None:
    repository = UserRepository(db_session)
    user = repository.create(
        UserCreate(
            email="VIEWER@EXAMPLE.TEST",
            display_name="Viewer",
            password="a-long-local-password",
            role=UserRole.VIEWER,
        )
    )
    repository.deactivate(user)

    assert repository.get_by_email("viewer@example.test") == user
    assert user.status == UserStatus.DISABLED
    assert user.disabled_at is not None


def test_dataset_repository_lists_by_status(db_session: Session, demo_user) -> None:
    repository = DatasetRepository(db_session)
    dataset = repository.create(
        DatasetCreate(
            source_filename="city_centre_footfall.csv",
            stored_filename="stored.csv",
            file_sha256="b" * 64,
            uploaded_by_user_id=demo_user.id,
        )
    )

    assert repository.get(dataset.id) == dataset
    assert repository.list(status=dataset.status) == [dataset]


def test_record_and_issue_repositories(
    db_session: Session,
    demo_dataset: Dataset,
) -> None:
    record_repository = FootfallRecordRepository(db_session)
    issue_repository = ImportIssueRepository(db_session)
    record = record_repository.create(
        FootfallRecordCreate(
            dataset_id=demo_dataset.id,
            source_row_number=4,
            source_file_line_number=5,
            raw_values={"Date": "2022-01-04"},
            area="Bradford City Centre",
            aggregation_interval=AggregationInterval.DAILY,
            source_date_value="2022-01-04",
            date_value_type=DateValueType.CALENDAR_DATE,
            parsed_date=date(2022, 1, 4),
            total_footfall=Decimal("10.0000"),
            average_footfall=Decimal("5.0000"),
            total_visiting=Decimal("6.0000"),
            average_visiting=Decimal("3.0000"),
            total_passing_through=Decimal("4.0000"),
            average_passing_through=Decimal("2.0000"),
            validation_status=RowValidationStatus.ACCEPTED_WITH_WARNINGS,
        )
    )
    issue = issue_repository.create(
        ImportIssueCreate(
            dataset_id=demo_dataset.id,
            footfall_record_id=record.id,
            source_row_number=record.source_row_number,
            source_file_line_number=record.source_file_line_number,
            rule_id="VAL-010",
            field_name="Average Footfall",
            severity=ValidationSeverity.WARNING,
            message="Component reconciliation warning.",
            raw_value="5",
            may_import_record=True,
        )
    )

    assert record_repository.search(dataset_id=demo_dataset.id) == [record]
    assert issue_repository.list_for_dataset(demo_dataset.id) == [issue]


def test_report_and_audit_repositories(db_session: Session, demo_user, demo_dataset) -> None:
    report_repository = SavedReportRepository(db_session)
    audit_repository = AuditLogRepository(db_session)
    report = report_repository.create(
        SavedReportCreate(
            title="Event comparison",
            created_by_user_id=demo_user.id,
            dataset_id=demo_dataset.id,
            report_type="event_comparison",
            filters={"event": "Bradford Festival"},
            report_metadata={"causation_disclaimer": True},
        )
    )
    audit_log = audit_repository.create(
        AuditLogCreate(
            actor_user_id=demo_user.id,
            actor_email_snapshot=demo_user.email,
            action="report.generated",
            target_type="report",
            target_id=report.id,
            outcome=AuditOutcome.SUCCESS,
        )
    )

    assert report_repository.list_for_user(demo_user.id) == [report]
    assert audit_repository.list() == [audit_log]
