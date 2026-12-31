import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import type { EvaluationArtifact } from "@/lib/contracts/EvaluationArtifact";
import { getEvaluations } from "@/lib/api/client";
import { comparisonRows, diagnostics } from "./evaluation-data";
import { EvaluationPage } from "./evaluation-page";

vi.mock("@/lib/api/client", () => ({ getEvaluations: vi.fn() }));
vi.mock("./evaluation-plots", () => ({ EvaluationPlots: (props: unknown) => <div data-testid="diagnostics">{JSON.stringify(props)}</div> }));
afterEach(() => { cleanup(); vi.resetAllMocks(); });

// Entirely synthetic values. No held-out observations or model inference.
const artifact: EvaluationArtifact = {
  schema_version: "1.0", label: "synthetic", experiment: "RQ2", dataset_id: "synthetic-bay", split: "test", model_id: "synthetic-rf",
  metrics: [
    { target: "speed", metric: "MAE", unit: "km/h", horizon_min: 15, value: 4 },
    { target: "speed", metric: "MAE", unit: "km/h", horizon_min: 30, group: "sensor:one", value: 0 },
    { target: "speed", metric: "R2", unit: "1", horizon_min: 15, value: -2 },
  ],
  baselines: [{ model_id: "persistence", metrics: [
    { target: "speed", metric: "R2", unit: "1", horizon_min: 15, value: -1 },
    { target: "speed", metric: "MAE", unit: "km/h", horizon_min: 15, value: 3 },
    { target: "speed", metric: "RMSE", unit: "km/h", horizon_min: 60, value: 9 },
  ] }],
  environment: { workspace: "bay-area", scheme: "synthetic-first" }, limitations: ["Synthetic fixture; not a research result"],
};

it("aligns by all dimensions, keeps zero/negative results and baseline-only metrics", () => {
  const rows = comparisonRows(artifact);
  expect(rows.map((r) => r.values)).toEqual([[4, 3], [0, null], [-2, -1], [null, 9]]);
  const differentUnits = structuredClone(artifact);
  differentUnits.baselines[0].metrics[1].unit = "m/s";
  expect(comparisonRows(differentUnits)[0].values).toEqual([4, null]);
});

it("shows baselines, group metrics, limitations, links and separate split records", async () => {
  const other = { ...artifact, split: "validation", environment: { scheme: "synthetic-second" } };
  vi.mocked(getEvaluations).mockResolvedValue([artifact, other]);
  render(<EvaluationPage />);
  const section = await screen.findByRole("region", { name: "RQ2 evaluations" });
  expect(within(section).getByRole("columnheader", { name: "Baseline: persistence" })).toBeTruthy();
  expect(within(section).getByText("-2")).toBeTruthy();
  expect(within(section).getByText(artifact.limitations[0])).toBeTruthy();
  expect(screen.getByRole("link", { name: "RQ3 model card" })).toHaveAttribute("href", expect.stringContaining("docs/research/RQ3_MODEL_CARD.md"));
  for (const rq of ["RQ2", "RQ5", "RQ6"]) expect(screen.getByRole("link", { name: `${rq} model card` })).toBeTruthy();
  expect(screen.getByText(/not independent confirmations/)).toBeTruthy();
  expect(within(section).getByText(/Plots unavailable/)).toBeTruthy();
  fireEvent.change(within(section).getByLabelText("Metric group"), { target: { value: "sensor:one" } });
  const table = within(section).getByRole("table");
  expect(within(table).getByText("0")).toBeTruthy();
  expect(within(table).getByText("Unavailable")).toBeTruthy();
  fireEvent.change(within(section).getByLabelText("RQ2 evaluation record"), { target: { value: "1" } });
  expect(within(section).getByLabelText("Metric group")).toHaveValue("");
  expect(within(section).getByText(/Workspace: Not recorded/)).toBeTruthy();
  expect(within(section).getByText(/Split: validation/)).toBeTruthy();
});

it("renders all five experiments separately and labels synthetic values", async () => {
  vi.mocked(getEvaluations).mockResolvedValue((["RQ1", "RQ2", "RQ3", "RQ5", "RQ6"] as const).map((experiment) => ({ ...artifact, experiment })));
  render(<EvaluationPage />);
  for (const rq of ["RQ1", "RQ2", "RQ3", "RQ5", "RQ6"]) {
    const section = await screen.findByRole("region", { name: `${rq} evaluations` });
    expect(within(section).getAllByText("Synthetic").length).toBeGreaterThan(0);
  }
});

it("shows saved diagnostic pairs only, retaining target/horizon/group context", async () => {
  const pairs = [{ target: "speed", unit: "km/h", horizon_min: 15, group: "sensor:one", points: [{ actual: 5, predicted: 3 }, { actual: 0, predicted: 2 }] }];
  const withPairs = { ...artifact, environment: { diagnostic_points: JSON.stringify(pairs) } };
  expect(diagnostics(withPairs)).toEqual(pairs);
  for (const invalid of ['{', '[{"points":[]}]', '[{"target":"speed","unit":"km/h","points":[{"actual":null,"predicted":2}]}]']) {
    expect(diagnostics({ ...artifact, environment: { diagnostic_points: invalid } })).toEqual([]);
  }
  vi.mocked(getEvaluations).mockResolvedValue([withPairs]);
  render(<EvaluationPage />);
  const plot = await screen.findByTestId("diagnostics");
  expect(JSON.parse(plot.textContent!)).toEqual({ diagnostic: pairs[0], label: "synthetic" });
  expect(screen.queryByText(/Plots unavailable/)).toBeNull();
});

it("shows loading then an honest empty state", async () => {
  vi.mocked(getEvaluations).mockResolvedValue([]);
  render(<EvaluationPage />);
  expect(screen.getByRole("status")).toHaveTextContent("Loading saved evaluations");
  expect(await screen.findByText("No saved evaluations")).toBeTruthy();
  expect(screen.queryByRole("table")).toBeNull();
});

it("shows API failure without substituting metrics", async () => {
  vi.mocked(getEvaluations).mockRejectedValue(new Error("API unavailable"));
  render(<EvaluationPage />);
  expect(await screen.findByRole("alert")).toHaveTextContent("API unavailable");
  expect(screen.queryByRole("table")).toBeNull();
});
