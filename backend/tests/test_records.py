from __future__ import annotations

import csv
import io
from datetime import date
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.audit_log import AuditLog
from app.models.dataset import Dataset
from app.models.enums import (
    AggregationInterval,
    DatasetStatus,
    DateValueType,
    RowValidationStatus,
    UserRole,
    ValidationSeverity,
)
from app.models.footfall_record import FootfallRecord
from app.models.import_issue import ImportIssue
from app.models.user import User


def create_user(db_session: Session, role: UserRole = UserRole.ANALYST) -> User:
    user = User(
        email="records@example.test",
        display_name="Records User",
        password_hash=hash_password("correct-local-password"),
        role=role,
    )
    db_session.add(user)
    db_session.flush()
    return user


def login(api_client: TestClient) -> None:
    response = api_client.post(
        "/api/v1/auth/login",
        json={"email": "records@example.test", "password": "correct-local-password"},
    )
    assert response.status_code == 200


def create_dataset(db_session: Session, user: User, checksum: str = "e") -> Dataset:
    dataset = Dataset(
        source_filename="records.csv",
        stored_filename="records.csv",
        file_sha256=checksum * 64,
        uploaded_by_user_id=user.id,
        status=DatasetStatus.IMPORTED,
        total_rows=6,
        accepted_rows=5,
        warning_rows=1,
        rejected_rows=0,
    )
    db_session.add(dataset)
    db_session.flush()
    return dataset


def add_record(
    db_session: Session,
    dataset: Dataset,
    *,
    row_number: int,
    total: str,
    parsed_date: date | None = None,
    date_label: str | None = None,
    interval: AggregationInterval = AggregationInterval.DAILY,
    event_name: str | None = None,
    event_took_place: bool | None = None,
    validation_status: RowValidationStatus = RowValidationStatus.ACCEPTED,
) -> FootfallRecord:
    source_date_value = date_label or (parsed_date.isoformat() if parsed_date else "Monday")
    record = FootfallRecord(
        dataset_id=dataset.id,
        source_row_number=row_number,
        source_file_line_number=row_number + 1,
        raw_values={"Date": source_date_value, "Event Name": event_name or ""},
        area="Bradford City Centre",
        aggregation_interval=interval,
        source_date_value=source_date_value,
        date_value_type=DateValueType.CATEGORY_LABEL if date_label else DateValueType.CALENDAR_DATE,
        parsed_date=parsed_date,
        date_label=date_label,
        total_footfall=Decimal(total),
        average_footfall=Decimal(total),
        total_visiting=Decimal(total) * Decimal("0.6"),
        average_visiting=Decimal(total) * Decimal("0.6"),
        total_passing_through=Decimal(total) * Decimal("0.4"),
        average_passing_through=Decimal(total) * Decimal("0.4"),
        event_name_raw=event_name,
        event_name_normalised=event_name,
        event_status_raw="YES" if event_took_place is True else "NO",
        event_took_place=event_took_place,
        validation_status=validation_status,
    )
    db_session.add(record)
    db_session.flush()
    return record


def seed_record_data(db_session: Session, role: UserRole = UserRole.ANALYST) -> Dataset:
    user = create_user(db_session, role=role)
    dataset = create_dataset(db_session, user)
    add_record(
        db_session,
        dataset,
        row_number=1,
        parsed_date=date(2024, 1, 1),
        total="100",
        event_name="Market",
        event_took_place=True,
    )
    warning_record = add_record(
        db_session,
        dataset,
        row_number=2,
        parsed_date=date(2024, 1, 2),
        total="250",
        event_took_place=False,
        validation_status=RowValidationStatus.ACCEPTED_WITH_WARNINGS,
    )
    add_record(
        db_session,
        dataset,
        row_number=3,
        parsed_date=date(2024, 1, 3),
        total="400",
        event_name="=SUM(1,1)",
        event_took_place=True,
    )
    add_record(
        db_session,
        dataset,
        row_number=4,
        parsed_date=date(2024, 1, 4),
        total="50",
        interval=AggregationInterval.WEEKLY,
    )
    add_record(
        db_session,
        dataset,
        row_number=5,
        total="75",
        date_label="Monday",
        interval=AggregationInterval.DAY_OF_WEEK,
    )
    db_session.add(
        ImportIssue(
            dataset_id=dataset.id,
            footfall_record_id=warning_record.id,
            source_row_number=2,
            source_file_line_number=3,
            rule_id="VAL-012",
            field_name="Event Name",
            severity=ValidationSeverity.WARNING,
            message="Event name is blank but may be imported.",
            raw_value="",
            may_import_record=True,
        )
    )
    db_session.flush()
    return dataset


def csv_data_rows(csv_text: str) -> list[dict[str, str]]:
    rows = list(csv.reader(io.StringIO(csv_text)))
    header_index = next(
        index
        for index, row in enumerate(rows)
        if len(row) > 1 and row[0] == "dataset_id" and row[1] == "source_row_number"
    )
    data_text = io.StringIO()
    writer = csv.writer(data_text)
    writer.writerows(rows[header_index:])
    data_text.seek(0)
    return list(csv.DictReader(data_text))


def test_record_search_defaults_to_daily_and_paginates_server_side(
    api_client: TestClient,
    db_session: Session,
) -> None:
    seed_record_data(db_session)
    login(api_client)

    response = api_client.get("/api/v1/records", params={"page": 1, "page_size": 2})

    payload = response.json()
    assert response.status_code == 200
    assert payload["applied_filters"]["aggregation_interval"] == "daily"
    assert payload["total_items"] == 3
    assert payload["total_pages"] == 2
    assert len(payload["items"]) == 2
    assert [item["source_row_number"] for item in payload["items"]] == [1, 2]


def test_record_search_supports_sorting_and_combined_filters(
    api_client: TestClient,
    db_session: Session,
) -> None:
    dataset = seed_record_data(db_session)
    login(api_client)

    response = api_client.get(
        "/api/v1/records",
        params={
            "dataset_id": str(dataset.id),
            "interval": "daily",
            "start_date": "2024-01-01",
            "end_date": "2024-01-03",
            "event_status": True,
            "minimum_footfall": 90,
            "maximum_footfall": 450,
            "sort_by": "total_footfall",
            "sort_direction": "desc",
        },
    )

    payload = response.json()
    assert response.status_code == 200
    assert payload["total_items"] == 2
    assert [item["total_footfall"] for item in payload["items"]] == [400, 100]
    assert payload["applied_filters"]["dataset_id"] == str(dataset.id)
    assert payload["applied_filters"]["event_status"] is True


def test_record_search_finds_event_text_and_returns_row_issues(
    api_client: TestClient,
    db_session: Session,
) -> None:
    seed_record_data(db_session)
    login(api_client)

    response = api_client.get("/api/v1/records", params={"search_term": "2024-01-02"})

    payload = response.json()
    assert response.status_code == 200
    assert payload["total_items"] == 1
    item = payload["items"][0]
    assert item["source_row_number"] == 2
    assert item["event_name_normalised"] is None
    assert item["validation_status"] == "accepted_with_warnings"
    assert item["import_issues"][0]["rule_id"] == "VAL-012"


def test_record_search_distinguishes_category_labels_from_calendar_dates(
    api_client: TestClient,
    db_session: Session,
) -> None:
    seed_record_data(db_session)
    login(api_client)

    response = api_client.get("/api/v1/records", params={"interval": "dayOfWeek"})

    payload = response.json()
    assert response.status_code == 200
    assert payload["items"][0]["date_value_type"] == "category_label"
    assert payload["items"][0]["parsed_date"] is None
    assert payload["items"][0]["date_label"] == "Monday"


def test_export_uses_active_filters_and_sanitises_formula_cells(
    api_client: TestClient,
    db_session: Session,
) -> None:
    seed_record_data(db_session)
    login(api_client)

    response = api_client.get(
        "/api/v1/records/export.csv",
        params={
            "interval": "daily",
            "event_status": True,
            "sort_by": "total_footfall",
            "sort_direction": "desc",
        },
    )

    rows = csv_data_rows(response.text)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert [row["total_footfall"] for row in rows] == ["400.0", "100.0"]
    assert rows[0]["event_name"] == "'=SUM(1,1)"
    assert all(row["event_status"] == "Event" for row in rows)
    assert "applied_filter,value" in response.text
    assert "interval,daily" in response.text


def test_export_uses_meaningful_filename_and_audits_action(
    api_client: TestClient,
    db_session: Session,
) -> None:
    dataset = seed_record_data(db_session)
    login(api_client)

    response = api_client.get(
        "/api/v1/records/export.csv",
        params={"dataset_id": str(dataset.id), "interval": "daily"},
    )

    audit_log = db_session.query(AuditLog).filter(AuditLog.action == "records.export.csv").one()
    assert response.status_code == 200
    assert "bd25-footfall-daily-" in response.headers["content-disposition"]
    assert audit_log.actor_email_snapshot == "records@example.test"
    assert audit_log.target_id == dataset.id
    assert audit_log.details is not None
    assert audit_log.details["row_count"] == 3
    assert audit_log.details["applied_filters"]["dataset_id"] == str(dataset.id)


def test_export_handles_empty_filtered_results_with_metadata(
    api_client: TestClient,
    db_session: Session,
) -> None:
    seed_record_data(db_session)
    login(api_client)

    response = api_client.get(
        "/api/v1/records/export.csv",
        params={"interval": "daily", "search_term": "not-present"},
    )

    rows = csv_data_rows(response.text)
    assert response.status_code == 200
    assert rows == []
    assert "record_count,0" in response.text


def test_viewer_can_search_but_cannot_export(
    api_client: TestClient,
    db_session: Session,
) -> None:
    seed_record_data(db_session, role=UserRole.VIEWER)
    login(api_client)

    search_response = api_client.get("/api/v1/records")
    export_response = api_client.get("/api/v1/records/export.csv")

    assert search_response.status_code == 200
    assert export_response.status_code == 403
