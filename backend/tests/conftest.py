from __future__ import annotations

# ruff: noqa: E402, I001

import os
from collections.abc import Iterator
from datetime import date
from decimal import Decimal

os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")
os.environ.setdefault("SECRET_KEY", "test-secret-key")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app import models as _models  # noqa: F401
from app.core.security import hash_password
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.dataset import Dataset
from app.models.enums import (
    AggregationInterval,
    DatasetStatus,
    DateValueType,
    RowValidationStatus,
    UserRole,
)
from app.models.footfall_record import FootfallRecord
from app.models.user import User


@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection: object, connection_record: object) -> None:
    del connection_record
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest.fixture()
def db_session() -> Iterator[Session]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionTesting = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with SessionTesting() as session:
        yield session
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture()
def api_client(db_session: Session) -> Iterator[TestClient]:
    def override_get_db() -> Iterator[Session]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture()
def demo_user(db_session: Session) -> User:
    user = User(
        email="admin@example.test",
        display_name="Admin User",
        password_hash=hash_password("local-demo-password"),
        role=UserRole.ADMINISTRATOR,
    )
    db_session.add(user)
    db_session.flush()
    return user


@pytest.fixture()
def demo_dataset(db_session: Session, demo_user: User) -> Dataset:
    dataset = Dataset(
        source_filename="city_centre_footfall.csv",
        stored_filename="demo-upload.csv",
        file_sha256="a" * 64,
        uploaded_by_user_id=demo_user.id,
        status=DatasetStatus.IMPORTED,
        total_rows=1,
        accepted_rows=1,
        warning_rows=0,
        rejected_rows=0,
    )
    db_session.add(dataset)
    db_session.flush()
    return dataset


@pytest.fixture()
def demo_record(db_session: Session, demo_dataset: Dataset) -> FootfallRecord:
    record = FootfallRecord(
        dataset_id=demo_dataset.id,
        source_row_number=1,
        source_file_line_number=2,
        raw_values={"Date": "2022-01-01"},
        area="Bradford City Centre",
        aggregation_interval=AggregationInterval.DAILY,
        source_date_value="2022-01-01",
        date_value_type=DateValueType.CALENDAR_DATE,
        parsed_date=date(2022, 1, 1),
        total_footfall=Decimal("100.0000"),
        average_footfall=Decimal("50.0000"),
        total_visiting=Decimal("60.0000"),
        average_visiting=Decimal("30.0000"),
        total_passing_through=Decimal("40.0000"),
        average_passing_through=Decimal("20.0000"),
        event_name_raw="",
        event_name_normalised=None,
        event_status_raw="",
        event_took_place=None,
        validation_status=RowValidationStatus.ACCEPTED,
    )
    db_session.add(record)
    db_session.flush()
    return record
