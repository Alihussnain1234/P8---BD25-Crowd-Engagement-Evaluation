from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.models.enums import (
    AggregationInterval,
    AuditOutcome,
    DateValueType,
    ReportStatus,
    ReportType,
    RowValidationStatus,
    ValidationSeverity,
)
from app.models.footfall_record import FootfallRecord
from app.models.import_issue import ImportIssue
from app.models.saved_report import SavedReport
from app.models.user import User


def test_model_creation_and_relationships(
    db_session: Session,
    demo_user: User,
    demo_record: FootfallRecord,
) -> None:
    issue = ImportIssue(
        dataset_id=demo_record.dataset_id,
        footfall_record_id=demo_record.id,
        source_row_number=1,
        source_file_line_number=2,
        rule_id="VAL-001",
        field_name="Date",
        severity=ValidationSeverity.WARNING,
        message="Demo warning",
        raw_value="2022-01-01",
        may_import_record=True,
    )
    audit_log = AuditLog(
        actor_user_id=demo_user.id,
        actor_email_snapshot=demo_user.email,
        action="dataset.import.completed",
        target_type="dataset",
        target_id=demo_record.dataset_id,
        outcome=AuditOutcome.SUCCESS,
        details={"records": 1},
    )
    report = SavedReport(
        title="Daily CSV export",
        created_by_user_id=demo_user.id,
        dataset_id=demo_record.dataset_id,
        report_type=ReportType.CSV_EXPORT,
        status=ReportStatus.QUEUED,
        filters={"interval": "daily"},
        report_metadata={"causation_disclaimer": True},
    )
    db_session.add_all([issue, audit_log, report])
    db_session.flush()

    assert demo_record.dataset.uploaded_by == demo_user
    assert issue.footfall_record == demo_record
    assert audit_log.actor == demo_user
    assert report.created_by == demo_user
    assert report.dataset == demo_record.dataset
    assert demo_user.created_at.tzinfo is not None
    assert demo_record.created_at.tzinfo is not None


def test_day_of_week_record_preserves_category_label(
    db_session: Session,
    demo_dataset,
) -> None:
    record = FootfallRecord(
        dataset_id=demo_dataset.id,
        source_row_number=2,
        source_file_line_number=3,
        raw_values={"Date": "Monday"},
        area="Bradford City Centre",
        aggregation_interval=AggregationInterval.DAY_OF_WEEK,
        source_date_value="Monday",
        date_value_type=DateValueType.CATEGORY_LABEL,
        parsed_date=None,
        date_label="Monday",
        total_footfall=Decimal("200.0000"),
        average_footfall=Decimal("100.0000"),
        total_visiting=Decimal("120.0000"),
        average_visiting=Decimal("60.0000"),
        total_passing_through=Decimal("80.0000"),
        average_passing_through=Decimal("40.0000"),
        validation_status=RowValidationStatus.ACCEPTED_WITH_WARNINGS,
    )
    db_session.add(record)
    db_session.flush()

    assert record.parsed_date is None
    assert record.date_label == "Monday"
    assert record.source_row_number == 2


def test_calendar_record_preserves_original_and_normalised_date(
    demo_record: FootfallRecord,
) -> None:
    assert demo_record.source_date_value == "2022-01-01"
    assert demo_record.parsed_date == date(2022, 1, 1)
    assert demo_record.source_file_line_number == 2
