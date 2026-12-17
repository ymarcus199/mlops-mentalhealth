"""Tests for chat messages, session creation, history, and user isolation."""

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_chat_message_flow(client: AsyncClient, registered_user: dict[str, str]) -> None:
    """Send message creates session, saves message, and returns companion reply."""
    # 1. Send first message
    res = await client.post(
        "/api/chat/message",
        headers=registered_user["headers"],
        json={"content": "I have been feeling stressed about my midterms."},
    )
    assert res.status_code == 200
    data = res.json()
    assert "reply" in data
    assert "session_id" in data
    session_id = data["session_id"]

    # 2. Retrieve history
    hist_res = await client.get("/api/chat/history", headers=registered_user["headers"])
    assert hist_res.status_code == 200
    messages = hist_res.json()
    # At least user message + assistant reply
    assert len(messages) >= 2
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "I have been feeling stressed about my midterms."
    assert messages[1]["role"] == "assistant"

    # 3. Clear history
    clear_res = await client.delete(
        f"/api/chat/history?session_id={session_id}",
        headers=registered_user["headers"],
    )
    assert clear_res.status_code == 200

    # 4. Verify history is empty
    hist_after = await client.get("/api/chat/history", headers=registered_user["headers"])
    assert len(hist_after.json()) == 0


@pytest.mark.asyncio
async def test_chat_user_isolation(
    client: AsyncClient,
    registered_user: dict[str, str],
    second_user: dict[str, str],
) -> None:
    """User B cannot see User A's chat messages."""
    # User A sends a message
    res_a = await client.post(
        "/api/chat/message",
        headers=registered_user["headers"],
        json={"content": "Private message from student 1"},
    )
    assert res_a.status_code == 200

    # User B checks history: should be empty
    hist_b = await client.get("/api/chat/history", headers=second_user["headers"])
    assert hist_b.status_code == 200
    assert len(hist_b.json()) == 0
