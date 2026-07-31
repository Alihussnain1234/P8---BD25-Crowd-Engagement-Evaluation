from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError, StatementError
from sqlalchemy.orm import Session

from app.models.dataset import Dataset
from app.models.enums import (
    AggregationInterval,
    DateValueType,
    RowValidationStatus,
    UserRole,
)
from app.models.footfall_record import FootfallRecord
from app.models.user import User


def test_duplicate_source_row_is_rejected(
    db_session: Session,
    demo_record: FootfallRecord,
) -> None:
    duplicate = FootfallRecord(
        dataset_id=demo_record.dataset_id,
        source_row_number=demo_record.source_row_number,
        source_file_line_number=3,
        raw_values={"Date": "2022-01-02"},
        area="Bradford City Centre",
        aggregation_interval=AggregationInterval.DAILY,
        source_date_value="2022-01-02",
        date_value_type=DateValueType.CALENDAR_DATE,
        parsed_date=date(2022, 1, 2),
        total_footfall=Decimal("10.0000"),
        average_footfall=Decimal("5.0000"),
        total_visiting=Decimal("6.0000"),
        average_visiting=Decimal("3.0000"),
        total_passing_through=Decimal("4.0000"),
        average_passing_through=Decimal("2.0000"),
        validation_status=RowValidationStatus.ACCEPTED,
    )
    db_session.add(duplicate)

    with pytest.raises(IntegrityError):
        db_session.flush()


def test_negative_metric_is_rejected(
    db_session: Session,
    demo_dataset: Dataset,
) -> None:
    record = FootfallRecord(
        dataset_id=demo_dataset.id,
        source_row_number=5,
        source_file_line_number=6,
        raw_values={"Date": "2022-01-03"},
        area="Bradford City Centre",
        aggregation_interval=AggregationInterval.DAILY,
        source_date_value="2022-01-03",
        date_value_type=DateValueType.CALENDAR_DATE,
        parsed_date=date(2022, 1, 3),
        total_footfall=Decimal("-1.0000"),
        average_footfall=Decimal("0.0000"),
        total_visiting=Decimal("0.0000"),
        average_visiting=Decimal("0.0000"),
        total_passing_through=Decimal("0.0000"),
        average_passing_through=Decimal("0.0000"),
        validation_status=RowValidationStatus.ACCEPTED,
    )
    db_session.add(record)

    with pytest.raises(IntegrityError):
        db_session.flush()


def test_user_email_uniqueness_is_enforced(db_session: Session) -> None:
    db_session.add_all(
        [
            User(
                email="same@example.test",
                display_name="First",
                password_hash="hash",
                role=UserRole.VIEWER,
            ),
            User(
                email="same@example.test",
                display_name="Second",
                password_hash="hash",
                role=UserRole.ANALYST,
            ),
        ]
    )

    with pytest.raises(IntegrityError):
        db_session.flush()


def test_invalid_enum_value_is_rejected(db_session: Session) -> None:
    user = User(
        email="bad-role@example.test",
        display_name="Bad Role",
        password_hash="hash",
        role="owner",
    )
    db_session.add(user)

    with pytest.raises((StatementError, LookupError)):
        db_session.flush()
