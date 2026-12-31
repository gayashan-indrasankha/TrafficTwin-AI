import { expect, test } from "@playwright/test";

test("speed replay journey through Next proxy, real API and frozen model files", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (issue) => errors.push(issue.message));
  await page.route("https://tile.openstreetmap.org/**", (route) => route.abort());
  const optionsResponse = await page.request.get("/api/v1/forecasts/options");
  expect(optionsResponse.status()).toBe(200);
  const options = await optionsResponse.json();
  await page.goto("/forecasting");
  await expect(page.getByRole("combobox", { name: /Speed sensor/ })).toHaveValue(options.sensors[0].location_id);
  const post = page.waitForResponse((r) => r.url().endsWith("/api/v1/forecasts") && r.request().method() === "POST");
  await page.getByRole("button", { name: "Show speed forecast" }).click();
  const response = await post;
  expect(response.status(), await response.text()).toBe(200);
  const answer = await response.json();
  expect(answer).toMatchObject({ label: "forecast_replay", metric: "speed", unit: "km/h", origin_utc: options.test_start_utc, horizons_min: [15, 30, 60] });
  expect(answer.values).toHaveLength(3);
  expect(answer.values.every((v: number) => Number.isFinite(v) && v >= 0)).toBe(true);
  expect(answer.history).toHaveLength(13);
  expect(answer.history.every((row: { timestamp_utc: string }) => row.timestamp_utc <= answer.origin_utc)).toBe(true);
  const result = page.getByRole("region", { name: "Speed forecast result" });
  await expect(result).toBeVisible();
  await expect(result.getByText(`Model: ${answer.model_id}. Version: ${answer.model_version}.`)).toBeVisible();
  await expect(result.getByRole("row")).toHaveCount(4);
  for (let i = 0; i < 3; i++) {
    await expect(result.getByRole("row", { name: new RegExp(`\\+${answer.horizons_min[i]} `) })).toContainText(answer.values[i].toFixed(2));
  }
  await expect(result.getByRole("region", { name: "Speed history and forecast (UTC)" }).locator(".recharts-line-curve")).toHaveCount(2);
  const rejected = await page.request.post("/api/v1/forecasts", { data: {
    ...response.request().postDataJSON(), origin_utc: options.test_end_utc_exclusive,
  } });
  expect(rejected.status()).toBe(422);
  expect((await rejected.json()).error.code).toBe("unsupported_domain");
  expect(errors).toEqual([]);
  // Report identity/shape only: no test metrics or fabricated expected speeds.
  console.log(JSON.stringify({ journey: "forecast_replay", scheme: options.scheme, sensor: answer.location_id,
    origin_utc: answer.origin_utc, model_version: answer.model_version, horizons: answer.values.length, history_rows: answer.history.length }));
});
