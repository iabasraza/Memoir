from __future__ import annotations

import hashlib
from pathlib import Path

from conftest import owner_headers


def test_signup_signin_get_memoir_and_media_upload(client, tmp_path: Path, monkeypatch):
    monkeypatch.setenv("MEMOIR_UPLOAD_DIR", str(tmp_path / "uploads"))

    signup_payload = {
        "email": "abbas@example.com",
        "password": "securepassword123",
        "display_name": "Abbas",
        "subject_name": "Ammi Jaan",
        "subject_birth_date": "1948-01-01",
        "subject_death_date": "2023-01-01",
        "short_description": "Stories and spice.",
        "share_slug": "ammi-jaan",
        "invitation_token_hash": hashlib.sha256(b"raw-token").hexdigest(),
        "invitation_token": "raw-token",
        "status": "collecting",
        "access_mode": "invited_only",
        "comment_permission": "invited_only",
        "relationship_to_subject": "child",
    }

    res = client.post("/auth/signup", json=signup_payload)
    assert res.status_code == 201
    created = res.json()
    owner_id = created["owner_id"]
    memoir_id = created["memoir_id"]
    assert created["share_slug"] == "ammi-jaan"
    assert len(created["rows_written"]) == 4

    # Duplicate email returns 409
    dup = client.post("/auth/signup", json=signup_payload)
    assert dup.status_code == 409

    # Wrong password returns 401
    bad_signin = client.post(
        "/auth/signin",
        json={"email": "abbas@example.com", "password": "wrongpassword"},
    )
    assert bad_signin.status_code == 401

    # Valid sign-in returns owner and memoir
    signin = client.post(
        "/auth/signin",
        json={"email": "abbas@example.com", "password": "securepassword123"},
    )
    assert signin.status_code == 200
    assert signin.json()["owner_id"] == owner_id
    assert signin.json()["memoir_id"] == memoir_id

    # Fetch owned memoir details
    memoir_res = client.get(f"/memoirs/{memoir_id}", headers=owner_headers(owner_id))
    assert memoir_res.status_code == 200
    assert memoir_res.json()["subject_name"] == "Ammi Jaan"

    # Presign -> upload -> complete -> attach -> download photo
    presign = client.post(
        f"/memoirs/{memoir_id}/media/presign",
        json={
            "kind": "photo",
            "filename": "porch.png",
            "mime_type": "image/png",
            "byte_size": 8,
            "caption": "Porch photo",
        },
        headers=owner_headers(owner_id),
    )
    assert presign.status_code == 201
    presign_data = presign.json()
    asset_id = presign_data["media_asset_id"]

    upload = client.put(
        f"/storage/upload/{asset_id}",
        content=b"\x89PNG\r\n\x1a\n",
        headers={"Content-Type": "image/png"},
    )
    assert upload.status_code == 200
    assert upload.json()["ok"] is True

    complete = client.post(
        f"/memoirs/{memoir_id}/media/complete",
        json={"media_asset_id": asset_id, "caption": "Summer porch"},
        headers=owner_headers(owner_id),
    )
    assert complete.status_code == 200
    assert complete.json()["caption"] == "Summer porch"

    download = client.get(f"/storage/files/{asset_id}")
    assert download.status_code == 200
    assert download.content == b"\x89PNG\r\n\x1a\n"
    assert download.headers["content-type"].startswith("image/png")
