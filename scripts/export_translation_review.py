# -*- coding: utf-8 -*-
"""Export all user-facing Hindi and Kannada strings into review CSVs."""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FRONTEND_I18N = ROOT / "frontend" / "src" / "i18n"
BACKEND_DATA = ROOT / "backend" / "app" / "data"
DOCS_DIR = ROOT / "docs"
DOCS_DIR.mkdir(parents=True, exist_ok=True)


def flatten_dict(d: dict, prefix: str = "") -> dict[str, str]:
    """Flatten nested dict into dot-separated keys."""
    items = {}
    for k, v in d.items():
        new_key = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict):
            items.update(flatten_dict(v, new_key))
        elif isinstance(v, str):
            items[new_key] = v
        elif isinstance(v, list):
            for i, val in enumerate(v):
                if isinstance(val, str):
                    items[f"{new_key}.{i}"] = val
    return items


def extract_ui_strings(target_lang: str) -> list[dict]:
    """Extract frontend i18n UI strings."""
    en_file = FRONTEND_I18N / "en.json"
    target_file = FRONTEND_I18N / f"{target_lang}.json"

    with open(en_file, "r", encoding="utf-8") as f:
        en_data = json.load(f)
    with open(target_file, "r", encoding="utf-8") as f:
        target_data = json.load(f)

    flat_en = flatten_dict(en_data)
    flat_target = flatten_dict(target_data)

    rows = []
    file_rel = f"frontend/src/i18n/{target_lang}.json"
    for key, en_text in flat_en.items():
        tr_text = flat_target.get(key, "")
        rows.append({
            "file": file_rel,
            "key": key,
            "english": en_text,
            "translation": tr_text,
            "reviewer_correction": "",
            "reviewer_ok": "YES" if tr_text else "NO",
        })
    return rows


def extract_screenings(target_lang: str, form_type: str) -> list[dict]:
    """Extract PHQ-9 or GAD-7 screening questionnaires."""
    en_path = BACKEND_DATA / f"screening_{form_type}_en.json"
    target_path = BACKEND_DATA / f"screening_{form_type}_{target_lang}.json"

    with open(en_path, "r", encoding="utf-8") as f:
        en_json = json.load(f)
    with open(target_path, "r", encoding="utf-8") as f:
        tr_json = json.load(f)

    file_rel = f"backend/app/data/screening_{form_type}_{target_lang}.json"
    rows = []

    # Title & description
    rows.append({
        "file": file_rel,
        "key": "title",
        "english": en_json.get("title", ""),
        "translation": tr_json.get("title", ""),
        "reviewer_correction": "",
        "reviewer_ok": "YES" if tr_json.get("title") else "NO",
    })
    rows.append({
        "file": file_rel,
        "key": "description",
        "english": en_json.get("description", ""),
        "translation": tr_json.get("description", ""),
        "reviewer_correction": "",
        "reviewer_ok": "YES" if tr_json.get("description") else "NO",
    })

    # Questions and options
    en_q_map = {q["index"]: q for q in en_json.get("questions", [])}
    for tr_q in tr_json.get("questions", []):
        idx = tr_q["index"]
        en_q = en_q_map.get(idx, {})
        rows.append({
            "file": file_rel,
            "key": f"question_{idx}.text",
            "english": en_q.get("text", ""),
            "translation": tr_q.get("text", ""),
            "reviewer_correction": "",
            "reviewer_ok": "YES" if tr_q.get("text") else "NO",
        })
        tr_opts = tr_q.get("options", [])
        en_opts = en_q.get("options", [])
        for opt_idx, tr_opt in enumerate(tr_opts):
            en_opt = en_opts[opt_idx] if opt_idx < len(en_opts) else {}
            rows.append({
                "file": file_rel,
                "key": f"question_{idx}.option_{opt_idx}.text",
                "english": en_opt.get("text", ""),
                "translation": tr_opt.get("text", ""),
                "reviewer_correction": "",
                "reviewer_ok": "YES" if tr_opt.get("text") else "NO",
            })
    return rows


def extract_fallback_replies(target_lang: str) -> list[dict]:
    """Extract crisis and emotion fallback replies."""
    fb_path = BACKEND_DATA / "fallback_replies.json"
    with open(fb_path, "r", encoding="utf-8") as f:
        fb_json = json.load(f)

    file_rel = "backend/app/data/fallback_replies.json"
    rows = []

    # Crisis replies
    en_crisis = fb_json.get("crisis", {}).get("en", [])
    tr_crisis = fb_json.get("crisis", {}).get(target_lang, [])
    for idx, en_msg in enumerate(en_crisis):
        tr_msg = tr_crisis[idx] if idx < len(tr_crisis) else ""
        rows.append({
            "file": file_rel,
            "key": f"crisis.{target_lang}.{idx}",
            "english": en_msg,
            "translation": tr_msg,
            "reviewer_correction": "",
            "reviewer_ok": "YES" if tr_msg else "NO",
        })

    # Emotion categories
    emotions = fb_json.get("emotions", {})
    for emo_name, levels in emotions.items():
        for level_name, lang_dict in levels.items():
            en_list = lang_dict.get("en", [])
            tr_list = lang_dict.get(target_lang, [])
            for idx, en_msg in enumerate(en_list):
                tr_msg = tr_list[idx] if idx < len(tr_list) else ""
                rows.append({
                    "file": file_rel,
                    "key": f"emotions.{emo_name}.{level_name}.{target_lang}.{idx}",
                    "english": en_msg,
                    "translation": tr_msg,
                    "reviewer_correction": "",
                    "reviewer_ok": "YES" if tr_msg else "NO",
                })
    return rows


def extract_resources(target_lang: str) -> list[dict]:
    """Extract self-care and psychoeducation resources."""
    en_path = BACKEND_DATA / "resources_en.json"
    tr_path = BACKEND_DATA / f"resources_{target_lang}.json"

    with open(en_path, "r", encoding="utf-8") as f:
        en_items = json.load(f)
    with open(tr_path, "r", encoding="utf-8") as f:
        tr_items = json.load(f)

    en_map = {item["id"]: item for item in en_items}
    file_rel = f"backend/app/data/resources_{target_lang}.json"
    rows = []

    for tr_item in tr_items:
        r_id = tr_item["id"]
        en_item = en_map.get(r_id, {})
        rows.append({
            "file": file_rel,
            "key": f"{r_id}.title",
            "english": en_item.get("title", ""),
            "translation": tr_item.get("title", ""),
            "reviewer_correction": "",
            "reviewer_ok": "YES" if tr_item.get("title") else "NO",
        })
        rows.append({
            "file": file_rel,
            "key": f"{r_id}.body",
            "english": en_item.get("body", ""),
            "translation": tr_item.get("body", ""),
            "reviewer_correction": "",
            "reviewer_ok": "YES" if tr_item.get("body") else "NO",
        })
        tr_steps = tr_item.get("steps") or []
        en_steps = en_item.get("steps") or []
        for step_idx, tr_step in enumerate(tr_steps):
            en_step = en_steps[step_idx] if step_idx < len(en_steps) else ""
            rows.append({
                "file": file_rel,
                "key": f"{r_id}.steps.{step_idx}",
                "english": en_step,
                "translation": tr_step,
                "reviewer_correction": "",
                "reviewer_ok": "YES" if tr_step else "NO",
            })
    return rows


def extract_helplines(target_lang: str) -> list[dict]:
    """Extract helpline descriptions and hours."""
    h_path = BACKEND_DATA / "helplines.json"
    with open(h_path, "r", encoding="utf-8") as f:
        helplines = json.load(f)

    file_rel = "backend/app/data/helplines.json"
    rows = []

    for h in helplines:
        name = h.get("name", "Helpline")
        # Hours
        rows.append({
            "file": file_rel,
            "key": f"{name}.hours",
            "english": h.get("hours", {}).get("en", ""),
            "translation": h.get("hours", {}).get(target_lang, ""),
            "reviewer_correction": "",
            "reviewer_ok": "YES" if h.get("hours", {}).get(target_lang) else "NO",
        })
        # Languages
        rows.append({
            "file": file_rel,
            "key": f"{name}.languages",
            "english": h.get("languages", {}).get("en", ""),
            "translation": h.get("languages", {}).get(target_lang, ""),
            "reviewer_correction": "",
            "reviewer_ok": "YES" if h.get("languages", {}).get(target_lang) else "NO",
        })
        # Description
        rows.append({
            "file": file_rel,
            "key": f"{name}.description",
            "english": h.get("description", {}).get("en", ""),
            "translation": h.get("description", {}).get(target_lang, ""),
            "reviewer_correction": "",
            "reviewer_ok": "YES" if h.get("description", {}).get(target_lang) else "NO",
        })
    return rows


def export_review_csv(target_lang: str):
    """Compile and export all strings to CSV."""
    all_rows = []
    all_rows.extend(extract_ui_strings(target_lang))
    all_rows.extend(extract_screenings(target_lang, "phq9"))
    all_rows.extend(extract_screenings(target_lang, "gad7"))
    all_rows.extend(extract_fallback_replies(target_lang))
    all_rows.extend(extract_resources(target_lang))
    all_rows.extend(extract_helplines(target_lang))

    out_path = DOCS_DIR / f"TRANSLATION_REVIEW_{target_lang}.csv"
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "file", "key", "english", "translation", "reviewer_correction", "reviewer_ok"
        ])
        writer.writeheader()
        writer.writerows(all_rows)

    print(f"Exported {len(all_rows)} strings to {out_path}")


if __name__ == "__main__":
    export_review_csv("hi")
    export_review_csv("kn")
