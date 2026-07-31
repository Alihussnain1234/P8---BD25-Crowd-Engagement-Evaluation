from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import AggregationInterval, RowValidationStatus
from app.models.footfall_record import FootfallRecord
from app.schemas.domain import FootfallRecordCreate


class FootfallRecordRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, record_in: FootfallRecordCreate) -> FootfallRecord:
        record = FootfallRecord(**record_in.model_dump())
        self.session.add(record)
        self.session.flush()
        return record

    def search(
        self,
        *,
        dataset_id: uuid.UUID | None = None,
        interval: AggregationInterval | None = None,
        validation_status: RowValidationStatus | None = None,
        event_name: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        limit: int = 100,
    ) -> list[FootfallRecord]:
        statement = select(FootfallRecord).order_by(
            FootfallRecord.parsed_date,
            FootfallRecord.source_row_number,
        )
        if dataset_id is not None:
            statement = statement.where(FootfallRecord.dataset_id == dataset_id)
        if interval is not None:
            statement = statement.where(FootfallRecord.aggregation_interval == interval)
        if validation_status is not None:
            statement = statement.where(FootfallRecord.validation_status == validation_status)
        if event_name is not None:
            statement = statement.where(FootfallRecord.event_name_normalised == event_name.strip())
        if date_from is not None:
            statement = statement.where(FootfallRecord.parsed_date >= date_from)
        if date_to is not None:
            statement = statement.where(FootfallRecord.parsed_date <= date_to)
        return list(self.session.scalars(statement.limit(limit)))
