from __future__ import annotations

import csv
import hashlib
import io
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.models.audit_log import AuditLog
from app.models.dataset import Dataset
from app.models.enums import (
    AggregationInterval,
    AuditOutcome,
    DatasetStatus,
    DateValueType,
    RowValidationStatus,
    UserRole,
    ValidationSeverity,
)
from app.models.footfall_record import FootfallRecord
from app.models.import_issue import ImportIssue
from app.models.user import User
from app.schemas.datasets import ValidationIssuePreview, ValidationSummary

EXPECTED_HEADERS = [
    "Event Name",
    "area",
    "Interval",
    "Date",
    "Total Footfall",
    "Average Footfall",
    "Total Visiting",
    "Average Visiting",
    "Total Passing through",
    "Average Passing through",
    "Event took place",
]
NUMERIC_FIELDS = [
    "Total Footfall",
    "Average Footfall",
    "Total Visiting",
    "Average Visiting",
    "Total Passing through",
    "Average Passing through",
]
INTERVAL_VALUES = {interval.value: interval for interval in AggregationInterval}
WEEKDAY_LABELS = {
    "monday": "Monday",
    "tuesday": "Tuesday",
    "wednesday": "Wednesday",
    "thursday": "Thursday",
    "friday": "Friday",
    "saturday": "Saturday",
    "sunday": "Sunday",
}
RECONCILIATION_TOLERANCE = Decimal("0.05")
CSV_CONTENT_TYPES = {
    "text/csv",
    "application/csv",
    "application/vnd.ms-excel",
    "text/plain",
}


RULE_MESSAGES = {
    "VAL-001": "The file cannot be imported because required columns are missing.",
    "VAL-002": (
        "The file contains extra columns; they will be preserved in raw data but excluded "
        "from standard analytics."
    ),
    "VAL-003": "Area is required for every row.",
    "VAL-004": "Aggregation interval must be daily, weekly, monthly or dayOfWeek.",
    "VAL-005": "Date or category label is required for every row.",
    "VAL-006": (
        "Date contains a weekday category label and will be stored as a label, not a calendar date."
    ),
    "VAL-007": "Date must be a valid dd/mm/yyyy date or recognised category label.",
    "VAL-008": "Footfall metric values are required.",
    "VAL-009": "Footfall metric values must be numeric.",
    "VAL-010": "Footfall metric values cannot be negative.",
    "VAL-011": "Event status is YES but the event name is blank.",
    "VAL-012": "Event name is blank and will be treated as non-event or unspecified-event data.",
    "VAL-013": "Event status is not a recognised value and will be preserved for review.",
    "VAL-014": "Total footfall does not reconcile with visiting plus passing-through values.",
    "VAL-015": (
        "Average footfall does not reconcile with average visiting plus "
        "average passing-through values."
    ),
    "VAL-016": "This row is an exact duplicate of another row and should be reviewed.",
    "VAL-017": (
        "This date value appears more than once; check interval and event context before "
        "comparing records."
    ),
    "VAL-018": "This metric is an interval-specific statistical outlier and should be reviewed.",
}
RULE_SEVERITIES = {
    "VAL-001": ValidationSeverity.ERROR,
    "VAL-002": ValidationSeverity.WARNING,
    "VAL-003": ValidationSeverity.ERROR,
    "VAL-004": ValidationSeverity.ERROR,
    "VAL-005": ValidationSeverity.ERROR,
    "VAL-006": ValidationSeverity.WARNING,
    "VAL-007": ValidationSeverity.ERROR,
    "VAL-008": ValidationSeverity.ERROR,
    "VAL-009": ValidationSeverity.ERROR,
    "VAL-010": ValidationSeverity.ERROR,
    "VAL-011": ValidationSeverity.WARNING,
    "VAL-012": ValidationSeverity.WARNING,
    "VAL-013": ValidationSeverity.WARNING,
    "VAL-014": ValidationSeverity.WARNING,
    "VAL-015": ValidationSeverity.WARNING,
    "VAL-016": ValidationSeverity.WARNING,
    "VAL-017": ValidationSeverity.WARNING,
    "VAL-018": ValidationSeverity.WARNING,
}
RULE_IMPORTABILITY = {
    rule_id: severity == ValidationSeverity.WARNING for rule_id, severity in RULE_SEVERITIES.items()
}
RULE_IMPORTABILITY["VAL-001"] = False


@dataclass
class RowIssue:
    rule_id: str
    field_name: str | None
    raw_value: str | None


@dataclass
class ParsedRow:
    source_row_number: int
    source_file_line_number: int
    raw_values: dict[str, str]
    issues: list[RowIssue] = field(default_factory=list)
    area: str | None = None
    aggregation_interval: AggregationInterval | None = None
    source_date_value: str | None = None
    date_value_type: DateValueType | None = None
    parsed_date: datetime | None = None
    date_label: str | None = None
    metrics: dict[str, Decimal] = field(default_factory=dict)
    event_name_raw: str | None = None
    event_name_normalised: str | None = None
    event_status_raw: str | None = None
    event_took_place: bool | None = None

    @property
    def has_error(self) -> bool:
        return any(
            RULE_SEVERITIES[issue.rule_id] == ValidationSeverity.ERROR for issue in self.issues
        )

    @property
    def validation_status(self) -> RowValidationStatus:
        if self.has_error:
            return RowValidationStatus.REJECTED
        if self.issues:
            return RowValidationStatus.ACCEPTED_WITH_WARNINGS
        return RowValidationStatus.ACCEPTED


@dataclass
class CsvValidationResult:
    filename: str
    checksum_sha256: str | None
    header_issues: list[ValidationIssuePreview]
    rows: list[ParsedRow]
    duplicate_import_exists: bool
    existing_dataset_id: UUID | None

    @property
    def issues(self) -> list[ValidationIssuePreview]:
        row_issues: list[ValidationIssuePreview] = []
        for row in self.rows:
            for issue in row.issues:
                row_issues.append(
                    issue_preview(
                        issue.rule_id,
                        source_row_number=row.source_row_number,
                        source_file_line_number=row.source_file_line_number,
                        field_name=issue.field_name,
                        raw_value=issue.raw_value,
                    )
                )
        return [*self.header_issues, *row_issues]

    def summary(self) -> ValidationSummary:
        issues = self.issues
        error_count = sum(1 for issue in issues if issue.severity == ValidationSeverity.ERROR)
        warning_count = sum(1 for issue in issues if issue.severity == ValidationSeverity.WARNING)
        accepted_rows = sum(
            1 for row in self.rows if row.validation_status == RowValidationStatus.ACCEPTED
        )
        warning_rows = sum(
            1
            for row in self.rows
            if row.validation_status == RowValidationStatus.ACCEPTED_WITH_WARNINGS
        )
        rejected_rows = sum(
            1 for row in self.rows if row.validation_status == RowValidationStatus.REJECTED
        )
        has_blocking_file_error = any(
            issue.severity == ValidationSeverity.ERROR for issue in self.header_issues
        )
        return ValidationSummary(
            filename=self.filename,
            checksum_sha256=self.checksum_sha256,
            total_rows=len(self.rows),
            accepted_rows=accepted_rows,
            warning_rows=warning_rows,
            rejected_rows=rejected_rows,
            issue_count=len(issues),
            error_count=error_count,
            warning_count=warning_count,
            duplicate_import_exists=self.duplicate_import_exists,
            existing_dataset_id=self.existing_dataset_id,
            can_import=not has_blocking_file_error and accepted_rows + warning_rows > 0,
            issues=issues,
        )


def issue_preview(
    rule_id: str,
    *,
    source_row_number: int | None,
    source_file_line_number: int | None,
    field_name: str | None,
    raw_value: str | None,
) -> ValidationIssuePreview:
    severity = RULE_SEVERITIES[rule_id]
    return ValidationIssuePreview(
        source_row_number=source_row_number,
        source_file_line_number=source_file_line_number,
        rule_id=rule_id,
        field_name=field_name,
        severity=severity,
        message=RULE_MESSAGES[rule_id],
        raw_value=raw_value,
        may_import_record=RULE_IMPORTABILITY[rule_id],
    )


class CsvImportService:
    def __init__(self, session: Session, settings: Settings) -> None:
        self.session = session
        self.settings = settings

    def validate_upload(
        self,
        *,
        filename: str,
        content_type: str | None,
        content: bytes,
        actor: User,
        audit: bool = True,
    ) -> ValidationSummary:
        result = self.validate_content(
            filename=filename,
            content_type=content_type,
            content=content,
        )
        summary = result.summary()
        if audit:
            self._audit(
                actor=actor,
                action="dataset.validation.completed",
                outcome=AuditOutcome.SUCCESS if summary.can_import else AuditOutcome.FAILURE,
                details=summary.model_dump(mode="json", exclude={"issues"}),
            )
            self.session.commit()
        return summary

    def import_upload(
        self,
        *,
        filename: str,
        content_type: str | None,
        content: bytes,
        actor: User,
        confirm_duplicate: bool,
    ) -> tuple[Dataset, ValidationSummary]:
        result = self.validate_content(
            filename=filename,
            content_type=content_type,
            content=content,
        )
        summary = result.summary()
        if not summary.can_import:
            self._audit(
                actor=actor,
                action="dataset.import.failed",
                outcome=AuditOutcome.FAILURE,
                details=summary.model_dump(mode="json", exclude={"issues"}),
            )
            self.session.commit()
            raise AppError(
                code="CSV_VALIDATION_FAILED",
                message="The CSV file cannot be imported because file-level validation failed.",
                status_code=400,
                details=summary.model_dump(mode="json"),
            )

        if summary.duplicate_import_exists and not confirm_duplicate:
            self._audit(
                actor=actor,
                action="dataset.import.duplicate_blocked",
                outcome=AuditOutcome.DENIED,
                details=summary.model_dump(mode="json", exclude={"issues"}),
            )
            self.session.commit()
            raise AppError(
                code="DUPLICATE_DATASET",
                message=(
                    "A dataset with the same file checksum has already been imported. "
                    "Confirm duplicate import to continue."
                ),
                status_code=409,
                details=summary.model_dump(mode="json"),
            )

        dataset = Dataset(
            source_filename=safe_filename(filename),
            stored_filename=f"{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}-{result.checksum_sha256}.csv",
            file_sha256=result.checksum_sha256 or "",
            uploaded_by_user_id=actor.id,
            status=DatasetStatus.IMPORTED
            if summary.accepted_rows + summary.warning_rows > 0
            else DatasetStatus.FAILED,
            total_rows=summary.total_rows,
            accepted_rows=summary.accepted_rows,
            warning_rows=summary.warning_rows,
            rejected_rows=summary.rejected_rows,
            validation_started_at=datetime.now(UTC),
            validation_completed_at=datetime.now(UTC),
            imported_at=datetime.now(UTC),
        )
        try:
            self.session.add(dataset)
            self.session.flush()
            record_by_row_number = self._insert_records(dataset, result.rows)
            self._insert_issues(dataset, result.rows, record_by_row_number)
            self._audit(
                actor=actor,
                action="dataset.import.completed",
                outcome=AuditOutcome.SUCCESS,
                target_type="dataset",
                target_id=dataset.id,
                details=summary.model_dump(mode="json", exclude={"issues"}),
            )
            self.session.commit()
        except Exception:
            self.session.rollback()
            self._audit(
                actor=actor,
                action="dataset.import.failed",
                outcome=AuditOutcome.FAILURE,
                details={
                    "filename": safe_filename(filename),
                    "checksum_sha256": result.checksum_sha256,
                },
            )
            self.session.commit()
            raise

        return dataset, summary

    def validate_content(
        self,
        *,
        filename: str,
        content_type: str | None,
        content: bytes,
    ) -> CsvValidationResult:
        self._validate_file_metadata(filename=filename, content_type=content_type, content=content)
        checksum = hashlib.sha256(content).hexdigest()
        existing_dataset_id = self._existing_dataset_id(checksum)

        if not content.strip():
            return CsvValidationResult(
                filename=safe_filename(filename),
                checksum_sha256=checksum,
                header_issues=[
                    issue_preview(
                        "VAL-001",
                        source_row_number=None,
                        source_file_line_number=None,
                        field_name="file",
                        raw_value=None,
                    )
                ],
                rows=[],
                duplicate_import_exists=existing_dataset_id is not None,
                existing_dataset_id=existing_dataset_id,
            )

        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise AppError(
                code="MALFORMED_CSV",
                message="The uploaded CSV could not be decoded as UTF-8 text.",
                status_code=400,
            ) from exc

        reader = csv.DictReader(
            io.StringIO(text, newline=""),
            restkey="__extra_values__",
            restval="",
        )
        header_issues = validate_headers(reader.fieldnames)
        if header_issues:
            return CsvValidationResult(
                filename=safe_filename(filename),
                checksum_sha256=checksum,
                header_issues=header_issues,
                rows=[],
                duplicate_import_exists=existing_dataset_id is not None,
                existing_dataset_id=existing_dataset_id,
            )

        rows = self._parse_rows(reader)
        self._add_cross_row_warnings(rows)
        return CsvValidationResult(
            filename=safe_filename(filename),
            checksum_sha256=checksum,
            header_issues=header_issues,
            rows=rows,
            duplicate_import_exists=existing_dataset_id is not None,
            existing_dataset_id=existing_dataset_id,
        )

    def _validate_file_metadata(
        self,
        *,
        filename: str,
        content_type: str | None,
        content: bytes,
    ) -> None:
        if Path(filename).suffix.lower() != ".csv":
            raise AppError(
                code="CSV_FILE_REQUIRED",
                message="Only CSV uploads are accepted.",
                status_code=400,
            )
        if content_type and content_type.split(";")[0].strip().lower() not in CSV_CONTENT_TYPES:
            raise AppError(
                code="CSV_FILE_REQUIRED",
                message="Only CSV uploads are accepted.",
                status_code=400,
            )
        if len(content) > self.settings.csv_upload_max_bytes:
            raise AppError(
                code="CSV_FILE_TOO_LARGE",
                message="The uploaded CSV exceeds the configured file-size limit.",
                status_code=413,
                details={"max_bytes": self.settings.csv_upload_max_bytes},
            )

    def _parse_rows(self, reader: csv.DictReader[str]) -> list[ParsedRow]:
        rows: list[ParsedRow] = []
        try:
            for source_row_number, raw_row in enumerate(reader, start=1):
                if raw_row.get("__extra_values__"):
                    raise AppError(
                        code="MALFORMED_CSV",
                        message="A CSV row contains more values than the header defines.",
                        status_code=400,
                    )
                rows.append(parse_row(source_row_number, source_row_number + 1, raw_row))
        except csv.Error as exc:
            raise AppError(
                code="MALFORMED_CSV",
                message="The uploaded CSV is malformed and could not be parsed safely.",
                status_code=400,
            ) from exc
        return rows

    def _add_cross_row_warnings(self, rows: list[ParsedRow]) -> None:
        row_signatures = Counter(
            tuple(row.raw_values.get(header, "") for header in EXPECTED_HEADERS) for row in rows
        )
        date_counts = Counter(row.raw_values.get("Date", "").strip() for row in rows)
        for row in rows:
            signature = tuple(row.raw_values.get(header, "") for header in EXPECTED_HEADERS)
            if row_signatures[signature] > 1:
                row.issues.append(RowIssue("VAL-016", "all_source_columns", None))
            raw_date = row.raw_values.get("Date", "").strip()
            if raw_date and date_counts[raw_date] > 1:
                row.issues.append(RowIssue("VAL-017", "Date", raw_date))

        add_outlier_warnings(rows)

    def _existing_dataset_id(self, checksum: str) -> UUID | None:
        statement = (
            select(Dataset.id)
            .where(Dataset.file_sha256 == checksum)
            .where(Dataset.status != DatasetStatus.DEACTIVATED)
            .order_by(Dataset.created_at.desc())
            .limit(1)
        )
        return self.session.scalar(statement)

    def _insert_records(
        self,
        dataset: Dataset,
        rows: list[ParsedRow],
    ) -> dict[int, FootfallRecord]:
        record_by_row_number: dict[int, FootfallRecord] = {}
        for row in rows:
            if row.validation_status == RowValidationStatus.REJECTED:
                continue
            assert row.aggregation_interval is not None
            assert row.date_value_type is not None
            record = FootfallRecord(
                dataset_id=dataset.id,
                source_row_number=row.source_row_number,
                source_file_line_number=row.source_file_line_number,
                raw_values=row.raw_values,
                area=row.area or "",
                aggregation_interval=row.aggregation_interval,
                source_date_value=row.source_date_value or "",
                date_value_type=row.date_value_type,
                parsed_date=row.parsed_date.date() if row.parsed_date is not None else None,
                date_label=row.date_label,
                total_footfall=row.metrics["Total Footfall"],
                average_footfall=row.metrics["Average Footfall"],
                total_visiting=row.metrics["Total Visiting"],
                average_visiting=row.metrics["Average Visiting"],
                total_passing_through=row.metrics["Total Passing through"],
                average_passing_through=row.metrics["Average Passing through"],
                event_name_raw=row.event_name_raw,
                event_name_normalised=row.event_name_normalised,
                event_status_raw=row.event_status_raw,
                event_took_place=row.event_took_place,
                validation_status=row.validation_status,
            )
            self.session.add(record)
            self.session.flush()
            record_by_row_number[row.source_row_number] = record
        return record_by_row_number

    def _insert_issues(
        self,
        dataset: Dataset,
        rows: list[ParsedRow],
        record_by_row_number: dict[int, FootfallRecord],
    ) -> None:
        for row in rows:
            record = record_by_row_number.get(row.source_row_number)
            for issue in row.issues:
                self.session.add(
                    ImportIssue(
                        dataset_id=dataset.id,
                        footfall_record_id=record.id if record is not None else None,
                        source_row_number=row.source_row_number,
                        source_file_line_number=row.source_file_line_number,
                        rule_id=issue.rule_id,
                        field_name=issue.field_name,
                        severity=RULE_SEVERITIES[issue.rule_id],
                        message=RULE_MESSAGES[issue.rule_id],
                        raw_value=issue.raw_value,
                        may_import_record=RULE_IMPORTABILITY[issue.rule_id],
                    )
                )

    def _audit(
        self,
        *,
        actor: User,
        action: str,
        outcome: AuditOutcome,
        details: dict[str, Any],
        target_type: str | None = None,
        target_id: UUID | None = None,
    ) -> None:
        self.session.add(
            AuditLog(
                actor_user_id=actor.id,
                actor_email_snapshot=actor.email,
                action=action,
                target_type=target_type,
                target_id=target_id,
                outcome=outcome,
                details=details,
            )
        )


def validate_headers(fieldnames: list[str] | None) -> list[ValidationIssuePreview]:
    if not fieldnames:
        return [
            issue_preview(
                "VAL-001",
                source_row_number=None,
                source_file_line_number=None,
                field_name="header",
                raw_value=None,
            )
        ]

    header_names = [field.strip() for field in fieldnames]
    missing = [header for header in EXPECTED_HEADERS if header not in header_names]
    issues: list[ValidationIssuePreview] = []
    if missing:
        issues.append(
            issue_preview(
                "VAL-001",
                source_row_number=None,
                source_file_line_number=None,
                field_name="header",
                raw_value=", ".join(missing),
            )
        )
    extra = [header for header in header_names if header not in EXPECTED_HEADERS]
    if extra:
        issues.append(
            issue_preview(
                "VAL-002",
                source_row_number=None,
                source_file_line_number=None,
                field_name="header",
                raw_value=", ".join(extra),
            )
        )
    return issues


def parse_row(
    source_row_number: int,
    source_file_line_number: int,
    raw_row: dict[str, Any],
) -> ParsedRow:
    raw_values = {header: str(raw_row.get(header, "") or "") for header in EXPECTED_HEADERS}
    extra_headers = [
        header for header in raw_row if header not in {*EXPECTED_HEADERS, "__extra_values__"}
    ]
    for header in extra_headers:
        raw_values[header] = str(raw_row.get(header, "") or "")

    row = ParsedRow(
        source_row_number=source_row_number,
        source_file_line_number=source_file_line_number,
        raw_values=raw_values,
    )
    row.area = parse_area(row)
    row.aggregation_interval = parse_interval(row)
    parse_date_value(row)
    parse_metrics(row)
    parse_event_fields(row)
    add_reconciliation_warnings(row)
    return row


def parse_area(row: ParsedRow) -> str | None:
    area = row.raw_values["area"].strip()
    if not area:
        row.issues.append(RowIssue("VAL-003", "area", row.raw_values["area"]))
        return None
    return area


def parse_interval(row: ParsedRow) -> AggregationInterval | None:
    raw_interval = row.raw_values["Interval"].strip()
    interval = INTERVAL_VALUES.get(raw_interval)
    if interval is None:
        row.issues.append(RowIssue("VAL-004", "Interval", row.raw_values["Interval"]))
    return interval


def parse_date_value(row: ParsedRow) -> None:
    raw_date = row.raw_values["Date"].strip()
    row.source_date_value = raw_date
    if not raw_date:
        row.issues.append(RowIssue("VAL-005", "Date", row.raw_values["Date"]))
        return
    try:
        row.parsed_date = datetime.strptime(raw_date, "%d/%m/%Y").replace(tzinfo=UTC)
        row.date_value_type = DateValueType.CALENDAR_DATE
        return
    except ValueError:
        weekday = WEEKDAY_LABELS.get(raw_date.lower())
        if weekday is not None:
            row.date_value_type = DateValueType.CATEGORY_LABEL
            row.date_label = weekday
            row.issues.append(RowIssue("VAL-006", "Date", raw_date))
            return
        row.issues.append(RowIssue("VAL-007", "Date", raw_date))


def parse_metrics(row: ParsedRow) -> None:
    for field_name in NUMERIC_FIELDS:
        raw_value = row.raw_values[field_name].strip()
        if not raw_value:
            row.issues.append(RowIssue("VAL-008", field_name, row.raw_values[field_name]))
            continue
        try:
            value = Decimal(raw_value)
        except InvalidOperation:
            row.issues.append(RowIssue("VAL-009", field_name, row.raw_values[field_name]))
            continue
        if value < 0:
            row.issues.append(RowIssue("VAL-010", field_name, row.raw_values[field_name]))
            continue
        row.metrics[field_name] = value


def parse_event_fields(row: ParsedRow) -> None:
    event_name = row.raw_values["Event Name"]
    event_status = row.raw_values["Event took place"]
    event_name_stripped = event_name.strip()
    event_status_stripped = event_status.strip()
    row.event_name_raw = event_name
    row.event_name_normalised = event_name_stripped or None
    row.event_status_raw = event_status
    if event_status_stripped.upper() == "YES":
        row.event_took_place = True
        if not event_name_stripped:
            row.issues.append(RowIssue("VAL-011", "Event Name", event_name))
    elif not event_status_stripped:
        row.event_took_place = None
        if not event_name_stripped:
            row.issues.append(RowIssue("VAL-012", "Event Name", event_name))
    else:
        row.event_took_place = None
        row.issues.append(RowIssue("VAL-013", "Event took place", event_status))


def add_reconciliation_warnings(row: ParsedRow) -> None:
    required_total_fields = {"Total Footfall", "Total Visiting", "Total Passing through"}
    if required_total_fields.issubset(row.metrics):
        diff = row.metrics["Total Footfall"] - (
            row.metrics["Total Visiting"] + row.metrics["Total Passing through"]
        )
        if abs(diff) > RECONCILIATION_TOLERANCE:
            row.issues.append(RowIssue("VAL-014", "Total Footfall", str(diff)))

    required_average_fields = {"Average Footfall", "Average Visiting", "Average Passing through"}
    if required_average_fields.issubset(row.metrics):
        diff = row.metrics["Average Footfall"] - (
            row.metrics["Average Visiting"] + row.metrics["Average Passing through"]
        )
        if abs(diff) > RECONCILIATION_TOLERANCE:
            row.issues.append(RowIssue("VAL-015", "Average Footfall", str(diff)))


def add_outlier_warnings(rows: list[ParsedRow]) -> None:
    interval_values: dict[tuple[AggregationInterval, str], list[Decimal]] = defaultdict(list)
    for row in rows:
        if row.aggregation_interval is None:
            continue
        for metric_name, value in row.metrics.items():
            interval_values[(row.aggregation_interval, metric_name)].append(value)

    bounds: dict[tuple[AggregationInterval, str], tuple[Decimal, Decimal]] = {}
    for key, values in interval_values.items():
        if len(values) < 4:
            continue
        sorted_values = sorted(values)
        q1 = percentile(sorted_values, Decimal("0.25"))
        q3 = percentile(sorted_values, Decimal("0.75"))
        iqr = q3 - q1
        bounds[key] = (q1 - (Decimal("1.5") * iqr), q3 + (Decimal("1.5") * iqr))

    for row in rows:
        if row.aggregation_interval is None:
            continue
        for metric_name, value in row.metrics.items():
            metric_bounds = bounds.get((row.aggregation_interval, metric_name))
            if metric_bounds is None:
                continue
            low, high = metric_bounds
            if value < low or value > high:
                row.issues.append(RowIssue("VAL-018", metric_name, str(value)))


def percentile(sorted_values: list[Decimal], proportion: Decimal) -> Decimal:
    if len(sorted_values) == 1:
        return sorted_values[0]
    index = proportion * Decimal(len(sorted_values) - 1)
    lower_index = int(index)
    upper_index = min(lower_index + 1, len(sorted_values) - 1)
    fraction = index - Decimal(lower_index)
    return (
        sorted_values[lower_index]
        + (sorted_values[upper_index] - sorted_values[lower_index]) * fraction
    )


def safe_filename(filename: str) -> str:
    return Path(filename).name or "upload.csv"


def role_can_import(user: User) -> bool:
    return user.role in {UserRole.ANALYST, UserRole.ADMINISTRATOR}
