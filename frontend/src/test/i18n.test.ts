import { describe, it, expect } from "vitest";
import en from "../i18n/en.json";
import hi from "../i18n/hi.json";
import kn from "../i18n/kn.json";

function getAllKeysAndValues(obj: Record<string, unknown>, prefix = ""): Record<string, string> {
  let result: Record<string, string> = {};
  for (const [key, value] of Object.entries(obj)) {
    const fullKey = prefix ? `${prefix}.${key}` : key;
    if (typeof value === "object" && value !== null && !Array.isArray(value)) {
      result = { ...result, ...getAllKeysAndValues(value as Record<string, unknown>, fullKey) };
    } else {
      result[fullKey] = String(value);
    }
  }
  return result;
}

describe("i18n Multilingual Integrity Tests", () => {
  const enMap = getAllKeysAndValues(en);
  const hiMap = getAllKeysAndValues(hi);
  const knMap = getAllKeysAndValues(kn);

  const enKeys = Object.keys(enMap).sort();
  const hiKeys = Object.keys(hiMap).sort();
  const knKeys = Object.keys(knMap).sort();

  it("en.json, hi.json, and kn.json have identical key sets", () => {
    expect(hiKeys).toEqual(enKeys);
    expect(knKeys).toEqual(enKeys);
  });

  it("no empty strings exist in en.json", () => {
    for (const [k, v] of Object.entries(enMap)) {
      expect(v.trim().length, `Empty string found at key en:${k}`).toBeGreaterThan(0);
    }
  });

  it("no empty strings exist in hi.json", () => {
    for (const [k, v] of Object.entries(hiMap)) {
      expect(v.trim().length, `Empty string found at key hi:${k}`).toBeGreaterThan(0);
    }
  });

  it("no empty strings exist in kn.json", () => {
    for (const [k, v] of Object.entries(knMap)) {
      expect(v.trim().length, `Empty string found at key kn:${k}`).toBeGreaterThan(0);
    }
  });

  it("preface texts match SPEC.md exactly across all three languages", () => {
    const expectedEn =
      "Hello! I'm your companion. Share how you're feeling, as openly as you like. I'm here to listen and help. I'm not a doctor or counsellor, and if things feel serious I'll show you people who can help right away.";
    const expectedHi =
      "नमस्ते! मैं आपका साथी हूँ। आप जैसा महसूस कर रहे हैं, बेझिझक बताइए। मैं सुनने और मदद करने के लिए यहाँ हूँ। मैं डॉक्टर या काउंसलर का विकल्प नहीं हूँ।";
    const expectedKn =
      "ನಮಸ್ಕಾರ! ನಾನು ನಿಮ್ಮ ಸಂಗಾತಿ. ನಿಮಗೆ ಹೇಗನಿಸುತ್ತಿದೆ ಎಂದು ಮುಕ್ತವಾಗಿ ಹೇಳಿ. ನಾನು ಕೇಳಲು ಮತ್ತು ಸಹಾಯ ಮಾಡಲು ಇಲ್ಲಿದ್ದೇನೆ. ನಾನು ವೈದ್ಯರು ಅಥವಾ ಕೌನ್ಸಿಲರ್‌ಗೆ ಪರ್ಯಾಯವಲ್ಲ.";

    expect(enMap["welcome.preface"]).toBe(expectedEn);
    expect(hiMap["welcome.preface"]).toBe(expectedHi);
    expect(knMap["welcome.preface"]).toBe(expectedKn);
  });
});

