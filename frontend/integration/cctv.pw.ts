import { expect, test } from "@playwright/test";

// No screenshots or recordings here: the replay can show faces and number plates.
test("detection during playback: real time, same counts as the saved run, and free again after leaving", async ({ page }) => {
  await page.goto("/cctv");
  const player = page.getByRole("region", { name: "Detection during playback" });
  await player.getByRole("button", { name: "Play and detect" }).click();
  await expect(player.getByText("Detecting in real time")).toBeVisible({ timeout: 90_000 });
  const began = Date.now();
  const summary = page.getByRole("region", { name: "Count summary" });
  const totals: number[] = [];
  let slow = 0;
  let checks = 0;
  while (!(await player.getByRole("button", { name: "Play again" }).isVisible())) {
    expect(await player.getByRole("alert").count()).toBe(0);
    totals.push(Number(await summary.locator("p.text-4xl").textContent()));
    checks += 1;
    if (await player.getByText(/this computer is slower/).isVisible()) slow += 1;
    await page.waitForTimeout(1000);
  }
  const seconds = (Date.now() - began) / 1000;
  await expect(player.getByText(/Counted by a person/)).toContainText("Counted by the system: 109");
  await expect(player.getByText(/Counted by a person/)).toContainText("Counted by a person: 111");
  expect(totals).toEqual([...totals].sort((a, b) => a - b)); // the total only grows while the clip plays
  expect(new Set(totals).size).toBeGreaterThan(20);
  expect(seconds).toBeLessThan(85); // the section is 75 s long

  await player.getByRole("button", { name: "Play again" }).click();
  await expect(player.getByText(/^Detecting (in real time|at )/)).toBeVisible({ timeout: 30_000 }); // free again, at any speed
  await page.goto("/about");
  await page.waitForTimeout(2000);
  await page.goto("/cctv");
  await player.getByRole("button", { name: "Play and detect" }).click();
  await expect(player.getByText(/^Detecting (in real time|at )/)).toBeVisible({ timeout: 30_000 });
  await player.getByRole("button", { name: "Stop" }).click();
  await page.waitForTimeout(1000);
  console.log(JSON.stringify({ seconds, checks, slow, totals }));
});

test("CCTV journey: count the approved clip with our model, watch the replay and see the accuracy", async ({ page }) => {
  await page.goto("/cctv");
  await page.getByRole("tab", { name: "Saved counts" }).click();
  await expect(page.getByRole("radio", { name: /Fine-tuned Nano/ })).toBeChecked();
  const post = page.waitForResponse((r) => r.url().endsWith("/api/v1/video/analyses") && r.request().method() === "POST");
  await page.getByRole("button", { name: "Run counting" }).click();
  const response = await post;
  expect(response.status()).toBe(202);
  const { job_id } = await response.json();

  const busy = await page.request.post("/api/v1/video/analyses", { data: { clip_id: "pettah-a", version: "default" } });
  expect(busy.status()).toBe(409);
  await expect(page.getByRole("progressbar", { name: "Job progress" })).not.toHaveAttribute("aria-valuenow", /^[0-9]$/, { timeout: 120_000 });
  await expect(page.getByText(/^(Succeeded|Failed)$/)).toBeVisible({ timeout: 540_000 }); // a failed job ends the test at once
  await expect(page.getByText("Succeeded", { exact: true })).toBeVisible();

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
