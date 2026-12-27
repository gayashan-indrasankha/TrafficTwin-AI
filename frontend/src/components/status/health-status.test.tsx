import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { checkHealth } from "@/lib/api/client";
import { HealthStatus } from "./health-status";

vi.mock("@/lib/api/client", () => ({ checkHealth: vi.fn() }));

describe("HealthStatus", () => {
  it("shows connected only after a successful health response", async () => {
    vi.mocked(checkHealth).mockResolvedValueOnce();
    render(<HealthStatus />);
    expect(await screen.findByText("API connected")).toBeVisible();
  });

  it("reports an unavailable backend without inventing a healthy state", async () => {
    vi.mocked(checkHealth).mockRejectedValueOnce(new Error("connection failed"));
    render(<HealthStatus />);
    expect(await screen.findByText("API unavailable")).toBeVisible();
  });
});
