import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";

import { CctvPage } from "./cctv-page";
import { countSummary, countTable, finalScores } from "./format";

const api = vi.hoisted(() => ({
  getVideoOptions: vi.fn(), listVideoAnalyses: vi.fn(), startVideoAnalysis: vi.fn(), uploadVideoClip: vi.fn(),
  getVideoAccuracy: vi.fn(), getFinalVideoAccuracy: vi.fn(), getJobStatus: vi.fn(),
  videoReplayUrl: (id: string) => `/replay/${id}`,
}));
vi.mock("@/lib/api/client", () => api);
const live = vi.hoisted(() => ({ playWithDetection: vi.fn() }));
vi.mock("@/lib/api/live-video", () => live);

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
  vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue(null); // jsdom cannot draw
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
  await openSaved();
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
  await openSaved();
  fireEvent.click(await screen.findByRole("button", { name: "Run counting" }));
  expect(await screen.findByText("Not the approved file.")).toBeVisible();
  expect(screen.getByRole("button", { name: "Run counting" })).toBeEnabled();
});

it("shows a refused start", async () => {
  api.startVideoAnalysis.mockRejectedValue(new Error("Another clip is being counted."));
  render(<CctvPage />);
  await openSaved();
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
  await openSaved(); // the clip can be played now, so the tabs appear
  expect(screen.getByRole("button", { name: "Run counting" })).toBeEnabled();
  expect(api.uploadVideoClip).toHaveBeenCalledTimes(1);
});

it("offers to try again when the API is not reachable", async () => {
  api.getVideoOptions.mockRejectedValueOnce(new Error("API is unavailable")).mockResolvedValue(options);
  render(<CctvPage />);
  expect(await screen.findByText("API is unavailable")).toBeVisible();
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  await openSaved();
  expect(await screen.findByRole("button", { name: "Run counting" })).toBeEnabled();
});

it("adds up counts per interval and keeps missing scores missing", () => {
  const table = countTable([row(90, "away", "car", 2), row(105, "away", "car", 0), row(90, "towards", "car", 0)]);
  expect(table.rows.map((item) => [item.start_s, item.direction, item.total])).toEqual([[90, "away", 2], [105, "away", 0]]);
  expect(finalScores("new-model", [])).toEqual({ name: "new-model", maeByType: null, mae: null, detected: null, relativeError: null });
});

it("follows the saved replay and jumps to an interval", async () => {
  api.listVideoAnalyses.mockResolvedValue([{ ...analysis("run-1"),
    counts: [row(90, "away", "car", 3), row(90, "away", "bus", 1), row(105, "away", "car", 2), row(105, "away", "bus", 0)] }]);
  render(<CctvPage />);
  await openSaved();
  const first = await screen.findByRole("button", { name: /1:30–1:45 4 vehicles/ });
  const second = screen.getByRole("button", { name: /1:45–2:00 2 vehicles/ });
  expect(first).toHaveAttribute("aria-current", "time");
  const video = screen.getByLabelText<HTMLVideoElement>("Replay with boxes and counting lines");
  let time = 0;
  Object.defineProperty(video, "currentTime", { get: () => time, set: (value) => { time = value; } });
  fireEvent.click(second);
  expect(time).toBe(15);
  expect(second).toHaveAttribute("aria-current", "time");
  time = 3;
  fireEvent.timeUpdate(video);
  expect(first).toHaveAttribute("aria-current", "time");
});

const crossing = (track_id: number) => ({ track_id, class: "car", zone_id: "left-road", direction: "away", time_s: 91 });
const frame = (time_s: number, extra = {}) => [{ type: "frame", time_s, speed: 1, lines: [], crossings: [],
  boxes: [{ box_px: [0, 0, 9, 9], track_id: 7, class: "car" }], ...extra }, new Uint8Array()];

/** Most tests start on the second tab. */
const openSaved = async () => fireEvent.click(await screen.findByRole("tab", { name: "Saved counts" }));

/** A stream that the test feeds one message at a time. */
function feed() {
  const ready: unknown[] = [];
  let wake = () => {};
  async function* messages() {
    while (true) {
      while (ready.length) yield ready.shift();
      await new Promise<void>((done) => { wake = done; });
    }
  }
  live.playWithDetection.mockResolvedValue(messages());
  return (...items: unknown[]) => { ready.push(...items); wake(); };
}

it("updates the numbers while the clip plays, pauses, and compares with the person at the end", async () => {
  const send = feed();
  render(<CctvPage />);
  const summary = await screen.findByRole("region", { name: "Count summary" });
  // Nothing was counted yet, which is not the same as 0. The total and each of the six types say so.
  expect(within(summary).getAllByText("–")).toHaveLength(7);
  expect(within(summary).queryByText("0")).toBeNull();
  fireEvent.change(screen.getByRole("combobox", { name: "Model" }), { target: { value: "default" } });
  fireEvent.click(screen.getByRole("button", { name: "Play and detect" }));
  send([{ type: "status", message: "Loading the detector" }, new Uint8Array()]);
  expect(await screen.findByText("Loading the detector…")).toBeVisible();
  expect(live.playWithDetection).toHaveBeenCalledWith("made-up", "default", expect.any(AbortSignal));
  expect(screen.getByRole("button", { name: "Run counting", hidden: true })).toBeDisabled();

  send(frame(90, { counts: [row(90, "away", "car", 0)] }), frame(90.01, { counts: [row(90, "away", "car", 1)], crossings: [crossing(7)] }));
  await waitFor(() => expect(within(summary).getByRole("listitem")).toHaveTextContent("car1100%"));
  expect(screen.getByText("car 7, left road, away")).toBeVisible();
  expect(screen.getByText("Detecting in real time")).toBeVisible();
  expect(screen.getByText("1 vehicles in view")).toBeVisible();

  fireEvent.click(screen.getByRole("button", { name: "Pause" }));
  send(frame(90.02, { counts: [row(90, "away", "car", 2)], crossings: [crossing(8)] }));
  await new Promise((done) => setTimeout(done, 30));
  expect(within(summary).getByRole("listitem")).toHaveTextContent("car1100%");
  fireEvent.click(screen.getByRole("button", { name: "Continue" }));
  await waitFor(() => expect(within(summary).getByRole("listitem")).toHaveTextContent("car2100%"));

  send([{ type: "done", accuracy }, new Uint8Array()]);
  expect(await screen.findByText(/Counted by a person/)).toHaveTextContent("Counted by the system: 4SyntheticCounted by a person: 5Synthetic");
  expect(screen.getByRole("button", { name: "Play again" })).toBeEnabled();
  expect(screen.getByRole("button", { name: "Run counting", hidden: true })).toBeEnabled();
});

it("shows one video at a time, and pauses detection while the saved counts are open", async () => {
  api.listVideoAnalyses.mockResolvedValue([analysis("run-1")]);
  const send = feed();
  render(<CctvPage />);
  const play = await screen.findByRole("tab", { name: "Play and detect" });
  const saved = screen.getByRole("tab", { name: "Saved counts" });
  const canvas = () => screen.queryByRole("img", { name: /vehicles that are detected now/ });
  const replay = () => screen.queryByLabelText("Replay with boxes and counting lines");
  expect(play).toHaveAttribute("aria-selected", "true");
  expect([canvas() !== null, replay() !== null]).toEqual([true, false]);

  fireEvent.click(screen.getByRole("button", { name: "Play and detect" }));
  send(frame(90, { counts: [row(90, "away", "car", 1)] }));
  await screen.findByRole("button", { name: "Pause" });
  fireEvent.keyDown(play, { key: "ArrowRight" });
  expect(saved).toHaveAttribute("aria-selected", "true");
  expect(saved).toHaveFocus();
  expect([canvas() !== null, replay() !== null]).toEqual([false, true]);
  expect(screen.getByRole("button", { name: "Run counting" })).toBeDisabled();
  expect(screen.getByText(/Detection is still open in the other tab/)).toBeVisible();

  send(frame(90.01, { counts: [row(90, "away", "car", 2)] }));
  await new Promise((done) => setTimeout(done, 30));
  fireEvent.click(play);
  const summary = screen.getByRole("region", { name: "Count summary" });
  expect(within(summary).getByRole("listitem")).toHaveTextContent("car1100%"); // the counts stayed and did not go on
  fireEvent.click(screen.getByRole("button", { name: "Continue" }));
  await waitFor(() => expect(within(summary).getByRole("listitem")).toHaveTextContent("car2100%"));
});

it("cancels a start that is not finished when the saved counts are opened", async () => {
  feed();
  render(<CctvPage />);
  fireEvent.click(await screen.findByRole("button", { name: "Play and detect" }));
  await waitFor(() => expect(live.playWithDetection).toHaveBeenCalled());
  await openSaved();
  expect(live.playWithDetection.mock.calls[0][2].aborted).toBe(true);
  expect(screen.getByRole("button", { name: "Run counting" })).toBeEnabled();
  expect(screen.getByText("No count is saved on this computer yet.")).toBeVisible();
});

it("stops the detector with the button and when the user leaves the page", async () => {
  const send = feed();
  const page = render(<CctvPage />);
  fireEvent.click(await screen.findByRole("button", { name: "Play and detect" }));
  send(frame(90));
  fireEvent.click(await screen.findByRole("button", { name: "Stop" }));
  expect(live.playWithDetection.mock.calls[0][2].aborted).toBe(true);
  feed();
  fireEvent.click(screen.getByRole("button", { name: "Play and detect" }));
  await waitFor(() => expect(live.playWithDetection).toHaveBeenCalledTimes(2));
  page.unmount();
  expect(live.playWithDetection.mock.calls[1][2].aborted).toBe(true);
});

it("shows why detection failed and lets the user start again", async () => {
  const send = feed();
  render(<CctvPage />);
  fireEvent.click(await screen.findByRole("button", { name: "Play and detect" }));
  send([{ type: "error", message: "The clip on this computer is not the approved file." }, new Uint8Array()]);
  expect(await screen.findByRole("alert")).toHaveTextContent("not the approved file");
  live.playWithDetection.mockRejectedValue(new Error("Another clip is being counted."));
  fireEvent.click(screen.getByRole("button", { name: "Play and detect" }));
  expect(await screen.findByText("Another clip is being counted.")).toBeVisible();
});

it("offers no detection on a computer that cannot detect", async () => {
  api.getVideoOptions.mockResolvedValue({ ...options, can_count: false });
  render(<CctvPage />);
  await screen.findByText(/Counting is not available on this computer/);
  expect(screen.queryByRole("button", { name: "Play and detect" })).toBeNull();
});

it("keeps an interval without vehicles as 0", () => {
  const summary = countSummary([row(90, "away", "car", 2), row(105, "away", "car", 0), row(90, "towards", "car", 0)]);
  expect(summary.total).toBe(2);
  expect(summary.routes).toEqual([{ zone_id: "left-road", direction: "away", count: 2 }]);
  expect(summary.intervals.map((item) => [item.start_s, item.total])).toEqual([[90, 2], [105, 0]]);
});
