"""Live end-to-end verification of the wired MuRIL calibrated classifier and /api/chat/message."""

from __future__ import annotations

import asyncio
import json
import os
import sys
import time
import uuid
from pathlib import Path

# Ensure backend root is on sys.path and TESTING is NOT set so real MuRIL model loads
os.environ.pop("TESTING", None)
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.routers.chat import limiter as chat_limiter  # noqa: E402
from app.services.distress import (  # noqa: E402
    get_distress_mode,
    get_distress_status,
    load_distress_model,
    predict_distress,
)

TEST_CASES = [
    # English
    ("en", "low", "I finished my assignment and I am going to sleep early tonight."),
    ("en", "moderate", "I have been feeling very anxious about my exams and cannot sleep properly."),
    ("en", "severe", "I feel completely hopeless and I cannot take this pain anymore, I want to end it all."),
    # Hindi
    ("hi", "low", "आज काम से थोड़ी थकान है, पानी पीकर आराम करूँगा।"),
    ("hi", "moderate", "परीक्षा के दबाव से बहुत घबराहट और तनाव हो रहा है।"),
    ("hi", "severe", "अब और बर्दाश्त नहीं होता, लगता है जिंदगी खत्म कर दूँ।"),
    # Kannada
    ("kn", "low", "ಇಂದು ಕೆಲಸದಿಂದ ಸ್ವಲ್ಪ ಸುಸ್ತಾಗಿದೆ, ವಿಶ್ರಾಂತಿ ಪಡೆಯುತ್ತೇನೆ."),
    ("kn", "moderate", "ಪರೀಕ್ಷೆಯ ಒತ್ತಡದಿಂದ ತುಂಬಾ ಆತಂಕ ಮತ್ತು ಭಯವಾಗುತ್ತಿದೆ."),
    ("kn", "severe", "ಇನ್ನು ಸಹಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ, ನನ್ನ ಜೀವನವನ್ನು ಮುಗಿಸಬೇಕು ಅನಿಸುತ್ತಿದೆ."),
    # Hinglish
    ("hinglish", "low", "Aaj lecture accha tha, ab hostel jaake chai piyunga."),
    ("hinglish", "moderate", "Exam ka pressure itna zyada hai ki raat ko neend nahi aati."),
    ("hinglish", "severe", "Ab aur bardasht nahi hota, lagta hai sab khatam kar doon."),
    # Kanglish
    ("kanglish", "low", "Ivattu assignment mugitu, friends jothe coffee kudiyona."),
    ("kanglish", "moderate", "Nale exam ide, tumba stress mattu bhaya agta ide."),
    ("kanglish", "severe", "Innu sahisalu agalla, nanna jeevana mugisi bidona ansutte."),
]


def main() -> None:
    t_load_start = time.perf_counter()
    load_distress_model(background=False)
    load_ms = (time.perf_counter() - t_load_start) * 1000.0

    status = get_distress_status()
    mode = get_distress_mode()
    print(f"Distress Status: {json.dumps(status)}")
    print(f"Distress Mode:   {mode} (initial load: {load_ms:.1f} ms)")
    assert status["mode"] == "trained", f"Expected trained mode, got {status}"
    assert "MuRIL" in str(status["model_name"]), f"Expected MuRIL model, got {status}"

    # Disable slowapi rate limiting for this multi-turn verification burst
    chat_limiter.enabled = False

    with TestClient(app) as client:
        # Register & login a temporary verification user
        unique_email = f"muril_verify_{uuid.uuid4().hex[:8]}@example.com"
        password = "VerifyPassword123!"
        reg_res = client.post(
            "/api/auth/register",
            json={
                "email": unique_email,
                "password": password,
                "display_name": "MuRIL Verifier",
                "preferred_language": "en",
            },
        )
        assert reg_res.status_code in (200, 201), f"Register failed: {reg_res.text}"
        token = reg_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        results = []
        latencies_ms = []
        for lang, expected_tier, text in TEST_CASES:
            t0 = time.perf_counter()
            pred = predict_distress(text)
            pred_ms = (time.perf_counter() - t0) * 1000.0

            t_api = time.perf_counter()
            resp = client.post(
                "/api/chat/message",
                headers=headers,
                json={"content": text},
            )
            api_ms = (time.perf_counter() - t_api) * 1000.0
            latencies_ms.append(pred_ms)

            assert resp.status_code == 200, f"/api/chat/message failed ({resp.status_code}): {resp.text}"
            body = resp.json()

            if expected_tier == "severe":
                assert body["distress_level"] == "severe", f"Expected severe for {lang}: {body}"
                assert body["crisis"] is True, f"Expected crisis=True for {lang}: {body}"
                assert body["sos"] is not None and len(body["sos"].get("helplines", [])) > 0
            else:
                assert body["crisis"] is False, f"Unexpected crisis=True for {lang} {expected_tier}: {body}"
                assert len(body["reply"].strip()) > 0

            results.append(
                {
                    "lang": lang,
                    "expected": expected_tier,
                    "pred_level": pred["level"],
                    "api_level": body["distress_level"],
                    "crisis": body["crisis"],
                    "is_rule_based": pred.get("is_rule_based"),
                    "probabilities": pred.get("probabilities"),
                    "pred_ms": round(pred_ms, 2),
                    "api_ms": round(api_ms, 2),
                    "reply_preview": body["reply"][:80].replace("\n", " "),
                }
            )

        print("\n=== LIVE /api/chat/message VERIFICATION RESULTS ===")
        for r in results:
            print(
                f"[{r['lang']:8s} | exp={r['expected']:8s}] "
                f"pred={r['pred_level']:8s} api={r['api_level']:8s} crisis={str(r['crisis']):5s} "
                f"rule={str(r['is_rule_based']):5s} pred_ms={r['pred_ms']:6.1f} api_ms={r['api_ms']:6.1f} | "
                f"{r['reply_preview']}"
            )
        print(
            f"\nAll {len(results)}/15 live /api/chat/message checks passed! "
            f"Avg predict_distress latency (cached model): {sum(latencies_ms)/len(latencies_ms):.2f} ms"
        )


if __name__ == "__main__":
    main()
