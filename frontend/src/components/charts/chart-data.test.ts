import { describe, expect, it } from "vitest";

import { timeSeriesRows } from "./chart-data";

describe("time-series chart data", () => {
  it("keeps gaps missing and separates history from forecast", () => {
    const rows = timeSeriesRows(
      [
        { timestamp_utc: "2026-01-01T00:15:00Z", value: null },
        { timestamp_utc: "2026-01-01T00:00:00Z", value: 30 },
      ],
      [{ timestamp_utc: "2026-01-01T00:30:00Z", value: 32 }],
    );
    expect(rows).toEqual([
      { timestamp_utc: "2026-01-01T00:00:00Z", minute_utc: Date.parse("2026-01-01T00:00:00Z") / 60_000, history: 30, forecast: null },
      { timestamp_utc: "2026-01-01T00:15:00Z", minute_utc: Date.parse("2026-01-01T00:15:00Z") / 60_000, history: null, forecast: null },
      { timestamp_utc: "2026-01-01T00:30:00Z", minute_utc: Date.parse("2026-01-01T00:30:00Z") / 60_000, history: null, forecast: 32 },
    ]);
    expect(rows[1].minute_utc - rows[0].minute_utc).toBe(15);
    expect(rows[2].minute_utc - rows[1].minute_utc).toBe(15);
  });
});
