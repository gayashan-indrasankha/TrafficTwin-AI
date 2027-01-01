import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";

import { getObservationOptions, getObservations } from "@/lib/api/client";
import { SensorsPage } from "./sensors-page";

vi.mock("@/lib/api/client", () => ({ getObservationOptions: vi.fn(), getObservations: vi.fn() }));
vi.mock("@/components/gps/gps-page", () => ({ GpsPage: () => <div /> }));
vi.mock("@/components/charts/shared-charts", () => ({
  TimeSeriesChart: ({ history }: { history: unknown }) => <div data-testid="history">{JSON.stringify(history)}</div>,
}));

afterEach(() => { cleanup(); vi.resetAllMocks(); });

it("preserves a missing gap and distinguishes it from an observed suspect zero", async () => {
  const start = "2019-01-01T08:00:00Z";
  vi.mocked(getObservationOptions).mockResolvedValue({
    workspace: "bay-area", stations: ["401129"],
    sources: [{ metric: "flow", unit: "vehicles/interval", source_id: "largest", dataset_version: "fixture",
      start_utc: start, end_utc: "2020-01-01T08:00:00Z" }],
  });
  const base = {
    schema_version: "1.0", label: "observed", source_id: "largest", location_id: "401129", workspace: "bay-area",
    interval_s: 300, metric: "flow", unit: "vehicles/interval", dataset_version: "fixture",
  } as const;
  vi.mocked(getObservations).mockResolvedValue([
    { ...base, timestamp_utc: start, value: null, quality_flag: "missing" },
    { ...base, timestamp_utc: "2019-01-01T08:05:00Z", value: 0, quality_flag: "suspect" },
  ]);
  render(<SensorsPage />);
  fireEvent.click(await screen.findByRole("button", { name: "Load observations" }));
  const chart = await screen.findByTestId("history");
  expect(JSON.parse(chart.textContent ?? "").map((row: { value: number | null }) => row.value)).toEqual([null, 0]);
  expect(screen.getByText("Missing", { exact: true })).toBeTruthy();
  expect(screen.getByText("suspect", { exact: true })).toBeTruthy();
  expect(screen.getByRole("link", { name: "CC BY-NC 4.0" })).toHaveAttribute("href", "https://creativecommons.org/licenses/by-nc/4.0/");
  expect(screen.getByRole("link", { name: "CC BY 4.0" })).toHaveAttribute("href", "https://creativecommons.org/licenses/by/4.0/");
  expect(getObservations).toHaveBeenCalledWith(expect.objectContaining({
    workspace: "bay-area", location_id: "401129", metric: "flow", start_utc: start, end_utc: "2019-01-01T09:00:00Z",
  }), expect.any(AbortSignal));
});
