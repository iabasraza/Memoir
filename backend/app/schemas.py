from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from .models import MemoryStatus


class RowsWrittenItem(BaseModel):
    table: str
    count: int


class SignupRequest(BaseModel):
    email: str
    password: str
    display_name: str
    subject_name: str
    subject_birth_date: str | None = None
    subject_death_date: str | None = None
    short_description: str = ""
    share_slug: str
    invitation_token_hash: str
    invitation_token: str
    status: str = "collecting"
    access_mode: str = "invited_only"
    comment_permission: str = "invited_only"
    relationship_to_subject: str | None = None
    consented_at: str | None = None
    session_id: str | None = None
    analytics_metadata: dict[str, Any] | None = None


class SignupResponse(BaseModel):
    owner_id: UUID
    memoir_id: UUID
    share_slug: str
    invitation_token: str
    rows_written: list[RowsWrittenItem]


class SigninRequest(BaseModel):
    email: str
    password: str


class SigninResponse(BaseModel):
    owner_id: UUID
    memoir_id: UUID | None
    display_name: str
    email: str


class MemoirDetailResponse(BaseModel):
    id: UUID
    owner_id: UUID
    subject_name: str
    subject_birth_date: str | None
    subject_death_date: str | None
    short_description: str
    share_slug: str | None
    status: str
    access_mode: str
    comment_permission: str


class DemoSessionResponse(BaseModel):
    owner_id: UUID
    memoir_id: UUID
    email: str


class MemoryCreateRequest(BaseModel):
    prompt_id: UUID | None = None


class MemoryPatchRequest(BaseModel):
    title: str | None = None
    body_text: str | None = None
    prompt_id: UUID | None = None


class AttachMediaRequest(BaseModel):
    media_asset_id: UUID


class MediaPresignRequest(BaseModel):
    kind: str  # "photo" | "audio"
    filename: str
    mime_type: str
    byte_size: int
    caption: str | None = None


class MediaPresignResponse(BaseModel):
    media_asset_id: UUID
    upload_url: str
    playback_url: str
    storage_key: str
    upload_method: str = "PUT"
    headers: dict[str, str] = {}


class MediaCompleteRequest(BaseModel):
    media_asset_id: UUID
    caption: str | None = None
    duration_seconds: float | None = None
    width_pixels: int | None = None
    height_pixels: int | None = None


class MediaItemResponse(BaseModel):
    id: UUID
    kind: str
    caption: str | None
    playback_ref: str
    playback_url: str | None = None
    duration_seconds: float | None = None

    model_config = ConfigDict(from_attributes=True)


class MemoryResponse(BaseModel):
    id: UUID
    memoir_id: UUID
    prompt_id: UUID | None
    title: str | None
    body_text: str | None
    status: MemoryStatus
    submitted_at: datetime | None
    created_at: datetime
    updated_at: datetime
    media: list[MediaItemResponse]


class MemoryListResponse(BaseModel):
    items: list[MemoryResponse]
