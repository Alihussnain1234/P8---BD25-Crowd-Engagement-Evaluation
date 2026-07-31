from __future__ import annotations

from pathlib import Path

from alembic.config import Config
from sqlalchemy import create_engine, inspect

from alembic import command
from app.core.config import get_settings


def test_alembic_upgrade_creates_core_tables(tmp_path: Path, monkeypatch) -> None:
    database_path = tmp_path / "migration_check.db"
    database_url = f"sqlite+pysqlite:///{database_path}"
    monkeypatch.setenv("DATABASE_URL", database_url)
    get_settings.cache_clear()

    config = Config("alembic.ini")
    command.upgrade(config, "head")

    engine = create_engine(database_url)
    try:
        inspector = inspect(engine)
        table_names = set(inspector.get_table_names())
        assert {
            "app_metadata",
            "auth_sessions",
            "users",
            "datasets",
            "footfall_records",
            "import_issues",
            "audit_logs",
            "saved_reports",
        }.issubset(table_names)

        record_indexes = {index["name"] for index in inspector.get_indexes("footfall_records")}
        assert "ix_records_dataset_interval_date" in record_indexes
    finally:
        engine.dispose()
        get_settings.cache_clear()
