from __future__ import annotations

from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.enums import AggregationInterval

SortField = Literal[
    "date",
    "total_footfall",
    "average_footfall",
    "total_visiting",
    "total_passing_through",
    "event_name",
]
SortDirection = Literal["asc", "desc"]


class AppliedAnalyticsFilters(BaseModel):
    dataset_id: UUID | None
    aggregation_interval: AggregationInterval
    start_date: date | None
    end_date: date | None
    event_name: str | None
    event_status: bool | None
    minimum_footfall: float | None
    maximum_footfall: float | None
    search_term: str | None
    sort_by: SortField
    sort_direction: SortDirection
    page: int
    page_size: int


class AnalyticsMeta(BaseModel):
    applied_filters: AppliedAnalyticsFilters
    record_count: int
    warnings: list[str] = Field(default_factory=list)


class MetricStats(BaseModel):
    total: float
    mean: float | None
    median: float | None
    minimum: float | None
    maximum: float | None


class SummaryMetricsResponse(BaseModel):
    meta: AnalyticsMeta
    total_footfall: MetricStats
    average_footfall: MetricStats
    total_visiting: MetricStats
    total_passing_through: MetricStats
    event_record_count: int
    non_event_record_count: int


class TimeSeriesPoint(BaseModel):
    period: date
    record_count: int
    total_footfall: float
    mean_footfall: float | None
    median_footfall: float | None


class TimeSeriesResponse(BaseModel):
    meta: AnalyticsMeta
    items: list[TimeSeriesPoint]
    total_items: int


class VisitingPassingPoint(BaseModel):
    period: date
    record_count: int
    total_visiting: float
    total_passing_through: float
    visiting_share_percent: float | None
    passing_through_share_percent: float | None


class VisitingPassingResponse(BaseModel):
    meta: AnalyticsMeta
    items: list[VisitingPassingPoint]
    total_items: int


class DayOfWeekPoint(BaseModel):
    day: str
    record_count: int
    total_footfall: float
    mean_footfall: float | None
    median_footfall: float | None


class DayOfWeekResponse(BaseModel):
    meta: AnalyticsMeta
    items: list[DayOfWeekPoint]


class EventNameComparisonPoint(BaseModel):
    event_name: str | None
    record_count: int
    total_footfall: float
    mean_footfall: float | None
    median_footfall: float | None


class EventNameComparisonResponse(BaseModel):
    meta: AnalyticsMeta
    items: list[EventNameComparisonPoint]
    methodological_warning: str


class ComparisonStats(BaseModel):
    record_count: int
    mean: float | None
    median: float | None
    total_visiting_mean: float | None
    total_visiting_median: float | None
    total_passing_through_mean: float | None
    total_passing_through_median: float | None


class EventVsNonEventResponse(BaseModel):
    meta: AnalyticsMeta
    event: ComparisonStats
    baseline: ComparisonStats
    absolute_difference: float | None
    percentage_difference: float | None
    visiting_mean_difference: float | None
    passing_through_mean_difference: float | None
    baseline_method: str
    methodological_warning: str


class PeriodExtremesPoint(BaseModel):
    period: str
    record_count: int
    total_footfall: float
    mean_footfall: float | None
    median_footfall: float | None


class HighestLowestPeriodsResponse(BaseModel):
    meta: AnalyticsMeta
    highest: list[PeriodExtremesPoint]
    lowest: list[PeriodExtremesPoint]


class DataQualitySummaryResponse(BaseModel):
    meta: AnalyticsMeta
    validation_status_counts: dict[str, int]
    issue_severity_counts: dict[str, int]
    issue_rule_counts: dict[str, int]
    datasets_in_scope: int
