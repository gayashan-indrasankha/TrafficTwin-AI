import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";

import { CctvPage } from "./cctv-page";
import { countTable, finalScores } from "./format";

const api = vi.hoisted(() => ({
  getVideoOptions: vi.fn(), listVideoAnalyses: vi.fn(), startVideoAnalysis: vi.fn(), uploadVideoClip: vi.fn(),
  getVideoAccuracy: vi.fn(), getFinalVideoAccuracy: vi.fn(), getJobStatus: vi.fn(),
  videoReplayUrl: (id: string) => `/replay/${id}`,
}));
vi.mock("@/lib/api/client", () => api);

// All values in this file are made up.
const options = {
  clips: [{ clip_id: "made-up", available: true, section: { start_s: 90, end_s: 165 } }],
  versions: [
    { id: "finetuned", name: "Fine-tuned Nano", description: "own clips" },
    { id: "default", name: "Default Nano", description: "pretrained" },
  ],
  can_count: true, upload_limits: { max_mb: 200, max_minutes: 5 },
};
const row = (start_s: number, direction: string, kind: string, count: number) =>
  ({ zone_id: "left-road", start_s, interval_s: 15, direction, class: kind, count });
const analysis = (analysis_id: string) => ({
  label: "synthetic", analysis_id, model_id: "rf-detr-nano-pettah-A", processing_fps: 10,
  counts: [row(90, "away", "car", 3), row(90, "away", "bus", 1), row(90, "towards", "car", 0), row(90, "towards", "bus", 0)],
});
const accuracy = {
  manual_label: "synthetic", detected_label: "synthetic", interval_s: 15, manual_total: 5, detected_total: 4,
  relative_error: 0.2, mae: 1, mae_by_type: 1.5, types: [{ class: "three_wheeler", manual: 2, detected: 1, mae: 1 }],
  intervals: [{ start_s: 90, zone_id: "left-road", direction: "away", manual: 5, detected: 4 }],
};
const metric = (name: string, value: number, group?: string) => ({ target: "vehicle_count", metric: name, value, unit: "x", group });
const evaluation = {
  label: "synthetic", split: "a made-up test", model_id: "rf-detr-nano-pettah-A", limitations: ["Made up."],
  metrics: [metric("MAE", 0.5), metric("MAE", 9, "all cells"), metric("MAE", 1, "type:car"), metric("MAE", 0.25, "type:bus"),
    metric("manual_total", 12), metric("detector_total", 11), metric("relative_error", 1 / 12)],
  baselines: [{ model_id: "rf-detr-small-tuned", metrics: [metric("MAE", 2)] }],
};
const job = (state: string, extra = {}) =>
  ({ job_id: "job-1", state, label: "synthetic", progress: 1, result_ref: null, error: null, ...extra });

beforeEach(() => {
  vi.resetAllMocks();
  vi.stubGlobal("ResizeObserver", class { observe() {} unobserve() {} disconnect() {} });
  api.getVideoOptions.mockResolvedValue(options);
  api.listVideoAnalyses.mockResolvedValue([]);
  api.getVideoAccuracy.mockResolvedValue(accuracy);
  api.getFinalVideoAccuracy.mockResolvedValue(evaluation);
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

it("counts the approved clip and shows the replay, counts and accuracy", async () => {
  api.startVideoAnalysis.mockResolvedValue({ job_id: "job-1" });
  api.getJobStatus.mockResolvedValue(job("succeeded", { result_ref: "run-2" }));
  api.listVideoAnalyses.mockResolvedValueOnce([analysis("run-1")]).mockResolvedValue([analysis("run-3"), analysis("run-2")]);
  render(<CctvPage />);
  fireEvent.click(await screen.findByRole("radio", { name: /Default Nano/ }));
  fireEvent.click(screen.getByRole("button", { name: "Run counting" }));
  // The finished run is shown, although a newer one is in the list.
  const video = await waitFor(() => {
    const element = screen.getByLabelText("Replay with boxes and counting lines");
    expect(element).toHaveAttribute("src", "/replay/run-2");
    return element;
  });
  expect(api.startVideoAnalysis).toHaveBeenCalledWith("made-up", "default");
  const counts = screen.getByRole("region", { name: "Counts" });
  expect(within(counts).getByRole("row", { name: "1:30–1:45 left road, away 3 1 4" })).toBeVisible();
  expect(within(counts).queryByText(/towards/)).toBeNull();
  const run = screen.getByRole("region", { name: "Accuracy of this run" });
  expect(await within(run).findByRole("row", { name: "three wheeler 2 1 1.00" })).toBeVisible();
  expect(within(run).getByText("1.50")).toBeVisible();
  expect(within(run).getByRole("columnheader", { name: "Person (synthetic)" })).toBeVisible();
  expect(screen.getByRole("button", { name: "Run counting" })).toBeEnabled();
  fireEvent.error(video);
  expect(screen.getByText(/replay is not on this computer/)).toBeVisible();
});

it("shows the saved final test and never fills a missing number", async () => {
  render(<CctvPage />);
  const table = await screen.findByRole("region", { name: "Final test" });
  expect(await within(table).findByRole("row", { name: "Fine-tuned Nano 1.25 0.50 11 8.3%" })).toBeVisible();
  expect(within(table).getByRole("row", { name: "Tuned Small Missing 2.00 Missing Missing" })).toBeVisible();
  expect(within(table).getByText(/only for a later section of the same clip/)).toBeVisible();
});

it("shows why a job failed and lets the user try again", async () => {
  api.startVideoAnalysis.mockResolvedValue({ job_id: "job-1" });
  api.getJobStatus.mockResolvedValue(job("failed", { error: { code: "clip_changed", message: "Not the approved file." } }));
  render(<CctvPage />);
  fireEvent.click(await screen.findByRole("button", { name: "Run counting" }));
  expect(await screen.findByText("Not the approved file.")).toBeVisible();
  expect(screen.getByRole("button", { name: "Run counting" })).toBeEnabled();
});

it("shows a refused start", async () => {
  api.startVideoAnalysis.mockRejectedValue(new Error("Another clip is being counted."));
  render(<CctvPage />);
  fireEvent.click(await screen.findByRole("button", { name: "Run counting" }));
  expect(await screen.findByText("Another clip is being counted.")).toBeVisible();
  expect(screen.getByRole("button", { name: "Run counting" })).toBeEnabled();
});

it("explains when this computer cannot count, but still shows the final test", async () => {
  api.getVideoOptions.mockResolvedValue({ ...options, can_count: false });
  render(<CctvPage />);
  expect(await screen.findByText(/Counting is not available on this computer/)).toBeVisible();
  expect(screen.getByRole("button", { name: "Run counting" })).toBeDisabled();
  expect(await screen.findByRole("row", { name: /^Fine-tuned Nano/ })).toBeVisible();
});

it("asks for the clip when it is missing, and refuses a file that is too large before sending it", async () => {
  api.getVideoOptions
    .mockResolvedValueOnce({ ...options, clips: [{ ...options.clips[0], available: false }] })
    .mockResolvedValue(options);
  api.uploadVideoClip.mockResolvedValue(undefined);
  render(<CctvPage />);
  const input = await screen.findByLabelText(/Upload the prepared MP4 file/);
  const large = new File(["x"], "large.mp4", { type: "video/mp4" });
  Object.defineProperty(large, "size", { value: 200_000_001 });
  fireEvent.change(input, { target: { files: [large] } });
  expect(await screen.findByText("A clip can have at most 200 MB.")).toBeVisible();
  expect(api.uploadVideoClip).not.toHaveBeenCalled();
  fireEvent.change(input, { target: { files: [new File(["x"], "clip.mp4", { type: "video/mp4" })] } });
  await waitFor(() => expect(screen.getByRole("button", { name: "Run counting" })).toBeEnabled());
  expect(api.uploadVideoClip).toHaveBeenCalledTimes(1);
});

it("offers to try again when the API is not reachable", async () => {
  api.getVideoOptions.mockRejectedValueOnce(new Error("API is unavailable")).mockResolvedValue(options);
  render(<CctvPage />);
  expect(await screen.findByText("API is unavailable")).toBeVisible();
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  expect(await screen.findByRole("button", { name: "Run counting" })).toBeEnabled();
});

it("adds up counts per interval and keeps missing scores missing", () => {
  const table = countTable([row(90, "away", "car", 2), row(105, "away", "car", 0), row(90, "towards", "car", 0)]);
  expect(table.rows.map((item) => [item.start_s, item.direction, item.total])).toEqual([[90, "away", 2], [105, "away", 0]]);
  expect(finalScores("new-model", [])).toEqual({ name: "new-model", maeByType: null, mae: null, detected: null, relativeError: null });
});
