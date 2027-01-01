import { expect, test } from "@playwright/test";

test("dataset explorer empty and failed API states do not invent datasets", async ({ page }) => {
  await page.route("**/api/v1/health", (route) => route.fulfill({ json: { status: "ok" } }));
  let fail = false;
  await page.route("**/api/v1/datasets", (route) => route.fulfill(fail ?
    { status: 503, json: { error: { code: "unavailable", message: "Dataset list unavailable" } } } : { json: [] }));
  await page.goto("/datasets");
  await expect(page.getByRole("heading", { name: "No dataset manifests", exact: true })).toBeVisible();
  await expect(page.getByRole("combobox")).toHaveCount(0);
  fail = true;
  await page.reload();
  await expect(page.getByRole("alert").filter({ hasText: "Dataset list unavailable" })).toBeVisible();
  await expect(page.getByRole("table")).toHaveCount(0);
});
