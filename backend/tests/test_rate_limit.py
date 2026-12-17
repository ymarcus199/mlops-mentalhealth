"""Tests verifying rate limiting functionality."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_auth_rate_limiting(client: AsyncClient) -> None:
    """Trigger auth rate limit by exceeding configured attempts."""
    try:
        app.state.limiter.enabled = True
        # Configured rate limit for auth is 10/minute
        statuses = []
        for i in range(15):
            res = await client.post(
                "/api/auth/login",
                json={"email": f"rate_limit_test_{i}@example.com", "password": "WrongPassword!"},
            )
            statuses.append(res.status_code)

        # At least one request beyond the limit should be 429 Too Many Requests
        assert 429 in statuses, f"Expected 429 in response statuses, got: {statuses}"
    finally:
        app.state.limiter.enabled = False
