from __future__ import annotations

from datetime import date
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.dataset import Dataset
from app.models.enums import (
    AggregationInterval,
    DatasetStatus,
    DateValueType,
    RowValidationStatus,
    UserRole,
)
from app.models.footfall_record import FootfallRecord
from app.models.import_issue import ImportIssue
from app.models.user import User


def create_user(db_session: Session, role: UserRole = UserRole.ANALYST) -> User:
    user = User(
        email="analytics@example.test",
        display_name="Analytics User",
        password_hash=hash_password("correct-local-password"),
        role=role,
    )
    db_session.add(user)
    db_session.flush()
    return user


def login(api_client: TestClient) -> None:
    response = api_client.post(
        "/api/v1/auth/login",
        json={"email": "analytics@example.test", "password": "correct-local-password"},
    )
    assert response.status_code == 200


def create_dataset(db_session: Session, user: User, checksum: str = "c") -> Dataset:
    dataset = Dataset(
        source_filename="analytics.csv",
        stored_filename="analytics.csv",
        file_sha256=checksum * 64,
        uploaded_by_user_id=user.id,
        status=DatasetStatus.IMPORTED,
        total_rows=5,
        accepted_rows=4,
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
    parsed_date: date | None,
    total: str,
    visiting: str,
    passing: str,
    interval: AggregationInterval = AggregationInterval.DAILY,
    event_name: str | None = None,
    event_took_place: bool | None = None,
    date_label: str | None = None,
    validation_status: RowValidationStatus = RowValidationStatus.ACCEPTED,
) -> FootfallRecord:
    source_date_value = date_label or (parsed_date.isoformat() if parsed_date else "Monday")
    record = FootfallRecord(
        dataset_id=dataset.id,
        source_row_number=row_number,
        source_file_line_number=row_number + 1,
        raw_values={"Date": source_date_value},
        area="Bradford - City Centre",
        aggregation_interval=interval,
        source_date_value=source_date_value,
        date_value_type=DateValueType.CATEGORY_LABEL if date_label else DateValueType.CALENDAR_DATE,
        parsed_date=parsed_date,
        date_label=date_label,
        total_footfall=Decimal(total),
        average_footfall=Decimal(total),
        total_visiting=Decimal(visiting),
        average_visiting=Decimal(visiting),
        total_passing_through=Decimal(passing),
        average_passing_through=Decimal(passing),
        event_name_raw=event_name,
        event_name_normalised=event_name,
        event_status_raw="YES" if event_took_place else "",
        event_took_place=event_took_place,
        validation_status=validation_status,
    )
    db_session.add(record)
    db_session.flush()
    return record


def seed_analytics_records(db_session: Session) -> Dataset:
    user = create_user(db_session)
    dataset = create_dataset(db_session, user)
    add_record(
        db_session,
        dataset,
        row_number=1,
        parsed_date=date(2024, 1, 1),
        total="100",
        visiting="60",
        passing="40",
        event_name="Market",
        event_took_place=True,
    )
    add_record(
        db_session,
        dataset,
        row_number=2,
        parsed_date=date(2024, 1, 2),
        total="200",
        visiting="120",
        passing="80",
        event_took_place=False,
        validation_status=RowValidationStatus.ACCEPTED_WITH_WARNINGS,
    )
    add_record(
        db_session,
        dataset,
        row_number=3,
        parsed_date=date(2024, 1, 3),
        total="300",
        visiting="180",
        passing="120",
        event_name="Market",
        event_took_place=True,
    )
    add_record(
        db_session,
        dataset,
        row_number=4,
        parsed_date=date(2024, 1, 4),
        total="400",
        visiting="240",
        passing="160",
        event_took_place=False,
    )
    add_record(
        db_session,
        dataset,
        row_number=5,
        parsed_date=date(2024, 1, 1),
        total="999",
        visiting="500",
        passing="499",
        interval=AggregationInterval.MONTHLY,
    )
    add_record(
        db_session,
        dataset,
        row_number=6,
        parsed_date=None,
        total="70",
        visiting="40",
        passing="30",
        interval=AggregationInterval.DAY_OF_WEEK,
        date_label="Monday",
    )
    db_session.add(
        ImportIssue(
            dataset_id=dataset.id,
            footfall_record_id=None,
            source_row_number=2,
            source_file_line_number=3,
            rule_id="VAL-012",
            field_name="Event Name",
            severity="warning",
            message="Event name is blank.",
            may_import_record=True,
        )
    )
    db_session.flush()
    return dataset


def test_summary_defaults_to_daily_and_does_not_mix_monthly(
    api_client: TestClient,
    db_session: Session,
) -> None:
    seed_analytics_records(db_session)
    login(api_client)

    response = api_client.get("/api/v1/analytics/summary")

    payload = response.json()
    assert response.status_code == 200
    assert payload["meta"]["applied_filters"]["aggregation_interval"] == "daily"
    assert payload["meta"]["record_count"] == 4
    assert payload["total_footfall"]["total"] == 1000
    assert payload["total_footfall"]["mean"] == 250
    assert payload["total_footfall"]["median"] == 250
    assert payload["event_record_count"] == 2
    assert payload["non_event_record_count"] == 2


def test_time_series_supports_date_filter_sorting_and_pagination(
    api_client: TestClient,
    db_session: Session,
) -> None:
    seed_analytics_records(db_session)
    login(api_client)

    response = api_client.get(
        "/api/v1/analytics/time-series",
        params={
            "start_date": "2024-01-02",
            "sort_by": "total_footfall",
            "sort_direction": "desc",
            "page": 1,
            "page_size": 2,
        },
    )

    payload = response.json()
    assert response.status_code == 200
    assert payload["total_items"] == 3
    assert [item["total_footfall"] for item in payload["items"]] == [400, 300]


def test_visiting_vs_passing_returns_component_shares(
    api_client: TestClient,
    db_session: Session,
) -> None:
    seed_analytics_records(db_session)
    login(api_client)

    response = api_client.get("/api/v1/analytics/visiting-vs-passing-through")

    first = response.json()["items"][0]
    assert response.status_code == 200
    assert first["total_visiting"] == 60
    assert first["total_passing_through"] == 40
    assert first["visiting_share_percent"] == 60
    assert first["passing_through_share_percent"] == 40


def test_day_of_week_uses_one_interval_and_labels(
    api_client: TestClient,
    db_session: Session,
) -> None:
    seed_analytics_records(db_session)
    login(api_client)

    response = api_client.get("/api/v1/analytics/day-of-week")

    payload = response.json()
    assert response.status_code == 200
    assert payload["meta"]["applied_filters"]["aggregation_interval"] == "dayOfWeek"
    assert payload["items"] == [
        {
            "day": "Monday",
            "record_count": 1,
            "total_footfall": 70,
            "mean_footfall": 70,
            "median_footfall": 70,
        }
    ]


def test_event_name_comparison_is_descriptive(
    api_client: TestClient,
    db_session: Session,
) -> None:
    seed_analytics_records(db_session)
    login(api_client)

    response = api_client.get("/api/v1/analytics/event-name-comparison")

    payload = response.json()
    market = next(item for item in payload["items"] if item["event_name"] == "Market")
    blank = next(item for item in payload["items"] if item["event_name"] is None)
    assert response.status_code == 200
    assert market["record_count"] == 2
    assert market["mean_footfall"] == 200
    assert blank["record_count"] == 2
    assert "descriptive only" in payload["methodological_warning"]


def test_event_vs_non_event_uses_same_interval_and_date_window_baseline(
    api_client: TestClient,
    db_session: Session,
) -> None:
    seed_analytics_records(db_session)
    login(api_client)

    response = api_client.get(
        "/api/v1/analytics/event-vs-non-event",
        params={"event_name": "Market"},
    )

    payload = response.json()
    assert response.status_code == 200
    assert payload["event"]["record_count"] == 2
    assert payload["baseline"]["record_count"] == 2
    assert payload["event"]["mean"] == 200
    assert payload["baseline"]["mean"] == 300
    assert payload["absolute_difference"] == -100
    assert payload["percentage_difference"] == -33.3333
    assert payload["visiting_mean_difference"] == -60
    assert payload["passing_through_mean_difference"] == -40
    assert "not evidence" in payload["methodological_warning"]


def test_event_vs_non_event_handles_zero_baseline_safely(
    api_client: TestClient,
    db_session: Session,
) -> None:
    user = create_user(db_session)
    dataset = create_dataset(db_session, user, checksum="d")
    add_record(
        db_session,
        dataset,
        row_number=1,
        parsed_date=date(2024, 1, 1),
        total="10",
        visiting="5",
        passing="5",
        event_name="Market",
        event_took_place=True,
    )
    add_record(
        db_session,
        dataset,
        row_number=2,
        parsed_date=date(2024, 1, 2),
        total="0",
        visiting="0",
        passing="0",
        event_took_place=False,
    )
    login(api_client)

    response = api_client.get("/api/v1/analytics/event-vs-non-event")

    payload = response.json()
    assert response.status_code == 200
    assert payload["baseline"]["mean"] == 0
    assert payload["percentage_difference"] is None
    assert "Small sample" in payload["meta"]["warnings"][0]


def test_highest_lowest_periods_are_independently_calculated(
    api_client: TestClient,
    db_session: Session,
) -> None:
    seed_analytics_records(db_session)
    login(api_client)

    response = api_client.get("/api/v1/analytics/highest-lowest-periods", params={"limit": 2})

    payload = response.json()
    assert response.status_code == 200
    assert [item["total_footfall"] for item in payload["highest"]] == [400, 300]
    assert [item["total_footfall"] for item in payload["lowest"]] == [100, 200]


def test_data_quality_summary_counts_statuses_and_rules(
    api_client: TestClient,
    db_session: Session,
) -> None:
    seed_analytics_records(db_session)
    login(api_client)

    response = api_client.get("/api/v1/analytics/data-quality-summary")

    payload = response.json()
    assert response.status_code == 200
    assert payload["validation_status_counts"]["accepted"] == 3
    assert payload["validation_status_counts"]["accepted_with_warnings"] == 1
    assert payload["issue_rule_counts"]["VAL-012"] == 1
    assert payload["datasets_in_scope"] == 1


def test_search_and_footfall_range_filters_are_applied(
    api_client: TestClient,
    db_session: Session,
) -> None:
    seed_analytics_records(db_session)
    login(api_client)

    response = api_client.get(
        "/api/v1/analytics/summary",
        params={"search_term": "Market", "minimum_footfall": 250, "maximum_footfall": 350},
    )

    payload = response.json()
    assert response.status_code == 200
    assert payload["meta"]["record_count"] == 1
    assert payload["total_footfall"]["total"] == 300
