"""PHQ-9 and GAD-7 screening scoring logic."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, cast

_DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Severity bands per SPEC section 6
PHQ9_BANDS: list[tuple[int, int, str]] = [
    (0, 4, "minimal"),
    (5, 9, "mild"),
    (10, 14, "moderate"),
    (15, 19, "moderately severe"),
    (20, 27, "severe"),
]

GAD7_BANDS: list[tuple[int, int, str]] = [
    (0, 4, "minimal"),
    (5, 9, "mild"),
    (10, 14, "moderate"),
    (15, 21, "severe"),
]

# Neutral interpretations per severity (SPEC: never "you have depression")
PHQ9_INTERPRETATIONS: dict[str, str] = {
    "minimal": "Your responses suggest minimal depressive symptoms. Continue taking care of yourself.",
    "mild": "Your responses suggest mild depressive symptoms. Consider exploring self-care resources.",
    "moderate": "Your responses suggest moderate depressive symptoms. Speaking with a counsellor could be helpful.",
    "moderately severe": "Your responses suggest moderately severe depressive symptoms. We recommend reaching out to a mental health professional.",
    "severe": "Your responses suggest severe depressive symptoms. Please consider contacting a helpline or healthcare professional.",
}

GAD7_INTERPRETATIONS: dict[str, str] = {
    "minimal": "Your responses suggest minimal anxiety symptoms. Keep up your healthy routines.",
    "mild": "Your responses suggest mild anxiety symptoms. Relaxation exercises may help relieve stress.",
    "moderate": "Your responses suggest moderate anxiety symptoms. Talking with a campus counsellor could be beneficial.",
    "severe": "Your responses suggest severe anxiety symptoms. We encourage you to seek guidance from a mental health professional.",
}

NEXT_STEPS: dict[str, list[str]] = {
    "minimal": [
        "Continue your current self-care routines.",
        "Check out our resources section for mindfulness and stress management tips.",
    ],
    "mild": [
        "Try the breathing and grounding exercises in Resources.",
        "Ensure you are getting regular sleep and physical activity.",
        "Consider retaking this check-in in 2 weeks to observe any changes.",
    ],
    "moderate": [
        "Reach out to a trusted mentor, friend, or campus counsellor.",
        "Browse the confidential, free 24/7 helplines in our Helplines tab.",
        "Incorporate daily relaxation exercises into your routine.",
    ],
    "moderately severe": [
        "We strongly encourage you to consult a healthcare or mental health professional.",
        "Free and confidential telephone support is available anytime through Tele-MANAS (14416) or KIRAN (1800-599-0019).",
        "Reach out to a close friend, family member, or counsellor for support.",
    ],
    "severe": [
        "Please connect with a doctor or mental health professional as soon as possible.",
        "Free, confidential, 24/7 help is immediately available: call Tele-MANAS at 14416 or KIRAN at 1800-599-0019.",
        "If you are feeling unsafe or in acute distress, please reach out to emergency services at 112.",
    ],
}


def get_severity_label(screening_type: str, total: int) -> str:
    """Return the severity label for a given total score."""
    bands = PHQ9_BANDS if screening_type.lower() == "phq9" else GAD7_BANDS
    for low, high, label in bands:
        if low <= total <= high:
            return label
    return bands[-1][2]


def get_interpretation(screening_type: str, severity: str) -> str:
    """Return a neutral explanation for the score."""
    interps = PHQ9_INTERPRETATIONS if screening_type.lower() == "phq9" else GAD7_INTERPRETATIONS
    return interps.get(severity, "Thank you for completing this self-assessment.")


def get_next_steps(severity: str) -> list[str]:
    """Return recommended next steps for the severity level."""
    return NEXT_STEPS.get(severity, NEXT_STEPS["minimal"])


def score_screening(screening_type: str, answers: list[int]) -> dict:
    """Score a screening submission and return the evaluated result."""
    stype = screening_type.lower()
    if stype not in ("phq9", "gad7"):
        raise ValueError(f"Unknown screening type: {screening_type}")

    expected_count = 9 if stype == "phq9" else 7
    if len(answers) != expected_count:
        raise ValueError(
            f"{stype.upper()} requires exactly {expected_count} answers, got {len(answers)}."
        )

    for idx, a in enumerate(answers):
        if not (0 <= a <= 3):
            raise ValueError(f"Answer at index {idx} must be between 0 and 3, got {a}.")

    total = sum(answers)
    severity = get_severity_label(stype, total)
    interpretation = get_interpretation(stype, severity)
    next_steps = get_next_steps(severity)

    # PHQ-9 item 9 flag: thoughts of self-harm
    item9_flag = False
    if stype == "phq9":
        item9_flag = answers[8] > 0

    return {
        "type": stype,
        "answers": answers,
        "total": total,
        "severity_label": severity,
        "item9_flag": item9_flag,
        "interpretation": interpretation,
        "next_steps": next_steps,
    }


def load_questionnaire(screening_type: str, lang: str = "en") -> dict | None:
    """Load a screening questionnaire from JSON data files."""
    stype = screening_type.lower()
    filename = f"screening_{stype}_{lang}.json"
    filepath = _DATA_DIR / filename
    if not filepath.exists():
        # Fall back to english if language file doesn't exist
        fallback_path = _DATA_DIR / f"screening_{stype}_en.json"
        if not fallback_path.exists():
            return None
        filepath = fallback_path

    try:
        with open(filepath, encoding="utf-8") as f:
            data = json.load(f)
            return cast(dict[Any, Any], data) if isinstance(data, dict) else None
    except Exception:
        return None
