from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.models.enums import AggregationInterval, DateValueType, RowValidationStatus, UserRole
from app.schemas.domain import FootfallRecordCreate, UserCreate


def test_user_schema_normalises_email() -> None:
    user = UserCreate(
        email="  ANALYST@EXAMPLE.TEST ",
        display_name="Analyst",
        password="a-long-local-password",
        role=UserRole.ANALYST,
    )

    assert user.email == "analyst@example.test"


def test_record_schema_rejects_calendar_date_without_parsed_date() -> None:
    with pytest.raises(ValidationError):
        FootfallRecordCreate(
            dataset_id=uuid4(),
            source_row_number=1,
            source_file_line_number=2,
            raw_values={"Date": "2022-01-01"},
            area="Bradford City Centre",
            aggregation_interval=AggregationInterval.DAILY,
            source_date_value="2022-01-01",
            date_value_type=DateValueType.CALENDAR_DATE,
            parsed_date=None,
            total_footfall=Decimal("1"),
            average_footfall=Decimal("1"),
            total_visiting=Decimal("1"),
            average_visiting=Decimal("1"),
            total_passing_through=Decimal("0"),
            average_passing_through=Decimal("0"),
            validation_status=RowValidationStatus.ACCEPTED,
        )


def test_record_schema_accepts_category_date_label() -> None:
    record = FootfallRecordCreate(
        dataset_id=uuid4(),
        source_row_number=1,
        source_file_line_number=2,
        raw_values={"Date": "Monday"},
        area="Bradford City Centre",
        aggregation_interval=AggregationInterval.DAY_OF_WEEK,
        source_date_value="Monday",
        date_value_type=DateValueType.CATEGORY_LABEL,
        date_label="Monday",
        total_footfall=Decimal("1"),
        average_footfall=Decimal("1"),
        total_visiting=Decimal("1"),
        average_visiting=Decimal("1"),
        total_passing_through=Decimal("0"),
        average_passing_through=Decimal("0"),
        validation_status=RowValidationStatus.ACCEPTED,
    )

    assert record.date_label == "Monday"
    assert record.parsed_date is None
