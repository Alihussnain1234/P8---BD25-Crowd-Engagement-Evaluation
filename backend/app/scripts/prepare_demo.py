from __future__ import annotations

from pathlib import Path

from alembic.config import Config
from sqlalchemy import select

from alembic import command
from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.dataset import Dataset
from app.models.enums import DatasetStatus, UserRole
from app.models.user import User
from app.services.csv_import import CsvImportService

ROOT = Path(__file__).resolve().parents[3]
DATASET_PATH = ROOT / "data" / "raw" / "city_centre_footfall.csv"
DEMO_ACCOUNTS = [
    ("admin@example.test", "local-admin-password", "Demo Administrator", UserRole.ADMINISTRATOR),
    ("analyst@example.test", "local-analyst-password", "Demo Analyst", UserRole.ANALYST),
    ("viewer@example.test", "local-viewer-password", "Demo Viewer", UserRole.VIEWER),
]


def main() -> None:
    settings = get_settings()
    command.upgrade(Config("alembic.ini"), "head")

    with SessionLocal() as session:
        users = []
        for email, password, display_name, role in DEMO_ACCOUNTS:
            user = session.scalar(select(User).where(User.email == email))
            if user is None:
                user = User(
                    email=email,
                    display_name=display_name,
                    password_hash=hash_password(password),
                    role=role,
                )
                session.add(user)
            else:
                user.display_name = display_name
                user.password_hash = hash_password(password)
                user.role = role
                user.activate()
            users.append(user)

        session.flush()
        analyst = next(user for user in users if user.role == UserRole.ANALYST)

        existing_dataset = session.scalar(
            select(Dataset).where(
                Dataset.source_filename == DATASET_PATH.name,
                Dataset.status == DatasetStatus.IMPORTED,
            )
        )
        if existing_dataset is None:
            content = DATASET_PATH.read_bytes()
            dataset, summary = CsvImportService(session, settings).import_upload(
                filename=DATASET_PATH.name,
                content_type="text/csv",
                content=content,
                actor=analyst,
                confirm_duplicate=True,
            )
            dataset_message = (
                f"Imported {summary.total_rows} rows into dataset {dataset.id} "
                f"({summary.warning_rows} warning rows, {summary.rejected_rows} rejected)."
            )
        else:
            dataset_message = f"Dataset already imported: {existing_dataset.id}."

        session.commit()

    print("Prepared local demo accounts:")
    for email, password, _display_name, role in DEMO_ACCOUNTS:
        print(f"- {role.value}: {email} / {password}")
    print(dataset_message)


if __name__ == "__main__":
    main()
