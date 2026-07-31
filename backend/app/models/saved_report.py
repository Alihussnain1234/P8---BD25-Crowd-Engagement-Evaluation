from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.common import TimestampMixin
from app.models.enums import ReportStatus, ReportType, enum_values

if TYPE_CHECKING:
    from app.models.dataset import Dataset
    from app.models.user import User


class SavedReport(TimestampMixin, Base):
    __tablename__ = "saved_reports"
    __table_args__ = (
        Index("ix_saved_reports_created_by_created_at", "created_by_user_id", "created_at"),
        Index("ix_saved_reports_dataset_id", "dataset_id"),
        Index("ix_saved_reports_type_created_at", "report_type", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    dataset_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("datasets.id", ondelete="SET NULL"),
    )
    report_type: Mapped[ReportType] = mapped_column(
        Enum(
            ReportType,
            values_callable=enum_values,
            native_enum=False,
            validate_strings=True,
            length=40,
        ),
        nullable=False,
    )
    status: Mapped[ReportStatus] = mapped_column(
        Enum(
            ReportStatus,
            values_callable=enum_values,
            native_enum=False,
            validate_strings=True,
            length=32,
        ),
        default=ReportStatus.QUEUED,
        nullable=False,
    )
    filters: Mapped[dict[str, object]] = mapped_column(JSON, default=dict, nullable=False)
    report_metadata: Mapped[dict[str, object]] = mapped_column(
        "metadata",
        JSON,
        default=dict,
        nullable=False,
    )
    file_path: Mapped[str | None] = mapped_column(Text)
    file_sha256: Mapped[str | None] = mapped_column(String(64))
    generated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    created_by: Mapped[User] = relationship(back_populates="saved_reports")
    dataset: Mapped[Dataset | None] = relationship(back_populates="saved_reports")
