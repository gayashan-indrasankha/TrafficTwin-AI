import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";

import { getCalibration, getCalibrationEvidence } from "@/lib/api/client";
import { CalibrationPage } from "./calibration-page";

vi.mock("@/lib/api/client", () => ({ getCalibration: vi.fn(), getCalibrationEvidence: vi.fn() }));
vi.mock("@/components/forecasting/sensor-map", () => ({ SensorMap: () => null }));
vi.mock("@/components/charts/shared-charts", () => ({ ComparisonBarChart: () => null }));

afterEach(() => { cleanup(); vi.resetAllMocks(); });

it("shows the saved fit settings, worse stations and selected detector edge", async () => {
  vi.mocked(getCalibration).mockResolvedValue({
    schema_version: "1.0", label: "simulated", data_label: "observed", network_id: "sr87-n",
    mapping: [{ sensor_id: "400178", edge_id: "24167679" }, { sensor_id: "404452", edge_id: "28379297" }],
    params: { base_vph: 3000, bypass_fraction: 0.05, multiplier_07_pacific: 1.25 },
    fit_window: { start_utc: "2019-06-03T07:00:00Z", end_utc: "2019-06-08T07:00:00Z" },
    holdout_window: { start_utc: "2019-06-10T07:00:00Z", end_utc: "2019-06-15T07:00:00Z" },
    metrics: {
      uncalibrated: { count_mae: 860.95, count_rmse: 1031.39, geh: 15.04 },
      calibrated: { count_mae: 635.99, count_rmse: 874.16, geh: 11.07 },
    },
  });
  vi.mocked(getCalibrationEvidence).mockResolvedValue({
    temporal_n: 200,
    lane_mismatch: { sensor_ids: ["400178", "404452"], n: 40, count_mae: { uncalibrated: 807.55, calibrated: 1161.13 } },
    sites: [
      { sensor_id: "400178", edge_id: "24167679", latitude: 37.28, longitude: -121.86, reported_lanes: 2, map_lanes: 3 },
      { sensor_id: "404452", edge_id: "28379297", latitude: 37.29, longitude: -121.87, reported_lanes: 2, map_lanes: 3 },
    ],
  });
  render(<CalibrationPage />);
  const fit = await screen.findByRole("region", { name: "Fitted parameters" });
  for (const text of ["2019-06-03T07:00:00Z", "2019-06-08T07:00:00Z", "3,000 vehicles/hour", "5%", "1.25×"]) {
    expect(within(fit).getByText(text)).toBeTruthy();
  }
  const mismatch = screen.getByRole("complementary", { name: "Calibration worsened at two lane-mismatch stations" });
  expect(mismatch).toHaveTextContent("400178 and 404452");
  expect(mismatch).toHaveTextContent("807.55 to 1,161.13");
  fireEvent.change(screen.getByLabelText("Mapped station"), { target: { value: "404452" } });
  expect(screen.getByLabelText("Selected station mapping")).toHaveTextContent("28379297");
});
