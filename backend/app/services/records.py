from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.dataset import Dataset
from app.models.enums import AggregationInterval, DatasetStatus
from app.models.footfall_record import FootfallRecord
from app.schemas.domain import ImportIssueRead
from app.schemas.records import (
    AppliedRecordFilters,
    FootfallRecordExplorerItem,
    FootfallRecordSearchResponse,
    RecordSortDirection,
    RecordSortField,
)

DANGEROUS_CSV_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


@dataclass(frozen=True)
class RecordFilters:
    dataset_id: UUID | None = None
    aggregation_interval: AggregationInterval = AggregationInterval.DAILY
    start_date: date | None = None
    end_date: date | None = None
    event_name: str | None = None
    event_status: bool | None = None
    minimum_footfall: Decimal | None = None
    maximum_footfall: Decimal | None = None
    search_term: str | None = None
    sort_by: RecordSortField = "date"
    sort_direction: RecordSortDirection = "asc"
    page: int = 1
    page_size: int = 50

    def applied(self) -> AppliedRecordFilters:
        return AppliedRecordFilters(
            dataset_id=self.dataset_id,
            aggregation_interval=self.aggregation_interval,
            start_date=self.start_date,
            end_date=self.end_date,
            event_name=self.event_name,
            event_status=self.event_status,
            minimum_footfall=decimal_to_float(self.minimum_footfall),
            maximum_footfall=decimal_to_float(self.maximum_footfall),
            search_term=self.search_term,
            sort_by=self.sort_by,
            sort_direction=self.sort_direction,
            page=self.page,
            page_size=self.page_size,
        )


class FootfallRecordExplorerService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def search(self, filters: RecordFilters) -> FootfallRecordSearchResponse:
        total_items = self.count(filters)
        records = list(
            self.session.scalars(
                self.order_statement(self.base_statement(filters), filters)
                .options(selectinload(FootfallRecord.import_issues))
                .offset((filters.page - 1) * filters.page_size)
                .limit(filters.page_size)
            )
        )
        total_pages = max(1, (total_items + filters.page_size - 1) // filters.page_size)
        return FootfallRecordSearchResponse(
            items=[to_explorer_item(record) for record in records],
            total_items=total_items,
            page=filters.page,
            page_size=filters.page_size,
            total_pages=total_pages,
            applied_filters=filters.applied(),
        )

    def export_csv(self, filters: RecordFilters, *, generated_at: datetime) -> str:
        records = list(
            self.session.scalars(
                self.order_statement(self.base_statement(filters), filters).options(
                    selectinload(FootfallRecord.import_issues)
                )
            )
        )
        output = io.StringIO(newline="")
        writer = csv.writer(output)
        writer.writerow(["BD25 Crowd Insights filtered records export"])
        writer.writerow(["generated_at_utc", generated_at.astimezone(UTC).isoformat()])
        writer.writerow(["record_count", len(records)])
        writer.writerow(["applied_filter", "value"])
        applied_filters = filters.applied().model_dump(mode="json")
        for key, value in applied_filters.items():
            writer.writerow([key, "" if value is None else safe_csv_cell(str(value))])
        writer.writerow([])
        writer.writerow(
            [
                "dataset_id",
                "source_row_number",
                "source_file_line_number",
                "date_or_category",
                "date_value_type",
                "interval",
                "event_name",
                "event_status",
                "total_footfall",
                "average_footfall",
                "total_visiting",
                "total_passing_through",
                "validation_status",
                "validation_issues",
            ]
        )
        for record in records:
            writer.writerow(
                [
                    record.dataset_id,
                    record.source_row_number,
                    record.source_file_line_number,
                    safe_csv_cell(
                        record.parsed_date.isoformat()
                        if record.parsed_date is not None
                        else record.date_label or record.source_date_value
                    ),
                    safe_csv_cell(record.date_value_type),
                    safe_csv_cell(record.aggregation_interval),
                    safe_csv_cell(record.event_name_normalised or ""),
                    safe_csv_cell(event_status_label(record.event_took_place)),
                    decimal_to_float(record.total_footfall),
                    decimal_to_float(record.average_footfall),
                    decimal_to_float(record.total_visiting),
                    decimal_to_float(record.total_passing_through),
                    safe_csv_cell(record.validation_status),
                    safe_csv_cell("; ".join(issue.message for issue in record.import_issues)),
                ]
            )
        return output.getvalue()

    def export_count(self, filters: RecordFilters) -> int:
        return self.count(filters)

    def count(self, filters: RecordFilters) -> int:
        statement = self.base_statement(filters).with_only_columns(func.count()).order_by(None)
        return int(self.session.scalar(statement) or 0)

    def base_statement(self, filters: RecordFilters) -> Select[tuple[FootfallRecord]]:
        statement = (
            select(FootfallRecord)
            .join(Dataset, FootfallRecord.dataset_id == Dataset.id)
            .where(Dataset.status == DatasetStatus.IMPORTED)
            .where(FootfallRecord.aggregation_interval == filters.aggregation_interval)
        )
        if filters.dataset_id is not None:
            statement = statement.where(FootfallRecord.dataset_id == filters.dataset_id)
        if filters.start_date is not None:
            statement = statement.where(FootfallRecord.parsed_date >= filters.start_date)
        if filters.end_date is not None:
            statement = statement.where(FootfallRecord.parsed_date <= filters.end_date)
        if filters.event_name is not None:
            statement = statement.where(FootfallRecord.event_name_normalised == filters.event_name)
        if filters.event_status is not None:
            statement = statement.where(FootfallRecord.event_took_place.is_(filters.event_status))
        if filters.minimum_footfall is not None:
            statement = statement.where(FootfallRecord.total_footfall >= filters.minimum_footfall)
        if filters.maximum_footfall is not None:
            statement = statement.where(FootfallRecord.total_footfall <= filters.maximum_footfall)
        if filters.search_term:
            search = f"%{filters.search_term.lower()}%"
            statement = statement.where(
                or_(
                    FootfallRecord.area.ilike(search),
                    FootfallRecord.event_name_raw.ilike(search),
                    FootfallRecord.event_name_normalised.ilike(search),
                    FootfallRecord.source_date_value.ilike(search),
                    FootfallRecord.date_label.ilike(search),
                )
            )
        return statement

    def order_statement(
        self,
        statement: Select[tuple[FootfallRecord]],
        filters: RecordFilters,
    ) -> Select[tuple[FootfallRecord]]:
        direction = filters.sort_direction
        sort_columns = {
            "date": FootfallRecord.parsed_date,
            "interval": FootfallRecord.aggregation_interval,
            "event_name": FootfallRecord.event_name_normalised,
            "event_status": FootfallRecord.event_took_place,
            "total_footfall": FootfallRecord.total_footfall,
            "average_footfall": FootfallRecord.average_footfall,
            "total_visiting": FootfallRecord.total_visiting,
            "total_passing_through": FootfallRecord.total_passing_through,
            "validation_status": FootfallRecord.validation_status,
        }
        primary = sort_columns[filters.sort_by]
        if direction == "desc":
            return statement.order_by(
                primary.desc().nullslast(),
                FootfallRecord.date_label.desc().nullslast(),
                FootfallRecord.source_row_number.desc(),
            )
        return statement.order_by(
            primary.asc().nullsfirst(),
            FootfallRecord.date_label.asc().nullsfirst(),
            FootfallRecord.source_row_number.asc(),
        )


def to_explorer_item(record: FootfallRecord) -> FootfallRecordExplorerItem:
    return FootfallRecordExplorerItem(
        id=record.id,
        dataset_id=record.dataset_id,
        source_row_number=record.source_row_number,
        source_file_line_number=record.source_file_line_number,
        area=record.area,
        aggregation_interval=record.aggregation_interval,
        source_date_value=record.source_date_value,
        date_value_type=record.date_value_type,
        parsed_date=record.parsed_date,
        date_label=record.date_label,
        total_footfall=decimal_to_float(record.total_footfall) or 0,
        average_footfall=decimal_to_float(record.average_footfall) or 0,
        total_visiting=decimal_to_float(record.total_visiting) or 0,
        average_visiting=decimal_to_float(record.average_visiting) or 0,
        total_passing_through=decimal_to_float(record.total_passing_through) or 0,
        average_passing_through=decimal_to_float(record.average_passing_through) or 0,
        event_name_raw=record.event_name_raw,
        event_name_normalised=record.event_name_normalised,
        event_status_raw=record.event_status_raw,
        event_took_place=record.event_took_place,
        validation_status=record.validation_status,
        import_issues=[ImportIssueRead.model_validate(issue) for issue in record.import_issues],
    )


def event_status_label(value: bool | None) -> str:
    if value is True:
        return "Event"
    if value is False:
        return "Non-event"
    return "Unknown"


def safe_csv_cell(value: object) -> object:
    if not isinstance(value, str):
        return value
    if value.startswith(DANGEROUS_CSV_PREFIXES):
        return f"'{value}"
    return value


def decimal_to_float(value: Decimal | None) -> float | None:
    if value is None:
        return None
    return float(round(value, 4))


def export_filename(filters: RecordFilters, *, generated_at: datetime) -> str:
    date_part = generated_at.astimezone(UTC).strftime("%Y%m%d-%H%M%S")
    interval = str(filters.aggregation_interval).replace("_", "-")
    return f"bd25-footfall-{interval}-{date_part}.csv"
