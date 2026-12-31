import { expect, test } from "@playwright/test";

// No screenshots or recordings here: the replay can show faces and number plates.
test("CCTV journey: count the approved clip with our model, watch the replay and see the accuracy", async ({ page }) => {
  await page.goto("/cctv");
  await expect(page.getByRole("radio", { name: /Fine-tuned Nano/ })).toBeChecked();
  const post = page.waitForResponse((r) => r.url().endsWith("/api/v1/video/analyses") && r.request().method() === "POST");
  await page.getByRole("button", { name: "Run counting" }).click();
  const response = await post;
  expect(response.status()).toBe(202);
  const { job_id } = await response.json();

  const busy = await page.request.post("/api/v1/video/analyses", { data: { clip_id: "pettah-a", version: "default" } });
  expect(busy.status()).toBe(409);
  await expect(page.getByRole("progressbar")).not.toHaveAttribute("aria-valuenow", /^[0-9]$/, { timeout: 120_000 });
  await expect(page.getByText("Succeeded", { exact: true })).toBeVisible({ timeout: 540_000 });

  const job = await (await page.request.get(`/api/v1/jobs/${job_id}`)).json();
  const path = `/api/v1/video/analyses/${job.result_ref}`;
  const result = await (await page.request.get(path)).json();
  const accuracy = await (await page.request.get(`${path}/accuracy`)).json();
  expect(result).toMatchObject({ label: "ml_estimate", clip_id: "pettah-a", model_id: "rf-detr-nano-pettah-A" });
  // The same model and settings gave these numbers in the TT-053 validation run (RQ3_FINETUNING.md section 7).
  expect(accuracy).toMatchObject({ manual_total: 111, detected_total: 109 });
  expect(accuracy.mae).toBeCloseTo(0.6, 5);
  expect(accuracy.mae_by_type).toBeCloseTo(1.6, 5);

  const run = page.getByRole("region", { name: "Accuracy of this run" });
  await expect(run.getByText("109", { exact: true })).toBeVisible();
  await expect(run.getByText("1.60", { exact: true })).toBeVisible();
  await expect(run.getByText("Observed", { exact: true })).toBeVisible();
  await expect(page.getByRole("region", { name: "Counts" }).getByRole("row")).toHaveCount(11); // 5 intervals x 2 directions
  await expect(page.getByRole("row", { name: /^Fine-tuned Nano 1\.75 0\.88 155/ })).toBeVisible();

  // The browser really plays the replay and can jump to another moment.
  const video = page.getByLabel("Replay with boxes and counting lines");
  const played = await video.evaluate(async (element: HTMLVideoElement) => {
    element.muted = true;
    element.currentTime = 60;
    await new Promise((done) => element.addEventListener("seeked", done, { once: true }));
    await element.play();
    await new Promise((done) => setTimeout(done, 1500));
    element.pause();
    return { duration: element.duration, time: element.currentTime, width: element.videoWidth, error: element.error?.message };
  });
  expect(played.error).toBeUndefined();
  expect(played.duration).toBeCloseTo(75, 0);
  expect(played.time).toBeGreaterThan(60.5);
  expect(played.width).toBe(1280);
  console.log(JSON.stringify({ job: job.state, run: job.result_ref, manual: accuracy.manual_total, detected: accuracy.detected_total,
    mae: accuracy.mae, maeByType: accuracy.mae_by_type, processingFps: result.processing_fps, played }));
});
