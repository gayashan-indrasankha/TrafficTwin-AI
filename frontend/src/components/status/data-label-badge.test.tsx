import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { DataLabelBadge, type DataLabel } from "./data-label-badge";

describe("DataLabelBadge", () => {
  it.each<[DataLabel, string]>([
    ["observed", "Observed"],
    ["simulated", "Simulated"],
    ["ml_estimate", "ML estimate"],
    ["forecast_replay", "Forecast replay"],
    ["synthetic", "Synthetic"],
  ])("shows the provenance label %s", (label, text) => {
    render(<DataLabelBadge label={label} />);
    expect(screen.getByText(text)).toBeVisible();
  });
});
