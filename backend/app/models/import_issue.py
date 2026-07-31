from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Enum, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.common import CreatedAtMixin
from app.models.enums import ValidationSeverity, enum_values

if TYPE_CHECKING:
    from app.models.dataset import Dataset
    from app.models.footfall_record import FootfallRecord


class ImportIssue(CreatedAtMixin, Base):
    __tablename__ = "import_issues"
    __table_args__ = (
        Index("ix_import_issues_dataset_severity", "dataset_id", "severity"),
        Index("ix_import_issues_dataset_source_row", "dataset_id", "source_row_number"),
        Index("ix_import_issues_dataset_file_line", "dataset_id", "source_file_line_number"),
        Index("ix_import_issues_rule_id", "rule_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("datasets.id", ondelete="RESTRICT"),
        nullable=False,
    )
    footfall_record_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("footfall_records.id", ondelete="SET NULL"),
    )
    source_row_number: Mapped[int | None]
    source_file_line_number: Mapped[int | None]
    rule_id: Mapped[str] = mapped_column(String(16), nullable=False)
    field_name: Mapped[str | None] = mapped_column(String(120))
    severity: Mapped[ValidationSeverity] = mapped_column(
        Enum(
            ValidationSeverity,
            values_callable=enum_values,
            native_enum=False,
            validate_strings=True,
            length=16,
        ),
        nullable=False,
    )
    message: Mapped[str] = mapped_column(Text, nullable=False)
    raw_value: Mapped[str | None] = mapped_column(Text)
    may_import_record: Mapped[bool] = mapped_column(nullable=False)

    dataset: Mapped[Dataset] = relationship(back_populates="import_issues")
    footfall_record: Mapped[FootfallRecord | None] = relationship(back_populates="import_issues")
