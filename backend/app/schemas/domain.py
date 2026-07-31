from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.enums import (
    AggregationInterval,
    AuditOutcome,
    DatasetStatus,
    DateValueType,
    ReportStatus,
    ReportType,
    RowValidationStatus,
    UserRole,
    UserStatus,
    ValidationSeverity,
)


class StrictBaseModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class UserCreate(StrictBaseModel):
    email: str = Field(max_length=320)
    display_name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=12, max_length=256)
    role: UserRole

    @field_validator("email")
    @classmethod
    def normalise_email(cls, value: str) -> str:
        return value.strip().lower()


class UserRead(StrictBaseModel):
    id: UUID
    email: str
    display_name: str
    role: UserRole
    status: UserStatus
    last_login_at: datetime | None
    disabled_at: datetime | None
    created_at: datetime
    updated_at: datetime


class DatasetCreate(StrictBaseModel):
    source_filename: str = Field(min_length=1, max_length=255)
    stored_filename: str = Field(min_length=1, max_length=255)
    file_sha256: str = Field(min_length=64, max_length=64)
    uploaded_by_user_id: UUID
    status: DatasetStatus = DatasetStatus.UPLOADED
    total_rows: int = Field(default=0, ge=0)
    accepted_rows: int = Field(default=0, ge=0)
    warning_rows: int = Field(default=0, ge=0)
    rejected_rows: int = Field(default=0, ge=0)


class DatasetRead(DatasetCreate):
    id: UUID
    validation_started_at: datetime | None
    validation_completed_at: datetime | None
    imported_at: datetime | None
    deactivated_at: datetime | None
    deactivated_by_user_id: UUID | None
    created_at: datetime
    updated_at: datetime


class FootfallRecordCreate(StrictBaseModel):
    dataset_id: UUID
    source_row_number: int = Field(ge=1)
    source_file_line_number: int = Field(ge=2)
    raw_values: dict[str, Any]
    area: str = Field(min_length=1, max_length=160)
    aggregation_interval: AggregationInterval
    source_date_value: str = Field(min_length=1, max_length=40)
    date_value_type: DateValueType
    parsed_date: date | None = None
    date_label: str | None = Field(default=None, max_length=40)
    total_footfall: Decimal = Field(ge=0)
    average_footfall: Decimal = Field(ge=0)
    total_visiting: Decimal = Field(ge=0)
    average_visiting: Decimal = Field(ge=0)
    total_passing_through: Decimal = Field(ge=0)
    average_passing_through: Decimal = Field(ge=0)
    event_name_raw: str | None = None
    event_name_normalised: str | None = Field(default=None, max_length=160)
    event_status_raw: str | None = Field(default=None, max_length=40)
    event_took_place: bool | None = None
    validation_status: RowValidationStatus

    @model_validator(mode="after")
    def validate_date_shape(self) -> FootfallRecordCreate:
        if self.date_value_type == DateValueType.CALENDAR_DATE:
            if self.parsed_date is None or self.date_label is not None:
                raise ValueError("Calendar-date records require parsed_date and no date_label.")
        if self.date_value_type == DateValueType.CATEGORY_LABEL:
            if self.date_label is None or self.parsed_date is not None:
                raise ValueError("Category-label records require date_label and no parsed_date.")
        return self


class FootfallRecordRead(FootfallRecordCreate):
    id: UUID
    created_at: datetime


class ImportIssueCreate(StrictBaseModel):
    dataset_id: UUID
    footfall_record_id: UUID | None = None
    source_row_number: int | None = Field(default=None, ge=1)
    source_file_line_number: int | None = Field(default=None, ge=2)
    rule_id: str = Field(min_length=1, max_length=16)
    field_name: str | None = Field(default=None, max_length=120)
    severity: ValidationSeverity
    message: str = Field(min_length=1)
    raw_value: str | None = None
    may_import_record: bool


class ImportIssueRead(ImportIssueCreate):
    id: UUID
    created_at: datetime


class AuditLogCreate(StrictBaseModel):
    actor_user_id: UUID | None = None
    actor_email_snapshot: str | None = Field(default=None, max_length=320)
    action: str = Field(min_length=1, max_length=80)
    target_type: str | None = Field(default=None, max_length=80)
    target_id: UUID | None = None
    outcome: AuditOutcome
    request_id: UUID | None = None
    ip_address: str | None = Field(default=None, max_length=64)
    user_agent: str | None = None
    details: dict[str, Any] | None = None


class AuditLogRead(AuditLogCreate):
    id: UUID
    created_at: datetime


class SavedReportCreate(StrictBaseModel):
    title: str = Field(min_length=1, max_length=180)
    created_by_user_id: UUID
    dataset_id: UUID | None = None
    report_type: ReportType
    status: ReportStatus = ReportStatus.QUEUED
    filters: dict[str, Any] = Field(default_factory=dict)
    report_metadata: dict[str, Any] = Field(default_factory=dict)
    file_path: str | None = None
    file_sha256: str | None = Field(default=None, min_length=64, max_length=64)
    generated_at: datetime | None = None


class SavedReportRead(SavedReportCreate):
    id: UUID
    created_at: datetime
    updated_at: datetime
