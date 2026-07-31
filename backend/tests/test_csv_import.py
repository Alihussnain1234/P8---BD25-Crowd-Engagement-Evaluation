from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.models.audit_log import AuditLog
from app.models.dataset import Dataset
from app.models.enums import DatasetStatus, UserRole
from app.models.footfall_record import FootfallRecord
from app.models.import_issue import ImportIssue
from app.models.user import User

HEADERS = [
    "Event Name",
    "area",
    "Interval",
    "Date",
    "Total Footfall",
    "Average Footfall",
    "Total Visiting",
    "Average Visiting",
    "Total Passing through",
    "Average Passing through",
    "Event took place",
]


def csv_text(rows: list[list[str]], headers: list[str] | None = None) -> str:
    selected_headers = headers or HEADERS
    lines = [",".join(selected_headers)]
    lines.extend(",".join(row) for row in rows)
    return "\n".join(lines) + "\n"


def valid_row(
    *,
    date: str = "01/01/2024",
    event_name: str = "Market",
    event: str = "YES",
) -> list[str]:
    return [
        event_name,
        "Bradford - City Centre",
        "daily",
        date,
        "100",
        "100",
        "60",
        "60",
        "40",
        "40",
        event,
    ]


def create_analyst(db_session: Session, role: UserRole = UserRole.ANALYST) -> User:
    user = User(
        email=f"{role.value}@example.test",
        display_name=role.value.title(),
        password_hash=hash_password("correct-local-password"),
        role=role,
    )
    db_session.add(user)
    db_session.flush()
    return user


def login(api_client: TestClient, email: str = "analyst@example.test") -> None:
    response = api_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "correct-local-password"},
    )
    assert response.status_code == 200


def upload(
    api_client: TestClient,
    path: str,
    content: str | bytes,
    *,
    endpoint: str = "/api/v1/datasets/validate",
) -> object:
    data = content.encode("utf-8") if isinstance(content, str) else content
    return api_client.post(endpoint, files={"file": (path, data, "text/csv")})


def test_valid_minimal_csv_preview_and_import(
    api_client: TestClient,
    db_session: Session,
) -> None:
    create_analyst(db_session)
    login(api_client)
    content = csv_text([valid_row()])

    preview = upload(api_client, "minimal.csv", content)
    imported = upload(api_client, "minimal.csv", content, endpoint="/api/v1/datasets/import")

    assert preview.status_code == 200
    assert preview.json()["can_import"] is True
    assert preview.json()["accepted_rows"] == 1
    assert preview.json()["warning_rows"] == 0
    assert imported.status_code == 201
    assert imported.json()["dataset"]["total_rows"] == 1
    assert db_session.query(Dataset).count() == 1
    assert db_session.query(FootfallRecord).count() == 1
    assert db_session.query(ImportIssue).count() == 0


def test_supplied_csv_imports_successfully_with_warnings(
    api_client: TestClient,
    db_session: Session,
) -> None:
    create_analyst(db_session)
    login(api_client)
    supplied_csv = Path(__file__).parents[2] / "data" / "raw" / "city_centre_footfall.csv"
    content = supplied_csv.read_bytes()

    response = upload(
        api_client,
        "city_centre_footfall.csv",
        content,
        endpoint="/api/v1/datasets/import",
    )

    payload = response.json()
    assert response.status_code == 201
    assert payload["summary"]["total_rows"] == 826
    assert payload["summary"]["rejected_rows"] == 0
    assert payload["summary"]["warning_rows"] > 0
    assert payload["summary"]["warning_count"] > 0
    assert db_session.query(FootfallRecord).count() == 826
    assert db_session.query(ImportIssue).count() > 0
    assert db_session.query(AuditLog).filter_by(action="dataset.import.completed").count() == 1


def test_missing_headers_are_reported_as_file_error(
    api_client: TestClient,
    db_session: Session,
) -> None:
    create_analyst(db_session)
    login(api_client)
    content = csv_text([["Bradford - City Centre", "daily"]], headers=["area", "Interval"])

    response = upload(api_client, "missing.csv", content)

    assert response.status_code == 200
    assert response.json()["can_import"] is False
    assert response.json()["error_count"] == 1
    assert response.json()["issues"][0]["rule_id"] == "VAL-001"


def test_invalid_numeric_field_rejects_row(
    api_client: TestClient,
    db_session: Session,
) -> None:
    create_analyst(db_session)
    login(api_client)
    row = valid_row()
    row[4] = "not-a-number"

    response = upload(api_client, "invalid-number.csv", csv_text([row]))

    assert response.status_code == 200
    assert response.json()["rejected_rows"] == 1
    assert response.json()["issues"][0]["rule_id"] == "VAL-009"


def test_negative_values_reject_row(api_client: TestClient, db_session: Session) -> None:
    create_analyst(db_session)
    login(api_client)
    row = valid_row()
    row[4] = "-1"

    response = upload(api_client, "negative.csv", csv_text([row]))

    assert response.status_code == 200
    assert response.json()["rejected_rows"] == 1
    assert response.json()["issues"][0]["rule_id"] == "VAL-010"


def test_invalid_dates_reject_row(api_client: TestClient, db_session: Session) -> None:
    create_analyst(db_session)
    login(api_client)

    response = upload(api_client, "bad-date.csv", csv_text([valid_row(date="32/01/2024")]))

    assert response.status_code == 200
    assert response.json()["rejected_rows"] == 1
    assert response.json()["issues"][0]["rule_id"] == "VAL-007"


def test_weekday_labels_import_transparently(
    api_client: TestClient,
    db_session: Session,
) -> None:
    create_analyst(db_session)
    login(api_client)

    response = upload(
        api_client,
        "weekday.csv",
        csv_text([valid_row(date="Monday")]),
        endpoint="/api/v1/datasets/import",
    )

    record = db_session.query(FootfallRecord).one()
    assert response.status_code == 201
    assert response.json()["summary"]["issues"][0]["rule_id"] == "VAL-006"
    assert record.parsed_date is None
    assert record.date_label == "Monday"
    assert record.validation_status == "accepted_with_warnings"


def test_unknown_interval_rejects_row(api_client: TestClient, db_session: Session) -> None:
    create_analyst(db_session)
    login(api_client)
    row = valid_row()
    row[2] = "hourly"

    response = upload(api_client, "bad-interval.csv", csv_text([row]))

    assert response.status_code == 200
    assert response.json()["rejected_rows"] == 1
    assert response.json()["issues"][0]["rule_id"] == "VAL-004"


def test_duplicate_rows_are_warnings_not_rejections(
    api_client: TestClient,
    db_session: Session,
) -> None:
    create_analyst(db_session)
    login(api_client)
    row = valid_row()

    response = upload(api_client, "duplicates.csv", csv_text([row, row]))

    issue_ids = {issue["rule_id"] for issue in response.json()["issues"]}
    assert response.status_code == 200
    assert response.json()["warning_rows"] == 2
    assert response.json()["rejected_rows"] == 0
    assert "VAL-016" in issue_ids
    assert "VAL-017" in issue_ids


def test_component_total_mismatches_are_warnings(
    api_client: TestClient,
    db_session: Session,
) -> None:
    create_analyst(db_session)
    login(api_client)
    row = valid_row()
    row[6] = "20"

    response = upload(api_client, "mismatch.csv", csv_text([row]))

    issue_ids = {issue["rule_id"] for issue in response.json()["issues"]}
    assert response.status_code == 200
    assert response.json()["warning_rows"] == 1
    assert response.json()["rejected_rows"] == 0
    assert "VAL-014" in issue_ids


def test_empty_files_are_rejected_before_import(
    api_client: TestClient,
    db_session: Session,
) -> None:
    create_analyst(db_session)
    login(api_client)

    preview = upload(api_client, "empty.csv", "")
    imported = upload(api_client, "empty.csv", "", endpoint="/api/v1/datasets/import")

    assert preview.status_code == 200
    assert preview.json()["can_import"] is False
    assert imported.status_code == 400
    assert db_session.query(Dataset).count() == 0


def test_oversized_files_are_rejected(
    api_client: TestClient,
    db_session: Session,
    monkeypatch,
) -> None:
    create_analyst(db_session)
    login(api_client)
    monkeypatch.setenv("CSV_UPLOAD_MAX_BYTES", "10")
    get_settings.cache_clear()

    try:
        response = upload(api_client, "oversized.csv", csv_text([valid_row()]))
    finally:
        get_settings.cache_clear()

    assert response.status_code == 413


def test_duplicate_import_requires_explicit_confirmation(
    api_client: TestClient,
    db_session: Session,
) -> None:
    create_analyst(db_session)
    login(api_client)
    content = csv_text([valid_row()])
    first = upload(api_client, "minimal.csv", content, endpoint="/api/v1/datasets/import")
    duplicate = upload(api_client, "minimal.csv", content, endpoint="/api/v1/datasets/import")
    confirmed = upload(
        api_client,
        "minimal.csv",
        content,
        endpoint="/api/v1/datasets/import?confirm_duplicate=true",
    )

    assert first.status_code == 201
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "DUPLICATE_DATASET"
    assert confirmed.status_code == 201
    assert db_session.query(Dataset).filter_by(status=DatasetStatus.IMPORTED).count() == 2


def test_dataset_list_details_and_issues_endpoints(
    api_client: TestClient,
    db_session: Session,
) -> None:
    create_analyst(db_session)
    login(api_client)
    response = upload(
        api_client,
        "mismatch.csv",
        csv_text([valid_row(event_name="", event="")]),
        endpoint="/api/v1/datasets/import",
    )
    dataset_id = response.json()["dataset"]["id"]

    list_response = api_client.get("/api/v1/datasets")
    detail_response = api_client.get(f"/api/v1/datasets/{dataset_id}")
    issues_response = api_client.get(f"/api/v1/datasets/{dataset_id}/issues")

    assert list_response.status_code == 200
    assert list_response.json()["items"][0]["id"] == dataset_id
    assert detail_response.status_code == 200
    assert issues_response.status_code == 200
    assert issues_response.json()["items"][0]["rule_id"] == "VAL-012"
