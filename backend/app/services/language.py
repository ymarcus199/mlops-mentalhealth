"""Language detection and text normalization for English, Hindi, and Kannada."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Mapping

# Common emoji translation mapping to preserve emotional context in NLP
EMOJI_TOKEN_MAP: Mapping[str, str] = {
    "😭": " [crying] ",
    "😢": " [tearful] ",
    "🥺": " [pleading] ",
    "💔": " [heartbroken] ",
    "😔": " [pensive] ",
    "😞": " [disappointed] ",
    "😟": " [worried] ",
    "😣": " [struggling] ",
    "😫": " [tired] ",
    "😩": " [weary] ",
    "😡": " [angry] ",
    "😠": " [irritated] ",
    "😰": " [anxious] ",
    "😥": " [relieved] ",
    "😓": " [stressed] ",
    "😱": " [shocked] ",
    "😊": " [smiling] ",
    "🙂": " [content] ",
    "😌": " [relieved] ",
    "❤️": " [love] ",
    "🙏": " [praying] ",
}

# Regex for scripts
DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
KANNADA_RE = re.compile(r"[\u0C80-\u0CFF]")

# Romanized keyword sets for student conversational text
HINGLISH_KEYWORDS = {
    "aap",
    "ab",
    "achha",
    "accha",
    "apna",
    "apne",
    "apni",
    "bahut",
    "bhai",
    "bhi",
    "bohot",
    "bura",
    "chahiye",
    "dard",
    "dil",
    "dost",
    "gaya",
    "gayi",
    "haan",
    "hai",
    "hain",
    "ho",
    "hoga",
    "hogi",
    "hua",
    "hui",
    "hum",
    "jaan",
    "jaise",
    "kaise",
    "kare",
    "karenge",
    "karna",
    "karni",
    "karta",
    "karti",
    "karu",
    "khatam",
    "khud",
    "koi",
    "kuch",
    "kya",
    "kyu",
    "kyun",
    "lag",
    "lagta",
    "lagti",
    "liye",
    "main",
    "mann",
    "marna",
    "marne",
    "mera",
    "meri",
    "mere",
    "mujhe",
    "mujhse",
    "nahi",
    "nahin",
    "pareshan",
    "pyaar",
    "raha",
    "rahe",
    "rahi",
    "sab",
    "sath",
    "se",
    "soch",
    "tha",
    "the",
    "theek",
    "thi",
    "thik",
    "tum",
    "wajah",
    "yaar",
    "ye",
    "yeh",
    "zindagi",
}

KANGLISH_KEYWORDS = {
    "aagalla",
    "aagide",
    "adhu",
    "agiruvudu",
    "aguthe",
    "aguttilla",
    "anthara",
    "arthavilla",
    "avashyakate",
    "aythu",
    "badukalu",
    "beku",
    "bekilla",
    "chennagi",
    "ellarigu",
    "enu",
    "eshtu",
    "haage",
    "haari",
    "hege",
    "houdu",
    "idu",
    "illa",
    "indu",
    "ishtavilla",
    "jeeva",
    "jeevana",
    "kasta",
    "kollalu",
    "koneyagisalu",
    "kooda",
    "madidini",
    "madikollalu",
    "madoke",
    "madtiya",
    "madtini",
    "munde",
    "naale",
    "nanage",
    "nandu",
    "nanna",
    "nannannu",
    "nanu",
    "neenu",
    "nimmannu",
    "nimmondige",
    "nimma",
    "nirdharisiddene",
    "novu",
    "ondhu",
    "saaku",
    "sattare",
    "sattuhogalu",
    "savu",
    "sayabeku",
    "sayalu",
    "sayuvude",
    "shashwatavagi",
    "snehita",
    "thadedu",
    "thumba",
    "tumba",
    "utti",
    "yake",
    "yarigu",
    "yaru",
    "yochane",
    "yochisuttiddene",
}


def normalize_text(text: str) -> str:
    """Normalize user input: Unicode NFC, replace emojis with descriptive tokens, strip noise."""
    if not text:
        return ""

    # 1. Unicode NFC normalization
    text = unicodedata.normalize("NFC", text)

    # 2. Replace emojis with descriptive tokens
    for emoji_char, token in EMOJI_TOKEN_MAP.items():
        if emoji_char in text:
            text = text.replace(emoji_char, token)

    # 3. Collapse multiple whitespace
    text = re.sub(r"\s+", " ", text).strip()
    return text


def detect_language(text: str, default_lang: str = "en") -> str:
    """Detect whether text is in English ('en'), Hindi ('hi'), or Kannada ('kn').

    Handles Devanagari script, Kannada script, and Romanized Hinglish/Kanglish.
    """
    if not text or not text.strip():
        return default_lang

    normalized = normalize_text(text)

    # 1. Check native script character presence
    devanagari_count = len(DEVANAGARI_RE.findall(normalized))
    kannada_count = len(KANNADA_RE.findall(normalized))

    if devanagari_count >= 2:
        return "hi"
    if kannada_count >= 2:
        return "kn"

    # 2. Tokenize lower-case words for romanized analysis
    tokens = set(re.findall(r"[a-z]+", normalized.lower()))
    if not tokens:
        return default_lang

    hinglish_matches = tokens.intersection(HINGLISH_KEYWORDS)
    kanglish_matches = tokens.intersection(KANGLISH_KEYWORDS)

    hinglish_score = len(hinglish_matches)
    kanglish_score = len(kanglish_matches)

    # Strong signal for romanized Indian languages (at least 2 keywords or >20% vocabulary)
    if hinglish_score > kanglish_score and (
        hinglish_score >= 2 or (len(tokens) > 0 and hinglish_score / len(tokens) >= 0.25)
    ):
        return "hi"

    if kanglish_score > hinglish_score and (
        kanglish_score >= 2 or (len(tokens) > 0 and kanglish_score / len(tokens) >= 0.25)
    ):
        return "kn"

    # 3. Fallback to langdetect if available
    try:
        from langdetect import DetectorFactory, detect

        DetectorFactory.seed = 0
        detected = detect(normalized)
        if detected in ("hi", "kn", "en"):
            return str(detected)
    except Exception:
        pass

    return default_lang if default_lang in ("en", "hi", "kn") else "en"
