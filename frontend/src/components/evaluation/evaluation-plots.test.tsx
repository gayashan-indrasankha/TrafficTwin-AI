import { cleanup, render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, expect, it, vi } from "vitest";
import { EvaluationPlots } from "./evaluation-plots";

vi.mock("@/components/charts/shared-charts", () => ({ axisStyle: {}, tooltipStyle: {}, PredictionScatterChart: (props: unknown) => <div data-testid="scatter">{JSON.stringify(props)}</div> }));
vi.mock("recharts", () => {
  const frame = ({ children }: { children?: ReactNode }) => <div>{children}</div>;
  const empty = () => null;
  return { ResponsiveContainer: frame, ScatterChart: frame, CartesianGrid: empty, XAxis: empty, YAxis: empty, Tooltip: empty, ReferenceLine: empty,
    Scatter: ({ data }: { data: unknown }) => <div data-testid="residuals">{JSON.stringify(data)}</div> };
});
afterEach(cleanup);

it("plots saved pairs without alteration and computes signed residuals as predicted minus actual", () => {
  const points = [{ actual: 5, predicted: 3 }, { actual: 0, predicted: 2 }];
  render(<EvaluationPlots label="synthetic" diagnostic={{ target: "speed", unit: "km/h", horizon_min: 30, group: "sensor:one", points }} />);
  expect(JSON.parse(screen.getByTestId("scatter").textContent!)).toMatchObject({ points, label: "synthetic", unit: "km/h" });
  expect(JSON.parse(screen.getByTestId("residuals").textContent!)).toEqual([{ predicted: 3, residual: -2 }, { predicted: 2, residual: 2 }]);
  expect(screen.getByRole("region", { name: "Residuals: speed (km/h), 30 min, sensor:one" })).toBeTruthy();
  expect(screen.getByText(/2 pairs/)).toBeTruthy();
});
