from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.dataset import Dataset
from app.models.enums import DatasetStatus
from app.schemas.domain import DatasetCreate


class DatasetRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, dataset_in: DatasetCreate) -> Dataset:
        dataset = Dataset(**dataset_in.model_dump())
        self.session.add(dataset)
        self.session.flush()
        return dataset

    def get(self, dataset_id: uuid.UUID) -> Dataset | None:
        return self.session.get(Dataset, dataset_id)

    def list(self, *, status: DatasetStatus | None = None) -> list[Dataset]:
        statement = select(Dataset).order_by(Dataset.created_at.desc())
        if status is not None:
            statement = statement.where(Dataset.status == status)
        return list(self.session.scalars(statement))
