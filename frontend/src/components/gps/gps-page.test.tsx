import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { GpsPage } from "./gps-page";

const { getGpsAggregates, predictTravelTime } = vi.hoisted(() => ({ getGpsAggregates: vi.fn(), predictTravelTime: vi.fn() }));
vi.mock("@/lib/api/client", () => ({ getGpsAggregates, predictTravelTime }));
vi.mock("./gps-map", () => ({ GpsMap: ({ rows, onPick }: { rows: { cell_id: string }[]; onPick: (cell: string) => void }) => <div>
  <p>Map cells: {rows.length}</p>{["cell-a", "cell-b", "cell-c"].map((cell) => <button key={cell} onClick={() => onPick(cell)}>{cell}</button>)}</div> }));

beforeEach(() => { vi.resetAllMocks(); getGpsAggregates.mockResolvedValue([]); });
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

const fields = [["Origin cell", "changed"], ["Destination cell", "changed"], ["Departure (UTC)", "2013-08-25T09:00"]];

it.each(fields)("clears a prior estimate when %s changes", async (field, value) => {
  predictTravelTime.mockResolvedValue({ label: "ml_estimate", travel_time_s: 123, model_version: "synthetic-v1" });
  render(<GpsPage />);
  fireEvent.click(screen.getByText("Estimate"));
  await waitFor(() => expect(screen.getByText(/Travel time: 123 seconds/)).toBeTruthy());
  fireEvent.change(screen.getByLabelText(field), { target: { value } });
  expect(screen.queryByText(/Travel time: 123 seconds/)).toBeNull();
});

it.each(fields)("ignores a pending estimate after %s changes", async (field, value) => {
  let finish!: (value: unknown) => void;
  predictTravelTime.mockImplementation(() => new Promise((resolve) => { finish = resolve; }));
  render(<GpsPage />);
  fireEvent.click(screen.getByText("Estimate"));
  fireEvent.change(screen.getByLabelText(field), { target: { value } });
  await act(async () => { finish({ label: "ml_estimate", travel_time_s: 123, model_version: "stale" }); });
  expect(screen.queryByText(/Travel time: 123 seconds/)).toBeNull();
});

it("clears old map cells after loading an hour fails", async () => {
  getGpsAggregates.mockResolvedValueOnce([{ cell_id: "porto-g01--861-4114" }]).mockRejectedValueOnce(new Error("Hour unavailable"));
  render(<GpsPage />);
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
  expect(screen.queryByText("No data for this hour.")).toBeNull();
  fireEvent.click(screen.getByText("Load speeds"));
  await waitFor(() => expect(screen.getByText("No data for this hour.")).toBeTruthy());
  expect(screen.queryByText(/Observed: 0 cells/)).toBeNull();
});

it("shows one recorded hour when the page opens, and asks for the chosen hour in UTC", async () => {
  render(<GpsPage />);
  await waitFor(() => expect(getGpsAggregates).toHaveBeenCalledWith("2013-07-01T13:00:00Z"));
  fireEvent.change(screen.getByLabelText("Recorded hour (UTC)"), { target: { value: "2013-07-02T08:00" } });
  fireEvent.click(screen.getByText("Load speeds"));
  await waitFor(() => expect(getGpsAggregates).toHaveBeenLastCalledWith("2013-07-02T08:00:00Z"));
});

it("keeps the newest hour when an older answer arrives late", async () => {
  let late!: (value: unknown) => void;
  getGpsAggregates.mockImplementationOnce(() => new Promise((resolve) => { late = resolve; }))
    .mockResolvedValueOnce([{ cell_id: "porto-g01--861-4114" }]);
  render(<GpsPage />);
  await waitFor(() => expect(getGpsAggregates).toHaveBeenCalledTimes(1));
  fireEvent.click(screen.getByText("Load speeds"));
  await waitFor(() => expect(screen.getByText("Map cells: 1")).toBeTruthy());
  await act(async () => { late([]); });
  expect(screen.getByText("Map cells: 1")).toBeTruthy();
});

it("takes the first map click as the start, the second as the end, and then starts again", () => {
  render(<GpsPage />);
  const value = (name: string) => screen.getByLabelText<HTMLInputElement>(name).value;
  fireEvent.click(screen.getByText("cell-a"));
  expect([value("Origin cell"), value("Destination cell")]).toEqual(["cell-a", ""]);
  fireEvent.click(screen.getByText("cell-b"));
  expect([value("Origin cell"), value("Destination cell")]).toEqual(["cell-a", "cell-b"]);
  fireEvent.click(screen.getByText("cell-c"));
  expect([value("Origin cell"), value("Destination cell")]).toEqual(["cell-c", ""]);
});
