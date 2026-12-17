# -*- coding: utf-8 -*-
"""Seed and Reset demo presentation data for Mann Saathi.

Creates a clearly labelled DEMO account with 14 days of mood history and
several journal entries so the mood analytics chart looks rich during presentations.
Uses standard library urllib so it runs on any Python installation without extra packages.
Idempotent and strictly touches only the demo account.

Usage:
  python scripts/seed_demo_data.py          # Seed or re-seed demo account
  python scripts/seed_demo_data.py --reset  # Cleanly delete only the demo account
"""

import sys
import json
import urllib.request
import urllib.error
import datetime
from pathlib import Path

API_BASE = "http://127.0.0.1:8000/api"
DEMO_EMAIL = "demo.student@mannsaathi.org"
DEMO_PASSWORD = "DemoStudent2026!"
DEMO_LANGUAGE = "en"

MOOD_HISTORY_14_DAYS = [
    {"days_ago": 13, "score": 2, "emotion": "stressed", "notes": "Mid-semester exam schedules were announced today, feeling overwhelmed."},
    {"days_ago": 12, "score": 2, "emotion": "anxious", "notes": "Late night studying in the hostel library, syllabus feels too vast."},
    {"days_ago": 11, "score": 1, "emotion": "sad", "notes": "Failed the mock test, felt completely discouraged and tired."},
    {"days_ago": 10, "score": 2, "emotion": "exhausted", "notes": "Coffee kept me awake all night, body aching from stress."},
    {"days_ago": 9, "score": 3, "emotion": "calm", "notes": "Talked to a classmate, formed a study group to share notes."},
    {"days_ago": 8, "score": 3, "emotion": "hopeful", "notes": "Understood the machine learning assignment problem, feeling a bit better."},
    {"days_ago": 7, "score": 4, "emotion": "happy", "notes": "First paper went reasonably well! Relieved the hardest one is over."},
    {"days_ago": 6, "score": 3, "emotion": "tired", "notes": "Preparing for the second paper, steady pace."},
    {"days_ago": 5, "score": 4, "emotion": "calm", "notes": "Practiced box breathing before the lab exam, felt much more centered."},
    {"days_ago": 4, "score": 4, "emotion": "happy", "notes": "Lab practical viva completed smoothly, guide was supportive."},
    {"days_ago": 3, "score": 5, "emotion": "joyful", "notes": "All exams finished! Celebrated with hostel friends over chai and samosas."},
    {"days_ago": 2, "score": 4, "emotion": "peaceful", "notes": "Finally slept 8 hours, went for an evening walk around the campus sports ground."},
    {"days_ago": 1, "score": 4, "emotion": "grateful", "notes": "Called my family back home, shared the good news about exam results."},
    {"days_ago": 0, "score": 5, "emotion": "energized", "notes": "Ready for the final project presentation today, feeling confident and clear."}
]

JOURNAL_ENTRIES = [
    {
        "title": "Reflecting on Exam Anxiety",
        "content": "Looking back at the past two weeks, my anxiety peaked right before midterms. The pressure felt all-consuming. What helped the most was breaking my study goals into tiny 25-minute sessions and actually talking to friends instead of isolating myself in my room."
    },
    {
        "title": "The Power of Grounding and Breathwork",
        "content": "Tried the 4-7-8 breathing exercise in the app before my lab viva today. Usually my hands shake and my heart pounds, but counting the breaths gave my nervous system something tangible to focus on. Small tools really do make a difference."
    },
    {
        "title": "Gratitude for the Support Circle",
        "content": "Grateful for my hostel roommates who checked in on me when I skipped dinner last week. Having peers who listen without judgment reminded me that nobody has to carry academic stress entirely alone."
    }
]


def make_request(url: str, method: str = "GET", data: dict | None = None, headers: dict | None = None) -> tuple[int, dict | str]:
    """Execute HTTP request using standard library urllib."""
    req_headers = {"Content-Type": "application/json"}
    if headers:
        req_headers.update(headers)
    
    encoded_data = json.dumps(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(url, data=encoded_data, headers=req_headers, method=method)
    
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            status = response.getcode()
            body = response.read().decode("utf-8")
            try:
                return status, json.loads(body)
            except Exception:
                return status, body
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8")
        try:
            return e.code, json.loads(body)
        except Exception:
            return e.code, body
    except Exception as e:
        return 500, str(e)


def get_token() -> str | None:
    """Login or register demo user and return access token."""
    status, res = make_request(f"{API_BASE}/auth/login", method="POST", data={
        "email": DEMO_EMAIL,
        "password": DEMO_PASSWORD
    })
    if status == 200 and isinstance(res, dict) and "access_token" in res:
        return res["access_token"]
    
    # Try register
    status, reg_res = make_request(f"{API_BASE}/auth/register", method="POST", data={
        "email": DEMO_EMAIL,
        "password": DEMO_PASSWORD,
        "preferred_language": DEMO_LANGUAGE
    })
    if status in (200, 201) and isinstance(reg_res, dict) and "access_token" in reg_res:
        return reg_res["access_token"]
    
    print(f"Failed to authenticate demo user: status {status}, {reg_res}")
    return None


def reset_demo_data() -> bool:
    """Delete the demo account and all its data."""
    token = get_token()
    if not token:
        print("Demo account does not exist or already deleted.")
        return True
    
    headers = {"Authorization": f"Bearer {token}"}
    status, res = make_request(f"{API_BASE}/me", method="DELETE", headers=headers)
    if status == 200:
        print(f"SUCCESS: Demo account ({DEMO_EMAIL}) and all associated data permanently deleted.")
        return True
    else:
        print(f"ERROR: Failed to delete demo account: status {status}, {res}")
        return False


def seed_demo_data() -> bool:
    """Idempotently seed 14 days of mood and journal data for presentation."""
    # Reset existing demo data first to ensure clean idempotent state
    token = get_token()
    if token:
        headers = {"Authorization": f"Bearer {token}"}
        make_request(f"{API_BASE}/me/data", method="DELETE", headers=headers)
        print("Cleared prior demo data for a fresh 14-day history.")
    else:
        # Register fresh
        status, reg_res = make_request(f"{API_BASE}/auth/register", method="POST", data={
            "email": DEMO_EMAIL,
            "password": DEMO_PASSWORD,
            "preferred_language": DEMO_LANGUAGE
        })
        if status not in (200, 201) or not isinstance(reg_res, dict):
            print(f"Failed to register demo user: {reg_res}")
            return False
        token = reg_res["access_token"]

    headers = {"Authorization": f"Bearer {token}"}

    # 1. Seed 14 days of Mood logs
    now = datetime.datetime.now(datetime.timezone.utc)
    for m in MOOD_HISTORY_14_DAYS:
        entry_time = now - datetime.timedelta(days=m["days_ago"])
        payload = {
            "score": m["score"],
            "emotion_tags": [m["emotion"]],
            "note": m["notes"],
            "created_at": entry_time.isoformat()
        }
        status, res = make_request(f"{API_BASE}/mood", method="POST", data=payload, headers=headers)
        if status not in (200, 201):
            print(f"Failed to log mood for {m['days_ago']} days ago: {res}")

    print(f"SUCCESS: Seeded {len(MOOD_HISTORY_14_DAYS)} daily mood entries across 14 days.")

    # 2. Seed Journal entries
    for j in JOURNAL_ENTRIES:
        payload = {
            "title": j["title"],
            "content": j["content"]
        }
        status, res = make_request(f"{API_BASE}/journal", method="POST", data=payload, headers=headers)
        if status not in (200, 201):
            print(f"Failed to create journal entry '{j['title']}': {res}")

    print(f"SUCCESS: Seeded {len(JOURNAL_ENTRIES)} presentation journal reflections.")
    print(f"\nDEMO ACCOUNT READY:\n  Email:    {DEMO_EMAIL}\n  Password: {DEMO_PASSWORD}")
    return True


if __name__ == "__main__":
    if "--reset" in sys.argv:
        reset_demo_data()
    else:
        seed_demo_data()
