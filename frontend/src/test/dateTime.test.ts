import { describe, it, expect } from "vitest";
import {
  formatLogTime,
  formatLogTimeWithPeriod,
  getTimeOfDayPeriod,
  normalizeUtcIsoString,
} from "../utils/dateTime";

describe("dateTime UTC normalization and local formatting", () => {
  it("appends Z to naive ISO strings while preserving explicit offsets", () => {
    expect(normalizeUtcIsoString("2026-12-03T12:05:00")).toBe("2026-12-03T12:05:00Z");
    expect(normalizeUtcIsoString("2026-12-03 12:05:00")).toBe("2026-12-03T12:05:00Z");
    expect(normalizeUtcIsoString("2026-12-03T12:05:00Z")).toBe("2026-12-03T12:05:00Z");
    expect(normalizeUtcIsoString("2026-12-03T17:35:00+05:30")).toBe("2026-12-03T17:35:00+05:30");
  });

  it("formats naive UTC strings identically to Z-suffixed UTC strings in local time", () => {
    const withZ = formatLogTime("2026-12-03T12:05:00Z");
    const withoutZ = formatLogTime("2026-12-03T12:05:00");
    expect(withZ).toBe(withoutZ);
    expect(withZ).toMatch(/AM|PM/);

    const partsWithZ = formatLogTimeWithPeriod("2026-12-03T12:05:00Z");
    const partsWithoutZ = formatLogTimeWithPeriod("2026-12-03T12:05:00");
    expect(partsWithZ).toEqual(partsWithoutZ);
  });

  it("derives accurate Morning, Afternoon, Evening, and Night badges from local hours", () => {
    const makeLocalHour = (hour: number) => new Date(2026, 11, 3, hour, 30, 0);

    expect(getTimeOfDayPeriod(makeLocalHour(5))).toBe("morning");
    expect(getTimeOfDayPeriod(makeLocalHour(11))).toBe("morning");
    expect(getTimeOfDayPeriod(makeLocalHour(12))).toBe("afternoon");
    expect(getTimeOfDayPeriod(makeLocalHour(16))).toBe("afternoon");
    expect(getTimeOfDayPeriod(makeLocalHour(17))).toBe("evening");
    expect(getTimeOfDayPeriod(makeLocalHour(20))).toBe("evening");
    expect(getTimeOfDayPeriod(makeLocalHour(21))).toBe("night");
    expect(getTimeOfDayPeriod(makeLocalHour(1))).toBe("night");
    expect(getTimeOfDayPeriod(makeLocalHour(4))).toBe("night");
  });
});
