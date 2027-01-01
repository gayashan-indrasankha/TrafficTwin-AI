import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import type { EvaluationArtifact } from "@/lib/contracts/EvaluationArtifact";
import { Scoreboard } from "./scoreboard";
import { scoreboard } from "./scoreboard-data";

afterEach(cleanup);

const mae = (value: number, group?: string) => ({ metric: "MAE", value, unit: "s", target: "travel_time_s", group });
const evaluation = (changes: Partial<EvaluationArtifact>) => ({
  schema_version: "1.0", label: "ml_estimate", experiment: "RQ6", dataset_id: "made-up", split: "test", model_id: "model",
  metrics: [mae(10)], baselines: [{ model_id: "weak", metrics: [mae(40)] }, { model_id: "strong", metrics: [mae(20)] }],
  environment: {}, limitations: [], ...changes,
}) as unknown as EvaluationArtifact;

it("compares the model with the baseline that has the lowest error", () => {
  expect(scoreboard([evaluation({})])).toMatchObject([{ model: 10, baseline: 20, baselineId: "strong", label: "ml_estimate" }]);
});

it("leaves out validation runs, models that were not selected and results without a matching baseline", () => {
  expect(scoreboard([
    evaluation({ split: "validation" }),
    evaluation({ environment: { primary_selected: "false" } } as Partial<EvaluationArtifact>),
    evaluation({ baselines: [{ model_id: "other-case", metrics: [mae(20, "hour:8")] }] }),
    evaluation({ metrics: [mae(10, "hour:8")] }),
  ])).toEqual([]);
});

it("says plainly when the model is worse than the simple method", () => {
  render(<Scoreboard scores={scoreboard([evaluation({ metrics: [mae(25)] })])} />);
  const row = screen.getByRole("row", { name: /all trips/i });
  expect(within(row).getByText("25% higher")).toBeTruthy();
  expect(screen.queryByText(/lower/)).toBeNull();
});
