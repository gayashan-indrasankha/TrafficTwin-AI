import { expect, test } from "@playwright/test";

// Synthetic API responses exercise the replay contract; these are not model results.
test("speed replay: map selection, UTC origin, three horizons and errors (synthetic API)", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (issue) => errors.push(issue.message));
  await page.route("https://tile.openstreetmap.org/**", (route) => route.abort());
  const start = "2017-06-04T03:35:00Z";
  const end = "2017-07-01T07:00:00Z";
  let submitted: Record<string, unknown> | null = null;
  let fail = false;
  await page.route("**/api/v1/forecasts/options", (route) => route.fulfill({ json: {
    source_id: "pems-bay", workspace: "bay-area", label: "forecast_replay", scheme: "70-15-15",
    test_start_utc: start, test_end_utc_exclusive: end, interval_s: 300,
    sensors: [{ location_id: "401129", latitude: 37.266722, longitude: -121.859225 }, { location_id: "404453", latitude: 37.309111, longitude: -121.882596 }],
    source_url: "https://example.com/synthetic", licence: "CC0-1.0", dataset_id: "synthetic-browser-fixture",
  } }));
  await page.route("**/api/v1/forecasts", async (route) => {
    submitted = route.request().postDataJSON();
    if (fail) return route.fulfill({ status: 422, json: { error: { code: "history_unavailable", message: "Complete past speed readings are required", details: {} } } });
    return route.fulfill({ json: {
      ...submitted, model_id: "synthetic-frozen-model", model_version: "synthetic-v1", unit: "km/h",
      period: { start_utc: "2017-01-01T08:00:00Z", end_utc: end }, values: [31, 32, 33],
      history: [{ timestamp_utc: "2017-06-04T03:55:00Z", value: 30 }, { timestamp_utc: "2017-06-04T04:00:00Z", value: 30.5 }],
    } });
  });
  await page.goto("/forecasting");
  await expect(page.getByRole("heading", { name: "Speed forecasting" })).toBeVisible();
  await page.getByRole("button", { name: "Select sensor 404453 on map" }).click();
  await expect(page.getByRole("combobox", { name: /Speed sensor/ })).toHaveValue("404453");
  const origin = page.getByLabel("Forecast origin (UTC)");
  await expect(origin).toHaveAttribute("min", "2017-06-04T03:35");
  await expect(origin).toHaveAttribute("max", "2017-07-01T06:55");
  await origin.fill("2017-06-04T04:00");
  await page.getByRole("button", { name: "Show speed forecast" }).click();
  const result = page.getByRole("region", { name: "Speed forecast result" });
  await expect(result).toBeVisible();
  expect(submitted).toEqual({ schema_version: "1.0", label: "forecast_replay", source_id: "pems-bay", location_id: "404453", metric: "speed", origin_utc: "2017-06-04T04:00:00Z", horizons_min: [15, 30, 60] });
  await expect(result.getByText(/Version: synthetic-v1/)).toBeVisible();
  await expect(result.getByText("Observed", { exact: true })).toBeVisible();
  await expect(result.getByText("Forecast replay", { exact: true }).first()).toBeVisible();
  await expect(result.getByRole("row")).toHaveCount(4);
  await expect(result.getByRole("row", { name: /\+60 .*33\.00/ })).toBeVisible();
  const chart = result.getByRole("region", { name: "Speed history and forecast (UTC)" });
  await expect(chart.locator(".recharts-line-curve")).toHaveCount(2);
  await expect(chart.locator(".recharts-line-dots").last().locator("circle")).toHaveCount(3);
  await page.getByRole("combobox", { name: /Speed sensor/ }).selectOption("401129");
  await expect(result).toHaveCount(0);
  fail = true;
  await page.getByRole("button", { name: "Show speed forecast" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "Complete past speed readings" })).toBeVisible();
  await expect(result).toHaveCount(0);
  expect(errors).toEqual([]);
});
