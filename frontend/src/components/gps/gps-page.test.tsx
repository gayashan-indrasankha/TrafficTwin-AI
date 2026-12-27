import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { GpsPage } from "./gps-page";

const { getGpsAggregates, predictTravelTime } = vi.hoisted(() => ({ getGpsAggregates: vi.fn(), predictTravelTime: vi.fn() }));
vi.mock("@/lib/api/client", () => ({ getGpsAggregates, predictTravelTime }));
vi.mock("./gps-map", () => ({ GpsMap: () => <div>Map</div> }));

beforeEach(() => { vi.clearAllMocks(); });

it("loads observed cells and requests a labelled travel-time estimate", async () => {
  getGpsAggregates.mockResolvedValue([{ cell_id: "porto-g01--861-4114", mean_speed_kmh: 20, count: 5 }]);
  predictTravelTime.mockResolvedValue({ label: "ml_estimate", travel_time_s: 123, model_version: "synthetic-v1" });
  render(<GpsPage />);
  fireEvent.click(screen.getByText("Load speeds"));
  await waitFor(() => expect(screen.getByText(/Observed: 1 cells/)).toBeTruthy());
  fireEvent.change(screen.getByLabelText("Origin cell"), { target: { value: "porto-g01--861-4114" } });
  fireEvent.change(screen.getByLabelText("Destination cell"), { target: { value: "porto-g01--861-4114" } });
  fireEvent.click(screen.getByText("Estimate"));
  await waitFor(() => expect(screen.getByText(/ML estimate: 123 seconds/)).toBeTruthy());
  expect(predictTravelTime).toHaveBeenCalledWith(expect.objectContaining({ origin_cell: "porto-g01--861-4114" }));
});
