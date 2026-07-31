from __future__ import annotations

from enum import Enum, StrEnum


class UserRole(StrEnum):
    VIEWER = "viewer"
    ANALYST = "analyst"
    ADMINISTRATOR = "administrator"


class UserStatus(StrEnum):
    ACTIVE = "active"
    DISABLED = "disabled"


class DatasetStatus(StrEnum):
    UPLOADED = "uploaded"
    VALIDATED = "validated"
    IMPORTED = "imported"
    FAILED = "failed"
    DEACTIVATED = "deactivated"


class ValidationSeverity(StrEnum):
    ERROR = "error"
    WARNING = "warning"


class RowValidationStatus(StrEnum):
    ACCEPTED = "accepted"
    ACCEPTED_WITH_WARNINGS = "accepted_with_warnings"
    REJECTED = "rejected"


class AggregationInterval(StrEnum):
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    DAY_OF_WEEK = "dayOfWeek"


class DateValueType(StrEnum):
    CALENDAR_DATE = "calendar_date"
    CATEGORY_LABEL = "category_label"


class AuditOutcome(StrEnum):
    SUCCESS = "success"
    FAILURE = "failure"
    DENIED = "denied"


class ReportType(StrEnum):
    CSV_EXPORT = "csv_export"
    SUMMARY_REPORT = "summary_report"
    EVENT_COMPARISON = "event_comparison"


class ReportStatus(StrEnum):
    QUEUED = "queued"
    GENERATED = "generated"
    FAILED = "failed"


def enum_values(enum_cls: type[Enum]) -> list[str]:
    return [item.value for item in enum_cls]
