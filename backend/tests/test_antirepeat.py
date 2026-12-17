"""Tests for anti-repetition mechanism and varied companion responses."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

from app.services.antirepeat import (
    calculate_difflib_ratio,
    calculate_jaccard_similarity,
    check_is_repetitive,
    compute_combined_similarity,
)
from app.services.llm import set_llm_provider


def test_jaccard_and_difflib_metrics() -> None:
    """Validate mathematical correctness of similarity metrics."""
    s1 = "I am feeling stressed about exams"
    s2 = "I am feeling stressed about exams"
    assert calculate_jaccard_similarity(s1, s2) == 1.0
    assert calculate_difflib_ratio(s1, s2) == 1.0
    assert compute_combined_similarity(s1, s2) == 1.0

    s3 = "Completely distinct phrase with other words"
    assert calculate_jaccard_similarity(s1, s3) == 0.0

    # Near duplicates trigger repetition check
    is_rep, reason = check_is_repetitive(s1, [s2], similarity_threshold=0.6)
    assert is_rep is True
    assert reason is not None


@pytest.mark.asyncio
async def test_antirepeat_ten_similar_messages(
    client: AsyncClient, registered_user: dict[str, str]
) -> None:
    """Simulate 10 consecutive similar user messages and assert no two replies are near-duplicates."""
    set_llm_provider(None)  # Use fallback template bank with anti-repetition selection

    similar_prompts = [
        "I am feeling so stressed about exams.",
        "Still stressed about my exams.",
        "Exam pressure is stressing me out.",
        "I feel worried and stressed about test scores.",
        "Stressed out again today.",
        "The exam stress is not going away.",
        "Feeling tense and stressed about studies.",
        "More stress today because of submissions.",
        "I am so stressed about my viva.",
        "Really stressed about my results.",
    ]

    session_id = None
    assistant_replies = []

    for prompt in similar_prompts:
        payload = {"content": prompt}
        if session_id:
            payload["session_id"] = session_id

        res = await client.post(
            "/api/chat/message",
            headers=registered_user["headers"],
            json=payload,
        )
        assert res.status_code == 200
        data = res.json()
        session_id = data["session_id"]
        assistant_replies.append(data["reply"])

    assert len(assistant_replies) == 10

    # Assert no two consecutive replies are identical or near-duplicates
    for i in range(len(assistant_replies)):
        for j in range(i + 1, len(assistant_replies)):
            r1 = assistant_replies[i]
            r2 = assistant_replies[j]

            # Stripped of screening addenda if any
            r1_clean = r1.split("\n\n")[0]
            r2_clean = r2.split("\n\n")[0]

            similarity = compute_combined_similarity(r1_clean, r2_clean)
            assert similarity < 0.75, (
                f"Replies {i} and {j} are near-duplicates (similarity={similarity:.2f}):\n"
                f"R1: {r1_clean}\nR2: {r2_clean}"
            )
