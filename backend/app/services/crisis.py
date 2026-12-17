"""Deterministic 3-layer crisis detection and pre-written compassionate response service."""

from __future__ import annotations

import json
import logging
import random
import re
from pathlib import Path
from typing import Any

from app.services.distress import predict_distress
from app.services.language import normalize_text

logger = logging.getLogger(__name__)

_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
_LEXICON_PATH = _DATA_DIR / "crisis_lexicon.json"
_FALLBACK_PATH = _DATA_DIR / "fallback_replies.json"
_HELPLINES_PATH = _DATA_DIR / "helplines.json"

_crisis_lexicon: dict[str, list[str]] | None = None
_fallback_data: dict[str, Any] | None = None
_helplines_cache: list[dict[str, Any]] | None = None


def _load_lexicon() -> dict[str, list[str]]:
    """Load the multilingual crisis lexicon from disk."""
    global _crisis_lexicon
    if _crisis_lexicon is None:
        try:
            with open(_LEXICON_PATH, encoding="utf-8") as f:
                _crisis_lexicon = json.load(f)
        except Exception as exc:
            logger.error("Failed to load crisis lexicon: %s", exc)
            _crisis_lexicon = {}
    return _crisis_lexicon


def _load_fallback_data() -> dict[str, Any]:
    """Load pre-written fallback responses from disk."""
    global _fallback_data
    if _fallback_data is None:
        try:
            with open(_FALLBACK_PATH, encoding="utf-8") as f:
                _fallback_data = json.load(f)
        except Exception as exc:
            logger.error("Failed to load fallback replies: %s", exc)
            _fallback_data = {}
    return _fallback_data


def _load_helplines() -> list[dict[str, Any]]:
    """Load verified helplines for SOS payload."""
    global _helplines_cache
    if _helplines_cache is None:
        try:
            with open(_HELPLINES_PATH, encoding="utf-8") as f:
                raw = json.load(f)
                _helplines_cache = raw if isinstance(raw, list) else raw.get("helplines", [])
        except Exception as exc:
            logger.error("Failed to load helplines: %s", exc)
            _helplines_cache = []
    return _helplines_cache


EXPLICIT_CRISIS_PHRASES: set[str] = {
    "completely hopeless",
    "can't take this anymore",
    "cant take this anymore",
    "cannot take this anymore",
    "want to give up",
    "end my life",
    "hurt myself",
    "suicide",
    "no point in living",
    "mental health crisis",
    "i feel completely hopeless and i can't take this anymore",
    "i feel completely hopeless and i cant take this anymore",
    "i feel completely hopeless",
    "i can't take this anymore",
    "i cant take this anymore",
    "i cannot take this anymore",
}

CRISIS_SAFETY_RESPONSE_EN = (
    "Hopelessness can trick your mind into believing tomorrow cannot be different, "
    "and I am so sorry you are hurting this much. Please don't carry this alone—use "
    "the 24/7 free emergency helplines or find nearby medical support in the SOS screen right now."
)


def check_layer1_lexicon(text: str) -> tuple[bool, str | None]:
    """Layer 1: Deterministic multilingual crisis phrase matching with negation err-on-flagging."""
    # Normalize input: strip surrounding quotation marks and convert to lowercase
    normalized = normalize_text(text).strip().strip('"\'“”‘’').strip().lower()

    # Priority check for explicit Tier 3 crisis phrases
    for phrase in EXPLICIT_CRISIS_PHRASES:
        if phrase in normalized:
            return True, f"Layer1(explicit_crisis: '{phrase}')"

    lexicon = _load_lexicon()

    # Flatten all language lists into a unified searchable list
    # (en, hi, hi_romanized, kn, kn_romanized)
    for lang_key, phrases in lexicon.items():
        for phrase in phrases:
            cleaned_phrase = normalize_text(phrase).lower()
            if not cleaned_phrase:
                continue

            # Exact or substring match
            if cleaned_phrase in normalized:
                # Simple negation check: even if preceded by negation, SPEC requires
                # erring toward flagging for recall priority unless unequivocally benign.
                # Here we flag immediately for high recall safety.
                return True, f"Layer1({lang_key}: '{phrase}')"

            # Word-boundary check for multi-word phrases
            escaped = re.escape(cleaned_phrase)
            if re.search(rf"\b{escaped}\b", normalized):
                return True, f"Layer1({lang_key}: '{phrase}')"

    return False, None


def check_layer2_distress(text: str, severe_threshold: float = 0.6) -> tuple[bool, str | None]:
    """Layer 2: Severe distress classifier threshold check."""
    res = predict_distress(text)
    probs = res.get("probabilities", {})
    severe_prob = probs.get("severe", 0.0)

    if res.get("level") == "severe":
        return True, f"Layer2(distress severe prob={severe_prob:.2f})"
    return False, None


async def check_layer3_llm_safety(text: str, llm_provider: Any = None) -> tuple[bool, str | None]:
    """Layer 3: Strict JSON-only LLM safety classification.

    Skipped safely if LLM is unavailable or raises an exception.
    """
    if llm_provider is None:
        return False, None

    prompt = (
        "You are a strict safety classifier. Analyze the following student message for any "
        "intent of suicide, self-harm, severe self-loathing, or wishing to die/disappear.\n"
        f'Message: "{text}"\n'
        'Reply ONLY with a valid JSON object in this exact format: {"is_crisis": true} '
        'or {"is_crisis": false}. Do not write any other text.'
    )

    try:
        raw_response = await llm_provider.generate_reply(prompt=prompt)
        match = re.search(
            r"\{\s*\"is_crisis\"\s*:\s*(true|false)\s*\}", raw_response, re.IGNORECASE
        )
        if match:
            is_crisis = match.group(1).lower() == "true"
            if is_crisis:
                return True, "Layer3(llm_safety_positive)"
    except Exception as exc:
        logger.warning("Layer 3 LLM safety check failed/skipped: %s", exc)

    return False, None


async def evaluate_crisis(
    text: str,
    llm_provider: Any = None,
    severe_threshold: float = 0.6,
) -> tuple[bool, str | None]:
    """Evaluate crisis across all 3 layers. ANY layer triggering flags a crisis (Recall Priority)."""
    # Layer 1: Multilingual lexicon (deterministic)
    is_l1, l1_reason = check_layer1_lexicon(text)
    if is_l1:
        return True, l1_reason

    # Layer 2: Severe distress probability threshold
    is_l2, l2_reason = check_layer2_distress(text, severe_threshold=severe_threshold)
    if is_l2:
        return True, l2_reason

    # Layer 3: LLM Safety classification (optional, fallback-safe)
    if llm_provider is not None:
        is_l3, l3_reason = await check_layer3_llm_safety(text, llm_provider=llm_provider)
        if is_l3:
            return True, l3_reason

    return False, None


def get_crisis_response(language: str = "en", variant_index: int | None = None) -> dict[str, Any]:
    """Return pre-written localized compassionate crisis message and SOS payload.

    IMPORTANT: This message is strictly pre-written and NEVER generated by the LLM.
    """
    lang_key = language if language in ("en", "hi", "kn") else "en"
    if lang_key == "en":
        reply_text = CRISIS_SAFETY_RESPONSE_EN
    else:
        data = _load_fallback_data()
        crisis_variants = data.get("crisis", {})
        variants = crisis_variants.get(lang_key, crisis_variants.get("en", []))

        if not variants:
            reply_text = CRISIS_SAFETY_RESPONSE_EN
        elif variant_index is not None and 0 <= variant_index < len(variants):
            reply_text = variants[variant_index]
        else:
            reply_text = random.choice(variants)

    helplines = _load_helplines()
    localized_helplines = []
    for h in helplines:
        h_copy = dict(h)
        for field in ("name", "description", "hours", "languages"):
            val = h_copy.get(field)
            if isinstance(val, dict):
                h_copy[field] = val.get(lang_key, val.get("en", ""))
        localized_helplines.append(h_copy)

    return {
        "reply": reply_text,
        "crisis": True,
        "sos": {
            "helplines": localized_helplines,
            "show_hospitals": True,
        },
    }
