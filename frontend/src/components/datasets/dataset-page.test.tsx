import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import type { DatasetManifest } from "@/lib/contracts/DatasetManifest";
import { getDataset, getDatasets, getDatasetSample } from "@/lib/api/client";
import { DatasetPage } from "./dataset-page";
import { fixturePreview, recordedCounts, webSource } from "./dataset-data";

vi.mock("@/lib/api/client", () => ({ getDataset: vi.fn(), getDatasets: vi.fn(), getDatasetSample: vi.fn() }));
const manifest: DatasetManifest = { schema_version: "1.0", label: "synthetic", dataset_id: "synthetic-a", source_url: "https://example.org/synthetic",
  licence: "Apache-2.0", geography: "Synthetic network", time_zone: "simulation seconds", period: null, interval_s: null,
  checksum: "synthetic-checksum", splits: { train: "160 runs at [300, 400] veh/h", test: "No recorded count" }, limitations: ["Synthetic only"] };
beforeEach(() => {
  vi.mocked(getDatasets).mockResolvedValue([manifest]);
  vi.mocked(getDataset).mockImplementation(async (id) => ({ ...manifest, dataset_id: id }));
  vi.mocked(getDatasetSample).mockResolvedValue(null);
});
afterEach(() => { cleanup(); vi.resetAllMocks(); });

it("extracts only explicit counts, not dates, ratios or demand", () => {
  expect(recordedCounts(manifest.splits.train)).toBe("160 runs");
  expect(recordedCounts("60 points, 600 runs")).toBe("60 points; 600 runs");
  expect(recordedCounts("[2013-07-01, 2013-08-14): 176175 observed trips")).toBe("176175 trips");
  expect(recordedCounts("2 observed rows with a duplicate ID; 75 observed trips crossing a boundary")).toBe("2 rows; 75 trips");
  expect(recordedCounts("2017-01-01T08:00:00Z/2017-05-08T00:05:00Z")).toBe("Not recorded");
  expect(recordedCounts("70/15/15")).toBe("Not recorded");
  expect(webSource("javascript:alert(1)")).toBe(false);
});

it("preserves fixture blanks and source zero values", () => {
  expect(fixturePreview(",speed\nlocal,0\nlocal2,\n")).toEqual({ columns: ["timestamp_local_1", "speed"], rows: [["local", "0"], ["local2", null]] });
});

it("shows manifest fields, actual counts, unknowns and limitations", async () => {
  render(<DatasetPage />);
  const section = await screen.findByRole("region", { name: "Dataset manifest" });
  expect(within(section).getByText("160 runs")).toBeTruthy();
  expect(within(section).getByText("Not recorded")).toBeTruthy();
  expect(within(section).getAllByText("Not recorded / not applicable")).toHaveLength(3);
  expect(within(section).getByText("synthetic-checksum")).toBeTruthy();
  expect(within(section).getByRole("link")).toHaveAttribute("href", manifest.source_url);
  expect(within(section).getByText("Synthetic only")).toBeTruthy();
  expect(await screen.findByText(/No permitted sample available/)).toBeTruthy();
});

it("shows only labelled synthetic sample rows without zero filling", async () => {
  vi.mocked(getDatasetSample).mockResolvedValue(",speed\n2017-03-12 01:30:00,\n2017-03-12 01:35:00,0\n");
  render(<DatasetPage />);
  const table = await screen.findByRole("table", { name: "Synthetic fixture sample rows" });
  expect(within(table).getByText("Missing")).toBeTruthy();
  expect(within(table).getByText("0")).toBeTruthy();
  expect(screen.getByText(/Speeds are mph/)).toBeTruthy();
});

it("ignores a delayed response for a previously selected dataset", async () => {
  vi.mocked(getDatasets).mockResolvedValue([manifest, { ...manifest, dataset_id: "synthetic-b" }]);
  let finish!: (m: DatasetManifest) => void;
  vi.mocked(getDataset).mockImplementation((id) => id === "synthetic-a" ? new Promise((resolve) => { finish = resolve; }) : Promise.resolve({ ...manifest, dataset_id: id }));
  render(<DatasetPage />);
  const picker = await screen.findByLabelText("Dataset");
  fireEvent.change(picker, { target: { value: "synthetic-b" } });
  await screen.findByRole("heading", { name: "synthetic-b" });
  await act(async () => finish(manifest));
  expect(screen.queryByRole("heading", { name: "synthetic-a" })).toBeNull();
});

it("keeps the manifest when the same dataset is chosen again", async () => {
  render(<DatasetPage />);
  await screen.findByRole("heading", { name: "synthetic-a" });
  fireEvent.change(screen.getByLabelText("Dataset"), { target: { value: "synthetic-a" } });
  expect(screen.getByRole("heading", { name: "synthetic-a" })).toBeTruthy();
});

it("shows empty and error states without fabricated datasets", async () => {
  vi.mocked(getDatasets).mockResolvedValue([]);
  const view = render(<DatasetPage />);
  expect(await screen.findByText("No dataset manifests")).toBeTruthy();
  view.unmount();
  vi.mocked(getDatasets).mockRejectedValue(new Error("API unavailable"));
  render(<DatasetPage />);
  expect(await screen.findByRole("alert")).toHaveTextContent("API unavailable");
  expect(screen.queryByRole("table")).toBeNull();
});
