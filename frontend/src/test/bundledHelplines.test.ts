import { describe, it, expect } from "vitest";
import { BUNDLED_HELPLINES } from "../data/bundledHelplines";
import backendHelplines from "../../../backend/app/data/helplines.json";

describe("Bundled Helplines Parity with Backend", () => {
  it("bundled list has identical count as backend helplines.json", () => {
    expect(BUNDLED_HELPLINES.length).toBe(backendHelplines.length);
  });

  it("all helpline names, phone numbers, and tel links match exactly", () => {
    for (let i = 0; i < backendHelplines.length; i++) {
      const backend = backendHelplines[i];
      const bundled = BUNDLED_HELPLINES[i];

      expect(bundled.name).toBe(backend.name);
      expect(bundled.number).toBe(backend.number);
      expect(bundled.tel_link).toBe(backend.tel_link);
      expect(bundled.last_verified).toBe(backend.last_verified);
    }
  });

  it("includes emergency 112 with tel:112", () => {
    const emergency = BUNDLED_HELPLINES.find((h) => h.number === "112");
    expect(emergency).toBeDefined();
    expect(emergency?.tel_link).toBe("tel:112");
  });

  it("includes Tele-MANAS with 14416", () => {
    const telemanas = BUNDLED_HELPLINES.find((h) => h.number === "14416");
    expect(telemanas).toBeDefined();
    expect(telemanas?.tel_link).toBe("tel:14416");
  });
});

