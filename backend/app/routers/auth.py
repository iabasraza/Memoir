from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import uuid
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from ..auth import OwnerContext, get_current_owner
from ..database import get_db
from ..models import AnalyticsEvent, Contributor, Memoir, Profile
from ..schemas import (
    DemoSessionResponse,
    MemoirDetailResponse,
    RowsWrittenItem,
    SigninRequest,
    SigninResponse,
    SignupRequest,
    SignupResponse,
)

router = APIRouter(tags=["auth", "memoirs"])

DEMO_OWNER_ID = "00000000-0000-4000-8000-000000000001"
DEMO_MEMOIR_ID = "00000000-0000-4000-8000-000000000002"
DEMO_EMAIL = "demo@memoir.com"
DEMO_PASSWORD = "password123"


def hash_password(password: str, salt: str | None = None) -> str:
    salt_hex = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 100_000).hex()
    return f"pbkdf2_sha256${salt_hex}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, salt_hex, expected = stored_hash.split("$", 2)
        if scheme != "pbkdf2_sha256":
            return False
    except ValueError:
        return False
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 100_000).hex()
    return hmac.compare_digest(actual, expected)


def _available_slug(db: Session, base_slug: str) -> str:
    base = (base_slug or "memoir").strip() or "memoir"
    existing = db.execute(select(Memoir.id).where(Memoir.share_slug == base)).scalar_one_or_none()
    if existing is None:
        return base

    for suffix in range(2, 1000):
        candidate = f"{base}-{suffix}"
        if db.execute(select(Memoir.id).where(Memoir.share_slug == candidate)).scalar_one_or_none() is None:
            return candidate
    return f"{base}-{uuid.uuid4().hex[:8]}"


def ensure_demo_seed(db: Session) -> None:
    existing_profile = db.execute(select(Profile).where(Profile.email == DEMO_EMAIL)).scalar_one_or_none()
    if existing_profile is None:
        existing_profile = Profile(
            id=DEMO_OWNER_ID,
            email=DEMO_EMAIL,
            password_hash=hash_password(DEMO_PASSWORD),
            display_name="Sarah",
        )
        db.add(existing_profile)
        db.flush()

    existing_memoir = db.execute(select(Memoir).where(Memoir.id == DEMO_MEMOIR_ID)).scalar_one_or_none()
    if existing_memoir is None:
        db.add(
            Memoir(
                id=DEMO_MEMOIR_ID,
                owner_id=existing_profile.id,
                subject_name="Nadia",
                subject_birth_date="1947-01-01",
                subject_death_date="2024-01-01",
                short_description="She gave everyone a second chance and made the world warmer.",
                share_slug=_available_slug(db, "nadia"),
                invitation_token_hash=hashlib.sha256(b"demo-nadia-invite").hexdigest(),
                status="collecting",
                access_mode="invited_only",
                comment_permission="invited_only",
            )
        )
    db.commit()


@router.post("/auth/signup", response_model=SignupResponse, status_code=status.HTTP_201_CREATED)
def signup_owner(payload: SignupRequest, db: Session = Depends(get_db)) -> SignupResponse:
    email = payload.email.strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="That email address does not look right.")
    if len(payload.password) < 8:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Passwords need at least 8 characters.")

    existing = db.execute(select(Profile).where(Profile.email == email)).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account already uses that email. Sign in instead.",
        )

    owner_id = str(uuid.uuid4())
    memoir_id = str(uuid.uuid4())
    share_slug = _available_slug(db, payload.share_slug)

    profile = Profile(
        id=owner_id,
        email=email,
        password_hash=hash_password(payload.password),
        display_name=payload.display_name.strip() or email.split("@")[0],
    )
    memoir = Memoir(
        id=memoir_id,
        owner_id=owner_id,
        subject_name=payload.subject_name.strip(),
        subject_birth_date=payload.subject_birth_date,
        subject_death_date=payload.subject_death_date,
        short_description=payload.short_description,
        share_slug=share_slug,
        invitation_token_hash=payload.invitation_token_hash,
        status=payload.status,
        access_mode=payload.access_mode,
        comment_permission=payload.comment_permission,
    )
    contributor = Contributor(
        memoir_id=memoir_id,
        display_name=profile.display_name,
        email=email,
        relationship_to_subject=payload.relationship_to_subject,
        consented_at=payload.consented_at,
    )
    analytics = AnalyticsEvent(
        memoir_id=memoir_id,
        session_id=payload.session_id or str(uuid.uuid4()),
        event_type="memoir_created",
        metadata_json=json.dumps(payload.analytics_metadata or {}),
    )

    db.add_all([profile, memoir, contributor, analytics])
    db.commit()

    return SignupResponse(
        owner_id=UUID(owner_id),
        memoir_id=UUID(memoir_id),
        share_slug=share_slug,
        invitation_token=payload.invitation_token,
        rows_written=[
            RowsWrittenItem(table="profiles", count=1),
            RowsWrittenItem(table="memoirs", count=1),
            RowsWrittenItem(table="contributors", count=1),
            RowsWrittenItem(table="analytics_events", count=1),
        ],
    )


@router.post("/auth/signin", response_model=SigninResponse)
def signin_owner(payload: SigninRequest, db: Session = Depends(get_db)) -> SigninResponse:
    email = payload.email.strip().lower()
    profile = db.execute(select(Profile).where(Profile.email == email)).scalar_one_or_none()
    if profile is None or not verify_password(payload.password, profile.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="We could not match that email and password.",
        )

    memoir = db.execute(
        select(Memoir).where(Memoir.owner_id == profile.id).order_by(Memoir.created_at.desc())
    ).scalars().first()

    return SigninResponse(
        owner_id=UUID(profile.id),
        memoir_id=UUID(memoir.id) if memoir else None,
        display_name=profile.display_name,
        email=profile.email,
    )


@router.get("/auth/demo", response_model=DemoSessionResponse)
def get_demo_session(db: Session = Depends(get_db)) -> DemoSessionResponse:
    ensure_demo_seed(db)
    return DemoSessionResponse(
        owner_id=UUID(DEMO_OWNER_ID),
        memoir_id=UUID(DEMO_MEMOIR_ID),
        email=DEMO_EMAIL,
    )


@router.get("/memoirs/{memoir_id}", response_model=MemoirDetailResponse)
def get_memoir(
    memoir_id: UUID,
    db: Session = Depends(get_db),
    owner: OwnerContext = Depends(get_current_owner),
) -> MemoirDetailResponse:
    memoir = db.execute(
        select(Memoir).where(
            and_(
                Memoir.id == str(memoir_id),
                Memoir.owner_id == str(owner.owner_id),
            )
        )
    ).scalar_one_or_none()

    if memoir is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Memoir not found")

    return MemoirDetailResponse(
        id=UUID(memoir.id),
        owner_id=UUID(memoir.owner_id),
        subject_name=memoir.subject_name,
        subject_birth_date=memoir.subject_birth_date,
        subject_death_date=memoir.subject_death_date,
        short_description=memoir.short_description,
        share_slug=memoir.share_slug,
        status=memoir.status,
        access_mode=memoir.access_mode,
        comment_permission=memoir.comment_permission,
    )
