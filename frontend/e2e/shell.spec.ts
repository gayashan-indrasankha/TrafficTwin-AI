import { expect, test } from "@playwright/test";

test("opens the shell and synthetic component demo", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Traffic evidence in one workspace." })).toBeVisible();

  await page.goto("/components-demo");
  await expect(page.getByRole("heading", { name: "Shared components demo" })).toBeVisible();
  await expect(page.getByText("Synthetic", { exact: true }).first()).toBeVisible();
  await expect(page.getByRole("button", { name: "edge-a" })).toBeEnabled();
  await expect(page.getByRole("button", { name: "edge-b (not eligible)" })).toBeDisabled();
  await page.getByRole("button", { name: "edge-a" }).click();
  await expect(page.getByText("Selected edge: edge-a")).toBeVisible();
});
