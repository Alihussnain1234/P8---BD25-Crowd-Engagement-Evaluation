from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.common import TimestampMixin, utc_now
from app.models.enums import UserRole, UserStatus, enum_values

if TYPE_CHECKING:
    from app.models.audit_log import AuditLog
    from app.models.auth_session import AuthSession
    from app.models.dataset import Dataset
    from app.models.saved_report import SavedReport


class User(TimestampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (
        Index("ix_users_role", "role"),
        Index("ix_users_status", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(
            UserRole,
            values_callable=enum_values,
            native_enum=False,
            validate_strings=True,
            length=32,
        ),
        nullable=False,
    )
    status: Mapped[UserStatus] = mapped_column(
        Enum(
            UserStatus,
            values_callable=enum_values,
            native_enum=False,
            validate_strings=True,
            length=32,
        ),
        default=UserStatus.ACTIVE,
        nullable=False,
    )
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    disabled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    uploaded_datasets: Mapped[list[Dataset]] = relationship(
        back_populates="uploaded_by",
        foreign_keys="Dataset.uploaded_by_user_id",
    )
    deactivated_datasets: Mapped[list[Dataset]] = relationship(
        back_populates="deactivated_by",
        foreign_keys="Dataset.deactivated_by_user_id",
    )
    audit_logs: Mapped[list[AuditLog]] = relationship(back_populates="actor")
    saved_reports: Mapped[list[SavedReport]] = relationship(back_populates="created_by")
    auth_sessions: Mapped[list[AuthSession]] = relationship(back_populates="user")

    def activate(self) -> None:
        self.status = UserStatus.ACTIVE
        self.disabled_at = None

    def deactivate(self) -> None:
        self.status = UserStatus.DISABLED
        self.disabled_at = utc_now()
