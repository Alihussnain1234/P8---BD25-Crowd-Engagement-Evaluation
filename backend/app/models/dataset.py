from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.common import TimestampMixin
from app.models.enums import DatasetStatus, enum_values

if TYPE_CHECKING:
    from app.models.footfall_record import FootfallRecord
    from app.models.import_issue import ImportIssue
    from app.models.saved_report import SavedReport
    from app.models.user import User


class Dataset(TimestampMixin, Base):
    __tablename__ = "datasets"
    __table_args__ = (
        CheckConstraint("total_rows >= 0", name="dataset_total_rows_non_negative"),
        CheckConstraint("accepted_rows >= 0", name="dataset_accepted_rows_non_negative"),
        CheckConstraint("warning_rows >= 0", name="dataset_warning_rows_non_negative"),
        CheckConstraint("rejected_rows >= 0", name="dataset_rejected_rows_non_negative"),
        Index("ix_datasets_status", "status"),
        Index("ix_datasets_uploaded_by_user_id", "uploaded_by_user_id"),
        Index("ix_datasets_created_at", "created_at"),
        Index("ix_datasets_file_sha256", "file_sha256"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    source_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    uploaded_by_user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    status: Mapped[DatasetStatus] = mapped_column(
        Enum(
            DatasetStatus,
            values_callable=enum_values,
            native_enum=False,
            validate_strings=True,
            length=32,
        ),
        default=DatasetStatus.UPLOADED,
        nullable=False,
    )
    total_rows: Mapped[int] = mapped_column(default=0, nullable=False)
    accepted_rows: Mapped[int] = mapped_column(default=0, nullable=False)
    warning_rows: Mapped[int] = mapped_column(default=0, nullable=False)
    rejected_rows: Mapped[int] = mapped_column(default=0, nullable=False)
    validation_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    validation_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    imported_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deactivated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deactivated_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
    )

    uploaded_by: Mapped[User] = relationship(
        back_populates="uploaded_datasets",
        foreign_keys=[uploaded_by_user_id],
    )
    deactivated_by: Mapped[User | None] = relationship(
        back_populates="deactivated_datasets",
        foreign_keys=[deactivated_by_user_id],
    )
    footfall_records: Mapped[list[FootfallRecord]] = relationship(back_populates="dataset")
    import_issues: Mapped[list[ImportIssue]] = relationship(back_populates="dataset")
    saved_reports: Mapped[list[SavedReport]] = relationship(back_populates="dataset")
