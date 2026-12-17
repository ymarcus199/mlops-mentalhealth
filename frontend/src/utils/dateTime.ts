export type TimeOfDayPeriod = "morning" | "afternoon" | "evening" | "night";

/**
 * Defensively normalize an ISO datetime string to explicit UTC before parsing.
 * If the timestamp lacks a trailing 'Z' or numeric offset (+HH:MM / -HH:MM),
 * appends 'Z' so JavaScript always interprets DB timestamps as UTC.
 */
export function normalizeUtcIsoString(isoString: string): string {
  const trimmed = isoString.trim().replace(/^(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2})/, "$1T$2");
  if (/(Z|[+-]\d{2}:?\d{2})$/i.test(trimmed)) {
    return trimmed;
  }
  return `${trimmed}Z`;
}

/**
 * Parse a backend ISO timestamp defensively as UTC.
 */
export function parseUtcDate(isoString: string): Date | null {
  if (!isoString) return null;
  const date = new Date(normalizeUtcIsoString(isoString));
  return Number.isNaN(date.getTime()) ? null : date;
}

/**
 * Derive a clear time-of-day label from local browser hours:
 * - Morning: 5:00 AM - 11:59 AM
 * - Afternoon: 12:00 PM - 4:59 PM
 * - Evening: 5:00 PM - 8:59 PM
 * - Night: 9:00 PM - 4:59 AM
 */
export function getTimeOfDayPeriod(date: Date): TimeOfDayPeriod {
  const hour = date.getHours();
  if (hour >= 5 && hour < 12) return "morning";
  if (hour >= 12 && hour < 17) return "afternoon";
  if (hour >= 17 && hour < 21) return "evening";
  return "night";
}

/**
 * Format a UTC ISO string into the user's local date and 12-hour AM/PM time
 * (e.g., "Dec 3, 5:35 PM").
 */
export function formatLogTime(isoString: string): string {
  const date = parseUtcDate(isoString);
  if (!date) return isoString;

  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
    hour12: true,
  }).format(date);
}

/**
 * Return both the local formatted timestamp and its local time-of-day badge.
 */
export function formatLogTimeWithPeriod(isoString: string): {
  formatted: string;
  period: TimeOfDayPeriod;
} {
  const date = parseUtcDate(isoString);
  if (!date) {
    return { formatted: isoString, period: "morning" };
  }
  return {
    formatted: formatLogTime(isoString),
    period: getTimeOfDayPeriod(date),
  };
}
