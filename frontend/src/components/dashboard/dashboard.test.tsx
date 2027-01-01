import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Dashboard } from "./dashboard";

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

it("shows an unavailable evidence state without inventing measurements", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false }));
  render(<Dashboard />);
  await waitFor(() => expect(screen.getByRole("status").textContent).toBe("Datasets: unavailable; evaluations: unavailable"));
  const gps = screen.getByText("GPS & Sensors").closest("[data-slot=module]")!;
  expect(within(gps as HTMLElement).getByText("Source: UCI Porto taxi trajectories (CC BY 4.0)")).toBeTruthy();
  expect(within(gps as HTMLElement).getByText("Period: 2013-07-01 to 2013-09-01 UTC")).toBeTruthy();
  expect(within(gps as HTMLElement).getByText("Status: Evidence unavailable")).toBeTruthy();
  const scenario = screen.getByText("Scenario Simulator").closest("[data-slot=module]")!;
  expect(within(scenario as HTMLElement).getByText("Source: Project-generated six-node SUMO network and synthetic demand")).toBeTruthy();
  expect(within(scenario as HTMLElement).getByText("Period: Simulation time only; no recorded period")).toBeTruthy();
  expect(within(scenario as HTMLElement).getByText("Synthetic")).toBeTruthy();
  const cctv = screen.getByText("CCTV Analytics").closest("[data-slot=module]")!;
  expect(within(cctv as HTMLElement).getByText("Source: Team-recorded Pettah road clips (not published)")).toBeTruthy();
  expect(within(cctv as HTMLElement).getByText("Period: 2026-12-28 02:36:06 to 02:43:52 UTC")).toBeTruthy();
  expect(within(cctv as HTMLElement).getByText("Observed")).toBeTruthy();
});

it("summarises calibration, every dataset and all evaluation workspaces", async () => {
  const datasets = [
    { dataset_id: "porto-taxi-hourly-aggregates-2013-07-08-v1", source_url: "https://example.org/porto", period: { start_utc: "2013-07-01T00:00:00Z", end_utc: "2013-09-01T00:00:00Z" }, label: "observed" },
    { dataset_id: "synthetic-example", source_url: "https://example.org/example", label: "synthetic" },
  ];
  const evaluations = [
    { experiment: "RQ6", split: "test", dataset_id: "porto-taxi-clean-features-2013-07-08-v2", label: "ml_estimate" },
    { experiment: "RQ1", split: "test", dataset_id: "six-node", label: "simulated" },
  ];
  const calibration = { schema_version: "1.0", label: "synthetic", data_label: "synthetic", network_id: "example",
    mapping: [{ sensor_id: "a", edge_id: "b" }], params: { base_vph: 1 },
    fit_window: { start_utc: "2019-01-01T00:00:00Z", end_utc: "2019-02-01T00:00:00Z" },
    holdout_window: { start_utc: "2019-02-01T00:00:00Z", end_utc: "2019-03-01T00:00:00Z" },
    metrics: { uncalibrated: { count_mae: 1, count_rmse: 1, geh: 1 }, calibrated: { count_mae: 1, count_rmse: 1, geh: 1 } } };
  vi.stubGlobal("fetch", vi.fn().mockImplementation((path: string) => Promise.resolve({ ok: true, json: async () => path.endsWith("datasets") ? datasets : path.endsWith("evaluations") ? evaluations : calibration })));
  render(<Dashboard />);
  await waitFor(() => expect(screen.getByRole("status").textContent).toBe("Datasets: available; evaluations: available"));
  const gps = screen.getByText("GPS & Sensors").closest("[data-slot=module]")!;
  expect(within(gps as HTMLElement).getByText("Status: Dataset manifest available")).toBeTruthy();
  expect(within(gps as HTMLElement).getByText("Source: https://example.org/porto")).toBeTruthy();
  expect(within(gps as HTMLElement).getByText("Period: 2013-07-01 to 2013-09-01 UTC")).toBeTruthy();
  expect(within(gps as HTMLElement).getByText("Observed")).toBeTruthy();
  const explorer = screen.getByText("Dataset Explorer").closest("[data-slot=module]")!;
  expect(within(explorer as HTMLElement).getByText("Status: 2 dataset manifests available")).toBeTruthy();
  expect(within(explorer as HTMLElement).getByText("Period: Varies by dataset")).toBeTruthy();
  expect(within(explorer as HTMLElement).getByText("Observed")).toBeTruthy();
  expect(within(explorer as HTMLElement).getByText("Synthetic")).toBeTruthy();
  const evaluation = screen.getByText("Model Evaluation").closest("[data-slot=module]")!;
  expect(within(evaluation as HTMLElement).getByText("Status: 2 saved evaluations available")).toBeTruthy();
  expect(within(evaluation as HTMLElement).getByText("Source: Saved RQ1, RQ6 evaluation artifacts")).toBeTruthy();
  expect(within(evaluation as HTMLElement).getByText("ML estimate")).toBeTruthy();
  expect(within(evaluation as HTMLElement).getByText("Simulated")).toBeTruthy();
  const calibrationCard = screen.getByText("SUMO & Calibration").closest("[data-slot=module]")!;
  await waitFor(() => expect(within(calibrationCard as HTMLElement).getByText("Status: Saved calibration result available")).toBeTruthy());
  expect(within(calibrationCard as HTMLElement).getByText("Period: 2019-02-01 to 2019-03-01 UTC (holdout)")).toBeTruthy();
  expect(within(calibrationCard as HTMLElement).getAllByText("Synthetic")).toHaveLength(2);
});

it("keeps dataset cards when evaluations return 501 and separates LargeST flow", async () => {
  const datasets = [
    { dataset_id: "pems-bay-sr87-northbound-prepared-v1", source_url: "https://example.org/pems", period: { start_utc: "2017-01-01T08:00:00Z", end_utc: "2017-07-01T07:00:00Z" }, label: "observed" },
    { dataset_id: "largest-ca-2019-v1", source_url: "https://example.org/largest", period: { start_utc: "2019-01-01T08:00:00Z", end_utc: "2020-01-01T08:00:00Z" }, label: "observed" },
  ];
  vi.stubGlobal("fetch", vi.fn().mockImplementation((path: string) => Promise.resolve(path.endsWith("datasets") ? { ok: true, json: async () => datasets } : { ok: false, status: 501 })));
  render(<Dashboard />);
  await waitFor(() => expect(screen.getByRole("status").textContent).toBe("Datasets: available; evaluations: unavailable"));
  const forecasting = screen.getByText("Forecasting").closest("[data-slot=module]")!;
  expect(within(forecasting as HTMLElement).getByText("Speed — PEMS-BAY, SR-87 northbound")).toBeTruthy();
  expect(within(forecasting as HTMLElement).getByText("Flow — LargeST, SR-87 northbound, 2019")).toBeTruthy();
  expect(within(forecasting as HTMLElement).getByText("Source: https://example.org/pems")).toBeTruthy();
  expect(within(forecasting as HTMLElement).getByText("Source: https://example.org/largest (CC BY-NC 4.0)")).toBeTruthy();
  expect(within(forecasting as HTMLElement).getByText("Period: 2019-01-01 to 2020-01-01 UTC")).toBeTruthy();
  expect(within(forecasting as HTMLElement).getAllByText("Observed")).toHaveLength(2);
  const evaluation = screen.getByText("Model Evaluation").closest("[data-slot=module]")!;
  expect(within(evaluation as HTMLElement).getByText("Status: Evidence unavailable")).toBeTruthy();
});

it("uses the CCTV manifest when datasets load", async () => {
  const datasets = [{ dataset_id: "team-cctv-v1", source_url: "https://example.org/team-cctv", period: { start_utc: "2026-12-28T02:36:06Z", end_utc: "2026-12-28T02:43:52Z" }, label: "observed" }];
  vi.stubGlobal("fetch", vi.fn().mockImplementation((path: string) => Promise.resolve(path.includes("calibrations") ? { ok: false } : { ok: true, json: async () => path.endsWith("datasets") ? datasets : [] })));
  render(<Dashboard />);
  await waitFor(() => expect(screen.getByRole("status").textContent).toBe("Datasets: available; evaluations: available"));
  const cctv = screen.getByText("CCTV Analytics").closest("[data-slot=module]")!;
  expect(within(cctv as HTMLElement).getByText("Status: Dataset manifest available")).toBeTruthy();
  expect(within(cctv as HTMLElement).getByText("Source: https://example.org/team-cctv")).toBeTruthy();
  expect(within(cctv as HTMLElement).getByText("Period: 2026-12-28 02:36:06 to 2026-12-28 02:43:52 UTC")).toBeTruthy();
});
