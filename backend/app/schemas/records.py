from __future__ import annotations

from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

from app.models.enums import AggregationInterval, DateValueType, RowValidationStatus
from app.schemas.domain import ImportIssueRead

RecordSortField = Literal[
    "date",
    "interval",
    "event_name",
    "event_status",
    "total_footfall",
    "average_footfall",
    "total_visiting",
    "total_passing_through",
    "validation_status",
]
RecordSortDirection = Literal["asc", "desc"]


class AppliedRecordFilters(BaseModel):
    dataset_id: UUID | None
    aggregation_interval: AggregationInterval
    start_date: date | None
    end_date: date | None
    event_name: str | None
    event_status: bool | None
    minimum_footfall: float | None
    maximum_footfall: float | None
    search_term: str | None
    sort_by: RecordSortField
    sort_direction: RecordSortDirection
    page: int
    page_size: int


class FootfallRecordExplorerItem(BaseModel):
    id: UUID
    dataset_id: UUID
    source_row_number: int
    source_file_line_number: int
    area: str
    aggregation_interval: AggregationInterval
    source_date_value: str
    date_value_type: DateValueType
    parsed_date: date | None
    date_label: str | None
    total_footfall: float
    average_footfall: float
    total_visiting: float
    average_visiting: float
    total_passing_through: float
    average_passing_through: float
    event_name_raw: str | None
    event_name_normalised: str | None
    event_status_raw: str | None
    event_took_place: bool | None
    validation_status: RowValidationStatus
    import_issues: list[ImportIssueRead]


class FootfallRecordSearchResponse(BaseModel):
    items: list[FootfallRecordExplorerItem]
    total_items: int
    page: int
    page_size: int
    total_pages: int
    applied_filters: AppliedRecordFilters
