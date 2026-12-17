"""Multi-label emotion classification service with rule-based fallback."""

from __future__ import annotations

import logging
import os
import re
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.services.language import normalize_text

logger = logging.getLogger(__name__)

_MODEL_PATH = (
    Path(__file__).resolve().parent.parent.parent / "ml" / "models" / "emotion_model.joblib"
)
_trained_emotion_model: Any | None = None
_emotion_model_checked: bool = False
_model_status: str = "rule-based"  # "loading" | "trained" | "rule-based"
_model_name: str | None = None
_model_timestamp: str | None = None
_load_lock = threading.Lock()

ALL_EMOTIONS = [
    "sad",
    "anxious",
    "stressed",
    "lonely",
    "angry",
    "hopeless",
    "tired",
    "happy/calm",
]

# Keywords mapping for each emotion across English, Hindi, and Kannada
EMOTION_KEYWORDS: dict[str, set[str]] = {
    "sad": {
        "sad",
        "crying",
        "tears",
        "unhappy",
        "heartbroken",
        "grief",
        "depressed",
        "उदास",
        "रो",
        "दुख",
        "दुखी",
        "दर्द",
        "udaas",
        "rona",
        "dukh",
        "dukhi",
        "ಬೇಸರ",
        "ದುಃಖ",
        "ಅಳು",
        "besara",
        "dukha",
    },
    "anxious": {
        "anxious",
        "anxiety",
        "worried",
        "worry",
        "nervous",
        "panic",
        "scared",
        "fear",
        "afraid",
        "चिंता",
        "घबराहट",
        "डर",
        "बेचैन",
        "chinta",
        "ghabrahat",
        "darr",
        "bechain",
        "ಆತಂಕ",
        "ಭಯ",
        "ಹೆದರಿಕೆ",
        "aathanka",
        "bhaya",
    },
    "stressed": {
        "stressed",
        "stress",
        "pressure",
        "overwhelmed",
        "exam",
        "deadline",
        "workload",
        "failing",
        "तनाव",
        "दबाव",
        "परेशान",
        "परीक्षा",
        "tanav",
        "pareshan",
        "pariksha",
        "ಒತ್ತಡ",
        "ಪರೀಕ್ಷೆ",
        "othada",
    },
    "lonely": {
        "lonely",
        "alone",
        "isolated",
        "abandoned",
        "nobody",
        "no friends",
        "left out",
        "अकेला",
        "अकेली",
        "अकेलापन",
        "कोई नहीं",
        "akela",
        "akeli",
        "akelapan",
        "koi nahi",
        "ಒಂಟಿ",
        "ಒಂಟಿತನ",
        "ಯಾರೂ ಇಲ್ಲ",
        "onti",
        "ontithana",
    },
    "angry": {
        "angry",
        "furious",
        "mad",
        "irritated",
        "frustrated",
        "annoyed",
        "rage",
        "hate",
        "गुस्सा",
        "नाराज",
        "क्रोध",
        "चिढ़",
        "gussa",
        "naraz",
        "krodh",
        "ಕೋಪ",
        "ಸಿಟ್ಟು",
        "ಅಸಮಾಧಾನ",
        "kopa",
        "sittu",
    },
    "hopeless": {
        "hopeless",
        "give up",
        "giving up",
        "useless",
        "worthless",
        "no future",
        "stuck",
        "निराश",
        "नाउम्मीद",
        "कोई उम्मीद नहीं",
        "व्यर्थ",
        "nirash",
        "naumeed",
        "vyarth",
        "ನಿರಾಶೆ",
        "ಭರವಸೆ ಇಲ್ಲ",
        "ಪ್ರಯೋಜನವಿಲ್ಲ",
        "nirashe",
    },
    "tired": {
        "tired",
        "exhausted",
        "sleepy",
        "fatigue",
        "fatigued",
        "drained",
        "burnout",
        "no energy",
        "work",
        "job",
        "jobs",
        "bored",
        "bore",
        "boredom",
        "busy",
        "long day",
        "weary",
        "worn out",
        "hard day",
        "exhausting",
        "थका",
        "थकी",
        "थकान",
        "नींद",
        "कमजोरी",
        "काम",
        "व्यस्त",
        "thaka",
        "thaki",
        "thakan",
        "neend",
        "kaam",
        "ಸುಸ್ತು",
        "ಆಯಾಸ",
        "ನಿದ್ದೆ",
        "ಕೆಲಸ",
        "susthu",
        "aayasa",
        "nidde",
        "kelasa",
    },
    "happy/calm": {
        "happy",
        "calm",
        "peaceful",
        "relaxed",
        "good",
        "great",
        "joy",
        "smiling",
        "content",
        "खुश",
        "शांत",
        "प्रसन्न",
        "सुकून",
        "बढ़िया",
        "khush",
        "shant",
        "sukoon",
        "badhiya",
        "ಸಂತೋಷ",
        "ಶಾಂತ",
        "ನೆಮ್ಮದಿ",
        "ಖುಷಿ",
        "santhosha",
        "shanta",
        "nemmadi",
    },
}


def load_emotion_model(background: bool = True) -> None:
    """Load the trained emotion model in a background thread or synchronously."""
    global _trained_emotion_model, _emotion_model_checked, _model_status, _model_name, _model_timestamp

    if os.environ.get("TESTING") == "1" and _trained_emotion_model is None:
        _model_status = "rule-based"
        _emotion_model_checked = True
        return

    def _worker() -> None:
        global _trained_emotion_model, _emotion_model_checked, _model_status, _model_name, _model_timestamp
        with _load_lock:
            if not _MODEL_PATH.exists():
                _trained_emotion_model = None
                _model_status = "rule-based"
                _model_name = None
                _model_timestamp = None
                _emotion_model_checked = True
                logger.info(
                    "Emotion model file not found at %s. Operating in rule-based mode.",
                    _MODEL_PATH,
                )
                return

            _model_status = "loading"
            try:
                import joblib

                loaded = joblib.load(_MODEL_PATH)
                _trained_emotion_model = loaded
                _model_status = "trained"
                _emotion_model_checked = True

                # Extract model name
                if hasattr(loaded, "model_name"):
                    _model_name = loaded.model_name
                elif hasattr(loaded, "named_steps") and "clf" in loaded.named_steps:
                    _model_name = loaded.named_steps["clf"].__class__.__name__
                else:
                    _model_name = loaded.__class__.__name__

                mtime = _MODEL_PATH.stat().st_mtime
                _model_timestamp = datetime.fromtimestamp(mtime, UTC).isoformat()
                logger.info(
                    "Successfully loaded trained emotion classifier (%s) from %s",
                    _model_name,
                    _MODEL_PATH,
                )
            except Exception as exc:
                _trained_emotion_model = None
                _model_status = "rule-based"
                _model_name = None
                _model_timestamp = None
                _emotion_model_checked = True
                logger.warning(
                    "Failed to load emotion model from %s: %s. Falling back to rule-based mode.",
                    _MODEL_PATH,
                    type(exc).__name__,
                )

    if background:
        _model_status = "loading"
        t = threading.Thread(target=_worker, name="emotion-model-loader", daemon=True)
        t.start()
    else:
        _worker()


def _load_emotion_model() -> Any | None:
    """Ensure emotion model is loaded and return it if present."""
    global _trained_emotion_model, _emotion_model_checked
    if not _emotion_model_checked and os.environ.get("TESTING") != "1":
        load_emotion_model(background=False)
    return _trained_emotion_model


def set_emotion_model(model: Any | None) -> None:
    """Explicitly set or mock the emotion model (for testing)."""
    global _trained_emotion_model, _emotion_model_checked, _model_status, _model_name, _model_timestamp
    _trained_emotion_model = model
    _emotion_model_checked = True
    if model is not None:
        _model_status = "trained"
        _model_name = getattr(model, "model_name", model.__class__.__name__)
        _model_timestamp = None
    else:
        _model_status = "rule-based"
        _model_name = None
        _model_timestamp = None


def get_emotion_status() -> dict[str, Any]:
    """Return structured emotion classifier metadata for /health."""
    _load_emotion_model()
    return {
        "mode": _model_status,
        "model_name": _model_name,
        "timestamp": _model_timestamp,
    }


def get_emotion_mode() -> str:
    """Return active emotion classification mode for /health."""
    _load_emotion_model()
    if _model_status == "trained" and _model_name:
        return f"trained-model ({_model_name})"
    return _model_status


def classify_emotions_rule_based(text: str) -> dict[str, Any]:
    """Classify text into multi-label emotions using token matching and sentiment cues."""
    normalized = normalize_text(text).lower()
    tokens = set(re.findall(r"\w+", normalized))

    scores: dict[str, float] = {e: 0.0 for e in ALL_EMOTIONS}

    # Token and substring matching
    for emotion, keywords in EMOTION_KEYWORDS.items():
        for kw in keywords:
            if " " in kw and kw in normalized:
                scores[emotion] += 2.0
            elif kw in tokens:
                scores[emotion] += 1.5

    # Emoji emotional weights
    if "[crying]" in normalized or "[tearful]" in normalized:
        scores["sad"] += 2.0
    if "[heartbroken]" in normalized:
        scores["sad"] += 1.5
        scores["lonely"] += 1.5
    if "[worried]" in normalized or "[anxious]" in normalized:
        scores["anxious"] += 2.0
    if "[stressed]" in normalized:
        scores["stressed"] += 2.0
    if "[angry]" in normalized or "[irritated]" in normalized:
        scores["angry"] += 2.0
    if "[tired]" in normalized or "[weary]" in normalized:
        scores["tired"] += 2.0
    if "[smiling]" in normalized or "[content]" in normalized:
        scores["happy/calm"] += 2.0

    # Filter detected emotions above threshold
    detected = [e for e, s in scores.items() if s >= 1.0]
    if not detected:
        if any(k in normalized for k in ["ok", "fine", "chilling", "good"]):
            detected = ["happy/calm"]
        elif any(k in normalized for k in EMOTION_KEYWORDS["tired"]):
            detected = ["tired"]
        else:
            detected = ["sad"]

    # If tiredness keywords are present without sadness keywords, ensure tired is prioritized
    has_tired_kw = any(kw in normalized for kw in EMOTION_KEYWORDS["tired"])
    has_sad_kw = any(kw in normalized for kw in EMOTION_KEYWORDS["sad"])
    if has_tired_kw and not has_sad_kw:
        if "sad" in detected:
            detected.remove("sad")
        if "tired" not in detected:
            detected.append("tired")

    # Sort by score descending
    detected.sort(key=lambda e: scores[e], reverse=True)
    if has_tired_kw and not has_sad_kw and "tired" in detected:
        detected.remove("tired")
        detected.insert(0, "tired")

    primary = detected[0] if detected else "tired"

    return {
        "emotions": detected,
        "primary_emotion": primary,
        "is_rule_based": True,
    }


def predict_emotions(text: str) -> dict[str, Any]:
    """Predict multi-label emotions using ML model if available, else rule-based."""
    model = _load_emotion_model()
    if model is not None:
        try:
            predictions = model.predict([text])[0]
            detected = [e for e, p in zip(ALL_EMOTIONS, predictions, strict=False) if p == 1]
            if not detected:
                # Use rule-based keyword matching when ML model triggers no labels
                rule_res = classify_emotions_rule_based(text)
                detected = rule_res["emotions"]

            # If user text expresses fatigue/tiredness without sadness keywords,
            # ensure "tired" is primary and not mislabeled as "sad"
            norm_text = normalize_text(text).lower()
            has_tired_kw = any(kw in norm_text for kw in EMOTION_KEYWORDS["tired"])
            has_sad_kw = any(kw in norm_text for kw in EMOTION_KEYWORDS["sad"])
            if has_tired_kw and not has_sad_kw:
                if "sad" in detected:
                    detected.remove("sad")
                if "tired" not in detected:
                    detected.insert(0, "tired")
                else:
                    detected.remove("tired")
                    detected.insert(0, "tired")

            primary = detected[0] if detected else "tired"
            return {
                "emotions": detected,
                "primary_emotion": primary,
                "is_rule_based": False,
            }
        except Exception as exc:
            logger.warning(
                "Inference with trained emotion model failed (%s). Falling back to rule-based.",
                type(exc).__name__,
            )

    return classify_emotions_rule_based(text)
