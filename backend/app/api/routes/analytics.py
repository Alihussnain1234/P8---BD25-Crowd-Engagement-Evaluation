from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.api.dependencies import AnalystAuth, DbSession, ViewerAuth
from app.models.enums import AggregationInterval
from app.schemas.analytics import (
    DataQualitySummaryResponse,
    DayOfWeekResponse,
    EventNameComparisonResponse,
    EventVsNonEventResponse,
    HighestLowestPeriodsResponse,
    SortDirection,
    SortField,
    SummaryMetricsResponse,
    TimeSeriesResponse,
    VisitingPassingResponse,
)
from app.services.analytics import AnalyticsFilters, AnalyticsService

router = APIRouter(prefix="/analytics", tags=["analytics"])

DatasetIdQuery = Annotated[UUID | None, Query(description="Optional dataset/import batch ID.")]
IntervalQuery = Annotated[
    AggregationInterval,
    Query(description="Exactly one aggregation interval. Defaults to daily."),
]
StartDateQuery = Annotated[date | None, Query(description="Inclusive parsed-date start.")]
EndDateQuery = Annotated[date | None, Query(description="Inclusive parsed-date end.")]
EventNameQuery = Annotated[str | None, Query(description="Exact normalised event name.")]
EventStatusQuery = Annotated[
    bool | None,
    Query(description="True for event rows, false for non-event rows."),
]
FootfallQuery = Annotated[Decimal | None, Query(ge=0)]
SearchQuery = Annotated[str | None, Query(min_length=1, max_length=120)]
SortByQuery = Annotated[SortField, Query()]
SortDirectionQuery = Annotated[SortDirection, Query()]
PageQuery = Annotated[int, Query(ge=1)]
PageSizeQuery = Annotated[int, Query(ge=1, le=250)]


def build_filters(
    *,
    dataset_id: UUID | None = None,
    interval: AggregationInterval = AggregationInterval.DAILY,
    start_date: date | None = None,
    end_date: date | None = None,
    event_name: str | None = None,
    event_status: bool | None = None,
    minimum_footfall: Decimal | None = None,
    maximum_footfall: Decimal | None = None,
    search_term: str | None = None,
    sort_by: SortField = "date",
    sort_direction: SortDirection = "asc",
    page: int = 1,
    page_size: int = 50,
) -> AnalyticsFilters:
    return AnalyticsFilters(
        dataset_id=dataset_id,
        aggregation_interval=interval,
        start_date=start_date,
        end_date=end_date,
        event_name=event_name.strip() if event_name else None,
        event_status=event_status,
        minimum_footfall=minimum_footfall,
        maximum_footfall=maximum_footfall,
        search_term=search_term.strip() if search_term else None,
        sort_by=sort_by,
        sort_direction=sort_direction,
        page=page,
        page_size=page_size,
    )


@router.get("/summary", response_model=SummaryMetricsResponse)
def summary_metrics(
    _context: ViewerAuth,
    db: DbSession,
    dataset_id: DatasetIdQuery = None,
    interval: IntervalQuery = AggregationInterval.DAILY,
    start_date: StartDateQuery = None,
    end_date: EndDateQuery = None,
    event_name: EventNameQuery = None,
    event_status: EventStatusQuery = None,
    minimum_footfall: FootfallQuery = None,
    maximum_footfall: FootfallQuery = None,
    search_term: SearchQuery = None,
) -> SummaryMetricsResponse:
    filters = build_filters(
        dataset_id=dataset_id,
        interval=interval,
        start_date=start_date,
        end_date=end_date,
        event_name=event_name,
        event_status=event_status,
        minimum_footfall=minimum_footfall,
        maximum_footfall=maximum_footfall,
        search_term=search_term,
    )
    return AnalyticsService(db).summary_metrics(filters)


@router.get("/time-series", response_model=TimeSeriesResponse)
def time_series(
    _context: ViewerAuth,
    db: DbSession,
    dataset_id: DatasetIdQuery = None,
    interval: IntervalQuery = AggregationInterval.DAILY,
    start_date: StartDateQuery = None,
    end_date: EndDateQuery = None,
    event_name: EventNameQuery = None,
    event_status: EventStatusQuery = None,
    minimum_footfall: FootfallQuery = None,
    maximum_footfall: FootfallQuery = None,
    search_term: SearchQuery = None,
    sort_by: SortByQuery = "date",
    sort_direction: SortDirectionQuery = "asc",
    page: PageQuery = 1,
    page_size: PageSizeQuery = 50,
) -> TimeSeriesResponse:
    filters = build_filters(
        dataset_id=dataset_id,
        interval=interval,
        start_date=start_date,
        end_date=end_date,
        event_name=event_name,
        event_status=event_status,
        minimum_footfall=minimum_footfall,
        maximum_footfall=maximum_footfall,
        search_term=search_term,
        sort_by=sort_by,
        sort_direction=sort_direction,
        page=page,
        page_size=page_size,
    )
    return AnalyticsService(db).time_series(filters)


@router.get("/visiting-vs-passing-through", response_model=VisitingPassingResponse)
def visiting_vs_passing(
    _context: ViewerAuth,
    db: DbSession,
    dataset_id: DatasetIdQuery = None,
    interval: IntervalQuery = AggregationInterval.DAILY,
    start_date: StartDateQuery = None,
    end_date: EndDateQuery = None,
    event_name: EventNameQuery = None,
    event_status: EventStatusQuery = None,
    minimum_footfall: FootfallQuery = None,
    maximum_footfall: FootfallQuery = None,
    search_term: SearchQuery = None,
    sort_direction: SortDirectionQuery = "asc",
    page: PageQuery = 1,
    page_size: PageSizeQuery = 50,
) -> VisitingPassingResponse:
    filters = build_filters(
        dataset_id=dataset_id,
        interval=interval,
        start_date=start_date,
        end_date=end_date,
        event_name=event_name,
        event_status=event_status,
        minimum_footfall=minimum_footfall,
        maximum_footfall=maximum_footfall,
        search_term=search_term,
        sort_direction=sort_direction,
        page=page,
        page_size=page_size,
    )
    return AnalyticsService(db).visiting_vs_passing(filters)


@router.get("/day-of-week", response_model=DayOfWeekResponse)
def day_of_week(
    _context: ViewerAuth,
    db: DbSession,
    dataset_id: DatasetIdQuery = None,
    interval: IntervalQuery = AggregationInterval.DAY_OF_WEEK,
    start_date: StartDateQuery = None,
    end_date: EndDateQuery = None,
    event_name: EventNameQuery = None,
    event_status: EventStatusQuery = None,
    minimum_footfall: FootfallQuery = None,
    maximum_footfall: FootfallQuery = None,
    search_term: SearchQuery = None,
) -> DayOfWeekResponse:
    filters = build_filters(
        dataset_id=dataset_id,
        interval=interval,
        start_date=start_date,
        end_date=end_date,
        event_name=event_name,
        event_status=event_status,
        minimum_footfall=minimum_footfall,
        maximum_footfall=maximum_footfall,
        search_term=search_term,
    )
    return AnalyticsService(db).day_of_week(filters)


@router.get("/event-name-comparison", response_model=EventNameComparisonResponse)
def event_name_comparison(
    _context: AnalystAuth,
    db: DbSession,
    dataset_id: DatasetIdQuery = None,
    interval: IntervalQuery = AggregationInterval.DAILY,
    start_date: StartDateQuery = None,
    end_date: EndDateQuery = None,
    event_status: EventStatusQuery = None,
    minimum_footfall: FootfallQuery = None,
    maximum_footfall: FootfallQuery = None,
    search_term: SearchQuery = None,
) -> EventNameComparisonResponse:
    filters = build_filters(
        dataset_id=dataset_id,
        interval=interval,
        start_date=start_date,
        end_date=end_date,
        event_status=event_status,
        minimum_footfall=minimum_footfall,
        maximum_footfall=maximum_footfall,
        search_term=search_term,
    )
    return AnalyticsService(db).event_name_comparison(filters)


@router.get("/event-vs-non-event", response_model=EventVsNonEventResponse)
def event_vs_non_event(
    _context: AnalystAuth,
    db: DbSession,
    dataset_id: DatasetIdQuery = None,
    interval: IntervalQuery = AggregationInterval.DAILY,
    start_date: StartDateQuery = None,
    end_date: EndDateQuery = None,
    event_name: EventNameQuery = None,
    minimum_footfall: FootfallQuery = None,
    maximum_footfall: FootfallQuery = None,
    search_term: SearchQuery = None,
) -> EventVsNonEventResponse:
    filters = build_filters(
        dataset_id=dataset_id,
        interval=interval,
        start_date=start_date,
        end_date=end_date,
        event_name=event_name,
        minimum_footfall=minimum_footfall,
        maximum_footfall=maximum_footfall,
        search_term=search_term,
    )
    return AnalyticsService(db).event_vs_non_event(filters)


@router.get("/highest-lowest-periods", response_model=HighestLowestPeriodsResponse)
def highest_lowest_periods(
    _context: ViewerAuth,
    db: DbSession,
    dataset_id: DatasetIdQuery = None,
    interval: IntervalQuery = AggregationInterval.DAILY,
    start_date: StartDateQuery = None,
    end_date: EndDateQuery = None,
    event_name: EventNameQuery = None,
    event_status: EventStatusQuery = None,
    minimum_footfall: FootfallQuery = None,
    maximum_footfall: FootfallQuery = None,
    search_term: SearchQuery = None,
    limit: Annotated[int, Query(ge=1, le=25)] = 5,
) -> HighestLowestPeriodsResponse:
    filters = build_filters(
        dataset_id=dataset_id,
        interval=interval,
        start_date=start_date,
        end_date=end_date,
        event_name=event_name,
        event_status=event_status,
        minimum_footfall=minimum_footfall,
        maximum_footfall=maximum_footfall,
        search_term=search_term,
    )
    return AnalyticsService(db).highest_lowest_periods(filters, limit=limit)


@router.get("/data-quality-summary", response_model=DataQualitySummaryResponse)
def data_quality_summary(
    _context: ViewerAuth,
    db: DbSession,
    dataset_id: DatasetIdQuery = None,
    interval: IntervalQuery = AggregationInterval.DAILY,
    start_date: StartDateQuery = None,
    end_date: EndDateQuery = None,
    event_name: EventNameQuery = None,
    event_status: EventStatusQuery = None,
    minimum_footfall: FootfallQuery = None,
    maximum_footfall: FootfallQuery = None,
    search_term: SearchQuery = None,
) -> DataQualitySummaryResponse:
    filters = build_filters(
        dataset_id=dataset_id,
        interval=interval,
        start_date=start_date,
        end_date=end_date,
        event_name=event_name,
        event_status=event_status,
        minimum_footfall=minimum_footfall,
        maximum_footfall=maximum_footfall,
        search_term=search_term,
    )
    return AnalyticsService(db).data_quality_summary(filters)
