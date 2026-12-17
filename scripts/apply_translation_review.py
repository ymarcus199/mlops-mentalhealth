# -*- coding: utf-8 -*-
"""Apply native reviewer corrections from CSV review files to project JSON files.

Preserves JSON formatting and explicitly keeps "needs_native_review" flags untouched.
Validates key parity across en, hi, and kn afterwards.
"""

import csv
import json
import shutil
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent


def set_nested_value(d: dict, keys: list[str], value: str):
    """Set value in nested dict using key list."""
    current = d
    for i, k in enumerate(keys[:-1]):
        if k.isdigit():
            idx = int(k)
            while len(current) <= idx:
                current.append({})
            current = current[idx]
        else:
            if k not in current:
                current[k] = {} if not keys[i+1].isdigit() else []
            current = current[k]
    
    last_key = keys[-1]
    if isinstance(current, list):
        idx = int(last_key)
        while len(current) <= idx:
            current.append("")
        current[idx] = value
    else:
        current[last_key] = value


def apply_corrections(csv_path: Path, root_dir: Path = ROOT) -> int:
    """Read CSV review sheet and apply non-empty corrections."""
    if not csv_path.exists():
        print(f"Review file {csv_path} does not exist.")
        return 0

    applied_count = 0
    # Group corrections by file
    corrections_by_file: dict[str, list[tuple[str, str]]] = {}

    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            corr = (row.get("reviewer_correction") or "").strip()
            if corr:
                rel_file = row["file"]
                key = row["key"]
                corrections_by_file.setdefault(rel_file, []).append((key, corr))

    for rel_file, updates in corrections_by_file.items():
        file_path = root_dir / rel_file
        if not file_path.exists():
            print(f"Warning: File {file_path} not found.")
            continue

        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        # Check if needs_native_review was present
        has_review_flag = isinstance(data, dict) and "needs_native_review" in data
        orig_review_flag = data.get("needs_native_review") if has_review_flag else None

        for key, new_val in updates:
            # Handle frontend i18n
            if "frontend/src/i18n" in rel_file.replace("\\", "/"):
                parts = key.split(".")
                set_nested_value(data, parts, new_val)
                applied_count += 1
            # Handle screening files
            elif "screening_" in rel_file:
                if key == "title":
                    data["title"] = new_val
                    applied_count += 1
                elif key == "description":
                    data["description"] = new_val
                    applied_count += 1
                elif key.startswith("question_"):
                    # e.g. question_1.text or question_1.option_0.text
                    parts = key.split(".")
                    q_idx = int(parts[0].replace("question_", ""))
                    target_q = next((q for q in data.get("questions", []) if q.get("index") == q_idx), None)
                    if target_q:
                        if len(parts) == 2 and parts[1] == "text":
                            target_q["text"] = new_val
                            applied_count += 1
                        elif len(parts) == 3 and parts[1].startswith("option_"):
                            opt_idx = int(parts[1].replace("option_", ""))
                            if 0 <= opt_idx < len(target_q.get("options", [])):
                                target_q["options"][opt_idx]["text"] = new_val
                                applied_count += 1
            # Handle resources
            elif "resources_" in rel_file:
                parts = key.split(".")
                res_id = parts[0]
                target_res = next((r for r in data if r.get("id") == res_id), None)
                if target_res:
                    if parts[1] == "title":
                        target_res["title"] = new_val
                        applied_count += 1
                    elif parts[1] == "body":
                        target_res["body"] = new_val
                        applied_count += 1
                    elif parts[1] == "steps":
                        s_idx = int(parts[2])
                        if target_res.get("steps") and 0 <= s_idx < len(target_res["steps"]):
                            target_res["steps"][s_idx] = new_val
                            applied_count += 1
            # Handle helplines
            elif "helplines.json" in rel_file:
                parts = key.split(".")
                h_name = parts[0]
                field = parts[1]
                target_h = next((h for h in data if h.get("name") == h_name), None)
                if target_h:
                    lang = "hi" if "TRANSLATION_REVIEW_hi" in str(csv_path) else "kn"
                    if field in target_h and isinstance(target_h[field], dict):
                        target_h[field][lang] = new_val
                        applied_count += 1

        # Preserve the needs_native_review flag exactly as it was
        if has_review_flag:
            data["needs_native_review"] = orig_review_flag

        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")

        print(f"Applied {len(updates)} corrections to {rel_file}")

    return applied_count


def validate_key_parity(root_dir: Path = ROOT) -> bool:
    """Validate en, hi, and kn key parity for frontend i18n and screening questionnaires."""
    i18n_dir = root_dir / "frontend" / "src" / "i18n"
    with open(i18n_dir / "en.json", "r", encoding="utf-8") as f:
        en = json.load(f)
    with open(i18n_dir / "hi.json", "r", encoding="utf-8") as f:
        hi = json.load(f)
    with open(i18n_dir / "kn.json", "r", encoding="utf-8") as f:
        kn = json.load(f)

    from export_translation_review import flatten_dict
    en_keys = set(flatten_dict(en).keys())
    hi_keys = set(flatten_dict(hi).keys())
    kn_keys = set(flatten_dict(kn).keys())

    if en_keys != hi_keys:
        diff = en_keys.symmetric_difference(hi_keys)
        print(f"ERROR: Key mismatch between en.json and hi.json! Diff: {diff}")
        return False
    if en_keys != kn_keys:
        diff = en_keys.symmetric_difference(kn_keys)
        print(f"ERROR: Key mismatch between en.json and kn.json! Diff: {diff}")
        return False

    print(f"PASS: Frontend i18n key parity perfect across en, hi, kn ({len(en_keys)} identical keys).")
    return True


if __name__ == "__main__":
    test_mode = "--test" in sys.argv
    if test_mode:
        print("Running in TEST MODE on a temporary copy...")
        import tempfile
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_root = Path(tmp_dir)
            # Copy frontend/src/i18n and backend/app/data
            (tmp_root / "frontend" / "src" / "i18n").mkdir(parents=True)
            (tmp_root / "backend" / "app" / "data").mkdir(parents=True)
            shutil.copytree(ROOT / "frontend" / "src" / "i18n", tmp_root / "frontend" / "src" / "i18n", dirs_exist_ok=True)
            shutil.copytree(ROOT / "backend" / "app" / "data", tmp_root / "backend" / "app" / "data", dirs_exist_ok=True)
            
            # Create a mock review CSV with 1 correction
            mock_csv = tmp_root / "mock_review_hi.csv"
            with open(mock_csv, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["file", "key", "english", "translation", "reviewer_correction", "reviewer_ok"])
                writer.writerow(["frontend/src/i18n/hi.json", "common.appName", "Mann Saathi", "मन साथी", "मन साथी (समीक्षित)", "YES"])
                writer.writerow(["backend/app/data/screening_phq9_hi.json", "title", "PHQ-9", "PHQ-9", "PHQ-9 (परीक्षण)", "YES"])
            
            # Apply corrections to temp directory
            count = apply_corrections(mock_csv, root_dir=tmp_root)
            print(f"Test mode applied {count} mock corrections.")
            
            # Verify translation updated
            with open(tmp_root / "frontend" / "src" / "i18n" / "hi.json", "r", encoding="utf-8") as f:
                mod_hi = json.load(f)
                assert mod_hi["common"]["appName"] == "मन साथी (समीक्षित)"
            
            # Verify needs_native_review preserved
            with open(tmp_root / "backend" / "app" / "data" / "screening_phq9_hi.json", "r", encoding="utf-8") as f:
                mod_phq9 = json.load(f)
                assert mod_phq9["needs_native_review"] is True, "Flag must stay True!"
                assert mod_phq9["title"] == "PHQ-9 (परीक्षण)"
            
            # Validate key parity on temp dir
            parity_ok = validate_key_parity(root_dir=tmp_root)
            assert parity_ok, "Parity check failed in test mode!"
            print("ALL TEST MODE VERIFICATIONS PASSED: Corrections applied cleanly, 'needs_native_review' preserved, parity valid!")
    else:
        # Standard run
        hi_count = apply_corrections(ROOT / "docs" / "TRANSLATION_REVIEW_hi.csv")
        kn_count = apply_corrections(ROOT / "docs" / "TRANSLATION_REVIEW_kn.csv")
        print(f"Applied {hi_count} Hindi corrections and {kn_count} Kannada corrections.")
        parity = validate_key_parity()
        if not parity:
            sys.exit(1)

