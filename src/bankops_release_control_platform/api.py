from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import APIRouter, Depends, FastAPI, File, HTTPException, UploadFile, status
from prometheus_fastapi_instrumentator import Instrumentator
from sqlalchemy import text
from sqlalchemy.orm import Session

from bankops_release_control_platform.config import get_settings
from bankops_release_control_platform.db import get_db, get_engine, init_database
from bankops_release_control_platform.logging_config import configure_logging
from bankops_release_control_platform.schemas import (
    ApprovalRequest,
    AuditRead,
    PromotionRequest,
    ReleaseCreate,
    ReleaseListResponse,
    ReleaseRead,
)
from bankops_release_control_platform.services.policy import PolicyViolation
from bankops_release_control_platform.services.release_service import ReleaseService

router = APIRouter(prefix="/api/v1", tags=["release-control"])


@router.get("/health/live")
def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/ready")
def ready() -> dict[str, str]:
    with get_engine().connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ready"}


@router.post("/releases", response_model=ReleaseRead, status_code=status.HTTP_201_CREATED)
def create_release(payload: ReleaseCreate, db: Session = Depends(get_db)) -> ReleaseRead:
    try:
        release = ReleaseService(db).create_release(payload)
    except PolicyViolation as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ReleaseRead.model_validate(release)


@router.post(
    "/releases/from-manifest",
    response_model=ReleaseRead,
    status_code=status.HTTP_201_CREATED,
)
def create_release_from_manifest(
    manifest_file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> ReleaseRead:
    service = ReleaseService(db)
    try:
        content = manifest_file.file.read().decode("utf-8")
        temp_path = Path(get_settings().release_output_dir) / ".upload-manifest.yaml"
        temp_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path.write_text(content, encoding="utf-8")
        payload = service.load_manifest(temp_path)
        release = service.create_release(payload)
    except PolicyViolation as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        if 'temp_path' in locals() and temp_path.exists():
            temp_path.unlink()
    return ReleaseRead.model_validate(release)


@router.get("/releases", response_model=ReleaseListResponse)
def list_releases(db: Session = Depends(get_db)) -> ReleaseListResponse:
    releases = ReleaseService(db).list_releases()
    return ReleaseListResponse(items=[ReleaseRead.model_validate(item) for item in releases])


@router.get("/releases/{release_id}", response_model=ReleaseRead)
def get_release(release_id: str, db: Session = Depends(get_db)) -> ReleaseRead:
    try:
        release = ReleaseService(db).get_release(release_id)
    except PolicyViolation as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return ReleaseRead.model_validate(release)


@router.get("/releases/{release_id}/audit", response_model=list[AuditRead])
def list_audit(release_id: str, db: Session = Depends(get_db)) -> list[AuditRead]:
    try:
        events = ReleaseService(db).list_audit_events(release_id)
    except PolicyViolation as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return [AuditRead.model_validate(item) for item in events]


@router.post("/releases/{release_id}/approve", response_model=ReleaseRead)
def approve_release(
    release_id: str,
    payload: ApprovalRequest,
    db: Session = Depends(get_db),
) -> ReleaseRead:
    try:
        release = ReleaseService(db).approve(release_id, payload)
    except PolicyViolation as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ReleaseRead.model_validate(release)


@router.post("/releases/{release_id}/promote", response_model=ReleaseRead)
def promote_release(
    release_id: str,
    payload: PromotionRequest,
    db: Session = Depends(get_db),
) -> ReleaseRead:
    try:
        release = ReleaseService(db).promote(release_id, payload)
    except PolicyViolation as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ReleaseRead.model_validate(release)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging()
    settings.ensure_storage_layout()
    if settings.auto_create_schema:
        init_database()
    yield


app = FastAPI(
    title="BankOps Release Control Platform",
    version="0.1.0",
    description="DevOps release automation for SIT, UAT, and PROD promotions.",
    lifespan=lifespan,
)
app.include_router(router)


@app.get("/")
def root() -> dict[str, str]:
    return {"message": get_settings().app_name}


if get_settings().enable_metrics:
    Instrumentator().instrument(app).expose(app, include_in_schema=False)


def run() -> None:
    settings = get_settings()
    uvicorn.run(
        "bankops_release_control_platform.api:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=True,
    )
