"""Distress classification service: IndicBERT / ML model with robust rule-based fallback."""

from __future__ import annotations

import logging
import os
import re
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.services.language import normalize_text

logger = logging.getLogger(__name__)

_MURIL_DIR = (
    Path(__file__).resolve().parent.parent.parent / "models" / "muril_calibrated_v2"
)
_MURIL_ARTIFACT_PATH = _MURIL_DIR / "muril_classifier.joblib"
_MODEL_PATH = (
    Path(__file__).resolve().parent.parent.parent / "ml" / "models" / "distress_model.joblib"
)
_CRISIS_PROB_THRESHOLD = 0.50
_trained_model: Any | None = None
_model_checked: bool = False
_model_status: str = "rule-based"  # "loading" | "trained" | "rule-based"
_model_name: str | None = None
_model_timestamp: str | None = None
_load_duration_ms: float | None = None
_load_error: str | None = None
_inference_count: int = 0
_inference_error_count: int = 0
_load_lock = threading.Lock()

# Lexicons for rule-based distress classification
SEVERE_INDICATORS = {
    # English
    "unbearable",
    "can't take it",
    "cannot take it",
    "can't take this anymore",
    "cant take this anymore",
    "cannot take this anymore",
    "completely hopeless",
    "hopeless completely",
    "want to give up",
    "end my life",
    "hurt myself",
    "suicide",
    "no point in living",
    "mental health crisis",
    "destroy myself",
    "end it all",
    "dying inside",
    "falling apart completely",
    "complete darkness",
    "excruciating pain",
    "suffocating",
    "want to disappear forever",
    "nobody cares",
    "mental torture",
    # Hindi
    "बर्दाश्त नहीं",
    "मरना चाहता",
    "मरना चाहती",
    "सब खत्म",
    "जिंदगी खत्म",
    "असहनीय",
    "टूट चुका",
    "टूट चुकी",
    "दम घुट रहा",
    "जिंदगी बर्बाद",
    "जीवन बर्बाद",
    "tabah",
    "sab khatam",
    "zindagi khatam",
    "seh nahi sakta",
    "seh nahi sakti",
    "bardasht nahi",
    # Kannada
    "ಸಹಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ",
    "ಸಾಯಬೇಕು",
    "ಎಲ್ಲ ಮುಗಿದುಹೋಯಿತು",
    "ಜೀವನ ಮುಗಿದುಹೋಯಿತು",
    "ಉಸಿರುಗಟ್ಟುತ್ತಿದೆ",
    "sayabeku",
    "sahisalu agalla",
    "ella mugidu hoyithu",
    "jeevana mugidu hoyithu",
}

MODERATE_INDICATORS = {
    # English
    "stressed",
    "anxious",
    "anxiety",
    "depressed",
    "depression",
    "panicking",
    "panic",
    "crying",
    "cried",
    "lost",
    "failing",
    "failed",
    "overwhelmed",
    "terrible",
    "scared",
    "worried",
    "worry",
    "pressure",
    "breakdown",
    "insomnia",
    "lonely",
    "alone",
    "isolated",
    "torture",
    # Hindi
    "तनाव",
    "चिंता",
    "घबराहट",
    "रोना",
    "रो रहा",
    "रो रही",
    "परेशान",
    "डर",
    "फेल",
    "बर्बाद",
    "pareshan",
    "tanav",
    "chinta",
    "ghabrahat",
    "darr",
    # Kannada
    "ಒತ್ತಡ",
    "ಆತಂಕ",
    "ಭಯ",
    "ಅಳು",
    "ಸೋಲು",
    "othada",
    "aathanka",
    "bhaya",
}

FATIGUE_LOW_INDICATORS: set[str] = {
    # English (Everyday tiredness, physical fatigue, work/study exhaustion)
    "tired",
    "exhausted",
    "sleepy",
    "drained",
    "fatigued",
    "fatigue",
    "work",
    "job",
    "jobs",
    "bored",
    "bore",
    "boredom",
    "busy",
    "long day",
    "weary",
    "need sleep",
    "need rest",
    "low energy",
    "worn out",
    "hard day",
    "exhausting",
    # Hindi
    "थक गया",
    "थक गई",
    "थकान",
    "नींद",
    "व्यस्त",
    "काम",
    "thak gaya",
    "thak gayi",
    "thakan",
    "neend",
    "kaam",
    # Kannada
    "ಸುಸ್ತು",
    "ಆಯಾಸ",
    "ನಿದ್ದೆ",
    "ಕೆಲಸ",
    "susthu",
    "aayasa",
    "nidde",
    "kelasa",
}

LOW_INDICATORS = {
    # English
    "fine",
    "good",
    "okay",
    "ok",
    "chilling",
    "relaxing",
    "relaxed",
    "happy",
    "calm",
    "peaceful",
    "normal",
    "studying",
    "curious",
    "neutral",
    "alright",
    # Fatigue & everyday tiredness indicators
    *FATIGUE_LOW_INDICATORS,
    # Hindi
    "ठीक",
    "अच्छा",
    "शांत",
    "खुश",
    "बढ़िया",
    "theek",
    "achha",
    "shant",
    "khush",
    "badhiya",
    # Kannada
    "ಚೆನ್ನಾಗಿದೆ",
    "ಆರಾಮ",
    "ಶಾಂತ",
    "ಖುಷಿ",
    "ನೆಮ್ಮದಿ",
    "ನೆಮ್ಮದಿಯಾಗಿ",
    "ಸಲ್ಲಿಕೆಯಾಗಿದೆ",
    "chennagide",
    "aarama",
    "shanta",
    "khushi",
    "sukoon",
    "nimmadhi",
}


class _MuRILCalibratedPredictor:
    """Wrapper combining frozen MuRIL embeddings with the calibrated classifier."""

    def __init__(self, artifact: dict[str, Any]) -> None:
        import torch
        import torch.nn.functional as F
        from transformers import AutoModel, AutoTokenizer

        self._torch = torch
        self._F = F
        self.base_model: str = artifact.get("base_model", "google/muril-base-cased")
        self.max_length: int = int(artifact.get("max_length", 128))
        self.classifier = artifact["classifier"]
        self.classifier_name: str = artifact.get(
            "classifier_name", self.classifier.__class__.__name__
        )
        self.model_name: str = f"MuRIL-{self.classifier_name}"
        id2label: dict[Any, str] = artifact.get(
            "id2label", {0: "low", 1: "moderate", 2: "severe"}
        )
        self.classes_: list[str] = [
            str(id2label[i]) if i in id2label else str(id2label[str(i)])
            for i in sorted(int(k) for k in id2label)
        ]

        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.tokenizer = AutoTokenizer.from_pretrained(self.base_model)
        self.encoder = AutoModel.from_pretrained(self.base_model).to(self.device)
        self.encoder.eval()

    def predict_proba(self, texts: list[str]) -> Any:
        encoded = self.tokenizer(
            texts,
            padding=True,
            truncation=True,
            max_length=self.max_length,
            return_tensors="pt",
        )
        encoded = {k: v.to(self.device) for k, v in encoded.items()}
        with self._torch.no_grad():
            outputs = self.encoder(**encoded)
            token_embeddings = outputs.last_hidden_state
            attention_mask = (
                encoded["attention_mask"]
                .unsqueeze(-1)
                .expand(token_embeddings.size())
                .float()
            )
            sum_embeddings = self._torch.sum(token_embeddings * attention_mask, dim=1)
            sum_mask = self._torch.clamp(attention_mask.sum(dim=1), min=1e-9)
            mean_pooled = sum_embeddings / sum_mask
            normalized = self._F.normalize(mean_pooled, p=2, dim=1)
        return self.classifier.predict_proba(normalized.cpu().numpy())


def load_distress_model(background: bool = True) -> None:
    """Load the trained distress model (MuRIL calibrated primary, legacy fallback)."""
    global _trained_model, _model_checked, _model_status, _model_name, _model_timestamp

    if os.environ.get("TESTING") == "1" and _trained_model is None:
        _model_status = "rule-based"
        _model_checked = True
        return

    def _worker() -> None:
        global _trained_model, _model_checked, _model_status, _model_name, _model_timestamp
        global _load_duration_ms, _load_error
        with _load_lock:
            import joblib

            if _MURIL_ARTIFACT_PATH.exists():
                _model_status = "loading"
                t0 = time.perf_counter()
                try:
                    artifact = joblib.load(_MURIL_ARTIFACT_PATH)
                    predictor = _MuRILCalibratedPredictor(artifact)
                    _trained_model = predictor
                    _model_status = "trained"
                    _model_checked = True
                    _model_name = predictor.model_name
                    mtime = _MURIL_ARTIFACT_PATH.stat().st_mtime
                    _model_timestamp = datetime.fromtimestamp(mtime, UTC).isoformat()
                    _load_duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                    _load_error = None
                    logger.info(
                        "Successfully loaded primary MuRIL calibrated classifier (%s) in %.2f ms",
                        _model_name,
                        _load_duration_ms,
                    )
                    return
                except Exception as exc:
                    _load_duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                    _load_error = type(exc).__name__
                    from app.metrics import record_muril_load_failure

                    record_muril_load_failure()
                    logger.warning(
                        "Failed to load primary MuRIL classifier (%s). Falling back to legacy model.",
                        type(exc).__name__,
                    )

            if not _MODEL_PATH.exists():
                _trained_model = None
                _model_status = "rule-based"
                _model_name = None
                _model_timestamp = None
                _model_checked = True
                logger.info(
                    "Distress model file not found at %s. Operating in rule-based mode.",
                    _MODEL_PATH,
                )
                return

            _model_status = "loading"
            try:
                loaded = joblib.load(_MODEL_PATH)
                _trained_model = loaded
                _model_status = "trained"
                _model_checked = True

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
                    "Successfully loaded legacy trained distress classifier (%s) from %s",
                    _model_name,
                    _MODEL_PATH,
                )
            except Exception as exc:
                _trained_model = None
                _model_status = "rule-based"
                _model_name = None
                _model_timestamp = None
                _model_checked = True
                logger.warning(
                    "Failed to load distress model from %s: %s. Falling back to rule-based mode.",
                    _MODEL_PATH,
                    type(exc).__name__,
                )

    if background:
        _model_status = "loading"
        t = threading.Thread(target=_worker, name="distress-model-loader", daemon=True)
        t.start()
    else:
        _worker()


def _load_model() -> Any | None:
    """Ensure distress model is loaded and return it if present."""
    global _trained_model, _model_checked
    if not _model_checked and os.environ.get("TESTING") != "1":
        load_distress_model(background=False)
    return _trained_model


def set_distress_model(model: Any | None) -> None:
    """Explicitly set or mock the distress model (for testing)."""
    global _trained_model, _model_checked, _model_status, _model_name, _model_timestamp
    _trained_model = model
    _model_checked = True
    if model is not None:
        _model_status = "trained"
        _model_name = getattr(model, "model_name", model.__class__.__name__)
        _model_timestamp = None
    else:
        _model_status = "rule-based"
        _model_name = None
        _model_timestamp = None


def get_distress_status() -> dict[str, Any]:
    """Return structured distress classifier metadata for /health."""
    _load_model()
    return {
        "mode": _model_status,
        "model_name": _model_name,
        "timestamp": _model_timestamp,
    }


def get_distress_mode() -> str:
    """Return active distress classification mode for /health."""
    _load_model()
    if _model_status == "trained" and _model_name:
        return f"trained-model ({_model_name})"
    return _model_status


def get_distress_diagnostics() -> dict[str, Any]:
    """Return non-sensitive MuRIL model diagnostics without triggering reload."""
    return {
        "mode": _model_status,
        "model_name": _model_name,
        "timestamp": _model_timestamp,
        "artifact_available": _MURIL_ARTIFACT_PATH.exists(),
        "load_duration_ms": _load_duration_ms,
        "load_error": _load_error,
        "inference_count": _inference_count,
        "inference_error_count": _inference_error_count,
        "ready": _model_status != "loading",
    }


def classify_distress_rule_based(text: str) -> dict[str, Any]:
    """Rule-based distress classification based on emotional cues and lexical markers."""
    normalized = normalize_text(text).lower()
    tokens = set(re.findall(r"\w+", normalized))

    has_fatigue = any(ind in normalized or ind in tokens for ind in FATIGUE_LOW_INDICATORS)
    has_severe = any(ind in normalized or ind in tokens for ind in SEVERE_INDICATORS)
    has_moderate_explicit = any(ind in normalized or ind in tokens for ind in MODERATE_INDICATORS)

    # Strictly route fatigue / everyday tiredness without severe or explicit moderate cues to LOW
    if has_fatigue and not (has_severe or has_moderate_explicit):
        return {
            "level": "low",
            "probabilities": {
                "low": 0.85,
                "moderate": 0.12,
                "severe": 0.03,
            },
            "is_rule_based": True,
        }

    # Neutral inquiries, greetings, and identity questions without severe or explicit moderate cues route to LOW
    is_neutral_inquiry = bool(
        re.search(
            r"(\bwho\s+are\s+you\b|\bwhat\s+is\s+your\s+name\b|\byour\s+name\b|\btell\s+me\s+about\s+yourself\b|"
            r"\bhello\b|\bhi\b|\bhey\b|\bgreetings\b|\bhowdy\b|"
            r"आप\s+कौन|तुम\s+कौन|आपका\s+नाम|तुम्हारा\s+नाम|नमस्ते|नमस्कार|"
            r"ನೀವು\s+ಯಾರು|ನಿಮ್ಮ\s+ಹೆಸರು|ನಮಸ್ಕಾರ)",
            normalized,
        )
    )
    if is_neutral_inquiry and not (has_severe or has_moderate_explicit):
        return {
            "level": "low",
            "probabilities": {
                "low": 0.90,
                "moderate": 0.08,
                "severe": 0.02,
            },
            "is_rule_based": True,
        }

    # Explicit severe/crisis cues strictly classify as SEVERE
    if has_severe:
        return {
            "level": "severe",
            "probabilities": {
                "low": 0.05,
                "moderate": 0.15,
                "severe": 0.80,
            },
            "is_rule_based": True,
        }

    severe_score: float = 0.0
    for indicator in SEVERE_INDICATORS:
        if indicator in normalized or indicator in tokens:
            severe_score += 2.0

    moderate_score: float = 0.0
    for indicator in MODERATE_INDICATORS:
        if indicator in normalized or indicator in tokens:
            moderate_score += 1.5

    low_score: float = 0.0
    for indicator in LOW_INDICATORS:
        if indicator in normalized or indicator in tokens:
            low_score += 1.0

    # Punctuation & emotional cues
    if "[crying]" in normalized or "[heartbroken]" in normalized:
        moderate_score += 1.5
    if "[pleading]" in normalized or "!!!" in text:
        moderate_score += 1.0
    if "[smiling]" in normalized or "[content]" in normalized:
        low_score += 1.5

    # Compute soft probabilities
    total_score = severe_score + moderate_score + low_score
    if total_score == 0:
        # Default mild/low prior
        p_low, p_mod, p_sev = 0.65, 0.25, 0.10
    else:
        raw_sev = severe_score / total_score
        raw_mod = moderate_score / total_score
        raw_low = low_score / total_score
        # Smooth with base prior
        p_sev = round(0.7 * raw_sev + 0.1, 3)
        p_mod = round(0.7 * raw_mod + 0.1, 3)
        p_low = round(0.7 * raw_low + 0.1, 3)
        sum_p = p_sev + p_mod + p_low
        p_sev = round(p_sev / sum_p, 3)
        p_mod = round(p_mod / sum_p, 3)
        p_low = round(1.0 - (p_sev + p_mod), 3)

    if p_sev >= 0.5:
        level = "severe"
    elif p_mod >= p_low:
        level = "moderate"
    else:
        level = "low"

    return {
        "level": level,
        "probabilities": {
            "low": p_low,
            "moderate": p_mod,
            "severe": p_sev,
        },
        "is_rule_based": True,
    }


def predict_distress(text: str) -> dict[str, Any]:
    """Classify user message distress level using ML model if present, or rule-based fallback."""
    normalized = normalize_text(text).lower()
    tokens = set(re.findall(r"\w+", normalized))
    has_low = any(ind in normalized for ind in LOW_INDICATORS)
    has_severe = any(ind in normalized or ind in tokens for ind in SEVERE_INDICATORS)
    has_moderate_explicit = any(ind in normalized or ind in tokens for ind in MODERATE_INDICATORS)
    has_fatigue = any(ind in normalized or ind in tokens for ind in FATIGUE_LOW_INDICATORS)

    # Strictly route fatigue / everyday tiredness without severe or explicit moderate cues to LOW
    if has_fatigue and not (has_severe or has_moderate_explicit):
        return {
            "level": "low",
            "probabilities": {
                "low": 0.85,
                "moderate": 0.12,
                "severe": 0.03,
            },
            "is_rule_based": True,
        }

    # Neutral inquiries, greetings, and identity questions without severe or explicit moderate cues route to LOW
    is_neutral_inquiry = bool(
        re.search(
            r"(\bwho\s+are\s+you\b|\bwhat\s+is\s+your\s+name\b|\byour\s+name\b|\btell\s+me\s+about\s+yourself\b|"
            r"\bhello\b|\bhi\b|\bhey\b|\bgreetings\b|\bhowdy\b|"
            r"आप\s+कौन|तुम\s+कौन|आपका\s+नाम|तुम्हारा\s+नाम|नमस्ते|नमस्कार|"
            r"ನೀವು\s+ಯಾರು|ನಿಮ್ಮ\s+ಹೆಸರು|ನಮಸ್ಕಾರ)",
            normalized,
        )
    )
    if is_neutral_inquiry and not (has_severe or has_moderate_explicit):
        return {
            "level": "low",
            "probabilities": {
                "low": 0.90,
                "moderate": 0.08,
                "severe": 0.02,
            },
            "is_rule_based": True,
        }

    # Explicit severe/crisis cues strictly classify as SEVERE
    if has_severe:
        return {
            "level": "severe",
            "probabilities": {
                "low": 0.05,
                "moderate": 0.15,
                "severe": 0.80,
            },
            "is_rule_based": True,
        }

    model = _load_model()
    if model is not None:
        global _inference_count, _inference_error_count
        from app.metrics import record_muril_inference

        _inference_count += 1
        inf_t0 = time.perf_counter()
        offline_flag = os.environ.get("HF_HUB_OFFLINE", "").strip() == "1"
        try:
            probs = model.predict_proba([text])[0]
            record_muril_inference(True, time.perf_counter() - inf_t0, offline_flag)
            classes = model.classes_
            prob_dict = {str(c): float(p) for c, p in zip(classes, probs, strict=False)}

            if prob_dict.get("severe", 0.0) >= _CRISIS_PROB_THRESHOLD:
                best_level = "severe"
            else:
                best_level = max(prob_dict, key=lambda k: prob_dict[k])

            # Safety Sanity Check: If strong low-distress / relief cues exist and zero severe cues,
            # prevent false positives from asserting severe crisis.
            if best_level == "severe" and has_low and not has_severe:
                return classify_distress_rule_based(text)

            return {
                "level": best_level,
                "probabilities": prob_dict,
                "is_rule_based": False,
            }
        except Exception as exc:
            _inference_error_count += 1
            record_muril_inference(False, time.perf_counter() - inf_t0, offline_flag)
            logger.warning(
                "Inference with trained distress model failed (%s). Falling back to rule-based.",
                type(exc).__name__,
            )

    return classify_distress_rule_based(text)
