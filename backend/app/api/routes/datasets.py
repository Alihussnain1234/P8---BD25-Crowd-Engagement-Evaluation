from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, File, Query, UploadFile

from app.api.dependencies import AnalystAuth, DbSession, SettingsDep, ViewerAuth
from app.core.errors import AppError
from app.models.dataset import Dataset
from app.repositories.datasets import DatasetRepository
from app.repositories.import_issues import ImportIssueRepository
from app.schemas.datasets import (
    DatasetDetailsResponse,
    DatasetListResponse,
    ImportIssueListResponse,
    ImportResponse,
    ValidationSummary,
)
from app.schemas.domain import DatasetRead, ImportIssueRead
from app.services.csv_import import CsvImportService

router = APIRouter(prefix="/datasets", tags=["datasets"])
CsvFile = Annotated[UploadFile, File(description="Bradford footfall CSV upload.")]


async def read_limited_upload(file: UploadFile, max_bytes: int) -> bytes:
    content = await file.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise AppError(
            code="CSV_FILE_TOO_LARGE",
            message="The uploaded CSV exceeds the configured file-size limit.",
            status_code=413,
            details={"max_bytes": max_bytes},
        )
    return content


@router.post("/validate", response_model=ValidationSummary)
async def validate_dataset_upload(
    context: AnalystAuth,
    db: DbSession,
    settings: SettingsDep,
    file: CsvFile,
) -> ValidationSummary:
    content = await read_limited_upload(file, settings.csv_upload_max_bytes)
    return CsvImportService(db, settings).validate_upload(
        filename=file.filename or "upload.csv",
        content_type=file.content_type,
        content=content,
        actor=context.user,
    )


@router.post("/import", response_model=ImportResponse, status_code=201)
async def import_dataset_upload(
    context: AnalystAuth,
    db: DbSession,
    settings: SettingsDep,
    file: CsvFile,
    confirm_duplicate: bool = Query(default=False),
) -> ImportResponse:
    content = await read_limited_upload(file, settings.csv_upload_max_bytes)
    dataset, summary = CsvImportService(db, settings).import_upload(
        filename=file.filename or "upload.csv",
        content_type=file.content_type,
        content=content,
        actor=context.user,
        confirm_duplicate=confirm_duplicate,
    )
    return ImportResponse(dataset=DatasetRead.model_validate(dataset), summary=summary)


@router.get("", response_model=DatasetListResponse)
def list_datasets(
    _context: ViewerAuth,
    db: DbSession,
) -> DatasetListResponse:
    datasets = DatasetRepository(db).list()
    return DatasetListResponse(items=[DatasetRead.model_validate(dataset) for dataset in datasets])


@router.get("/{dataset_id}", response_model=DatasetDetailsResponse)
def get_dataset(
    dataset_id: UUID,
    _context: ViewerAuth,
    db: DbSession,
) -> DatasetDetailsResponse:
    dataset = get_dataset_or_404(db, dataset_id)
    return DatasetDetailsResponse(dataset=DatasetRead.model_validate(dataset))


@router.get("/{dataset_id}/issues", response_model=ImportIssueListResponse)
def list_import_issues(
    dataset_id: UUID,
    _context: AnalystAuth,
    db: DbSession,
) -> ImportIssueListResponse:
    get_dataset_or_404(db, dataset_id)
    issues = ImportIssueRepository(db).list_for_dataset(dataset_id)
    return ImportIssueListResponse(
        items=[ImportIssueRead.model_validate(issue) for issue in issues]
    )


def get_dataset_or_404(db: DbSession, dataset_id: UUID) -> Dataset:
    dataset = DatasetRepository(db).get(dataset_id)
    if dataset is None:
        raise AppError(
            code="DATASET_NOT_FOUND",
            message="Dataset was not found.",
            status_code=404,
        )
    return dataset
