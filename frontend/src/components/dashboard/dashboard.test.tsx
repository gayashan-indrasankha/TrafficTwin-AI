import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Dashboard } from "./dashboard";

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

it("shows an unavailable evidence state without inventing measurements", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false }));
  render(<Dashboard />);
  await waitFor(() => expect(screen.getByRole("status").textContent).toBe("Evidence unavailable"));
  const gps = screen.getByText("GPS & Sensors").closest("[data-slot=card]")!;
  expect(within(gps as HTMLElement).getByText("Source: UCI Porto taxi trajectories (CC BY 4.0)")).toBeTruthy();
  expect(within(gps as HTMLElement).getByText("Period: 2013-07-01 to 2013-09-01 UTC")).toBeTruthy();
  expect(within(gps as HTMLElement).getByText("Status: Evidence unavailable")).toBeTruthy();
});

it("shows only the returned manifest and final evaluation status", async () => {
  const datasets = [{ dataset_id: "porto-taxi-hourly-aggregates-2013-07-08-v1", source_url: "https://example.org/porto", period: { start_utc: "2013-07-01T00:00:00Z", end_utc: "2013-09-01T00:00:00Z" }, label: "observed" }];
  const evaluations = [{ experiment: "RQ6", split: "test", dataset_id: "porto-taxi-clean-features-2013-07-08-v2", label: "ml_estimate" }];
  vi.stubGlobal("fetch", vi.fn().mockImplementation((path: string) => Promise.resolve({ ok: true, json: async () => path.endsWith("datasets") ? datasets : evaluations })));
  render(<Dashboard />);
  await waitFor(() => expect(screen.getByRole("status").textContent).toBe("Evidence checked"));
  const gps = screen.getByText("GPS & Sensors").closest("[data-slot=card]")!;
  expect(within(gps as HTMLElement).getByText("Status: Dataset manifest available")).toBeTruthy();
  expect(within(gps as HTMLElement).getByText("Source: https://example.org/porto")).toBeTruthy();
  expect(within(gps as HTMLElement).getByText("Period: 2013-07-01 to 2013-09-01 UTC")).toBeTruthy();
  expect(within(gps as HTMLElement).getByText("Observed")).toBeTruthy();
  const evaluation = screen.getByText("Model Evaluation").closest("[data-slot=card]")!;
  expect(within(evaluation as HTMLElement).getByText("Status: Final test artifact available")).toBeTruthy();
  expect(within(evaluation as HTMLElement).getByText("ML estimate")).toBeTruthy();
});
