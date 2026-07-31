from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ValidationSeverity
from app.schemas.domain import DatasetRead, ImportIssueRead


class ValidationIssuePreview(BaseModel):
    source_row_number: int | None
    source_file_line_number: int | None
    rule_id: str
    field_name: str | None
    severity: ValidationSeverity
    message: str
    raw_value: str | None
    may_import_record: bool


class ValidationSummary(BaseModel):
    filename: str
    checksum_sha256: str | None
    total_rows: int
    accepted_rows: int
    warning_rows: int
    rejected_rows: int
    issue_count: int
    error_count: int
    warning_count: int
    duplicate_import_exists: bool = False
    existing_dataset_id: UUID | None = None
    can_import: bool
    issues: list[ValidationIssuePreview] = Field(default_factory=list)


class ImportResponse(BaseModel):
    dataset: DatasetRead
    summary: ValidationSummary


class DatasetListResponse(BaseModel):
    items: list[DatasetRead]


class DatasetDetailsResponse(BaseModel):
    dataset: DatasetRead


class ImportIssueListResponse(BaseModel):
    items: list[ImportIssueRead]


class DatasetAuditContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    checksum_sha256: str | None = None
    total_rows: int = 0
    accepted_rows: int = 0
    warning_rows: int = 0
    rejected_rows: int = 0
    issue_count: int = 0
    duplicate_import_exists: bool = False
    error: str | None = None
    extra: dict[str, Any] = Field(default_factory=dict)
