from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from statistics import median
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.dataset import Dataset
from app.models.enums import AggregationInterval, DatasetStatus
from app.models.footfall_record import FootfallRecord
from app.models.import_issue import ImportIssue
from app.schemas.analytics import (
    AnalyticsMeta,
    AppliedAnalyticsFilters,
    ComparisonStats,
    DataQualitySummaryResponse,
    DayOfWeekPoint,
    DayOfWeekResponse,
    EventNameComparisonPoint,
    EventNameComparisonResponse,
    EventVsNonEventResponse,
    HighestLowestPeriodsResponse,
    MetricStats,
    PeriodExtremesPoint,
    SortDirection,
    SortField,
    SummaryMetricsResponse,
    TimeSeriesPoint,
    TimeSeriesResponse,
    VisitingPassingPoint,
    VisitingPassingResponse,
)

SMALL_SAMPLE_THRESHOLD = 3
NON_CAUSATION_WARNING = (
    "Event comparisons are descriptive only. Differences are not evidence that an event "
    "caused a change in footfall."
)
EVENT_BASELINE_METHOD = (
    "Event records are compared with non-event records from the same aggregation interval "
    "and selected date window after the same dataset and footfall filters are applied."
)
DAY_ORDER = {
    "Monday": 1,
    "Tuesday": 2,
    "Wednesday": 3,
    "Thursday": 4,
    "Friday": 5,
    "Saturday": 6,
    "Sunday": 7,
}


@dataclass(frozen=True)
class AnalyticsFilters:
    dataset_id: UUID | None = None
    aggregation_interval: AggregationInterval = AggregationInterval.DAILY
    start_date: date | None = None
    end_date: date | None = None
    event_name: str | None = None
    event_status: bool | None = None
    minimum_footfall: Decimal | None = None
    maximum_footfall: Decimal | None = None
    search_term: str | None = None
    sort_by: SortField = "date"
    sort_direction: SortDirection = "asc"
    page: int = 1
    page_size: int = 50

    def applied(self) -> AppliedAnalyticsFilters:
        return AppliedAnalyticsFilters(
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


class AnalyticsService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def summary_metrics(self, filters: AnalyticsFilters) -> SummaryMetricsResponse:
        records = self.filtered_records(filters)
        return SummaryMetricsResponse(
            meta=self.meta(filters, records),
            total_footfall=metric_stats([record.total_footfall for record in records]),
            average_footfall=metric_stats([record.average_footfall for record in records]),
            total_visiting=metric_stats([record.total_visiting for record in records]),
            total_passing_through=metric_stats(
                [record.total_passing_through for record in records]
            ),
            event_record_count=sum(1 for record in records if record.event_took_place is True),
            non_event_record_count=sum(
                1 for record in records if record.event_took_place is not True
            ),
        )

    def time_series(self, filters: AnalyticsFilters) -> TimeSeriesResponse:
        records = [
            record for record in self.filtered_records(filters) if record.parsed_date is not None
        ]
        grouped = group_by_period(records)
        points = [
            TimeSeriesPoint(
                period=period,
                record_count=len(period_records),
                total_footfall=decimal_to_float(
                    sum_decimal(r.total_footfall for r in period_records)
                ),
                mean_footfall=decimal_to_float(
                    mean_decimal(r.total_footfall for r in period_records)
                ),
                median_footfall=decimal_to_float(
                    median_decimal(r.total_footfall for r in period_records)
                ),
            )
            for period, period_records in grouped.items()
        ]
        points = sort_time_series(points, filters)
        total_items = len(points)
        return TimeSeriesResponse(
            meta=self.meta(filters, records),
            items=paginate(points, filters),
            total_items=total_items,
        )

    def visiting_vs_passing(self, filters: AnalyticsFilters) -> VisitingPassingResponse:
        records = [
            record for record in self.filtered_records(filters) if record.parsed_date is not None
        ]
        grouped = group_by_period(records)
        points = []
        for period, period_records in grouped.items():
            visiting = sum_decimal(record.total_visiting for record in period_records)
            passing = sum_decimal(record.total_passing_through for record in period_records)
            combined = visiting + passing
            points.append(
                VisitingPassingPoint(
                    period=period,
                    record_count=len(period_records),
                    total_visiting=decimal_to_float(visiting),
                    total_passing_through=decimal_to_float(passing),
                    visiting_share_percent=percentage_share(visiting, combined),
                    passing_through_share_percent=percentage_share(passing, combined),
                )
            )
        points = sorted(
            points, key=lambda point: point.period, reverse=filters.sort_direction == "desc"
        )
        return VisitingPassingResponse(
            meta=self.meta(filters, records),
            items=paginate(points, filters),
            total_items=len(points),
        )

    def day_of_week(self, filters: AnalyticsFilters) -> DayOfWeekResponse:
        records = self.filtered_records(filters)
        grouped: dict[str, list[FootfallRecord]] = defaultdict(list)
        for record in records:
            label = record.date_label
            if label is None and record.parsed_date is not None:
                label = record.parsed_date.strftime("%A")
            if label is not None:
                grouped[label].append(record)

        points = [
            DayOfWeekPoint(
                day=day,
                record_count=len(day_records),
                total_footfall=decimal_to_float(sum_decimal(r.total_footfall for r in day_records)),
                mean_footfall=decimal_to_float(mean_decimal(r.total_footfall for r in day_records)),
                median_footfall=decimal_to_float(
                    median_decimal(r.total_footfall for r in day_records)
                ),
            )
            for day, day_records in grouped.items()
        ]
        points.sort(key=lambda point: DAY_ORDER.get(point.day, 99))
        return DayOfWeekResponse(meta=self.meta(filters, records), items=points)

    def event_name_comparison(self, filters: AnalyticsFilters) -> EventNameComparisonResponse:
        records = self.filtered_records(filters)
        grouped: dict[str | None, list[FootfallRecord]] = defaultdict(list)
        for record in records:
            grouped[record.event_name_normalised].append(record)
        points = [
            EventNameComparisonPoint(
                event_name=event_name,
                record_count=len(event_records),
                total_footfall=decimal_to_float(
                    sum_decimal(r.total_footfall for r in event_records)
                ),
                mean_footfall=decimal_to_float(
                    mean_decimal(r.total_footfall for r in event_records)
                ),
                median_footfall=decimal_to_float(
                    median_decimal(r.total_footfall for r in event_records)
                ),
            )
            for event_name, event_records in grouped.items()
        ]
        points.sort(key=lambda point: point.total_footfall, reverse=True)
        return EventNameComparisonResponse(
            meta=self.meta(filters, records, include_method_warning=True),
            items=points,
            methodological_warning=NON_CAUSATION_WARNING,
        )

    def event_vs_non_event(self, filters: AnalyticsFilters) -> EventVsNonEventResponse:
        baseline_scope_filters = replace(filters, event_name=None, event_status=None)
        records = self.filtered_records(baseline_scope_filters)
        event_records = [
            record
            for record in records
            if record.event_took_place is True
            and (filters.event_name is None or record.event_name_normalised == filters.event_name)
        ]
        baseline_records = [record for record in records if record.event_took_place is not True]
        event_stats = comparison_stats(event_records)
        baseline_stats = comparison_stats(baseline_records)
        absolute_difference = nullable_difference(event_stats.mean, baseline_stats.mean)
        percentage_difference = safe_percentage_difference(event_stats.mean, baseline_stats.mean)
        return EventVsNonEventResponse(
            meta=self.meta(
                filters,
                records,
                event_count=len(event_records),
                baseline_count=len(baseline_records),
            ),
            event=event_stats,
            baseline=baseline_stats,
            absolute_difference=absolute_difference,
            percentage_difference=percentage_difference,
            visiting_mean_difference=nullable_difference(
                event_stats.total_visiting_mean,
                baseline_stats.total_visiting_mean,
            ),
            passing_through_mean_difference=nullable_difference(
                event_stats.total_passing_through_mean,
                baseline_stats.total_passing_through_mean,
            ),
            baseline_method=EVENT_BASELINE_METHOD,
            methodological_warning=NON_CAUSATION_WARNING,
        )

    def highest_lowest_periods(
        self,
        filters: AnalyticsFilters,
        *,
        limit: int,
    ) -> HighestLowestPeriodsResponse:
        records = self.filtered_records(filters)
        grouped = group_by_display_period(records)
        periods = [
            PeriodExtremesPoint(
                period=period,
                record_count=len(period_records),
                total_footfall=decimal_to_float(
                    sum_decimal(r.total_footfall for r in period_records)
                ),
                mean_footfall=decimal_to_float(
                    mean_decimal(r.total_footfall for r in period_records)
                ),
                median_footfall=decimal_to_float(
                    median_decimal(r.total_footfall for r in period_records)
                ),
            )
            for period, period_records in grouped.items()
        ]
        by_total = sorted(periods, key=lambda point: point.total_footfall)
        return HighestLowestPeriodsResponse(
            meta=self.meta(filters, records),
            highest=list(reversed(by_total[-limit:])),
            lowest=by_total[:limit],
        )

    def data_quality_summary(self, filters: AnalyticsFilters) -> DataQualitySummaryResponse:
        records = self.filtered_records(filters)
        record_ids = [record.id for record in records]
        issue_statement = select(ImportIssue)
        if filters.dataset_id is not None:
            issue_statement = issue_statement.where(ImportIssue.dataset_id == filters.dataset_id)
        if record_ids:
            issue_statement = issue_statement.where(
                or_(
                    ImportIssue.footfall_record_id.in_(record_ids),
                    ImportIssue.footfall_record_id.is_(None),
                )
            )
        issues = list(self.session.scalars(issue_statement))
        dataset_count_statement = select(Dataset.id).where(Dataset.status == DatasetStatus.IMPORTED)
        if filters.dataset_id is not None:
            dataset_count_statement = dataset_count_statement.where(
                Dataset.id == filters.dataset_id
            )
        return DataQualitySummaryResponse(
            meta=self.meta(filters, records),
            validation_status_counts=dict(
                Counter(str(record.validation_status) for record in records)
            ),
            issue_severity_counts=dict(Counter(str(issue.severity) for issue in issues)),
            issue_rule_counts=dict(Counter(issue.rule_id for issue in issues)),
            datasets_in_scope=len(list(self.session.scalars(dataset_count_statement))),
        )

    def filtered_records(self, filters: AnalyticsFilters) -> list[FootfallRecord]:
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
                    FootfallRecord.event_name_normalised.ilike(search),
                    FootfallRecord.source_date_value.ilike(search),
                )
            )
        return sort_records(list(self.session.scalars(statement)), filters)

    def meta(
        self,
        filters: AnalyticsFilters,
        records: list[FootfallRecord],
        *,
        include_method_warning: bool = False,
        event_count: int | None = None,
        baseline_count: int | None = None,
    ) -> AnalyticsMeta:
        warnings = []
        if len(records) < SMALL_SAMPLE_THRESHOLD:
            warnings.append("Small sample size; interpret the result cautiously.")
        if event_count is not None and event_count < SMALL_SAMPLE_THRESHOLD:
            warnings.append("Event sample size is small; interpret event statistics cautiously.")
        if baseline_count is not None and baseline_count < SMALL_SAMPLE_THRESHOLD:
            warnings.append(
                "Baseline sample size is small; interpret baseline statistics cautiously."
            )
        if include_method_warning:
            warnings.append(NON_CAUSATION_WARNING)
        return AnalyticsMeta(
            applied_filters=filters.applied(),
            record_count=len(records),
            warnings=warnings,
        )


def sort_records(
    records: list[FootfallRecord],
    filters: AnalyticsFilters,
) -> list[FootfallRecord]:
    reverse = filters.sort_direction == "desc"
    key_functions = {
        "date": lambda record: (record.parsed_date or date.min, record.source_row_number),
        "total_footfall": lambda record: (record.total_footfall, record.source_row_number),
        "average_footfall": lambda record: (record.average_footfall, record.source_row_number),
        "total_visiting": lambda record: (record.total_visiting, record.source_row_number),
        "total_passing_through": lambda record: (
            record.total_passing_through,
            record.source_row_number,
        ),
        "event_name": lambda record: (record.event_name_normalised or "", record.source_row_number),
    }
    return sorted(records, key=key_functions[filters.sort_by], reverse=reverse)


def sort_time_series(
    points: list[TimeSeriesPoint],
    filters: AnalyticsFilters,
) -> list[TimeSeriesPoint]:
    reverse = filters.sort_direction == "desc"
    if filters.sort_by == "total_footfall":
        return sorted(points, key=lambda point: point.total_footfall, reverse=reverse)
    if filters.sort_by == "average_footfall":
        return sorted(points, key=lambda point: point.mean_footfall or 0, reverse=reverse)
    return sorted(points, key=lambda point: point.period, reverse=reverse)


def group_by_period(records: list[FootfallRecord]) -> dict[date, list[FootfallRecord]]:
    grouped: dict[date, list[FootfallRecord]] = defaultdict(list)
    for record in records:
        if record.parsed_date is not None:
            grouped[record.parsed_date].append(record)
    return dict(grouped)


def group_by_display_period(records: list[FootfallRecord]) -> dict[str, list[FootfallRecord]]:
    grouped: dict[str, list[FootfallRecord]] = defaultdict(list)
    for record in records:
        if record.parsed_date is not None:
            key = record.parsed_date.isoformat()
        else:
            key = record.date_label or record.source_date_value
        grouped[key].append(record)
    return dict(grouped)


def paginate(items: list, filters: AnalyticsFilters) -> list:
    start = (filters.page - 1) * filters.page_size
    end = start + filters.page_size
    return items[start:end]


def metric_stats(values: list[Decimal]) -> MetricStats:
    return MetricStats(
        total=decimal_to_float(sum_decimal(values)),
        mean=decimal_to_float(mean_decimal(values)),
        median=decimal_to_float(median_decimal(values)),
        minimum=decimal_to_float(min(values) if values else None),
        maximum=decimal_to_float(max(values) if values else None),
    )


def comparison_stats(records: list[FootfallRecord]) -> ComparisonStats:
    return ComparisonStats(
        record_count=len(records),
        mean=decimal_to_float(mean_decimal(record.total_footfall for record in records)),
        median=decimal_to_float(median_decimal(record.total_footfall for record in records)),
        total_visiting_mean=decimal_to_float(
            mean_decimal(record.total_visiting for record in records)
        ),
        total_visiting_median=decimal_to_float(
            median_decimal(record.total_visiting for record in records)
        ),
        total_passing_through_mean=decimal_to_float(
            mean_decimal(record.total_passing_through for record in records)
        ),
        total_passing_through_median=decimal_to_float(
            median_decimal(record.total_passing_through for record in records)
        ),
    )


def mean_decimal(values) -> Decimal | None:
    value_list = list(values)
    if not value_list:
        return None
    return sum_decimal(value_list) / Decimal(len(value_list))


def median_decimal(values) -> Decimal | None:
    value_list = list(values)
    if not value_list:
        return None
    return Decimal(str(median(value_list)))


def sum_decimal(values) -> Decimal:
    return sum(values, Decimal("0"))


def decimal_to_float(value: Decimal | None) -> float | None:
    if value is None:
        return None
    return float(round(value, 4))


def percentage_share(value: Decimal, total: Decimal) -> float | None:
    if total == 0:
        return None
    return decimal_to_float((value / total) * Decimal("100"))


def nullable_difference(value: float | None, baseline: float | None) -> float | None:
    if value is None or baseline is None:
        return None
    return round(value - baseline, 4)


def safe_percentage_difference(value: float | None, baseline: float | None) -> float | None:
    if value is None or baseline in {None, 0}:
        return None
    return round(((value - baseline) / baseline) * 100, 4)
