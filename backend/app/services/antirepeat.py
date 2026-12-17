"""Anti-repetition service for companion dialogues using token Jaccard and difflib ratio."""

from __future__ import annotations

import difflib
import re
from collections.abc import Sequence

from app.services.language import normalize_text


def extract_opening_sentence(text: str) -> str:
    """Extract and normalize the opening sentence of a message."""
    if not text:
        return ""
    # Split on first sentence terminator or newline
    parts = re.split(r"[.!?\n।]", text.strip())
    first_part = parts[0].strip() if parts else text.strip()
    return normalize_text(first_part).lower()


def calculate_jaccard_similarity(text1: str, text2: str) -> float:
    """Calculate token-set Jaccard similarity between two texts."""
    tokens1 = set(re.findall(r"\w+", text1.lower()))
    tokens2 = set(re.findall(r"\w+", text2.lower()))
    if not tokens1 or not tokens2:
        return 0.0

    intersection = len(tokens1.intersection(tokens2))
    union = len(tokens1.union(tokens2))
    return intersection / union if union > 0 else 0.0


def calculate_difflib_ratio(text1: str, text2: str) -> float:
    """Calculate character-sequence difflib similarity ratio."""
    norm1 = normalize_text(text1).lower()
    norm2 = normalize_text(text2).lower()
    return difflib.SequenceMatcher(None, norm1, norm2).ratio()


def compute_combined_similarity(text1: str, text2: str) -> float:
    """Compute combined similarity score as the maximum of token Jaccard and character ratio."""
    jaccard = calculate_jaccard_similarity(text1, text2)
    diff_ratio = calculate_difflib_ratio(text1, text2)
    return max(jaccard, diff_ratio)


def check_is_repetitive(
    candidate_reply: str,
    recent_assistant_replies: Sequence[str],
    similarity_threshold: float = 0.6,
) -> tuple[bool, str | None]:
    """Check if candidate reply is too similar to any of the last 8 assistant replies.

    Returns (is_repetitive, reason).
    """
    if not candidate_reply or not recent_assistant_replies:
        return False, None

    # Compare against up to last 8 replies
    history_window = recent_assistant_replies[-8:]
    candidate_opening = extract_opening_sentence(candidate_reply)

    for past_reply in history_window:
        past_opening = extract_opening_sentence(past_reply)

        # Check opening sentence match (exact or high difflib similarity)
        if candidate_opening and past_opening:
            opening_ratio = difflib.SequenceMatcher(None, candidate_opening, past_opening).ratio()
            if opening_ratio >= 0.75:
                return (
                    True,
                    f"Opening sentence too similar ({opening_ratio:.2f}) to recent opening: '{past_opening}'",
                )

        # Check overall similarity
        sim = compute_combined_similarity(candidate_reply, past_reply)
        if sim >= similarity_threshold:
            return (
                True,
                f"Overall similarity ({sim:.2f}) exceeds threshold ({similarity_threshold})",
            )

    return False, None
