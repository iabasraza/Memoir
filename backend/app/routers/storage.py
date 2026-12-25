from __future__ import annotations

import os
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import MediaAsset

router = APIRouter(tags=["storage"])


def get_upload_dir() -> Path:
    configured = os.getenv("MEMOIR_UPLOAD_DIR")
    upload_dir = Path(configured) if configured else Path(__file__).resolve().parents[2] / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    return upload_dir


def _asset_path(asset_id: str) -> Path:
    return get_upload_dir() / asset_id


async def _handle_upload(asset_id: UUID, request: Request, db: Session) -> dict[str, object]:
    asset = db.execute(select(MediaAsset).where(MediaAsset.id == str(asset_id))).scalar_one_or_none()
    if asset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media asset not found")

    body = await request.body()
    if not body:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Empty upload body")

    target = _asset_path(asset.id)
    target.write_bytes(body)

    content_type = request.headers.get("content-type")
    if content_type and not asset.mime_type:
        asset.mime_type = content_type.split(";")[0].strip()
    asset.byte_size = len(body)
    db.commit()

    return {
        "ok": True,
        "media_asset_id": asset.id,
        "byte_size": len(body),
        "playback_url": f"/api/backend/storage/files/{asset.id}",
    }


@router.put("/storage/upload/{asset_id}")
async def upload_storage_object(
    asset_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return await _handle_upload(asset_id, request, db)


@router.put("/api/storage/upload/{asset_id}")
async def upload_storage_object_compat(
    asset_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return await _handle_upload(asset_id, request, db)


@router.get("/storage/files/{asset_id}")
def get_storage_object(asset_id: UUID, db: Session = Depends(get_db)) -> FileResponse:
    asset = db.execute(select(MediaAsset).where(MediaAsset.id == str(asset_id))).scalar_one_or_none()
    if asset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media asset not found")

    target = _asset_path(asset.id)
    if not target.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media file not uploaded")

    return FileResponse(
        path=target,
        media_type=asset.mime_type or "application/octet-stream",
        filename=asset.original_filename or asset.id,
    )
