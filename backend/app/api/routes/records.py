from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Request, Response

from app.api.dependencies import AnalystAuth, DbSession, ViewerAuth
from app.models.enums import AggregationInterval, AuditOutcome
from app.repositories.audit_logs import AuditLogRepository
from app.schemas.domain import AuditLogCreate
from app.schemas.records import (
    FootfallRecordSearchResponse,
    RecordSortDirection,
    RecordSortField,
)
from app.services.records import FootfallRecordExplorerService, RecordFilters, export_filename

router = APIRouter(prefix="/records", tags=["footfall records"])

DatasetIdQuery = Annotated[UUID | None, Query(description="Optional imported dataset ID.")]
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
SortByQuery = Annotated[RecordSortField, Query()]
SortDirectionQuery = Annotated[RecordSortDirection, Query()]
PageQuery = Annotated[int, Query(ge=1)]
PageSizeQuery = Annotated[int, Query(ge=1, le=250)]


def build_record_filters(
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
    sort_by: RecordSortField = "date",
    sort_direction: RecordSortDirection = "asc",
    page: int = 1,
    page_size: int = 50,
) -> RecordFilters:
    return RecordFilters(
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


@router.get("", response_model=FootfallRecordSearchResponse)
def search_records(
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
) -> FootfallRecordSearchResponse:
    filters = build_record_filters(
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
    return FootfallRecordExplorerService(db).search(filters)


@router.get("/export.csv")
def export_records_csv(
    context: AnalystAuth,
    request: Request,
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
) -> Response:
    filters = build_record_filters(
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
    )
    generated_at = datetime.now(UTC)
    service = FootfallRecordExplorerService(db)
    row_count = service.export_count(filters)
    csv_content = service.export_csv(filters, generated_at=generated_at)
    filename = export_filename(filters, generated_at=generated_at)
    AuditLogRepository(db).create(
        AuditLogCreate(
            actor_user_id=context.user.id,
            actor_email_snapshot=context.user.email,
            action="records.export.csv",
            target_type="footfall_records",
            target_id=filters.dataset_id,
            outcome=AuditOutcome.SUCCESS,
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
            details={
                "row_count": row_count,
                "filename": filename,
                "applied_filters": filters.applied().model_dump(mode="json"),
            },
        )
    )
    db.commit()
    return Response(
        content=csv_content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
