from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class MemoryStatus(str, enum.Enum):
    draft = "draft"
    submitted = "submitted"


class MediaLinkType(str, enum.Enum):
    primary = "primary"
    reference = "reference"


class CreatedBy(str, enum.Enum):
    contributor = "contributor"
    owner = "owner"
    ai = "ai"


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


class Memoir(Base):
    __tablename__ = "memoirs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    owner_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    subject_name: Mapped[str] = mapped_column(Text, nullable=False, default="Untitled")
    subject_birth_date: Mapped[str | None] = mapped_column(String(32), nullable=True)
    subject_death_date: Mapped[str | None] = mapped_column(String(32), nullable=True)
    short_description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    share_slug: Mapped[str | None] = mapped_column(String(128), nullable=True, unique=True, index=True)
    invitation_token_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="collecting")
    access_mode: Mapped[str] = mapped_column(String(32), nullable=False, default="invited_only")
    comment_permission: Mapped[str] = mapped_column(String(32), nullable=False, default="invited_only")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


class Contributor(Base):
    __tablename__ = "contributors"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    memoir_id: Mapped[str] = mapped_column(String(36), ForeignKey("memoirs.id", ondelete="CASCADE"), nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    relationship_to_subject: Mapped[str | None] = mapped_column(String(128), nullable=True)
    consented_at: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class AnalyticsEvent(Base):
    __tablename__ = "analytics_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    memoir_id: Mapped[str] = mapped_column(String(36), ForeignKey("memoirs.id", ondelete="CASCADE"), nullable=False, index=True)
    session_id: Mapped[str] = mapped_column(String(64), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    metadata_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class Memory(Base):
    __tablename__ = "memory"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    memoir_id: Mapped[str] = mapped_column(String(36), ForeignKey("memoirs.id", ondelete="CASCADE"), nullable=False, index=True)
    author_participant_id: Mapped[str] = mapped_column(String(36), nullable=False)
    prompt_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    title: Mapped[str | None] = mapped_column(Text, nullable=True)
    body_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[MemoryStatus] = mapped_column(Enum(MemoryStatus), nullable=False, default=MemoryStatus.draft)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_by_participant_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    media_links: Mapped[list[MemoryMedia]] = relationship("MemoryMedia", back_populates="memory", cascade="all, delete-orphan")


class MediaAsset(Base):
    __tablename__ = "media_asset"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    memoir_id: Mapped[str] = mapped_column(String(36), ForeignKey("memoirs.id", ondelete="CASCADE"), nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    storage_key: Mapped[str] = mapped_column(Text, nullable=False)
    caption: Mapped[str | None] = mapped_column(Text, nullable=True)
    mime_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    original_filename: Mapped[str | None] = mapped_column(Text, nullable=True)
    byte_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)


class MemoryMedia(Base):
    __tablename__ = "memory_media"
    __table_args__ = (UniqueConstraint("memory_id", "media_asset_id", name="uq_memory_media_pair"),)

    memory_id: Mapped[str] = mapped_column(String(36), ForeignKey("memory.id", ondelete="CASCADE"), primary_key=True)
    media_asset_id: Mapped[str] = mapped_column(String(36), ForeignKey("media_asset.id", ondelete="CASCADE"), primary_key=True)
    memoir_id: Mapped[str] = mapped_column(String(36), ForeignKey("memoirs.id", ondelete="CASCADE"), nullable=False, index=True)
    link_type: Mapped[MediaLinkType] = mapped_column(Enum(MediaLinkType), nullable=False, default=MediaLinkType.primary)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_by: Mapped[CreatedBy] = mapped_column(Enum(CreatedBy), nullable=False, default=CreatedBy.owner)
    confirmed_by_owner: Mapped[bool] = mapped_column(nullable=False, default=True)

    memory: Mapped[Memory] = relationship("Memory", back_populates="media_links")
    media_asset: Mapped[MediaAsset] = relationship("MediaAsset")
