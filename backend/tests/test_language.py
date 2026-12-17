"""Tests for multilingual language detection and text normalization."""

from __future__ import annotations

from app.services.language import detect_language, normalize_text


def test_text_normalization() -> None:
    """Test Unicode NFC normalization and emoji descriptive conversion."""
    raw = "I am so sad 😭😭😭 and my heart is broken 💔"
    normalized = normalize_text(raw)
    assert "[crying]" in normalized
    assert "[heartbroken]" in normalized
    assert "😭😭😭" not in normalized


def test_language_detection_native_scripts() -> None:
    """Detect Hindi Devanagari and Kannada native scripts."""
    assert detect_language("नमस्ते, मुझे मदद चाहिए।") == "hi"
    assert detect_language("ನಮಸ್ಕಾರ, ನನಗೆ ಸಹಾಯ ಬೇಕು.") == "kn"
    assert detect_language("Hello, I need some guidance today.") == "en"


def test_language_detection_romanized_hinglish_and_kanglish() -> None:
    """Detect Hinglish and Kanglish student phrasing."""
    # Hinglish
    assert detect_language("mujhe padhai me bohot stress ho raha hai yaar") == "hi"
    assert detect_language("kya tum meri baat sun sakte ho please?") == "hi"

    # Kanglish
    assert detect_language("nanage thumba aathanka aagide enu madoke agtilla") == "kn"
    assert detect_language("nanna jeevana tumba kasta anusthide") == "kn"

    # English default
    assert detect_language("I am preparing for computer science lab.") == "en"
