import { expect, test } from "@playwright/test";

const hour = "2013-07-01T13:00:00Z";
const origin = "porto-g01--861-4114";
const destination = "porto-g01--862-4115";

test("Porto GPS loads a map and estimates travel time (synthetic API)", async ({ page }) => {
  const browserErrors: string[] = [];
  page.on("pageerror", (error) => browserErrors.push(error.message));
  page.on("console", (message) => {
    if (message.type() === "error" && /worker failed to load/i.test(message.text())) browserErrors.push(message.text());
  });
  await page.route("https://tile.openstreetmap.org/**", (route) => route.abort());
  let requestedHour = "";
  let predictionInputs: unknown = null;
  await page.route("**/api/v1/gps/aggregates?**", (route) => {
    requestedHour = new URL(route.request().url()).searchParams.get("hour_utc") ?? "";
    return route.fulfill({ json: { aggregates: [
      { schema_version: "1.0", label: "synthetic", workspace: "porto", cell_id: origin,
        timestamp_utc: hour, interval_s: 3600, mean_speed_kmh: 24, count: 5 },
      { schema_version: "1.0", label: "synthetic", workspace: "porto", cell_id: destination,
        timestamp_utc: hour, interval_s: 3600, mean_speed_kmh: 42, count: 3 },
    ] } });
  });
  await page.route("**/api/v1/gps/predictions", (route) => {
    predictionInputs = route.request().postDataJSON();
    return route.fulfill({ json: { schema_version: "1.0", label: "ml_estimate", workspace: "porto",
      model_id: "synthetic-browser-model", model_version: "synthetic-v1",
      inputs: predictionInputs, travel_time_s: 123, in_supported_domain: true } });
  });

  await page.goto("/gps-sensors");
  await expect(page.getByRole("heading", { name: "Porto GPS" })).toBeVisible();
  await expect(page.getByText(/Observed: 0 cells/)).toHaveCount(0);
  await page.getByRole("button", { name: "Load speeds" }).click();
  await expect(page.getByText("Observed: 2 cells.", { exact: false })).toBeVisible();
  expect(requestedHour).toBe(hour);
  await expect(page.getByRole("img", { name: "Porto observed taxi mean speeds by cell" }).locator(".maplibregl-canvas")).toBeVisible();
  await page.getByRole("combobox", { name: "Origin cell" }).fill(origin);
  await page.getByRole("combobox", { name: "Destination cell" }).fill(destination);
  await page.getByRole("button", { name: "Estimate" }).click();
  await expect(page.getByText("Travel time: 123 seconds.", { exact: false })).toBeVisible();
  await expect(page.getByRole("main").getByText("ML estimate")).toBeVisible();
  expect(predictionInputs).toEqual({ origin_cell: origin, destination_cell: destination, departure_utc: "2013-08-24T13:00:00Z" });
  await page.getByRole("combobox", { name: "Destination cell" }).fill(origin);
  await expect(page.getByText(/Travel time: 123 seconds/)).toHaveCount(0);
  expect(browserErrors).toEqual([]);
});

test("Porto GPS distinguishes an empty hour from a failed load (synthetic API)", async ({ page }) => {
  let fail = false;
  await page.route("https://tile.openstreetmap.org/**", (route) => route.abort());
  await page.route("**/api/v1/gps/aggregates?**", (route) => fail
    ? route.fulfill({ status: 503, json: { error: { code: "unavailable", message: "Porto data unavailable" } } })
    : route.fulfill({ json: { aggregates: [] } }));
  await page.goto("/gps-sensors");
  await page.getByRole("button", { name: "Load speeds" }).click();
  await expect(page.getByText("No data for this hour.")).toBeVisible();
  await expect(page.getByText(/Observed: 0 cells/)).toHaveCount(0);
  fail = true;
  await page.getByRole("button", { name: "Load speeds" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "Porto data unavailable" })).toBeVisible();
  await expect(page.getByText("No data for this hour.")).toHaveCount(0);
  await expect(page.getByText(/Observed: 0 cells/)).toHaveCount(0);
});
