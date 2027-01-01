import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ForecastingPage } from "./forecasting-page";
import { createFlowForecast, createSpeedForecast, getFlowForecastOptions, getSpeedForecastOptions } from "@/lib/api/client";

vi.mock("@/lib/api/client", () => ({
  getSpeedForecastOptions: vi.fn(), createSpeedForecast: vi.fn(), getFlowForecastOptions: vi.fn(), createFlowForecast: vi.fn(),
}));
vi.mock("./sensor-map", () => ({ SensorMap: ({ onSelect }: { onSelect: (s: string) => void }) => <button onClick={() => onSelect("401957")}>Select second map sensor</button> }));
vi.mock("@/components/charts/shared-charts", () => ({ TimeSeriesChart: (props: unknown) => <div data-testid="chart">{JSON.stringify(props)}</div> }));

// All speeds and model identities in this fixture are synthetic test values.
const options = { source_id: "pems-bay", workspace: "bay-area" as const, label: "forecast_replay" as const, scheme: "70-15-15",
  test_start_utc: "2017-06-04T03:35:00Z", test_end_utc_exclusive: "2017-07-01T07:00:00Z", interval_s: 300,
  sensors: [{ location_id: "401129", latitude: 37.266722, longitude: -121.859225 }, { location_id: "401957", latitude: 37.270311, longitude: -121.861079 }],
  source_url: "https://example.com/synthetic", licence: "CC0-1.0", dataset_id: "synthetic-test" };
const answer = { schema_version: "1.0" as const, label: "forecast_replay" as const, source_id: "pems-bay", location_id: "401129", metric: "speed" as const,
  origin_utc: options.test_start_utc, horizons_min: [15, 30, 60] as [15, 30, 60], values: [30, 25, 20] as [number, number, number],
  model_id: "synthetic-model", model_version: "synthetic-v1", unit: "km/h", period: { start_utc: "2017-01-01T08:00:00Z", end_utc: options.test_end_utc_exclusive },
  history: [{ timestamp_utc: "2017-06-04T03:30:00Z", value: null }, { timestamp_utc: options.test_start_utc, value: 35 }] as [{ timestamp_utc: string; value: number | null }, ...{ timestamp_utc: string; value: number | null }[]] };

beforeEach(() => {
  vi.mocked(getSpeedForecastOptions).mockResolvedValue(options);
  vi.mocked(createSpeedForecast).mockResolvedValue(answer);
});
afterEach(() => { cleanup(); vi.resetAllMocks(); });
async function ready() { render(<ForecastingPage />); await screen.findByLabelText("Speed sensor"); }

it("requests the selected origin and displays replay, model, data period, units and gap-preserving chart", async () => {
  await ready();
  fireEvent.click(screen.getByRole("button", { name: "Show speed forecast" }));
  await screen.findByRole("region", { name: "Speed forecast result" });
  expect(createSpeedForecast).toHaveBeenCalledWith(expect.objectContaining({ metric: "speed", location_id: "401129", origin_utc: options.test_start_utc, horizons_min: [15, 30, 60], label: "forecast_replay" }));
  expect(screen.getByText(/Version: synthetic-v1/)).toBeTruthy();
  expect(screen.getByText(/Recorded data period: 2017-01-01/)).toBeTruthy();
  expect(screen.getByText("Observed")).toBeTruthy();
  expect(screen.getAllByText("Forecast replay").length).toBeGreaterThan(0);
  expect(screen.getByText("+60")).toBeTruthy();
  const chart = JSON.parse(screen.getByTestId("chart").textContent!);
  expect(chart.history[0].value).toBeNull();
  expect(chart.forecast).toEqual([
    { timestamp_utc: "2017-06-04T03:50:00.000Z", value: 30 },
    { timestamp_utc: "2017-06-04T04:05:00.000Z", value: 25 },
    { timestamp_utc: "2017-06-04T04:35:00.000Z", value: 20 },
  ]);
});

it("uses the map selection for the dropdown and request", async () => {
  await ready();
  fireEvent.click(screen.getByText("Select second map sensor"));
  expect(screen.getByLabelText("Speed sensor")).toHaveValue("401957");
  fireEvent.click(screen.getByText("Show speed forecast"));
  await waitFor(() => expect(createSpeedForecast).toHaveBeenCalledWith(expect.objectContaining({ location_id: "401957" })));
});

it.each(["Speed sensor", "Forecast origin (UTC)"])("discards a pending forecast when %s changes", async (field) => {
  let finish!: (value: typeof answer) => void;
  vi.mocked(createSpeedForecast).mockImplementation(() => new Promise((resolve) => { finish = resolve; }));
  await ready();
  fireEvent.click(screen.getByText("Show speed forecast"));
  fireEvent.change(screen.getByLabelText(field), { target: { value: field === "Speed sensor" ? "401957" : "2017-06-04T04:00" } });
  await act(async () => finish(answer));
  expect(screen.queryByRole("region", { name: "Speed forecast result" })).toBeNull();
});

it("reports backend missing-history errors without showing stale results", async () => {
  vi.mocked(createSpeedForecast).mockRejectedValue(new Error("Complete past speed readings are required"));
  await ready();
  fireEvent.click(screen.getByText("Show speed forecast"));
  expect(await screen.findByRole("alert")).toHaveTextContent("Complete past speed readings");
  expect(screen.queryByTestId("chart")).toBeNull();
});

it("reports unavailable options without invented sensors or forecasts", async () => {
  vi.mocked(getSpeedForecastOptions).mockRejectedValue(new Error("Speed replay options are unavailable"));
  render(<ForecastingPage />);
  expect(await screen.findByRole("alert")).toHaveTextContent("Speed replay options are unavailable");
  expect(screen.queryByLabelText("Speed sensor")).toBeNull();
  expect(createSpeedForecast).not.toHaveBeenCalled();
});

it("switches to LargeST flow replay and displays the correct units", async () => {
  const origin = "2019-11-01T07:00:00Z";
  vi.mocked(getFlowForecastOptions).mockResolvedValue({
    ...options, source_id: "largest", test_start_utc: origin, test_end_utc_exclusive: "2020-01-01T08:00:00Z",
  });
  vi.mocked(createFlowForecast).mockResolvedValue({
    ...answer, source_id: "largest", metric: "flow", unit: "vehicles/interval", origin_utc: origin,
  });
  await ready();
  fireEvent.click(screen.getByRole("button", { name: "Flow" }));
  await screen.findByLabelText("Flow sensor");
  fireEvent.click(screen.getByRole("button", { name: "Show flow forecast" }));
  const result = await screen.findByRole("region", { name: "Flow forecast result" });
  expect(result).toHaveTextContent("vehicles per 5 min");
  expect(result).toHaveTextContent("CC BY-NC 4.0");
  expect(result).toHaveTextContent("Historical replay for SR-87 northbound only.");
  expect(result).toHaveTextContent("Thanksgiving and Christmas");
  expect(result).toHaveTextContent("repeated autumn hour remains unresolved");
  expect(createFlowForecast).toHaveBeenCalledWith(expect.objectContaining({ metric: "flow", source_id: "largest", origin_utc: origin }));
  expect(createSpeedForecast).not.toHaveBeenCalled();
});
