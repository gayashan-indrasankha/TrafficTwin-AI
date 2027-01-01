import { expect, test } from "@playwright/test";

test("flow replay shows three horizons and reports missing history (synthetic API)", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  const start = "2019-10-01T00:00:00Z";
  const end = "2019-12-01T00:00:00Z";
  let submitted: Record<string, unknown> | null = null;
  let fail = false;
  await page.route("**/api/v1/health", (route) => route.fulfill({ json: { status: "ok" } }));
  await page.route("**/api/v1/forecasts/options?metric=flow", (route) => route.fulfill({ json: {
    source_id: "synthetic-flow-source", workspace: "bay-area", label: "forecast_replay",
    test_start_utc: start, test_end_utc_exclusive: end, interval_s: 300,
    sensors: [{ location_id: "station-a" }, { location_id: "station-b" }],
    source_url: "https://example.org/synthetic-flow", licence: "CC BY-NC 4.0", dataset_id: "synthetic-flow-fixture",
  } }));
  await page.route("**/api/v1/forecasts", (route) => {
    submitted = route.request().postDataJSON();
    if (fail) return route.fulfill({ status: 422, json: { error: {
      code: "history_unavailable", message: "Complete past flow readings are required", details: {},
    } } });
    return route.fulfill({ json: {
      ...submitted, model_id: "synthetic-frozen-flow", model_version: "synthetic-v1", unit: "vehicles/interval",
      period: { start_utc: "2019-01-01T00:00:00Z", end_utc: end }, values: [12, 13, 14],
      history: [{ timestamp_utc: "2019-11-01T02:55:00Z", value: 10 }, { timestamp_utc: "2019-11-01T03:00:00Z", value: 11 }],
    } });
  });

  await page.goto("/forecasting");
  await page.getByRole("button", { name: "Flow", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Flow forecasting" })).toBeVisible();
  await expect(page.getByText("synthetic-flow-fixture")).toBeVisible();
  await page.getByRole("combobox", { name: "Flow sensor" }).selectOption("station-b");
  await page.getByLabel("Forecast origin (UTC)").fill("2019-11-01T03:00");
  await page.getByRole("button", { name: "Show flow forecast" }).click();
  expect(submitted).toEqual({ schema_version: "1.0", label: "forecast_replay", source_id: "synthetic-flow-source",
    location_id: "station-b", metric: "flow", origin_utc: "2019-11-01T03:00:00Z", horizons_min: [15, 30, 60] });
  const result = page.getByRole("region", { name: "Flow forecast result" });
  await expect(result).toBeVisible();
  await expect(result.getByRole("row")).toHaveCount(4);
  await expect(result.getByRole("row", { name: /\+60 .*14\.00/ })).toBeVisible();
  await expect(result.getByRole("region", { name: "Flow history and forecast (UTC)" }).locator(".recharts-line-curve")).toHaveCount(2);
  await expect(page.getByRole("complementary", { name: "Flow data licence and limitations" })).toContainText("CC BY-NC 4.0");
  await page.getByRole("combobox", { name: "Flow sensor" }).selectOption("station-a");
  await expect(result).toHaveCount(0);
  fail = true;
  await page.getByRole("button", { name: "Show flow forecast" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "Complete past flow readings" })).toBeVisible();
  await expect(result).toHaveCount(0);
  expect(errors).toEqual([]);
});
