"""Tests for authentication routes: register, login, and guest creation."""

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_success(client: AsyncClient) -> None:
    """Test successful user registration."""
    res = await client.post(
        "/api/auth/register",
        json={"email": "newstudent@univ.edu", "password": "SecurePassword1!", "language": "en"},
    )
    assert res.status_code == 201
    data = res.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["is_guest"] is False
    assert "user_id" in data


@pytest.mark.asyncio
async def test_register_duplicate_email(
    client: AsyncClient, registered_user: dict[str, str]
) -> None:
    """Test duplicate registration fails with 400 Bad Request."""
    res = await client.post(
        "/api/auth/register",
        json={
            "email": registered_user["email"],
            "password": "AnotherPassword123!",
            "language": "en",
        },
    )
    assert res.status_code == 400
    assert "already exists" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_register_validation_errors(client: AsyncClient) -> None:
    """Test registration input validation (short password, invalid email)."""
    # Short password (< 8 chars)
    res = await client.post(
        "/api/auth/register",
        json={"email": "valid@email.com", "password": "short", "language": "en"},
    )
    assert res.status_code == 422

    # Invalid email
    res2 = await client.post(
        "/api/auth/register",
        json={"email": "notanemail", "password": "ValidPassword123!", "language": "en"},
    )
    assert res2.status_code == 422


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient, registered_user: dict[str, str]) -> None:
    """Test login with correct credentials."""
    res = await client.post(
        "/api/auth/login",
        json={"email": registered_user["email"], "password": "Password123!"},
    )
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert data["user_id"] == registered_user["user_id"]


@pytest.mark.asyncio
async def test_login_bad_password(client: AsyncClient, registered_user: dict[str, str]) -> None:
    """Test login with incorrect password returns 401."""
    res = await client.post(
        "/api/auth/login",
        json={"email": registered_user["email"], "password": "WrongPassword!"},
    )
    assert res.status_code == 401
    assert "invalid" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_login_nonexistent_user(client: AsyncClient) -> None:
    """Test login with unknown email returns 401."""
    res = await client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": "Password123!"},
    )
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_guest_account_creation_and_access(client: AsyncClient) -> None:
    """Test anonymous guest creation and authenticate calls with guest token."""
    res = await client.post("/api/auth/guest", json={"language": "kn"})
    assert res.status_code == 201
    data = res.json()
    assert data["is_guest"] is True
    assert "access_token" in data
    assert "user_id" in data

    token = data["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Verify guest token works for /me
    me_res = await client.get("/api/me", headers=headers)
    assert me_res.status_code == 200
    me_data = me_res.json()
    assert me_data["is_guest"] is True
    assert me_data["language"] == "kn"

    # Verify guest can log mood
    mood_res = await client.post(
        "/api/mood", headers=headers, json={"score": 4, "emotion_tags": ["calm"]}
    )
    assert mood_res.status_code == 201
