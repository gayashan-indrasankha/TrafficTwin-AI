import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ComparisonBarChart } from "./shared-charts";

describe("comparison chart labels", () => {
  it("keeps units in the chart heading and preserves bar labels and missing values", () => {
    render(
      <ComparisonBarChart
        title="Travel time"
        unit="s"
        items={[
          { name: "Simulation", value: 42, label: "simulated" },
          { name: "Model", value: 39, label: "ml_estimate" },
          { name: "Unavailable", value: null, label: "observed" },
        ]}
      />,
    );
    const values = screen.getByRole("list", { name: "Bar values and data labels" });
    const items = within(values).getAllByRole("listitem");
    expect(items).toHaveLength(3);
    expect(screen.getByRole("heading", { name: "Travel time (s)" })).toBeTruthy();
    expect(items[0]).toHaveTextContent(/Simulation: 42\s*Simulated/);
    expect(items[1]).toHaveTextContent(/Model: 39\s*ML estimate/);
    expect(items[2]).toHaveTextContent(/Unavailable: Missing\s*Observed/);
    expect(items[2]).not.toHaveTextContent(/Unavailable: 0/);
  });
});
