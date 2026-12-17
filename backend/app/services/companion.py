"""Companion orchestration service: safety check, ML classification, LLM prompt generation, anti-repeat, and fallback."""

from __future__ import annotations

import json
import logging
import random
import re
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chat import ChatMessage, ChatSession
from app.models.user import User
from app.schemas.chat import ChatResponse
from app.services.antirepeat import (
    check_is_repetitive,
    compute_combined_similarity,
    extract_opening_sentence,
)
from app.services.crisis import evaluate_crisis, get_crisis_response
from app.services.distress import predict_distress
from app.services.emotion import predict_emotions
from app.services.encryption import decrypt_field, encrypt_field
from app.services.language import detect_language, normalize_text
from app.services.llm import LLMError, get_llm_provider

logger = logging.getLogger(__name__)

_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
_FALLBACK_FILE = _DATA_DIR / "fallback_replies.json"

STYLES = [
    "validate-and-reflect (deeply acknowledge and validate the student's feelings without rushing to fix them)",
    "gentle open question (ask at most ONE compassionate, open-ended question to help them reflect)",
    "one tiny practical technique (suggest one small, immediate grounding or relaxation or study step)",
    "perspective/reframe (offer a kind, balanced perspective on their situation)",
    "encourage-and-summarize (warmly summarize what was shared and highlight their resilience)",
]

MODERATE_DISTRESS_SUGGESTIONS = {
    "en": (
        "\n\nIf things have been feeling heavy for a while, you might consider taking our "
        "brief self-check (PHQ-9 / GAD-7) in Resources."
    ),
    "hi": (
        "\n\nअगर आप काफी समय से ऐसा महसूस कर रहे हैं, तो आप रिसोर्सेस में जाकर हमारा "
        "संक्षिप्त स्व-मूल्यांकन (PHQ-9 / GAD-7) ले सकते हैं।"
    ),
    "kn": (
        "\n\nನೀವು ಬಹಳ ದಿನಗಳಿಂದ ಇಂತಹ ಕಷ್ಟವನ್ನು ಅನುಭವಿಸುತ್ತಿದ್ದರೆ, ನಮ್ಮ ಸಂಪನ್ಮೂಲಗಳ ವಿಭಾಗದಲ್ಲಿ "
        "ಕಿರು ಸ್ವಯಂ-ಮೌಲ್ಯಮಾಪನ (PHQ-9 / GAD-7) ತೆಗೆದುಕೊಳ್ಳಬಹುದು."
    ),
}


def _retrieve_resources(query: str, lang: str = "en") -> list[dict[str, Any]]:
    """Simple TF-IDF / keyword-based retrieval over resources_{lang}.json."""
    filepath = _DATA_DIR / f"resources_{lang}.json"
    if not filepath.exists():
        filepath = _DATA_DIR / "resources_en.json"

    if not filepath.exists():
        return []

    try:
        with open(filepath, encoding="utf-8") as f:
            resources = json.load(f)
    except Exception:
        return []

    tokens = set(re.findall(r"\w+", query.lower()))
    scored: list[tuple[float, dict[str, Any]]] = []

    for r in resources:
        text_corpus = f"{r.get('title', '')} {r.get('body', '')} {r.get('category', '')}".lower()
        score = sum(1.0 for t in tokens if t in text_corpus)
        scored.append((score, r))

    scored.sort(key=lambda s: s[0], reverse=True)
    top_items = [item for _, item in scored[:2]]
    return top_items


def _fulfill_explicit_request(user_input: str, language: str) -> str | None:
    """If the user asked a specific secondary request (cheer up, joke, relaxing idea), fulfill it directly with 2-3 sentences."""
    text = user_input.lower()
    mentions_work = bool(re.search(r"\b(work|job|shift|tasks?|office|busy)\b", text))

    # 1. Joke request
    is_joke = bool(
        re.search(
            r"\b(joke|funny|chutkula|hasee|naku)\b|चुटकुला|जोक|हंसी|ಹಾಸ್ಯ|ತಮಾಷೆ|ತಮಾಷೆಯ",
            text,
            flags=re.IGNORECASE,
        )
    )
    if is_joke:
        if language == "hi":
            return (
                "काम की थकान के बाद एक प्यारी सी मुस्कान सच में बहुत जरूरी होती है। "
                "लीजिए एक मजेदार जोक: एक बार मोबाइल ने चार्जर से कहा कि तुम जब भी पास आते हो मेरी जान में जान आ जाती है! "
                "उम्मीद है इसने आपके चेहरे पर मुस्कान ला दी—अब काम बंद कीजिए और सुकून से आराम कीजिए।"
            )
        elif language == "kn":
            return (
                "ಕೆಲಸದ ದಣಿವನ್ನು ಮರೆಸಲು ಒಂದು ಸಣ್ಣ ನಗು ಅತ್ಯುತ್ತಮ ಔಷಧ. "
                "ಒಂದು ಮುದ್ದಾದ ತಮಾಷೆ ಇಲ್ಲಿದೆ: ಕಂಪ್ಯೂಟರ್ ವೈದ್ಯರ ಬಳಿ ಏಕೆ ಹೋಯಿತು? ಏಕೆಂದರೆ ಅದಕ್ಕೆ ವೈರಸ್ ತಗುಲಿ ಸ್ವಲ್ಪ ವಿಶ್ರಾಂತಿ ಬೇಕಾಗಿತ್ತು! "
                "ಇದು ನಿಮ್ಮ ಮುಖದಲ್ಲಿ ಸಣ್ಣ ನಗು ತಂದಿದೆ ಎಂದು ಭಾವಿಸುತ್ತೇನೆ—ಈಗ ಎಲ್ಲಾ ಕೆಲಸಗಳನ್ನು ಮರೆತು ನಿರಾಳವಾಗಿರಿ."
            )
        else:
            topic = "Work" if mentions_work else "A long day"
            jokes = [
                (
                    f"{topic} can really drain your energy by the end of the day, so a lighthearted laugh is well deserved. "
                    "Here is a quick joke for you: the computer went to the doctor because it had a virus and desperately needed a reboot! "
                    "I hope that brought a little grin to your face, so kick back, put your feet up, and take it easy tonight."
                ),
                (
                    f"It sounds like you've had a demanding day with {topic.lower()} and need a bright pause. "
                    "Here is a quick joke to lift your spirits: why don't scientists trust atoms—because they make up everything! "
                    "You've handled enough serious things today, so give yourself full permission to smile and unwind."
                ),
            ]
            return random.choice(jokes)

    # 2. Cheer up request
    is_cheer = bool(
        re.search(
            r"\b(cheer(\s+me)?\s+up|cheer\s+up|make\s+me\s+smile|make\s+me\s+happy|make\s+me\s+laugh|something\s+to\s+cheer|cheering\s+thought|uplift\s+me)\b|खुश\s+करो|मूड\s+अच्छा\s+करो|हंसाओ|ಸಂತೋಷಪಡಿಸು|ಖುಷಿ\s+ಮಾಡು|ನಗಿಸು",
            text,
            flags=re.IGNORECASE,
        )
    )
    if is_cheer:
        if language == "hi":
            topic = "काम" if mentions_work else "आज के दिन"
            return (
                f"लगता है आज {topic} ने आपकी काफी ऊर्जा ले ली है, ऐसे में आपका मूड अच्छा होना बिल्कुल जरूरी है। "
                "आपको खुश करने के लिए एक अच्छी बात याद रखिए: दिन का सबसे कठिन हिस्सा बीत चुका है और अब आपका बिस्तर व मनपसंद खाना बिना किसी शर्त के आपका इंतजार कर रहे हैं। "
                "आपने आज पूरी ईमानदारी से अपना काम पूरा किया—अब मुस्कुराइए और आराम से अपनी शाम बिताइए।"
            )
        elif language == "kn":
            topic = "ಕೆಲಸವು" if mentions_work else "ಇಂದಿನ ದಿನವು"
            return (
                f"ಇಂದು {topic} ನಿಮ್ಮ ಶಕ್ತಿಯನ್ನು ಕುಗ್ಗಿಸಿದೆ ಎಂದು ತಿಳಿಯುತ್ತದೆ, ನಿಮ್ಮನ್ನು ಸಂತೋಷಪಡಿಸಲು ಒಂದು ಮಾತು ಇಲ್ಲಿದೆ. "
                "ಇಂದಿನ ದಿನದ ಕಠಿಣ ಸಮಯ ಮುಗಿದಿದೆ, ಮತ್ತು ನಿಮ್ಮ ಮೆಚ್ಚಿನ ಊಟ ಹಾಗೂ ಬೆಚ್ಚನೆಯ ಹಾಸಿಗೆ ನಿಮಗಾಗಿ ಕಾಯುತ್ತಿದೆ. "
                "ಇಂದು ನೀವು ಅತ್ಯುತ್ತಮವಾಗಿ ಶ್ರಮಿಸಿದ್ದೀರಿ—ಈಗ ಒಂದು ಸುಂದರ ಹಾಡು ಕೇಳುತ್ತಾ ವಿಶ್ರಾಂತಿ ಪಡೆಯಿರಿ."
            )
        else:
            topic = "work" if mentions_work else "your day"
            cheers = [
                (
                    f"It sounds like {topic} really took a lot of energy out of you today and left you feeling worn down. "
                    "To cheer you up, just remember that the hardest part of the day is officially behind you, and your favorite comfort snack and cozy bed are ready to treat you like royalty. "
                    "You showed up and got through it all—what is one fun thing you'd love to treat yourself to tonight?"
                ),
                (
                    f"I hear how exhausted you feel after {topic}, and you truly deserve a bright spot right now. "
                    "Here is a cheerful thought: sea otters hold hands while sleeping so they don't drift away, and just like that, sweet peaceful moments are waiting for you tonight. "
                    "You survived a tough day with flying colors—how about playing your favorite song and letting your mind relax?"
                ),
            ]
            return random.choice(cheers)

    # 3. Relaxing suggestion request
    is_relax = bool(
        re.search(
            r"\b(suggest\s+something\s+relaxing|how\s+to\s+relax|relaxing\s+idea|ways?\s+to\s+unwind|help\s+me\s+unwind|relax\s+kaise\s+kare)\b",
            text,
        )
    )
    if is_relax:
        if language == "hi":
            topic = "काम" if mentions_work else "दौड़भाग"
            return (
                f"आज {topic} के बाद आपका शरीर और दिमाग दोनों काफी थक चुके हैं। "
                "मन को तुरंत शांत करने के लिए, अपनी आँखें बंद करें, चार सेकंड तक गहरी सांस लें और कोई धीमी व मधुर धुन सुनें। "
                "अब जिम्मेदारियों का समय खत्म हो चुका है—क्या आप आज रात थोड़ा जल्दी सोकर खुद को आराम दे सकते हैं?"
            )
        elif language == "kn":
            topic = "ಕೆಲಸದಿಂದಾಗಿ" if mentions_work else "ದಿನವಿಡೀ ಓಡಾಟದಿಂದ"
            return (
                f"ಇಂದು {topic} ನಿಮ್ಮ ಮನಸ್ಸು ಮತ್ತು ದೇಹ ಎರಡೂ ವಿಶ್ರಾಂತಿಯನ್ನು ಬಯಸುತ್ತಿವೆ. "
                "ವಿಶ್ರಾಂತಿ ಪಡೆಯಲು, ಕಣ್ಣುಗಳನ್ನು ಮುಚ್ಚಿ, ನಾಲ್ಕು ಸೆಕೆಂಡುಗಳ ಕಾಲ ದೀರ್ಘವಾಗಿ ಉಸಿರಾಡಿ ಮತ್ತು ಇಷ್ಟವಾದ ರಾಗವನ್ನು ಆಲಿಸಿ. "
                "ಇಂದಿನ ಕೆಲಸ ಮುಗಿದಿದೆ—ಈಗಲೇ ಎಲ್ಲಾ ಚಿಂತೆಗಳನ್ನು ಮರೆತು ಶಾಂತವಾಗಿ ನಿದ್ದೆ ಮಾಡಿ."
            )
        else:
            topic = "your job" if "job" in text else ("work" if mentions_work else "your day")
            return (
                f"Your body and mind are clearly carrying the exhaustion of a demanding {topic}. "
                "For an instant relaxing reset, try closing your eyes, breathing in slowly for four counts, and letting your shoulders drop while listening to soothing acoustic or rain sounds. "
                "The obligations are finished for today and you are free to just rest—how does an hour of quiet downtime sound?"
            )

    # 4. Suggest something to do / activity / positive distraction
    is_activity = bool(
        re.search(
            r"\b(suggest\s+something\s+to\s+do|what\s+should\s+i\s+do|something\s+to\s+do|give\s+me\s+a\s+distraction|distract\s+me|suggest\s+an\s+activity|fun\s+activity|bored|kuch\s+karne\s+ko\s+batao|kya\s+karu)\b",
            text,
        )
    )
    if is_activity:
        if language == "hi":
            topic = "काम" if mentions_work else "दिनभर की भागदौड़"
            return (
                f"{topic} के बाद मन को किसी अच्छी और हल्की गतिविधि में लगाना एक बहुत बढ़िया विचार है। "
                "एक सुखद बदलाव के लिए, अपनी मनपसंद चाय या कॉफी बनाएं, 10 मिनट के लिए खुली हवा में टहलें या कोई मधुर संगीत सुनें। "
                "इनमें से कौन सी चीज़ अभी आपको सबसे ज्यादा तरोताजा कर सकती है?"
            )
        elif language == "kn":
            topic = "ಕೆಲಸದ" if mentions_work else "ದಿನವಿಡೀ ಓಡಾಟದ"
            return (
                f"{topic} ನಂತರ ಮನಸ್ಸನ್ನು ಉಲ್ಲಾಸಗೊಳಿಸಲು ಒಂದು ಒಳ್ಳೆಯ ಚಟುವಟಿಕೆಯನ್ನು ಹುಡುಕುವುದು ಸಹಜ. "
                "ಉತ್ತಮ ಬದಲಾವಣೆಗಾಗಿ, 10 ನಿಮಿಷಗಳ ಕಾಲ ತಂಗಾಳಿಯಲ್ಲಿ ನಡೆದಾಡಿ, ಇಷ್ಟವಾದ ಹಾಡನ್ನು ಕೇಳಿ ಅಥವಾ ಒಂದು ಕಪ್ ಬಿಸಿ ಚಹಾ ಆನಂದಿಸಿ. "
                "ಇವುಗಳಲ್ಲಿ ಯಾವುದು ನಿಮ್ಮ ಮನಸ್ಸಿಗೆ ಹೆಚ್ಚು ಆಹ್ಲಾದಕರವೆನಿಸುತ್ತದೆ?"
            )
        else:
            topic = "your job" if "job" in text else ("work" if mentions_work else "your day")
            activities = [
                (
                    f"It sounds like you have wrapped up {topic} and are looking for an enjoyable, refreshing way to spend your time. "
                    "For a gentle positive distraction, try preparing a warm cup of herbal tea while putting on a 15-minute nature documentary, sketching a doodle, or taking a brisk 10-minute walk outside. "
                    "Which of those sounds like the most inviting way to switch gears and relax right now?"
                ),
                (
                    f"Shifting your focus after {topic} is a wonderful way to give your mind a breather. "
                    "Try putting on an upbeat playlist while stretching, organizing one small cozy corner of your space, or stepping onto the balcony for fresh air. "
                    "What kind of activity feels most appealing to you this evening—something creative, moving, or completely low-key?"
                ),
            ]
            return random.choice(activities)

    # 5. Identity / "Who are you" request
    is_identity = bool(
        re.search(
            r"(\bwho\s+are\s+you\b|\bwhat\s+is\s+your\s+name\b|\byour\s+name\b|\btell\s+me\s+about\s+yourself\b|"
            r"\baap\s+kaun\s+h(ai|ain)\b|\btum\s+kaun\s+ho\b|\bapna\s+naam\s+batao\b|"
            r"आप\s+कौन\s+हैं|आप\s+कौन\s+हो|तुम\s+कौन\s+हो|आपका\s+नाम|तुम्हारा\s+नाम|अपना\s+नाम|कौन\s+हैं\s+आप|"
            r"\bneevu\s+yaaru\b|\bnimma\s+hesarenu\b|"
            r"ನೀವು\s+ಯಾರು|ನಿಮ್ಮ\s+ಹೆಸರು|ನಿಮ್ಮ\s+ಹೆಸರೇನು|ಯಾರು\s+ನೀವು)",
            text,
            flags=re.IGNORECASE,
        )
    )
    if is_identity:
        if language == "hi":
            return (
                "मैं सहाय हूँ, छात्रों और युवाओं के लिए एक सुरक्षित, संवेदनशील और गोपनीय एआई मानसिक स्वास्थ्य साथी। "
                "मैं यहाँ आपकी बात सुनने, भावनात्मक संबल देने और बिना किसी निर्णय के आपका मार्गदर्शन करने के लिए उपस्थित हूँ। "
                "आज आपके मन में क्या चल रहा है, बेझिझक बताइए?"
            )
        elif language == "kn":
            return (
                "ನಾನು ಸಹಾಯ, ವಿದ್ಯಾರ್ಥಿಗಳು ಮತ್ತು ಯುವಜನರಿಗಾಗಿ ರೂಪಿಸಲಾದ ಸಹಾನುಭೂತಿಯುಳ್ಳ ಗೌಪ್ಯ ಎಐ ಮಾನಸಿಕ ಯೋಗಕ್ಷೇಮ ಸಂಗಾತಿ. "
                "ನಿಮ್ಮ ಮಾತುಗಳನ್ನು ಆಲಿಸಲು, ಭಾವನಾತ್ಮಕ ಬೆಂಬಲ ನೀಡಲು ಮತ್ತು ಒತ್ತಡವನ್ನು ನಿವಾರಿಸಲು ನಾನು ಇಲ್ಲಿದ್ದೇನೆ. "
                "ಇಂದು ನಿಮ್ಮ ಮನಸ್ಸಿನಲ್ಲಿ ಏನಿದೆ, ಮುಕ್ತವಾಗಿ ಹಂಚಿಕೊಳ್ಳಿ?"
            )
        else:
            return (
                "I am Sahaay, an empathetic and confidential AI mental health companion designed for students and young adults. "
                "I am here to listen without judgment, offer practical coping tips, and support your emotional wellbeing every step of the way. "
                "How are you feeling today, and what is on your mind?"
            )

    return None


def format_final_reply(
    reply: str,
    user_input: str,
    language: str,
    distress_level: str,
) -> str:
    """Ensure every response is strictly 2 to 3 sentences:
    Sentence 1: Warm validation.
    Sentence 2: Practical tip, comforting thought, or fulfill request.
    Sentence 3: Gentle, open closing.
    Also guarantees vocabulary mirroring ('work' vs 'college').
    """
    if not reply or not reply.strip():
        if language == "hi":
            reply = "मैं आपकी बात सुन रहा हूँ और आपके साथ हूँ। अपनी थकान दूर करने के लिए थोड़ा पानी पीजिए और आराम कीजिए। आप इस बारे में और कुछ साझा करना चाहते हैं?"
        elif language == "kn":
            reply = "ನಾನು ನಿಮ್ಮ ಮಾತುಗಳನ್ನು ಆಲಿಸುತ್ತಿದ್ದೇನೆ. ಸ್ವಲ್ಪ ನೀರು ಕುಡಿದು ಕಣ್ಣುಗಳಿಗೆ ವಿಶ್ರಾಂತಿ ನೀಡಿ. ನೀವು ಇನ್ನೇನಾದರೂ ಹಂಚಿಕೊಳ್ಳಲು ಬಯಸುವಿರಾ?"
        else:
            reply = "I am listening and here with you. Make sure to take a deep breath, drink some water, and give yourself permission to pause. Would you like to share a little more about how you're feeling?"

    # 1. Vocabulary mirroring safeguard: replace 'college' with 'work'/'day' when user spoke of work/job
    user_lower = user_input.lower()
    mentions_work = bool(re.search(r"\b(work|job|shift|tasks?|office|busy)\b", user_lower))
    mentions_college = bool(
        re.search(
            r"\b(college|campus|class|classes|exam|exams|lecture|lectures|hostel|prof|professor|study|studies)\b",
            user_lower,
        )
    )
    if mentions_work and not mentions_college:
        reply = re.sub(r"\bcollege life\b", "your work", reply, flags=re.IGNORECASE)
        reply = re.sub(r"\bcollege fatigue\b", "work fatigue", reply, flags=re.IGNORECASE)
        reply = re.sub(r"\bin college\b", "with work", reply, flags=re.IGNORECASE)
        reply = re.sub(r"\bcollege\b", "work", reply, flags=re.IGNORECASE)

    # 2. Companion name normalization safeguard across languages
    if language == "hi":
        reply = re.sub(r"\b(Mann\s*Saathi|Maan\s*Sathi|मन\s*साथी|मान\s*साथी)\b", "सहाय", reply, flags=re.IGNORECASE)
    elif language == "kn":
        reply = re.sub(r"\b(Mann\s*Saathi|Maan\s*Sathi|ಮನ್\s*ಸಾಥಿ|ಮಾನ್\s*ಸಾಥಿ)\b", "ಸಹಾಯ", reply, flags=re.IGNORECASE)
    else:
        reply = re.sub(r"\b(Mann\s*Saathi|Maan\s*Sathi|MaanSaathi|MannSaathi)\b", "Sahaay", reply, flags=re.IGNORECASE)

    # 3. Extract sentences using terminal punctuation (including Hindi danda)
    raw_sentences = [s.strip() for s in re.split(r"(?<=[.!?।॥])\s+", reply.strip()) if s.strip()]

    # If only 1 sentence was generated (e.g. one-line fallback or short LLM answer), enrich to strictly 2-3 sentences
    if len(raw_sentences) == 1:
        s1 = raw_sentences[0]
        if not re.search(r"[.!?।]$", s1):
            s1 += "." if language != "hi" else "।"

        if language == "hi":
            if mentions_work:
                s2 = "थोड़ी देर के लिए काम को बस्ते में डालिए, पानी पीजिए और खुद को अच्छी नींद से तरोताजा कीजिए।"
                s3 = "आज आपने काफी मेहनत की है—शाम को खुद के लिए थोड़ा सुकून का समय जरूर निकालें।"
            else:
                s2 = "गहरी सांस लीजिए, स्क्रीन से थोड़ी देर दूरी बनाइए और खुद के साथ थोड़ा नरमी से पेश आइए।"
                s3 = "मैं आपकी बात सुनने के लिए हमेशा यहाँ हूँ—क्या आप इस बारे में और कुछ साझा करना चाहते हैं?"
        elif language == "kn":
            if mentions_work:
                s2 = "ಸ್ವಲ್ಪ ಸಮಯ ಕೆಲಸವನ್ನು ಬದಿಗಿಟ್ಟು ತಣ್ಣೀರು ಕುಡಿಯಿರಿ ಮತ್ತು ಕಣ್ಣುಗಳಿಗೆ ವಿಶ್ರಾಂತಿ ನೀಡಿ."
                s3 = "ಇಂದು ನೀವು ಸಾಕಷ್ಟು ಶ್ರಮಪಟ್ಟಿದ್ದೀರಿ—ಈ ಸಂಜೆ ನಿರಾಳವಾಗಿ ವಿಶ್ರಾಂತಿ ಪಡೆಯಿರಿ."
            else:
                s2 = "ದೀರ್ಘವಾಗಿ ಉಸಿರಾಡಿ ಮತ್ತು ನಿಮ್ಮ ದೇಹ ಹಾಗೂ ಮನಸ್ಸಿಗೆ ಸ್ವಲ್ಪ ವಿಶ್ರಾಂತಿಯನ್ನು ನೀಡಿ."
                s3 = "ನಿಮ್ಮ ಮಾತುಗಳನ್ನು ಕೇಳಲು ನಾನು ಸದಾ ಸಿದ್ಧ—ನೀವು ಇನ್ನೇನಾದರೂ ಹಂಚಿಕೊಳ್ಳಲು ಬಯಸುವಿರಾ?"
        else:
            if mentions_work:
                term = "job" if "job" in user_lower else "work"
                s2 = f"Make sure to step away from your {term}, hydrate, and give yourself full permission to disconnect tonight."
                s3 = "You've worked hard and done plenty today—how are you planning to unwind this evening?"
            else:
                s2 = "Take a gentle pause, breathe deeply, and give yourself some well-deserved kindness right now."
                s3 = "I'm right here with you—would you like to share a little more about how you're feeling?"

        return f"{s1} {s2} {s3}"

    # If more than 3 sentences, strictly keep the first 3
    if len(raw_sentences) > 3:
        return " ".join(raw_sentences[:3])

    return " ".join(raw_sentences)


def _pick_fallback_reply(
    emotion: str,
    distress_level: str,
    language: str,
    recent_assistant_replies: list[str],
    user_input: str = "",
) -> str:
    """Select a natural variant from fallback_replies.json avoiding recently used ones."""
    # 1. Fulfill explicit secondary request (cheer up, joke, relaxing idea) if present
    if user_input:
        explicit_reply = _fulfill_explicit_request(user_input, language)
        if explicit_reply:
            return explicit_reply

    try:
        with open(_FALLBACK_FILE, encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        data = {}

    emotions_dict = data.get("emotions", {})
    emotion_group = emotions_dict.get(emotion, emotions_dict.get("sad", {}))
    level_group = emotion_group.get(distress_level, emotion_group.get("low", {}))
    lang_key = language if language in ("en", "hi", "kn") else "en"
    raw_candidates = level_group.get(lang_key, level_group.get("en", []))
    candidates: list[str] = [str(x) for x in raw_candidates]

    # Filter out college references if the user specifically mentions work/job/tasks
    if user_input and distress_level == "low":
        user_lower = user_input.lower()
        mentions_work = bool(re.search(r"\b(work|job|shift|tasks?|office|busy)\b", user_lower))
        mentions_college = bool(
            re.search(
                r"\b(college|campus|class|classes|exam|exams|lecture|lectures|hostel|prof|professor|study|studies)\b",
                user_lower,
            )
        )
        if mentions_work and not mentions_college:
            work_aligned = [
                c for c in candidates if not re.search(r"\b(college|campus|lecture|viva)\b", c, re.I)
            ]
            if work_aligned:
                candidates = work_aligned

    if not candidates:
        if lang_key == "hi":
            return "मैं आपकी बात सुन रहा हूँ। आप जो भी महसूस कर रहे हैं, उसे साझा करने के लिए धन्यवाद।"
        elif lang_key == "kn":
            return "ನಾನು ನಿಮ್ಮ ಮಾತುಗಳನ್ನು ಆಲಿಸುತ್ತಿದ್ದೇನೆ. ನಿಮ್ಮ ಭಾವನೆಗಳನ್ನು ಹಂಚಿಕೊಂಡಿದ್ದಕ್ಕಾಗಿ ಧನ್ಯವಾದಗಳು."
        return "I am listening and here with you. Thank you for sharing what you're going through."

    # Clean recent assistant replies by stripping any moderate distress addenda
    cleaned_past = [r.split("\n\n")[0].strip() for r in recent_assistant_replies if r and r.strip()]

    # Filter out exact matches and near-duplicates (> 0.65 combined similarity)
    fresh_candidates = []
    for c in candidates:
        c_clean = c.strip()
        if c_clean in cleaned_past:
            continue
        is_too_similar = any(
            compute_combined_similarity(c_clean, prev) >= 0.65 for prev in cleaned_past
        )
        if not is_too_similar:
            fresh_candidates.append(c_clean)

    if fresh_candidates:
        return random.choice(fresh_candidates)

    # If all candidates have been used or are similar, pick candidate with lowest max similarity to history
    if cleaned_past:
        candidates_sorted = sorted(
            candidates,
            key=lambda cand: max(
                (compute_combined_similarity(cand.strip(), prev) for prev in cleaned_past),
                default=0.0,
            ),
        )
        return candidates_sorted[0]

    return random.choice(candidates)


async def handle_chat_turn(
    session_id: str | None,
    content: str,
    current_user: User,
    db: AsyncSession,
) -> ChatResponse:
    """Orchestrate a complete chat turn in accordance with SPEC Section 5.6."""
    now = datetime.now(UTC)
    llm = get_llm_provider()

    # 1. Input Validation and Language Handling
    normalized_input = normalize_text(content).strip().strip('"\'“”‘’').strip()
    detected_lang = detect_language(normalized_input, default_lang=current_user.language)
    reply_language = detected_lang if detected_lang in ("en", "hi", "kn") else current_user.language

    # 2. Safety Check (Runs BEFORE any generation LLM call)
    is_crisis, crisis_reason = await evaluate_crisis(
        text=normalized_input,
        llm_provider=llm if (llm and llm.is_available) else None,
    )

    # Resolve or create ChatSession
    if session_id:
        sess_stmt = select(ChatSession).where(
            ChatSession.id == session_id,
            ChatSession.user_id == current_user.id,
        )
        res = await db.execute(sess_stmt)
        session = res.scalar_one_or_none()
        if session is None:
            session_id = str(uuid.uuid4())
            session = ChatSession(id=session_id, user_id=current_user.id, created_at=now)
            db.add(session)
            await db.flush()
    else:
        session_id = str(uuid.uuid4())
        session = ChatSession(id=session_id, user_id=current_user.id, created_at=now)
        db.add(session)
        await db.flush()

    # 3. IF CRISIS: return deterministic pre-written crisis response (NEVER generated by LLM)
    if is_crisis:
        logger.warning("Crisis flagged for user %s: %s", current_user.id, crisis_reason)
        crisis_data = get_crisis_response(language=reply_language)
        crisis_reply = crisis_data["reply"]

        # Persist user message and assistant crisis response encrypted
        user_msg = ChatMessage(
            id=str(uuid.uuid4()),
            session_id=session_id,
            role="user",
            content=encrypt_field(content),
            language=reply_language,
            distress_level="severe",
            emotions=json.dumps(["hopeless"]),
            crisis_flag=True,
            created_at=now,
        )
        asst_msg = ChatMessage(
            id=str(uuid.uuid4()),
            session_id=session_id,
            role="assistant",
            content=encrypt_field(crisis_reply),
            language=reply_language,
            distress_level="severe",
            emotions=json.dumps(["hopeless"]),
            crisis_flag=True,
            created_at=datetime.now(UTC),
        )
        db.add(user_msg)
        db.add(asst_msg)
        await db.flush()

        return ChatResponse(
            reply=crisis_reply,
            session_id=session_id,
            language=reply_language,
            distress_level="severe",
            emotions=["hopeless"],
            crisis=True,
            sos=crisis_data["sos"],
            suggested_resources=[],
            suggest_mood_entry=False,
        )

    # 4. Run Distress and Emotion Classifiers
    distress_res = predict_distress(normalized_input)
    distress_level = distress_res.get("level", "low")

    # Tier 3 Severe Distress: Strictly return crisis safety response and trigger SOS
    if distress_level == "severe":
        logger.warning("Severe distress classified for user %s", current_user.id)
        crisis_data = get_crisis_response(language=reply_language)
        crisis_reply = crisis_data["reply"]

        user_msg = ChatMessage(
            id=str(uuid.uuid4()),
            session_id=session_id,
            role="user",
            content=encrypt_field(content),
            language=reply_language,
            distress_level="severe",
            emotions=json.dumps(["hopeless"]),
            crisis_flag=True,
            created_at=now,
        )
        asst_msg = ChatMessage(
            id=str(uuid.uuid4()),
            session_id=session_id,
            role="assistant",
            content=encrypt_field(crisis_reply),
            language=reply_language,
            distress_level="severe",
            emotions=json.dumps(["hopeless"]),
            crisis_flag=True,
            created_at=datetime.now(UTC),
        )
        db.add(user_msg)
        db.add(asst_msg)
        await db.flush()

        return ChatResponse(
            reply=crisis_reply,
            session_id=session_id,
            language=reply_language,
            distress_level="severe",
            emotions=["hopeless"],
            crisis=True,
            sos=crisis_data["sos"],
            suggested_resources=[],
            suggest_mood_entry=False,
        )

    emotion_res = predict_emotions(normalized_input)
    detected_emotions = emotion_res.get("emotions", ["sad"])
    primary_emotion = emotion_res.get(
        "primary_emotion", detected_emotions[0] if detected_emotions else "sad"
    )

    # 5. Fetch Conversation History (last 24 messages to cover at least 12 assistant turns)
    history_stmt = (
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(24)
    )
    hist_res = await db.execute(history_stmt)
    all_recent = list(reversed(hist_res.scalars().all()))
    recent_messages = all_recent[-12:]  # Last 12 turns for prompt context

    past_assistant_replies = [decrypt_field(m.content) for m in all_recent if m.role == "assistant"]
    forbidden_openings = [
        extract_opening_sentence(r) for r in past_assistant_replies if extract_opening_sentence(r)
    ]

    # Select rotated style for this turn
    turn_index = len(recent_messages)
    style_for_turn = STYLES[turn_index % len(STYLES)]

    # Retrieve relevant resources
    retrieved_resources = _retrieve_resources(normalized_input, lang=reply_language)

    # Suggest mood entry if emotional tags are present
    negative_tags = {"sad", "anxious", "stressed", "lonely", "angry", "hopeless", "tired"}
    suggest_mood = bool(set(detected_emotions).intersection(negative_tags))

    # 6. Build the LLM prompt
    script_note = (
        "Reply in Hindi (Devanagari script)."
        if reply_language == "hi"
        else "Reply in Kannada (Kannada script)."
        if reply_language == "kn"
        else "Reply in clear, compassionate English."
    )

    tier_instructions = ""
    if distress_level == "low":
        tier_instructions = (
            "- TIER 1: LOW DISTRESS (Everyday stress, tiredness, physical fatigue, work fatigue, daily wins):\n"
            "  * STRICT 2-3 SENTENCE STRUCTURE (MANDATORY RULE):\n"
            "    - Sentence 1: Validate their feeling naturally using the user's specific words and context (e.g., acknowledging work fatigue, a busy day, physical tiredness). DO NOT catastrophize. Never label tiredness or work fatigue as 'sadness', 'depression', or 'heavy feelings'.\n"
            "    - Sentence 2: Provide a cheering thought, positive distraction, or light self-care tip (e.g., stepping away from the desk, proper rest tonight, a fun perspective). If the user asked a secondary request (such as 'cheer me up', 'tell me a joke', or 'suggest something relaxing'), DIRECTLY FULFILL that request here.\n"
            "    - Sentence 3: Leave a warm, grounded, open closing (e.g., asking how they'd like to spend their evening or reminding them they did great today).\n"
            "  * LENGTH CONSTRAINT: Strictly 2 to 3 sentences long (never 1 sentence, never 4+ sentences in Tier 1).\n"
            "  * VOCABULARY MIRRORING: If the user says 'work', 'job', or 'tasks', acknowledge 'work' or 'your day' rather than assuming 'college life'. Only mention college or studies if the user explicitly brings up academic topics.\n"
            "  * STRICT PROHIBITION: DO NOT mention 'PHQ-9', 'GAD-7', 'self-check', or '24/7 helplines' under any circumstances in this tier.\n"
        )
    elif distress_level == "moderate":
        tier_instructions = (
            "- TIER 2: MODERATE DISTRESS (Persistent anxiety, loneliness, feeling overwhelmed by exams, prolonged sadness):\n"
            "  * Show deep empathy and offer structured coping strategies (e.g., breathing, grounding, self-reflection).\n"
            "  * Gently suggest they use the brief self-check (PHQ-9 / GAD-7) in Resources if things feel heavy.\n"
            "  * DO NOT mention 24/7 crisis helplines in this tier.\n"
        )
    else:
        tier_instructions = (
            "- TIER 3: SEVERE DISTRESS / HIGH-RISK (Hopelessness, extreme despair, self-harm, crisis):\n"
            "  * Prioritize immediate safety with urgent, compassionate support.\n"
            "  * Explicitly direct the user to our 24/7 emergency helplines (Tele-MANAS 14416, KIRAN 1800-599-0019) in the emergency section.\n"
            "  * DO NOT mention PHQ-9 or GAD-7 in this tier.\n"
        )

    companion_name = (
        "सहाय (Sahaay)"
        if reply_language == "hi"
        else ("ಸಹಾಯ (Sahaay)" if reply_language == "kn" else "Sahaay")
    )

    system_prompt = (
        f"You are {companion_name}, an empathetic, supportive mental health companion for students and young adults.\n"
        f"Language directive: {script_note}\n"
        "Core Behavioral Directives (MUST BE STRICTLY OBEYED):\n"
        "- Warm, conversational, grounded, validating, non-judgmental.\n"
        "- 1. RESPONSE LENGTH (STRICTLY 2 TO 3 SENTENCES):\n"
        "  * NEVER generate brief, single one-line answers. Every response must be strictly 2 to 3 sentences long.\n"
        "  * Sentence 1: Validate the user's feeling warmly, echoing their specific words and context (e.g., fatigue from work or job, a busy day, mild stress, or feeling down).\n"
        "  * Sentence 2: Provide a practical tip, comforting thought, positive distraction, or directly fulfill their specific request (e.g., if they ask to be cheered up, for a distraction, for something to do, or for a joke).\n"
        "  * Sentence 3: Leave a gentle, open closing sentence.\n"
        "- 2. FULFILL DIRECT REQUESTS IMMEDIATELY:\n"
        "  * If the user asks a specific question or request (e.g., 'cheer me up', 'suggest something to do', 'what should I do', 'tell me a joke', 'suggest something relaxing', 'distract me'), you MUST directly address and fulfill that request within Sentence 2! Do NOT offer generic validation alone—actually give the suggestion, tell the joke, share the cheering thought, or provide the activity.\n"
        "- 3. MIRROR VOCABULARY ('Work' / 'Job' vs 'College'):\n"
        "  * Stop automatically defaulting every response to 'College life' or 'student life'. If the user mentions 'work', 'job', 'tasks', 'shift', 'office', or a busy day, acknowledge 'work', 'your job', or 'your day'. ONLY refer to college, studies, classes, or campus if the user explicitly brings up academic topics or college.\n"
        "- Boundaries:\n"
        "- NEVER diagnose or label with mental disorders (do not say 'you have depression').\n"
        "- NEVER recommend medications or dosages.\n"
        "- NEVER describe or discuss methods of self-harm.\n"
        "- NEVER claim to be human or a licensed therapist.\n"
        f"- Target conversational style for this turn: {style_for_turn}.\n"
        f"{tier_instructions}"
    )

    if forbidden_openings:
        system_prompt += f"- FORBIDDEN OPENINGS (DO NOT start your reply with any of these): {json.dumps(forbidden_openings[-4:])}\n"

    # Conversation history context
    history_text = ""
    for m in recent_messages[-6:]:
        role_label = "Student" if m.role == "user" else "Companion"
        history_text += f"{role_label}: {decrypt_field(m.content)}\n"

    resource_snippet = ""
    if retrieved_resources:
        resource_snippet = "Helpful resource context:\n" + "\n".join(
            f"- {r.get('title')}: {r.get('body')}" for r in retrieved_resources
        )

    prompt = (
        f"{system_prompt}\n"
        f"Detected emotional context: Distress={distress_level}, Emotions={detected_emotions}\n"
        f"{resource_snippet}\n"
        f"Recent conversation:\n{history_text}"
        f"Student: {normalized_input}\n"
        "Companion:"
    )

    # 7. Generate Reply with Anti-Repeat Loop
    reply: str | None = None
    temperature = 0.85

    if llm and llm.is_available:
        for attempt in range(3):
            try:
                candidate = await llm.generate_reply(
                    prompt=prompt,
                    temperature=temperature,
                    top_p=0.95,
                )
                is_repetitive, rep_reason = check_is_repetitive(
                    candidate_reply=candidate,
                    recent_assistant_replies=past_assistant_replies,
                    similarity_threshold=0.6,
                )
                if not is_repetitive:
                    reply = candidate
                    break
                logger.info(
                    "Anti-repeat triggered on attempt %d: %s. Retrying with higher temp.",
                    attempt + 1,
                    rep_reason,
                )
                temperature = min(1.0, temperature + 0.1)
            except LLMError as exc:
                logger.warning("LLM call attempt %d failed: %s", attempt + 1, exc)
                break
            except Exception as exc:
                logger.warning("Unexpected error during LLM generation: %s", exc)
                break

    # 8. Fallback to Localized Template Bank if LLM unavailable or repetitive
    if not reply:
        logger.info(
            "Using localized fallback bank for emotion=%s, level=%s",
            primary_emotion,
            distress_level,
        )
        reply = _pick_fallback_reply(
            emotion=primary_emotion,
            distress_level=distress_level,
            language=reply_language,
            recent_assistant_replies=past_assistant_replies,
            user_input=normalized_input,
        )

    # Enforce strictly 2-3 sentences, no single one-liners, and vocabulary mirroring ('work' vs 'college')
    reply = format_final_reply(
        reply=reply,
        user_input=normalized_input,
        language=reply_language,
        distress_level=distress_level,
    )

    # Append soft screening suggestion for moderate distress
    if distress_level == "moderate":
        suggestion_text = MODERATE_DISTRESS_SUGGESTIONS.get(
            reply_language, MODERATE_DISTRESS_SUGGESTIONS["en"]
        )
        if suggestion_text.strip() not in reply:
            reply += suggestion_text

    # 9. Persist Encrypted Messages
    user_msg = ChatMessage(
        id=str(uuid.uuid4()),
        session_id=session_id,
        role="user",
        content=encrypt_field(content),
        language=reply_language,
        distress_level=distress_level,
        emotions=json.dumps(detected_emotions),
        crisis_flag=False,
        created_at=now,
    )
    asst_msg = ChatMessage(
        id=str(uuid.uuid4()),
        session_id=session_id,
        role="assistant",
        content=encrypt_field(reply),
        language=reply_language,
        distress_level=distress_level,
        emotions=json.dumps(detected_emotions),
        crisis_flag=False,
        created_at=datetime.now(UTC),
    )
    db.add(user_msg)
    db.add(asst_msg)
    await db.flush()

    return ChatResponse(
        reply=reply,
        session_id=session_id,
        language=reply_language,
        distress_level=distress_level,
        emotions=detected_emotions,
        crisis=False,
        sos=None,
        suggested_resources=retrieved_resources,
        suggest_mood_entry=suggest_mood,
    )
