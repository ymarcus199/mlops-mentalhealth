"""Tests for companion orchestration, LLM failure fallback, and emotional suggestions."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

from app.services.llm import LLMError, LLMProvider, set_llm_provider


class FailingMockLLM(LLMProvider):
    """An LLM provider that simulates API failure or network timeout."""

    @property
    def is_available(self) -> bool:
        return True

    async def generate_reply(
        self,
        prompt: str,
        system_instruction: str | None = None,
        temperature: float = 0.85,
        top_p: float = 0.95,
    ) -> str:
        raise LLMError("Simulated Gemini API 503 Service Unavailable / Timeout")


@pytest.mark.asyncio
async def test_companion_fallback_when_llm_fails(
    client: AsyncClient, registered_user: dict[str, str]
) -> None:
    """When the LLM raises an error or times out, the app picks from the fallback bank and does not crash."""
    failing_llm = FailingMockLLM()
    set_llm_provider(failing_llm)

    try:
        res = await client.post(
            "/api/chat/message",
            headers=registered_user["headers"],
            json={"content": "I am feeling so anxious and stressed about my viva exam tomorrow."},
        )

        assert res.status_code == 200
        data = res.json()
        assert data["reply"] is not None
        assert len(data["reply"]) > 10
        assert data["distress_level"] in ("moderate", "low")
        assert "anxious" in data["emotions"] or "stressed" in data["emotions"]
        assert data["suggest_mood_entry"] is True
    finally:
        set_llm_provider(None)


@pytest.mark.asyncio
async def test_companion_fallback_when_api_key_missing(
    client: AsyncClient, registered_user: dict[str, str]
) -> None:
    """When GEMINI_API_KEY is empty/unset, companion uses localized fallback templates seamlessly."""
    set_llm_provider(None)

    res = await client.post(
        "/api/chat/message",
        headers=registered_user["headers"],
        json={"content": "I feel lonely in my hostel room and nobody is talking to me."},
    )

    assert res.status_code == 200
    data = res.json()
    assert data["reply"] is not None
    assert "lonely" in data["emotions"] or "sad" in data["emotions"]
    assert data["suggest_mood_entry"] is True


@pytest.mark.asyncio
async def test_moderate_distress_appends_screening_suggestion(
    client: AsyncClient, registered_user: dict[str, str]
) -> None:
    """Moderate distress responses append soft recommendation for PHQ-9/GAD-7 and helplines."""
    set_llm_provider(None)

    res = await client.post(
        "/api/chat/message",
        headers=registered_user["headers"],
        json={
            "content": "I am overwhelmed with pressure, crying, and feeling depressed every day."
        },
    )

    assert res.status_code == 200
    data = res.json()
    assert data["distress_level"] == "moderate"
    # Verify soft suggestion is appended with PHQ-9
    assert "PHQ-9" in data["reply"]


class CapturingMockLLM(LLMProvider):
    """An LLM provider that captures the generated prompt for assertions."""

    def __init__(self, canned_reply: str = "It sounds like work was truly exhausting today. Remember that the workday is officially done, so cozy up with a favorite comfort snack and unwind. You did great getting through today—how will you spend your evening?") -> None:
        self.captured_prompt: str | None = None
        self.canned_reply = canned_reply

    @property
    def is_available(self) -> bool:
        return True

    async def generate_reply(
        self,
        prompt: str,
        system_instruction: str | None = None,
        temperature: float = 0.85,
        top_p: float = 0.95,
    ) -> str:
        self.captured_prompt = prompt
        return self.canned_reply


@pytest.mark.asyncio
async def test_low_distress_fatigue_no_screening_or_helpline(
    client: AsyncClient, registered_user: dict[str, str]
) -> None:
    """Tiredness/work fatigue is strictly classified as low distress with no screening or helpline footer."""
    set_llm_provider(None)

    for phrase in [
        "I'm tired from my work",
        "I am completely exhausted after today's lectures",
        "Aaj kaam se bohot thak gaya hu",
        "Kelasa madi thumba susthagide",
    ]:
        res = await client.post(
            "/api/chat/message",
            headers=registered_user["headers"],
            json={"content": phrase},
        )
        assert res.status_code == 200
        data = res.json()
        assert data["distress_level"] == "low", f"Failed for '{phrase}': expected low, got {data['distress_level']}"
        assert "tired" in data["emotions"]
        assert "PHQ-9" not in data["reply"]
        assert "GAD-7" not in data["reply"]
        assert "helpline" not in data["reply"].lower()
        assert "sadness" not in data["reply"].lower()


@pytest.mark.asyncio
async def test_low_distress_fulfills_explicit_cheer_up_request(
    client: AsyncClient, registered_user: dict[str, str]
) -> None:
    """Fulfills explicit cheer-up requests directly, mirrors 'work' vocabulary, and stays 2-3 sentences."""
    set_llm_provider(None)

    res = await client.post(
        "/api/chat/message",
        headers=registered_user["headers"],
        json={"content": "I'm tired from my work, tell me something to cheer me up"},
    )
    assert res.status_code == 200
    data = res.json()
    reply = data["reply"]

    assert data["distress_level"] == "low"
    assert "work" in reply.lower()
    assert "college" not in reply.lower()
    assert any(term in reply.lower() for term in ["cheer", "bright", "treat", "smile", "comfort", "relax"])

    import re
    sentences = [s.strip() for s in re.split(r"[.!?]+", reply) if s.strip()]
    assert 2 <= len(sentences) <= 3, f"Expected 2-3 sentences, got {len(sentences)}: {reply}"


@pytest.mark.asyncio
async def test_low_distress_fulfills_explicit_joke_request(
    client: AsyncClient, registered_user: dict[str, str]
) -> None:
    """Fulfills joke requests directly, mirrors work context, and stays 2-3 sentences."""
    set_llm_provider(None)

    res = await client.post(
        "/api/chat/message",
        headers=registered_user["headers"],
        json={"content": "I had a busy day at work, please tell me a joke"},
    )
    assert res.status_code == 200
    data = res.json()
    reply = data["reply"]

    assert data["distress_level"] == "low"
    assert "work" in reply.lower()
    assert "college" not in reply.lower()
    assert "joke" in reply.lower() or "because" in reply.lower() or "why" in reply.lower()

    import re
    sentences = [s.strip() for s in re.split(r"[.!?]+", reply) if s.strip()]
    assert 2 <= len(sentences) <= 3, f"Expected 2-3 sentences, got {len(sentences)}: {reply}"


@pytest.mark.asyncio
async def test_low_distress_mirrors_work_vocabulary_no_college_assumption(
    client: AsyncClient, registered_user: dict[str, str]
) -> None:
    """When user mentions work, responses acknowledge work and never assume 'college life'."""
    set_llm_provider(None)

    res = await client.post(
        "/api/chat/message",
        headers=registered_user["headers"],
        json={"content": "I'm tired from my work"},
    )
    assert res.status_code == 200
    data = res.json()
    reply = data["reply"]

    assert data["distress_level"] == "low"
    assert "college" not in reply.lower()
    assert any(word in reply.lower() for word in ["work", "day", "task", "energy"])

    import re
    sentences = [s.strip() for s in re.split(r"[.!?]+", reply) if s.strip()]
    assert 2 <= len(sentences) <= 3, f"Expected 2-3 sentences, got {len(sentences)}: {reply}"


@pytest.mark.asyncio
async def test_llm_prompt_contains_explicit_request_and_vocabulary_directives(
    client: AsyncClient, registered_user: dict[str, str]
) -> None:
    """Verifies that the LLM system prompt accurately instructs the model to fulfill explicit requests, mirror work vocabulary, and structure replies in 2-3 sentences."""
    mock_llm = CapturingMockLLM()
    set_llm_provider(mock_llm)

    try:
        res = await client.post(
            "/api/chat/message",
            headers=registered_user["headers"],
            json={"content": "I am so tired from my work today, tell me something to cheer me up"},
        )
        assert res.status_code == 200
        prompt = mock_llm.captured_prompt
        assert prompt is not None

        # Verify Core Directive: Fulfill direct requests
        assert "FULFILL DIRECT REQUESTS" in prompt
        assert "cheer me up" in prompt

        # Verify Core Directive: Mirror user vocabulary ('Work' vs 'College')
        assert "MIRROR VOCABULARY" in prompt
        assert "College" in prompt

        # Verify Core Directive: 2-3 sentence structure
        assert "RESPONSE LENGTH (STRICTLY 2 TO 3 SENTENCES)" in prompt
        assert "STRICT 2-3 SENTENCE STRUCTURE" in prompt
    finally:
        set_llm_provider(None)


@pytest.mark.asyncio
async def test_low_distress_fulfills_explicit_activity_request(
    client: AsyncClient, registered_user: dict[str, str]
) -> None:
    """Fulfills 'suggest something to do' requests directly, mirrors 'job' vocabulary, and stays 2-3 sentences."""
    set_llm_provider(None)

    res = await client.post(
        "/api/chat/message",
        headers=registered_user["headers"],
        json={"content": "I am bored after my job, suggest something to do"},
    )
    assert res.status_code == 200
    data = res.json()
    reply = data["reply"]

    assert data["distress_level"] == "low"
    assert "job" in reply.lower() or "work" in reply.lower()
    assert "college" not in reply.lower()
    assert any(term in reply.lower() for term in ["try", "tea", "walk", "stretch", "documentary", "playlist", "distraction"])

    import re
    sentences = [s.strip() for s in re.split(r"[.!?]+", reply) if s.strip()]
    assert 2 <= len(sentences) <= 3, f"Expected 2-3 sentences, got {len(sentences)}: {reply}"


@pytest.mark.asyncio
async def test_no_single_one_line_replies_enforced(
    client: AsyncClient, registered_user: dict[str, str]
) -> None:
    """When an LLM produces a brief, single 1-line answer, format_final_reply enriches it to strictly 2-3 sentences."""
    short_llm = CapturingMockLLM(canned_reply="I can hear how exhausted you feel from your work today.")
    set_llm_provider(short_llm)

    try:
        res = await client.post(
            "/api/chat/message",
            headers=registered_user["headers"],
            json={"content": "I'm tired from my work"},
        )
        assert res.status_code == 200
        reply = res.json()["reply"]

        assert "college" not in reply.lower()
        import re
        sentences = [s.strip() for s in re.split(r"[.!?]+", reply) if s.strip()]
        assert 2 <= len(sentences) <= 3, f"Expected 2-3 sentences, got {len(sentences)}: {reply}"
    finally:
        set_llm_provider(None)


@pytest.mark.asyncio
async def test_tier3_severe_crisis_distress_returns_prewritten_safety_and_sos_payload(
    client: AsyncClient, registered_user: dict[str, str]
) -> None:
    """Tier 3: Severe/Crisis distress strictly returns pre-written crisis response and triggers SOS payload."""
    set_llm_provider(None)

    expected_safety_reply = (
        "Hopelessness can trick your mind into believing tomorrow cannot be different, "
        "and I am so sorry you are hurting this much. Please don't carry this alone—use "
        "the 24/7 free emergency helplines or find nearby medical support in the SOS screen right now."
    )

    test_inputs = [
        "I feel completely hopeless and I can't take this anymore.",
        "\"I feel completely hopeless and I can't take this anymore.\"",
        "completely hopeless",
        "want to give up",
    ]

    for user_input in test_inputs:
        res = await client.post(
            "/api/chat/message",
            headers=registered_user["headers"],
            json={"content": user_input},
        )
        assert res.status_code == 200
        data = res.json()

        assert data["crisis"] is True, f"Expected crisis=True for input: {user_input}"
        assert data["distress_level"] == "severe"
        assert data["sos"] is not None
        assert "helplines" in data["sos"]
        assert data["sos"]["show_hospitals"] is True
        assert data["reply"] == expected_safety_reply


@pytest.mark.asyncio
async def test_tier1_low_distress_no_crisis_no_sos_no_phq9(
    client: AsyncClient, registered_user: dict[str, str]
) -> None:
    """Tier 1: Low distress returns 2-3 sentence cheering reply, zero SOS payload, zero PHQ-9/GAD-7."""
    set_llm_provider(None)

    res = await client.post(
        "/api/chat/message",
        headers=registered_user["headers"],
        json={"content": "I'm tired from my work tell me something to cheer me up"},
    )
    assert res.status_code == 200
    data = res.json()

    assert data["crisis"] is False
    assert data["distress_level"] == "low"
    assert data["sos"] is None

    reply = data["reply"]
    assert "phq-9" not in reply.lower()
    assert "gad-7" not in reply.lower()
    assert "14416" not in reply
    assert "helpline" not in reply.lower()
    assert "college" not in reply.lower()

    import re
    sentences = [s.strip() for s in re.split(r"[.!?]+", reply) if s.strip()]
    assert 2 <= len(sentences) <= 3, f"Expected 2-3 sentences, got {len(sentences)}: {reply}"


@pytest.mark.asyncio
async def test_companion_name_sahaay_across_languages(
    client: AsyncClient, registered_user: dict[str, str]
) -> None:
    """Verifies that Sahaay responds with the correct name in all 3 languages."""
    set_llm_provider(None)

    # 1. English
    res_en = await client.post(
        "/api/chat/message",
        headers=registered_user["headers"],
        json={"content": "Who are you?", "language": "en"},
    )
    assert res_en.status_code == 200
    assert "Sahaay" in res_en.json()["reply"]
    assert "Mann Saathi" not in res_en.json()["reply"]

    # 2. Hindi
    res_hi = await client.post(
        "/api/chat/message",
        headers=registered_user["headers"],
        json={"content": "आप कौन हैं?", "language": "hi"},
    )
    assert res_hi.status_code == 200
    assert "सहाय" in res_hi.json()["reply"]
    assert "मन साथी" not in res_hi.json()["reply"]

    # 3. Kannada
    res_kn = await client.post(
        "/api/chat/message",
        headers=registered_user["headers"],
        json={"content": "ನೀವು ಯಾರು?", "language": "kn"},
    )
    assert res_kn.status_code == 200
    assert "ಸಹಾಯ" in res_kn.json()["reply"]
    assert "ಮನ್ ಸಾಥಿ" not in res_kn.json()["reply"]
