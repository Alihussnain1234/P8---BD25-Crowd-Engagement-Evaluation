from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Enum,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.common import CreatedAtMixin
from app.models.enums import (
    AggregationInterval,
    DateValueType,
    RowValidationStatus,
    enum_values,
)

if TYPE_CHECKING:
    from app.models.dataset import Dataset
    from app.models.import_issue import ImportIssue


class FootfallRecord(CreatedAtMixin, Base):
    __tablename__ = "footfall_records"
    __table_args__ = (
        UniqueConstraint("dataset_id", "source_row_number", name="uq_record_dataset_source_row"),
        UniqueConstraint(
            "dataset_id", "source_file_line_number", name="uq_record_dataset_file_line"
        ),
        CheckConstraint("source_row_number >= 1", name="record_source_row_number_min"),
        CheckConstraint("source_file_line_number >= 2", name="record_source_file_line_number_min"),
        CheckConstraint(
            """
            (
                date_value_type = 'calendar_date'
                AND parsed_date IS NOT NULL
                AND date_label IS NULL
            )
            OR
            (
                date_value_type = 'category_label'
                AND date_label IS NOT NULL
                AND parsed_date IS NULL
            )
            """,
            name="record_date_value_type_consistent",
        ),
        CheckConstraint("total_footfall >= 0", name="record_total_footfall_non_negative"),
        CheckConstraint("average_footfall >= 0", name="record_average_footfall_non_negative"),
        CheckConstraint("total_visiting >= 0", name="record_total_visiting_non_negative"),
        CheckConstraint("average_visiting >= 0", name="record_average_visiting_non_negative"),
        CheckConstraint(
            "total_passing_through >= 0",
            name="record_total_passing_through_non_negative",
        ),
        CheckConstraint(
            "average_passing_through >= 0",
            name="record_average_passing_through_non_negative",
        ),
        Index("ix_records_interval_parsed_date", "aggregation_interval", "parsed_date"),
        Index("ix_records_interval_date_label", "aggregation_interval", "date_label"),
        Index("ix_records_event", "event_took_place", "event_name_normalised"),
        Index("ix_records_dataset_validation", "dataset_id", "validation_status"),
        Index(
            "ix_records_dataset_interval_date", "dataset_id", "aggregation_interval", "parsed_date"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("datasets.id", ondelete="RESTRICT"),
        nullable=False,
    )
    source_row_number: Mapped[int] = mapped_column(nullable=False)
    source_file_line_number: Mapped[int] = mapped_column(nullable=False)
    raw_values: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False)
    area: Mapped[str] = mapped_column(String(160), nullable=False)
    aggregation_interval: Mapped[AggregationInterval] = mapped_column(
        Enum(
            AggregationInterval,
            values_callable=enum_values,
            native_enum=False,
            validate_strings=True,
            length=32,
        ),
        nullable=False,
    )
    source_date_value: Mapped[str] = mapped_column(String(40), nullable=False)
    date_value_type: Mapped[DateValueType] = mapped_column(
        Enum(
            DateValueType,
            values_callable=enum_values,
            native_enum=False,
            validate_strings=True,
            length=32,
        ),
        nullable=False,
    )
    parsed_date: Mapped[date | None]
    date_label: Mapped[str | None] = mapped_column(String(40))
    total_footfall: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    average_footfall: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    total_visiting: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    average_visiting: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    total_passing_through: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    average_passing_through: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    event_name_raw: Mapped[str | None] = mapped_column(Text)
    event_name_normalised: Mapped[str | None] = mapped_column(String(160))
    event_status_raw: Mapped[str | None] = mapped_column(String(40))
    event_took_place: Mapped[bool | None]
    validation_status: Mapped[RowValidationStatus] = mapped_column(
        Enum(
            RowValidationStatus,
            values_callable=enum_values,
            native_enum=False,
            validate_strings=True,
            length=32,
        ),
        nullable=False,
    )

    dataset: Mapped[Dataset] = relationship(back_populates="footfall_records")
    import_issues: Mapped[list[ImportIssue]] = relationship(back_populates="footfall_record")
