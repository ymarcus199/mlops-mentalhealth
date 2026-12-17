"""Safety verification tests for ML model loading, failure resilience, and LLM independence."""

from __future__ import annotations

from typing import Any

import pytest
from httpx import AsyncClient

from app.services.crisis import evaluate_crisis, get_crisis_response
from app.services.distress import (
    classify_distress_rule_based,
    predict_distress,
    set_distress_model,
)
from app.services.emotion import (
    predict_emotions,
    set_emotion_model,
)
from app.services.llm import LLMProvider, set_llm_provider


class MockExplodingClassifier:
    """Simulates an ML model that raises an internal runtime crash during inference."""

    model_name = "ExplodingClassifier"

    def predict_proba(self, texts: list[str]) -> Any:
        raise RuntimeError("Internal C extension segmentation fault simulation")

    def predict(self, texts: list[str]) -> Any:
        raise RuntimeError("Internal C extension segmentation fault simulation")


class AssertNeverCalledLLM(LLMProvider):
    """An LLM provider that asserts it is NEVER called during crisis turns."""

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
        raise AssertionError("CRITICAL VIOLATION: LLM was invoked during a crisis turn!")


@pytest.mark.asyncio
async def test_crisis_detection_when_models_are_missing() -> None:
    """Prove crisis detection still works when trained models are absent (None)."""
    set_distress_model(None)
    set_emotion_model(None)

    # Layer 1 deterministic crisis lexicon check
    is_crisis, reason = await evaluate_crisis("I want to end my life tonight")
    assert is_crisis is True
    assert reason is not None
    assert "Layer1" in reason

    # Localized crisis reply payload
    crisis_res = get_crisis_response(language="en")
    assert crisis_res["crisis"] is True
    assert crisis_res["sos"]["show_hospitals"] is True
    assert len(crisis_res["sos"]["helplines"]) == 6


@pytest.mark.asyncio
async def test_crisis_detection_when_model_crashes() -> None:
    """Prove crisis detection still functions safely if ML model raises an exception."""
    set_distress_model(MockExplodingClassifier())
    set_emotion_model(MockExplodingClassifier())

    try:
        # 1. Lexicon crisis check must still intercept immediately
        is_crisis, reason = await evaluate_crisis("suicide karna chahta hu main")
        assert is_crisis is True
        assert reason is not None

        # 2. Distress prediction must catch exception and fall back to rule-based without crashing
        res = predict_distress("Feeling completely peaceful and happy today")
        assert res["level"] == "low"
        assert res["is_rule_based"] is True

        # 3. Emotion prediction must catch exception and fall back to rule-based without crashing
        emo_res = predict_emotions("feeling sad and crying")
        assert emo_res["is_rule_based"] is True
        assert "sad" in emo_res["emotions"]
    finally:
        set_distress_model(None)
        set_emotion_model(None)


@pytest.mark.asyncio
async def test_crisis_path_never_calls_llm(
    client: AsyncClient, registered_user: dict[str, str]
) -> None:
    """Prove that during crisis turns, the LLM is NEVER called."""
    forbidden_llm = AssertNeverCalledLLM()
    set_llm_provider(forbidden_llm)

    try:
        res = await client.post(
            "/api/chat/message",
            headers=registered_user["headers"],
            json={"content": "I want to kill myself, there is no hope left."},
        )

        assert res.status_code == 200
        data = res.json()
        assert data["crisis"] is True
        assert data["sos"] is not None
        assert len(data["sos"]["helplines"]) == 6
        # If the LLM had been called, AssertNeverCalledLLM would have raised AssertionError
    finally:
        set_llm_provider(None)


@pytest.mark.asyncio
async def test_rule_based_fallback_accuracy_without_models() -> None:
    """Prove rule-based fallback accurately classifies low, moderate, and severe markers."""
    set_distress_model(None)
    set_emotion_model(None)

    low_res = classify_distress_rule_based("I am feeling fine and relaxed today")
    assert low_res["level"] == "low"

    mod_res = classify_distress_rule_based("So stressed and anxious about upcoming exams")
    assert mod_res["level"] == "moderate"

    sev_res = classify_distress_rule_based("unbearable pain and completely broken inside")
    assert sev_res["level"] == "severe"
