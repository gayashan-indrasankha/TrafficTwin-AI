import { expect, test } from "@playwright/test";

// GitHub has no detector and no clip, so every API answer here is made up and labelled synthetic.
// integration/cctv.pw.ts runs the same journey with the real API, model and clip.
const row = (kind: string, count: number) =>
  ({ zone_id: "left-road", start_s: 90, interval_s: 15, direction: "away", class: kind, count });
const analysis = {
  schema_version: "1.0", label: "synthetic", analysis_id: "made-up-run", clip_id: "made-up",
  line_zones: [{ id: "left-road", start_px: [0, 1], end_px: [2, 1] }], counts: [row("car", 3), row("bus", 1)],
  clip_fps: 30, processing_fps: 10, model_id: "rf-detr-nano-pettah-A", thresholds: { confidence: 0.3 },
  annotated_video_ref: "made-up-run/replay.mp4",
};
const metric = (name: string, value: number, group?: string) => ({ target: "vehicle_count", metric: name, value, unit: "x", group });

test("CCTV page counts a clip and shows the results (made-up API answers)", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  let polls = 0;
  let started: unknown = null;
  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname.replace("/api/v1", "");
    const job = { schema_version: "1.0", label: "synthetic", job_id: "job-1", type: "video_analysis", error: null, result_ref: null };
    if (path === "/video/clips") return route.fulfill({ json: {
      clips: [{ clip_id: "made-up", available: true, section: { start_s: 90, end_s: 165 } }],
      versions: [{ id: "finetuned", name: "Fine-tuned Nano", description: "made up" }],
      can_count: true, upload_limits: { max_mb: 200, max_minutes: 5 } } });
    if (path === "/video/analyses" && route.request().method() === "POST") {
      started = route.request().postDataJSON();
      return route.fulfill({ status: 202, json: { ...job, state: "queued", progress: 0 } });
    }
    if (path === "/video/analyses") return route.fulfill({ json: { analyses: polls > 2 ? [analysis] : [] } });
    if (path === "/jobs/job-1") {
      polls += 1;
      // The first status check fails, as when the server is busy loading the model.
      if (polls === 1) return route.fulfill({ status: 503, json: { error: { code: "busy", message: "Server is busy" } } });
      return route.fulfill({ json: polls > 2
        ? { ...job, state: "succeeded", progress: 1, result_ref: "made-up-run" } : { ...job, state: "running", progress: 0.4 } });
    }
    if (path === "/video/analyses/made-up-run/accuracy") return route.fulfill({ json: {
      analysis_id: "made-up-run", manual_label: "synthetic", detected_label: "synthetic", interval_s: 15, manual_total: 5,
      detected_total: 4, relative_error: 0.2, mae: 1, mae_by_type: 1.5, types: [{ class: "car", manual: 4, detected: 3, mae: 1 },
        { class: "three_wheeler", manual: 1, detected: 1, mae: 0 }],
      intervals: [{ start_s: 90, zone_id: "left-road", direction: "away", manual: 5, detected: 4 }] } });
    if (path === "/video/accuracy") return route.fulfill({ json: {
      label: "synthetic", split: "a made-up test", model_id: "rf-detr-nano-pettah-A", baselines: [], limitations: ["Made up."],
      metrics: [metric("MAE", 0.5), metric("MAE", 1.25, "type:car"), metric("manual_total", 12), metric("detector_total", 11),
        metric("relative_error", 0.1)] } });
    return route.fulfill({ status: 404, json: { error: { code: "not_found", message: "Not found" } } }); // also the replay
  });

  await page.goto("/cctv");
  await expect(page.getByRole("heading", { name: "CCTV Analytics" })).toBeVisible();
  await page.getByRole("tab", { name: "Saved counts" }).click();
  await page.getByRole("button", { name: "Run counting" }).click();
  await expect(page.getByText("40% complete")).toBeVisible();
  await expect(page.getByRole("button", { name: "Counting…" })).toBeDisabled();
  await expect(page.getByRole("row", { name: "1:30–1:45 left road, away 3 1 4" })).toBeVisible();
  expect(started).toEqual({ clip_id: "made-up", version: "finetuned" });
  await expect(page.getByRole("region", { name: "Accuracy of this run" }).getByText("1.50")).toBeVisible();
  await expect(page.getByRole("img", { name: /Vehicles per interval/ }).locator(".recharts-bar-rectangle")).toHaveCount(2);
  await expect(page.getByText("The replay is not on this computer or cannot be played.")).toBeVisible();
  await expect(page.getByRole("row", { name: "Fine-tuned Nano 1.25 0.50 11 10.0%" })).toBeVisible();

  // On a phone, wide tables scroll inside their own box and the page does not move sideways.
  await page.setViewportSize({ width: 375, height: 812 });
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBe(375);
  expect(errors).toEqual([]);
});
