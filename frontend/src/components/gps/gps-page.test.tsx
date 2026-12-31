import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { GpsPage } from "./gps-page";

const { getGpsAggregates, predictTravelTime } = vi.hoisted(() => ({ getGpsAggregates: vi.fn(), predictTravelTime: vi.fn() }));
vi.mock("@/lib/api/client", () => ({ getGpsAggregates, predictTravelTime }));
vi.mock("./gps-map", () => ({ GpsMap: ({ rows }: { rows: unknown[] }) => <div>Map cells: {rows.length}</div> }));

beforeEach(() => { vi.clearAllMocks(); });
afterEach(cleanup);

it("loads observed cells and requests a labelled travel-time estimate", async () => {
  getGpsAggregates.mockResolvedValue([{ cell_id: "porto-g01--861-4114", mean_speed_kmh: 20, count: 5 }]);
  predictTravelTime.mockResolvedValue({ label: "ml_estimate", travel_time_s: 123, model_version: "synthetic-v1" });
  render(<GpsPage />);
  fireEvent.click(screen.getByText("Load speeds"));
  await waitFor(() => expect(screen.getByText(/Observed: 1 cells/)).toBeTruthy());
  fireEvent.change(screen.getByLabelText("Origin cell"), { target: { value: "porto-g01--861-4114" } });
  fireEvent.change(screen.getByLabelText("Destination cell"), { target: { value: "porto-g01--861-4114" } });
  fireEvent.click(screen.getByText("Estimate"));
  await waitFor(() => expect(screen.getByText(/Travel time: 123 seconds/)).toBeTruthy());
  expect(predictTravelTime).toHaveBeenCalledWith(expect.objectContaining({ origin_cell: "porto-g01--861-4114" }));
  expect(screen.getByText("Observed")).toBeTruthy();
  expect(screen.getByText("ML estimate")).toBeTruthy();
  expect(screen.getByText(/UCI Porto taxi data, CC BY 4.0/)).toBeTruthy();
  expect(screen.getByText(/red 0 km\/h, amber 30 km\/h, green 60 km\/h/)).toBeTruthy();
});

it.each(["Origin cell", "Destination cell", "Departure UTC"])("clears a prior estimate when %s changes", async (field) => {
  predictTravelTime.mockResolvedValue({ label: "ml_estimate", travel_time_s: 123, model_version: "synthetic-v1" });
  render(<GpsPage />);
  fireEvent.click(screen.getByText("Estimate"));
  await waitFor(() => expect(screen.getByText(/Travel time: 123 seconds/)).toBeTruthy());
  fireEvent.change(screen.getByLabelText(field), { target: { value: "changed" } });
  expect(screen.queryByText(/Travel time: 123 seconds/)).toBeNull();
});

it.each(["Origin cell", "Destination cell", "Departure UTC"])("ignores a pending estimate after %s changes", async (field) => {
  let finish!: (value: unknown) => void;
  predictTravelTime.mockImplementation(() => new Promise((resolve) => { finish = resolve; }));
  render(<GpsPage />);
  fireEvent.click(screen.getByText("Estimate"));
  fireEvent.change(screen.getByLabelText(field), { target: { value: "changed" } });
  await act(async () => { finish({ label: "ml_estimate", travel_time_s: 123, model_version: "stale" }); });
  expect(screen.queryByText(/Travel time: 123 seconds/)).toBeNull();
});

it("clears old map cells after loading an hour fails", async () => {
  getGpsAggregates.mockResolvedValueOnce([{ cell_id: "porto-g01--861-4114" }]).mockRejectedValueOnce(new Error("Hour unavailable"));
  render(<GpsPage />);
  fireEvent.click(screen.getByText("Load speeds"));
  await waitFor(() => expect(screen.getByText("Map cells: 1")).toBeTruthy());
  fireEvent.click(screen.getByText("Load speeds"));
  await waitFor(() => expect(screen.getByRole("alert").textContent).toBe("Hour unavailable"));
  expect(screen.getByText("Map cells: 0")).toBeTruthy();
  expect(screen.queryByText(/Observed: 0 cells/)).toBeNull();
});

it("explains when a valid recorded hour has no aggregates", async () => {
  getGpsAggregates.mockResolvedValue([]);
  render(<GpsPage />);
  expect(screen.queryByText(/Observed: 0 cells/)).toBeNull();
  fireEvent.click(screen.getByText("Load speeds"));
  await waitFor(() => expect(screen.getByText("No data for this hour.")).toBeTruthy());
  expect(screen.queryByText(/Observed: 0 cells/)).toBeNull();
});
